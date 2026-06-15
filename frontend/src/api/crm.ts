import { apiClient } from './client'
import type { Contact, Lead, PaginatedResponse } from './types'

export interface ContactFilters {
  page?: number
  size?: number
  search?: string
  contact_type?: string
  status?: string
}

export interface LeadFilters {
  page?: number
  size?: number
  search?: string
  stage?: string
  assigned_to?: number
}

export const crmApi = {
  contacts: {
    list: async (filters: ContactFilters = {}): Promise<PaginatedResponse<Contact>> => {
      const params = new URLSearchParams()
      Object.entries(filters).forEach(([k, v]) => { if (v !== undefined) params.set(k, String(v)) })
      const { data } = await apiClient.get<PaginatedResponse<Contact>>(`/crm/contacts?${params}`)
      return data
    },
    get: async (id: number): Promise<Contact> => {
      const { data } = await apiClient.get<Contact>(`/crm/contacts/${id}`)
      return data
    },
    create: async (payload: Partial<Contact>): Promise<Contact> => {
      const { data } = await apiClient.post<Contact>('/crm/contacts', payload)
      return data
    },
    update: async (id: number, payload: Partial<Contact>): Promise<Contact> => {
      const { data } = await apiClient.put<Contact>(`/crm/contacts/${id}`, payload)
      return data
    },
    delete: async (id: number): Promise<void> => {
      await apiClient.delete(`/crm/contacts/${id}`)
    },
  },
  leads: {
    list: async (filters: LeadFilters = {}): Promise<PaginatedResponse<Lead>> => {
      const params = new URLSearchParams()
      Object.entries(filters).forEach(([k, v]) => { if (v !== undefined) params.set(k, String(v)) })
      const { data } = await apiClient.get<PaginatedResponse<Lead>>(`/crm/leads?${params}`)
      return data
    },
    get: async (id: number): Promise<Lead> => {
      const { data } = await apiClient.get<Lead>(`/crm/leads/${id}`)
      return data
    },
    create: async (payload: Partial<Lead>): Promise<Lead> => {
      const { data } = await apiClient.post<Lead>('/crm/leads', payload)
      return data
    },
    update: async (id: number, payload: Partial<Lead>): Promise<Lead> => {
      const { data } = await apiClient.put<Lead>(`/crm/leads/${id}`, payload)
      return data
    },
    updateStage: async (id: number, stage: string): Promise<Lead> => {
      const { data } = await apiClient.patch<Lead>(`/crm/leads/${id}/stage`, { stage })
      return data
    },
    delete: async (id: number): Promise<void> => {
      await apiClient.delete(`/crm/leads/${id}`)
    },
  },
}
