import { apiClient } from './client'
import type { Promotion, PaginatedResponse, OrderContext, DiscountResult } from './types'

export interface PromotionFilters {
  page?: number
  size?: number
  status?: string
  promotion_type?: string
  search?: string
}

export const promotionsApi = {
  list: async (filters: PromotionFilters = {}): Promise<PaginatedResponse<Promotion>> => {
    const params = new URLSearchParams()
    if (filters.page) params.set('page', String(filters.page))
    if (filters.size) params.set('size', String(filters.size))
    if (filters.status) params.set('status', filters.status)
    if (filters.promotion_type) params.set('promotion_type', filters.promotion_type)
    if (filters.search) params.set('search', filters.search)
    const { data } = await apiClient.get<PaginatedResponse<Promotion>>(`/promotions?${params}`)
    return data
  },

  get: async (id: number): Promise<Promotion> => {
    const { data } = await apiClient.get<Promotion>(`/promotions/${id}`)
    return data
  },

  create: async (payload: Partial<Promotion>): Promise<Promotion> => {
    const { data } = await apiClient.post<Promotion>('/promotions', payload)
    return data
  },

  update: async (id: number, payload: Partial<Promotion>): Promise<Promotion> => {
    const { data } = await apiClient.put<Promotion>(`/promotions/${id}`, payload)
    return data
  },

  delete: async (id: number): Promise<void> => {
    await apiClient.delete(`/promotions/${id}`)
  },

  activate: async (id: number): Promise<Promotion> => {
    const { data } = await apiClient.post<Promotion>(`/promotions/${id}/activate`)
    return data
  },

  pause: async (id: number): Promise<Promotion> => {
    const { data } = await apiClient.post<Promotion>(`/promotions/${id}/pause`)
    return data
  },

  simulate: async (context: OrderContext): Promise<DiscountResult[]> => {
    const { data } = await apiClient.post<DiscountResult[]>('/promotions/simulate', context)
    return data
  },

  getAnalytics: async (id: number, days = 30): Promise<{
    total_discount: number
    total_uses: number
    unique_customers: number
    avg_discount_per_order: number
    uses_over_time: Array<{ date: string; uses: number; discount_amount: number }>
    recent_applications: Array<{
      date: string
      customer_name: string
      order_number: string
      discount_amount: number
    }>
  }> => {
    const { data } = await apiClient.get(`/promotions/${id}/analytics?days=${days}`)
    return data
  },
}
