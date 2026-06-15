"""
SAP 4/HANA Connector.

Supports REST (OData v4) via httpx async with:
- Session-based basic auth
- CSRF token management (required for mutating calls)
- Exponential backoff retry (max 3 retries)
- ETag-aware requests for delta sync
- Optional RFC connection (pyrfc) for direct BAPI/FM calls
"""
from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# OData endpoint registry
# ---------------------------------------------------------------------------

ODATA_ENDPOINTS = {
    "business_partners": "/sap/opu/odata/sap/API_BUSINESS_PARTNER/A_BusinessPartner",
    "material_documents": "/sap/opu/odata/sap/API_MATERIAL_DOCUMENT_SRV/A_MaterialDocumentHeader",
    "stock": "/sap/opu/odata/sap/API_MATERIAL_STOCK_SRV/A_MatlStkInAcctMod",
    "sales_orders": "/sap/opu/odata/sap/API_SALES_ORDER_SRV/A_SalesOrder",
    "purchase_orders": "/sap/opu/odata/sap/API_PURCHASEORDER_PROCESS_SRV/A_PurchaseOrder",
    "gl_accounts": "/sap/opu/odata/sap/API_GL_ACCOUNT_MASTER_DATA_SRV/A_GLAccountInChartOfAccounts",
}

_RETRY_DELAYS = [1.0, 2.0, 4.0]  # exponential backoff (seconds)


class SAPConnectionError(Exception):
    """Raised when we can't reach the SAP system."""


class SAPAuthError(SAPConnectionError):
    """Authentication failure against SAP."""


class SAPResponseError(SAPConnectionError):
    """SAP returned an unexpected / error response."""


# ---------------------------------------------------------------------------
# REST (OData) connector
# ---------------------------------------------------------------------------


