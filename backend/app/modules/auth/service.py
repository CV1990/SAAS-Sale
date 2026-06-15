from datetime import datetime, timezone
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status

from app.core.security import get_password_hash, verify_password, create_access_token, create_refresh_token, verify_token
from app.modules.auth.models import User, Tenant, RefreshToken, UserRole, PlanType
from app.modules.auth.schemas import UserCreate, TokenResponse, UserResponse, RegisterRequest


class AuthService:

    async def register(self, db: AsyncSession, data: RegisterRequest) -> dict:
        # Check email unique
        result = await db.execute(select(User).where(User.email == data.email))
        existing = result.scalar_one_or_none()
        if existing:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

        # Check slug unique
        result = await db.execute(select(Tenant).where(Tenant.slug == data.company_slug))
        existing_tenant = result.scalar_one_or_none()
        if existing_tenant:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Company slug already taken")

        # Create tenant
        tenant = Tenant(
            name=data.company_name,
            slug=data.company_slug,
            plan=data.plan,
            max_users=5 if data.plan == PlanType.free else (20 if data.plan == PlanType.starter else (100 if data.plan == PlanType.pro else 999)),
        )
        db.add(tenant)
        await db.flush()

        # Create admin user
        user = User(
            tenant_id=tenant.id,
            email=data.email,
            hashed_password=get_password_hash(data.password),
            full_name=data.full_name,
            role=UserRole.admin,
            is_superuser=False,
        )
        db.add(user)
        await db.flush()
        await db.refresh(user)
        await db.refresh(tenant)
        return {"user": user, "tenant": tenant}

    async def login(self, db: AsyncSession, email: str, password: str) -> TokenResponse:
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if not user or not verify_password(password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        if not user.is_active:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user account")

        # Update last login
        user.last_login = datetime.now(timezone.utc)

        # Create tokens
        access_token = create_access_token({"sub": str(user.id), "tenant_id": user.tenant_id, "role": user.role.value})
        refresh_token_str = create_refresh_token({"sub": str(user.id)})

        # Decode refresh token to get expiry
        payload = verify_token(refresh_token_str)
        expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)

        # Save refresh token
        rt = RefreshToken(user_id=user.id, token=refresh_token_str, expires_at=expires_at)
        db.add(rt)
        await db.flush()
        await db.refresh(user)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token_str,
            token_type="bearer",
            user=UserResponse.model_validate(user),
        )

    async def refresh_token(self, db: AsyncSession, token: str) -> TokenResponse:
        payload = verify_token(token)
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")

        result = await db.execute(select(RefreshToken).where(RefreshToken.token == token))
        rt = result.scalar_one_or_none()
        if not rt or rt.revoked:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token revoked or not found")
        if rt.expires_at < datetime.now(timezone.utc):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token expired")

        result = await db.execute(select(User).where(User.id == rt.user_id))
        user = result.scalar_one_or_none()
        if not user or not user.is_active:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or inactive")

        # Revoke old token
        rt.revoked = True

        # Issue new tokens
        access_token = create_access_token({"sub": str(user.id), "tenant_id": user.tenant_id, "role": user.role.value})
        new_refresh_token = create_refresh_token({"sub": str(user.id)})
        new_payload = verify_token(new_refresh_token)
        new_expires_at = datetime.fromtimestamp(new_payload["exp"], tz=timezone.utc)

        new_rt = RefreshToken(user_id=user.id, token=new_refresh_token, expires_at=new_expires_at)
        db.add(new_rt)
        await db.flush()
        await db.refresh(user)

        return TokenResponse(
            access_token=access_token,
            refresh_token=new_refresh_token,
            token_type="bearer",
            user=UserResponse.model_validate(user),
        )

    async def logout(self, db: AsyncSession, token: str) -> None:
        result = await db.execute(select(RefreshToken).where(RefreshToken.token == token))
        rt = result.scalar_one_or_none()
        if rt:
            rt.revoked = True

    async def get_user_by_id(self, db: AsyncSession, user_id: int) -> Optional[User]:
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    async def get_user_by_email(self, db: AsyncSession, email: str) -> Optional[User]:
        result = await db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()


auth_service = AuthService()
