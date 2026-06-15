import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { Plus, Play, Pause, Trash2, BarChart2, Edit, Tag, Percent, DollarSign, Gift, Layers, TrendingUp } from 'lucide-react'
import PageHeader from '@/shared/components/PageHeader'
import StatusBadge from '@/shared/components/StatusBadge'
import apiClient from '@/api/client'
import type { Promotion } from '@/api/types'

const TYPE_ICONS: Record<string, React.ElementType> = {
  percentage: Percent,
  fixed_amount: DollarSign,
  buy_x_get_y: Gift,
  tiered: TrendingUp,
  bundle: Layers,
  free_product: Gift,
  free_shipping: Tag,
}

const TYPE_LABELS: Record<string, string> = {
  percentage: '% Percentage',
  fixed_amount: 'Fixed Amount',
  buy_x_get_y: 'Buy X Get Y',
  tiered: 'Tiered',
  bundle: 'Bundle',
  free_product: 'Free Product',
  free_shipping: 'Free Shipping',
}

export default function PromotionsPage() {
  const [statusFilter, setStatusFilter] = useState<string>('all')
  const qc = useQueryClient()

  const { data, isLoading } = useQuery({
    queryKey: ['promotions', statusFilter],
    queryFn: () =>
      apiClient
        .get('/promotions', { params: statusFilter !== 'all' ? { status: statusFilter } : {} })
        .then(r => r.data),
  })

  const activateMutation = useMutation({
    mutationFn: (id: number) => apiClient.post(`/promotions/${id}/activate`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['promotions'] }),
  })

  const pauseMutation = useMutation({
    mutationFn: (id: number) => apiClient.post(`/promotions/${id}/pause`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['promotions'] }),
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => apiClient.delete(`/promotions/${id}`),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['promotions'] }),
  })

  const promotions: Promotion[] = data?.items ?? []
  const tabs = ['all', 'active', 'draft', 'paused', 'expired']

  return (
    <div className="space-y-5">
      <PageHeader
        title="Promotions"
        subtitle="Create and manage promotional campaigns with advanced targeting rules."
        actions={
          <Link
            to="/promotions/create"
            className="inline-flex items-center gap-2 bg-blue-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-blue-700"
          >
            <Plus className="h-4 w-4" />
            New Promotion
          </Link>
        }
      />

      {/* Status Tabs */}
      <div className="flex gap-1 border-b border-gray-200">
        {tabs.map(tab => (
          <button
            key={tab}
            onClick={() => setStatusFilter(tab)}
            className={`px-4 py-2 text-sm font-medium capitalize border-b-2 transition-colors ${
              statusFilter === tab
                ? 'border-blue-600 text-blue-600'
                : 'border-transparent text-gray-500 hover:text-gray-700'
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

      {/* Table */}
      <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
        {isLoading ? (
          <div className="p-8 text-center text-gray-400">Loading promotions...</div>
        ) : promotions.length === 0 ? (
          <div className="p-12 text-center">
            <Tag className="h-10 w-10 text-gray-300 mx-auto mb-3" />
            <p className="text-gray-500 font-medium">No promotions yet</p>
            <p className="text-gray-400 text-sm mt-1">Create your first promotion to get started</p>
            <Link
              to="/promotions/create"
              className="mt-4 inline-flex items-center gap-2 bg-blue-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-blue-700"
            >
              <Plus className="h-4 w-4" />
              New Promotion
            </Link>
          </div>
        ) : (
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-xs text-gray-400 border-b border-gray-100 bg-gray-50">
                <th className="px-5 py-3 font-medium">Name</th>
                <th className="px-5 py-3 font-medium">Type</th>
                <th className="px-5 py-3 font-medium">Status</th>
                <th className="px-5 py-3 font-medium">Priority</th>
                <th className="px-5 py-3 font-medium">Valid Period</th>
                <th className="px-5 py-3 font-medium">Uses</th>
                <th className="px-5 py-3 font-medium">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-50">
              {promotions.map(promo => {
                const TypeIcon = TYPE_ICONS[promo.type] ?? Tag
                return (
                  <tr key={promo.id} className="hover:bg-gray-50">
                    <td className="px-5 py-3">
                      <div>
                        <p className="font-medium text-gray-900">{promo.name}</p>
                        {promo.code && (
                          <span className="text-xs text-gray-400 font-mono">Code: {promo.code}</span>
                        )}
                      </div>
                    </td>
                    <td className="px-5 py-3">
                      <span className="inline-flex items-center gap-1.5 text-gray-600">
                        <TypeIcon className="h-3.5 w-3.5" />
                        {TYPE_LABELS[promo.type] ?? promo.type}
                      </span>
                    </td>
                    <td className="px-5 py-3">
                      <StatusBadge status={promo.status} />
                    </td>
                    <td className="px-5 py-3 text-gray-600">{promo.priority}</td>
                    <td className="px-5 py-3 text-gray-500 text-xs">
                      {promo.valid_from ? new Date(promo.valid_from).toLocaleDateString() : '—'} →{' '}
                      {promo.valid_to ? new Date(promo.valid_to).toLocaleDateString() : '∞'}
                    </td>
                    <td className="px-5 py-3 text-gray-600">
                      {promo.current_uses}
                      {promo.max_uses_total ? `/${promo.max_uses_total}` : ''}
                    </td>
                    <td className="px-5 py-3">
                      <div className="flex items-center gap-1">
                        {promo.status === 'draft' || promo.status === 'paused' ? (
                          <button
                            onClick={() => activateMutation.mutate(promo.id)}
                            className="p-1.5 text-green-600 hover:bg-green-50 rounded"
                            title="Activate"
                          >
                            <Play className="h-3.5 w-3.5" />
                          </button>
                        ) : promo.status === 'active' ? (
                          <button
                            onClick={() => pauseMutation.mutate(promo.id)}
                            className="p-1.5 text-yellow-600 hover:bg-yellow-50 rounded"
                            title="Pause"
                          >
                            <Pause className="h-3.5 w-3.5" />
                          </button>
                        ) : null}
                        <Link
                          to={`/promotions/${promo.id}/edit`}
                          className="p-1.5 text-blue-600 hover:bg-blue-50 rounded"
                          title="Edit"
                        >
                          <Edit className="h-3.5 w-3.5" />
                        </Link>
                        <Link
                          to={`/promotions/${promo.id}/analytics`}
                          className="p-1.5 text-purple-600 hover:bg-purple-50 rounded"
                          title="Analytics"
                        >
                          <BarChart2 className="h-3.5 w-3.5" />
                        </Link>
                        <button
                          onClick={() => {
                            if (confirm('Delete this promotion?')) deleteMutation.mutate(promo.id)
                          }}
                          className="p-1.5 text-red-400 hover:bg-red-50 rounded"
                          title="Delete"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
