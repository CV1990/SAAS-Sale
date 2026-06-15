import { apiClient } from './client'
import type { Product, ProductCategory, Warehouse, StockQuant, PaginatedResponse } from './types'

export const inventoryApi = {
  products: {
    list: async (params: Record<string, string | number> = {}): Promise<PaginatedResponse<Product>> => {
      const searchParams = new URLSearchParams()
      Object.entries(params).forEach(([k, v]) => searchParams.set(k, String(v)))
      const { data } = await apiClient.get<PaginatedResponse<Product>>(`/inventory/products?${searchParams}`)
      return data
    },
    get: async (id: number): Promise<Product> => {
      const { data } = await apiClient.get<Product>(`/inventory/products/${id}`)
      return data
    },
    create: async (payload: Partial<Product>): Promise<Product> => {
      const { data } = await apiClient.post<Product>('/inventory/products', payload)
      return data
    },
    update: async (id: number, payload: Partial<Product>): Promise<Product> => {
      const { data } = await apiClient.put<Product>(`/inventory/products/${id}`, payload)
      return data
    },
  },
  categories: {
    list: async (): Promise<ProductCategory[]> => {
      const { data } = await apiClient.get<ProductCategory[]>('/inventory/categories')
      return data
    },
  },
  warehouses: {
    list: async (): Promise<Warehouse[]> => {
      const { data } = await apiClient.get<Warehouse[]>('/inventory/warehouses')
      return data
    },
  },
  stock: {
    list: async (params: Record<string, string | number> = {}): Promise<PaginatedResponse<StockQuant>> => {
      const searchParams = new URLSearchParams()
      Object.entries(params).forEach(([k, v]) => searchParams.set(k, String(v)))
      const { data } = await apiClient.get<PaginatedResponse<StockQuant>>(`/inventory/stock?${searchParams}`)
      return data
    },
  },
}
