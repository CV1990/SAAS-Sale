import { apiClient } from './client'
import type { Customer, SalesOrder, PriceList, PaginatedResponse } from './types'

export const salesApi = {
  customers: {
    list: async (params: Record<string, string | number> = {}): Promise<PaginatedResponse<Customer>> => {
      const searchParams = new URLSearchParams()
      Object.entries(params).forEach(([k, v]) => searchParams.set(k, String(v)))
      const { data } = await apiClient.get<PaginatedResponse<Customer>>(`/sales/customers?${searchParams}`)
      return data
    },
    get: async (id: number): Promise<Customer> => {
      const { data } = await apiClient.get<Customer>(`/sales/customers/${id}`)
      return data
    },
    create: async (payload: Partial<Customer>): Promise<Customer> => {
      const { data } = await apiClient.post<Customer>('/sales/customers', payload)
      return data
    },
    update: async (id: number, payload: Partial<Customer>): Promise<Customer> => {
      const { data } = await apiClient.put<Customer>(`/sales/customers/${id}`, payload)
      return data
    },
  },
  orders: {
    list: async (params: Record<string, string | number> = {}): Promise<PaginatedResponse<SalesOrder>> => {
      const searchParams = new URLSearchParams()
      Object.entries(params).forEach(([k, v]) => searchParams.set(k, String(v)))
      const { data } = await apiClient.get<PaginatedResponse<SalesOrder>>(`/sales/orders?${searchParams}`)
      return data
    },
    get: async (id: number): Promise<SalesOrder> => {
      const { data } = await apiClient.get<SalesOrder>(`/sales/orders/${id}`)
      return data
    },
    create: async (payload: Partial<SalesOrder>): Promise<SalesOrder> => {
      const { data } = await apiClient.post<SalesOrder>('/sales/orders', payload)
      return data
    },
    confirm: async (id: number): Promise<SalesOrder> => {
      const { data } = await apiClient.post<SalesOrder>(`/sales/orders/${id}/confirm`)
      return data
    },
    cancel: async (id: number): Promise<SalesOrder> => {
      const { data } = await apiClient.post<SalesOrder>(`/sales/orders/${id}/cancel`)
      return data
    },
  },
  priceLists: {
    list: async (): Promise<PriceList[]> => {
      const { data } = await apiClient.get<PriceList[]>('/sales/price-lists')
      return data
    },
  },
}