class SAPODataConnector:
    """
    Async HTTP connector for SAP S/4HANA Cloud Public APIs (OData v2/v4).

    Usage::

        async with SAPODataConnector() as sap:
            partners = await sap.list("business_partners", top=100)
    """

    def __init__(
        self,
        base_url: Optional[str] = None,
        username: Optional[str] = None,
        password: Optional[str] = None,
        timeout: int = 30,
    ) -> None:
        self.base_url = (base_url or settings.SAP_BASE_URL).rstrip("/")
        self.username = username or settings.SAP_USER
        self.password = password or settings.SAP_PASSWORD
        self.timeout = timeout
        self._client: Optional[httpx.AsyncClient] = None
        self._csrf_token: Optional[str] = None

    async def __aenter__(self) -> "SAPODataConnector":
        await self._init_client()
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()

    async def _init_client(self) -> None:
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            auth=(self.username, self.password),
            headers={
                "Accept": "application/json",
                "sap-client": settings.SAP_CLIENT,
            },
            timeout=self.timeout,
            follow_redirects=True,
        )
        await self._fetch_csrf_token()

    async def _fetch_csrf_token(self) -> None:
        """Fetch and store the CSRF token required for mutating requests."""
        if not self._client:
            return
        try:
            resp = await self._client.get(
                "/sap/opu/odata/sap/API_BUSINESS_PARTNER/",
                headers={"x-csrf-token": "Fetch"},
            )
            self._csrf_token = resp.headers.get("x-csrf-token")
            logger.debug(f"SAP CSRF token acquired: {'yes' if self._csrf_token else 'no'}")
        except Exception as exc:
            logger.warning(f"Could not fetch CSRF token: {exc}")

    async def close(self) -> None:
        if self._client:
            await self._client.aclose()
            self._client = None

    # ------------------------------------------------------------------
    # Internal request helper with retry / backoff
    # ------------------------------------------------------------------

    async def _request(
        self,
        method: str,
        url: str,
        *,
        params: Optional[Dict] = None,
        json: Optional[Any] = None,
        headers: Optional[Dict] = None,
        etag: Optional[str] = None,
    ) -> httpx.Response:
        if not self._client:
            await self._init_client()

        req_headers: Dict[str, str] = {}
        if headers:
            req_headers.update(headers)
        if method.upper() in ("POST", "PUT", "PATCH", "DELETE") and self._csrf_token:
            req_headers["x-csrf-token"] = self._csrf_token
        if etag:
            req_headers["If-Match"] = etag

        last_exc: Optional[Exception] = None
        for attempt, delay in enumerate([0.0] + _RETRY_DELAYS, start=1):
            if delay:
                await asyncio.sleep(delay)
            try:
                resp = await self._client.request(  # type: ignore[union-attr]
                    method,
                    url,
                    params=params,
                    json=json,
                    headers=req_headers,
                )
                if resp.status_code == 401:
                    raise SAPAuthError("SAP authentication failed (401)")
                if resp.status_code == 403 and "csrf" in resp.text.lower():
                    # Token expired – re-fetch and retry once
                    await self._fetch_csrf_token()
                    req_headers["x-csrf-token"] = self._csrf_token or ""
                    continue
                if resp.status_code >= 500:
                    logger.warning(f"SAP server error {resp.status_code} on attempt {attempt}: {resp.text[:200]}")
                    last_exc = SAPResponseError(f"SAP returned {resp.status_code}")
                    continue
                return resp
            except (httpx.TimeoutException, httpx.NetworkError) as exc:
                logger.warning(f"SAP request error on attempt {attempt}: {exc}")
                last_exc = SAPConnectionError(str(exc))
                continue

        raise last_exc or SAPConnectionError("SAP request failed after retries")

    # ------------------------------------------------------------------
    # OData CRUD helpers
    # ------------------------------------------------------------------

    async def list(
        self,
        endpoint_key: str,
        top: int = 100,
        skip: int = 0,
        filters: Optional[str] = None,
        select: Optional[str] = None,
        expand: Optional[str] = None,
        updated_since: Optional[str] = None,  # ISO datetime string for delta sync
    ) -> List[Dict]:
        """Retrieve a list of entities from an OData endpoint."""
        url = ODATA_ENDPOINTS.get(endpoint_key, endpoint_key)
        params: Dict[str, Any] = {
            "$format": "json",
            "$top": top,
            "$skip": skip,
        }
        if filters:
            params["$filter"] = filters
        if updated_since:
            delta_filter = f"LastChangeDateTime ge datetime'{updated_since}'"
            params["$filter"] = (
                f"({params['$filter']}) and {delta_filter}" if filters else delta_filter
            )
        if select:
            params["$select"] = select
        if expand:
            params["$expand"] = expand

        resp = await self._request("GET", url, params=params)
        if resp.status_code == 200:
            data = resp.json()
            # OData v2 wraps in {"d": {"results": [...]}}
            if "d" in data:
                return data["d"].get("results", [])
            # OData v4 uses {"value": [...]}
            return data.get("value", [])
        raise SAPResponseError(f"List failed ({resp.status_code}): {resp.text[:300]}")

    async def get(
        self,
        endpoint_key: str,
        entity_key: str,
        select: Optional[str] = None,
        expand: Optional[str] = None,
    ) -> Dict:
        """Retrieve a single entity by its OData key."""
        base_url = ODATA_ENDPOINTS.get(endpoint_key, endpoint_key)
        url = f"{base_url}('{entity_key}')"
        params: Dict[str, Any] = {"$format": "json"}
        if select:
            params["$select"] = select
        if expand:
            params["$expand"] = expand
        resp = await self._request("GET", url, params=params)
        if resp.status_code == 200:
            data = resp.json()
            return data.get("d", data)
        if resp.status_code == 404:
            raise KeyError(f"SAP entity not found: {url}")
        raise SAPResponseError(f"GET failed ({resp.status_code}): {resp.text[:300]}")

    async def create(self, endpoint_key: str, payload: Dict) -> Dict:
        """Create an entity via OData POST."""
        url = ODATA_ENDPOINTS.get(endpoint_key, endpoint_key)
        resp = await self._request("POST", url, json=payload)
        if resp.status_code in (200, 201):
            data = resp.json()
            return data.get("d", data)
        raise SAPResponseError(f"Create failed ({resp.status_code}): {resp.text[:300]}")

    async def update(self, endpoint_key: str, entity_key: str, payload: Dict, etag: Optional[str] = None) -> bool:
        """Update an entity via OData PATCH."""
        base_url = ODATA_ENDPOINTS.get(endpoint_key, endpoint_key)
        url = f"{base_url}('{entity_key}')"
        etag_header = etag or "*"  # "*" = unconditional update
        resp = await self._request("PATCH", url, json=payload, etag=etag_header)
        return resp.status_code in (200, 204)

    async def delete(self, endpoint_key: str, entity_key: str, etag: Optional[str] = None) -> bool:
        """Delete an entity via OData DELETE."""
        base_url = ODATA_ENDPOINTS.get(endpoint_key, endpoint_key)
        url = f"{base_url}('{entity_key}')"
        resp = await self._request("DELETE", url, etag=etag or "*")
        return resp.status_code in (200, 204)

    # ------------------------------------------------------------------
    # Domain-specific shortcuts
    # ------------------------------------------------------------------

    async def get_business_partners(self, top: int = 100, skip: int = 0, updated_since: Optional[str] = None) -> List[Dict]:
        return await self.list("business_partners", top=top, skip=skip, updated_since=updated_since)

    async def get_sales_orders(self, top: int = 100, skip: int = 0, updated_since: Optional[str] = None) -> List[Dict]:
        return await self.list("sales_orders", top=top, skip=skip, updated_since=updated_since, expand="to_Item")

    async def get_purchase_orders(self, top: int = 100, skip: int = 0, updated_since: Optional[str] = None) -> List[Dict]:
        return await self.list("purchase_orders", top=top, skip=skip, updated_since=updated_since)

    async def get_stock(self, material: Optional[str] = None, plant: Optional[str] = None, top: int = 500) -> List[Dict]:
        filters = []
        if material:
            filters.append(f"Material eq '{material}'")
        if plant:
            filters.append(f"Plant eq '{plant}'")
        filter_str = " and ".join(filters) if filters else None
        return await self.list("stock", top=top, filters=filter_str)

    async def get_gl_accounts(self, chart: str = "INT", top: int = 500) -> List[Dict]:
        return await self.list("gl_accounts", top=top, filters=f"ChartOfAccounts eq '{chart}'")

    async def post_sales_order(self, payload: Dict) -> Dict:
        return await self.create("sales_orders", payload)


