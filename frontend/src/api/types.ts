// Pagination
export interface PaginatedResponse<T> {
  items: T[]
  total: number
  page: number
  size: number
  pages: number
}

export interface ApiError {
  detail: string
  status_code: number
}

// Auth
export interface User {
  id: number
  email: string
  full_name: string
  role: string
  tenant_id: number
  is_active: boolean
  created_at: string
}

export interface Tenant {
  id: number
  name: string
  slug: string
  is_active: boolean
  created_at: string
}

// CRM
export interface Contact {
  id: number
  name: string
  email: string
  phone?: string
  mobile?: string
  company?: string
  region?: string
  country?: string
  contact_type: 'lead' | 'customer' | 'partner' | 'supplier'
  status: 'active' | 'inactive' | 'prospect'
  assigned_to?: number
  assigned_to_name?: string
  notes?: string
  tags?: string[]
  created_at: string
  updated_at: string
}

export interface Lead {
  id: number
  title: string
  contact_id?: number
  contact_name?: string
  contact_email?: string
  expected_value?: number
  probability?: number
  stage: 'new' | 'qualified' | 'proposal' | 'negotiation' | 'won' | 'lost'
  close_date?: string
  assigned_to?: number
  assigned_to_name?: string
  notes?: string
  created_at: string
  updated_at: string
}

export interface Pipeline {
  id: number
  name: string
  stages: PipelineStage[]
}

export interface PipelineStage {
  id: number
  name: string
  order: number
  leads_count: number
  leads_value: number
}

export interface Activity {
  id: number
  type: 'call' | 'email' | 'meeting' | 'task' | 'note'
  title: string
  description?: string
  due_date?: string
  done: boolean
  contact_id?: number
  lead_id?: number
  assigned_to?: number
  created_at: string
}

// Sales
export interface Customer {
  id: number
  name: string
  email: string
  phone?: string
  address?: string
  city?: string
  region?: string
  country?: string
  customer_type: 'B2B' | 'B2C'
  segment?: string
  credit_limit?: number
  balance?: number
  is_active: boolean
  created_at: string
}

export interface SalesOrder {
  id: number
  order_number: string
  customer_id: number
  customer_name: string
  order_date: string
  delivery_date?: string
  status: 'draft' | 'confirmed' | 'shipped' | 'delivered' | 'cancelled'
  subtotal: number
  discount_total: number
  tax_total: number
  total: number
  currency: string
  lines: SalesOrderLine[]
  notes?: string
  created_at: string
}

export interface SalesOrderLine {
  id: number
  order_id: number
  product_id: number
  product_name: string
  product_sku: string
  quantity: number
  unit_price: number
  discount_percent: number
  discount_amount: number
  tax_percent: number
  subtotal: number
  total: number
}

export interface PriceList {
  id: number
  name: string
  currency: string
  is_active: boolean
  start_date?: string
  end_date?: string
  items_count: number
  created_at: string
}

// Inventory
export interface Product {
  id: number
  name: string
  sku: string
  description?: string
  category_id?: number
  category_name?: string
  price: number
  cost?: number
  currency: string
  unit_of_measure: string
  weight?: number
  is_active: boolean
  track_inventory: boolean
  stock_quantity?: number
  reorder_point?: number
  image_url?: string
  created_at: string
}

export interface ProductCategory {
  id: number
  name: string
  parent_id?: number
  products_count: number
}

export interface Warehouse {
  id: number
  name: string
  code: string
  address?: string
  city?: string
  country?: string
  is_active: boolean
  products_count: number
  total_value?: number
}

export interface StockQuant {
  id: number
  product_id: number
  product_name: string
  product_sku: string
  warehouse_id: number
  warehouse_name: string
  quantity: number
  reserved_quantity: number
  available_quantity: number
  unit_cost?: number
  total_value?: number
}

// Promotions
export type PromotionType =
  | 'percentage'
  | 'fixed_amount'
  | 'buy_x_get_y'
  | 'bundle'
  | 'free_shipping'
  | 'tiered'
  | 'free_product'

export type PromotionStatus = 'draft' | 'active' | 'paused' | 'expired' | 'scheduled'

export interface PromotionCondition {
  id?: number
  promotion_id?: number
  condition_type: string
  operator: string
  value: string | number | string[]
  negate: boolean
  group_id?: number
}

export interface PromotionDiscount {
  id?: number
  promotion_id?: number
  discount_type: PromotionType
  discount_value?: number
  max_discount_cap?: number
  buy_quantity?: number
  get_quantity?: number
  get_product_id?: number
  get_discount_percent?: number
  applies_to: 'entire_order' | 'specific_products' | 'specific_categories' | 'cheapest_item' | 'most_expensive_item'
  product_ids?: number[]
  category_ids?: number[]
  tiers?: DiscountTier[]
  free_product_id?: number
  free_product_qty?: number
}

export interface DiscountTier {
  min_quantity: number
  discount_percent: number
}

export interface PromotionRegion {
  id?: number
  promotion_id?: number
  region_type: 'country' | 'state' | 'city' | 'territory'
  region_code: string
  region_name: string
}

export interface Promotion {
  id: number
  name: string
  description?: string
  promo_code?: string
  promotion_type: PromotionType
  status: PromotionStatus
  priority: number
  is_combinable: boolean
  valid_from?: string
  valid_to?: string
  max_uses_total?: number
  max_uses_per_customer?: number
  current_uses: number
  conditions: PromotionCondition[]
  discounts: PromotionDiscount[]
  regions: PromotionRegion[]
  created_at: string
  updated_at: string
}

export interface OrderContext {
  customer_id?: number
  customer_type?: string
  customer_segment?: string
  customer_region?: string
  is_first_order?: boolean
  loyalty_points?: number
  order_date: string
  channel?: string
  payment_method?: string
  cart_items: CartItem[]
}

export interface CartItem {
  product_id: number
  product_name: string
  quantity: number
  unit_price: number
  category_id?: number
}

export interface DiscountResult {
  promotion_id: number
  promotion_name: string
  discount_amount: number
  discount_type: PromotionType
  applied_to: string
  conditions_matched: string[]
  promo_code_used?: string
}

// SAP Integration
export interface SAPSyncLog {
  id: number
  entity_type: string
  sync_type: 'full' | 'incremental' | 'manual'
  started_at: string
  completed_at?: string
  duration_seconds?: number
  records_processed: number
  records_success: number
  records_failed: number
  status: 'running' | 'success' | 'failed' | 'partial'
  error_message?: string
  error_details?: Record<string, unknown>
}

export interface SAPMapping {
  id: number
  entity_type: string
  local_id: number
  sap_id: string
  last_synced_at: string
  sync_status: 'synced' | 'pending' | 'error'
}

export interface SAPConnectionStatus {
  connected: boolean
  last_check: string
  sap_system: string
  sap_client: string
  error?: string
}