# ---------------------------------------------------------------------------
# RFC connector (optional — requires pyrfc library and SAP NW RFC SDK)
# ---------------------------------------------------------------------------


class SAPRFCConnector:
    """
    Wrapper around pyrfc for direct BAPI / Function Module calls.
    pyrfc and the SAP NW RFC SDK are NOT installed by default — this
    connector gracefully fails with a clear error if they are missing.
    """

    def __init__(self) -> None:
        self._conn: Any = None

    def connect(self) -> None:
        try:
            import pyrfc  # type: ignore[import]
        except ImportError:
            raise ImportError(
                "pyrfc is not installed. Install it together with the SAP NW RFC SDK "
                "to use RFC connections. REST/OData is the recommended integration method."
            )
        params = {
            "ashost": settings.SAP_HOST,
            "sysnr": settings.SAP_SYSTEM_ID or "00",
            "client": settings.SAP_CLIENT,
            "user": settings.SAP_USER,
            "passwd": settings.SAP_PASSWORD,
            "lang": "EN",
        }
        self._conn = pyrfc.Connection(**params)  # type: ignore[attr-defined]
        logger.info(f"SAP RFC connection established to {settings.SAP_HOST}")

    def call(self, function_name: str, **params: Any) -> Dict:
        if not self._conn:
            self.connect()
        return self._conn.call(function_name, **params)

    def close(self) -> None:
        if self._conn:
            self._conn.close()
            self._conn = None

    # ------------------------------------------------------------------
    # Common BAPI wrappers
    # ------------------------------------------------------------------

    def get_customer_data(self, customer_no: str) -> Dict:
        return self.call("BAPI_CUSTOMER_GETDETAIL2", CUSTOMERNO=customer_no)

    def create_sales_order(self, order_header: Dict, order_items: List[Dict]) -> Dict:
        return self.call(
            "BAPI_SALESORDER_CREATEFROMDAT2",
            ORDER_HEADER_IN=order_header,
            ORDER_ITEMS_IN=order_items,
        )

    def get_material(self, material: str, plant: str) -> Dict:
        return self.call(
            "BAPI_MATERIAL_GET_ALL",
            MATERIAL=material,
            PLANT=plant,
        )

    def check_availability(self, material: str, plant: str, req_qty: float) -> Dict:
        return self.call(
            "BAPI_MATERIAL_AVAILABILITY",
            MATERIAL=material,
            PLANT=plant,
            REQ_QTY=req_qty,
        )


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------


def get_sap_connector() -> SAPODataConnector:
    """FastAPI dependency: returns a REST connector (preferred)."""
    return SAPODataConnector()
