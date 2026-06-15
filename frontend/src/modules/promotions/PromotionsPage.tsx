import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { promotionsApi } from '@/api/promotions'
import { PageHeader } from '@/shared/components/PageHeader'
import { StatusBadge } from '@/shared/components/StatusBadge'
import { Promotion, PromotionType } from '@/api/types'
import {
  Plus, Search, Tag, Percent, DollarSign, Gift, Package, Truck, BarChart2, Layers,
  Play, Pause, Edit, Trash2, TrendingUp, Filter, MoreHorizontal
} from 'lucide-react'
import * as DropdownMenu from '@radix-ui/react-dropdown-menu'
import { PromotionSimulator } from './PromotionSimulator'
import { clsx } from 'clsx'

const PROMO_TYPE_CONFIG: Record<PromotionType, { label: string; icon: React.ReactNode; color: string }> = {
  percentage: { label: 'Percentage Off', icon: <Percent size={14} />, color: 'bg-blue-100 text-blue-700' },
  fixed_amount: { label: 'Fixed Amount', icon: <DollarSign size={14} />, color: 'bg-green-100 text-green-700' },
  buy_x_get_y: { label: 'Buy X Get Y', icon: <Gift size={14} />, color: 'bg-purple-100 text-purple-700' },
  bundle: { label: 'Bundle', icon: <Package size={14} />, color: 'bg-orange-100 text-orange-700' },
  free_shipping: { label: 'Free Shipping', icon: <Truck size={14} />, color: 'bg-teal-100 text-teal-700' },
  tiered: { label: 'Tiered', icon: <BarChart2 size={14} />, color: 'bg-indigo-100 text-indigo-700' },
  free_product: { label: 'Free Product', icon: <Layers size={14} />, color: 'bg-rose-100 text-rose-700' },
}

const STATUS_FILTERS = ['all', 'active', 'draft', 'paused', 'expired', 'scheduled'] as const

const mockPromotions: Promotion[] = [
  {
    id: 1, name: 'Summer Sale 20% Off', description: 'Seasonal discount for all products', promo_code: 'SUMMER20',
    promotion_type: 'percentage', status: 'active', priority: 80, is_combinable: false,
    valid_from: '2024-06-01', valid_to: '2024-08-31', max_uses_total: 500, max_uses_per_customer: 2,
    current_uses: 187, conditions: [], discounts: [], regions: [
      { region_type: 'territory', region_code: 'LATAM', region_name: 'Latin America' },
      { region_type: 'territory', region_code: 'EMEA', region_name: 'Europe, Middle East & Africa' },
    ],
    created_at: '2024-05-15', updated_at: '2024-06-01'
  },
  {
    id: 2, name: 'VIP Bundle Deal', description: 'Exclusive bundle for VIP customers',
    promotion_type: 'bundle', status: 'active', priority: 90, is_combinable: false,
    valid_from: '2024-01-01', valid_to: '2024-12-31', max_uses_per_customer: 1,
    current_uses: 45, conditions: [], discounts: [], regions: [],
    created_at: '2024-01-01', updated_at: '2024-01-15'
  },
  {
    id: 3, name: 'LATAM Free Shipping', description: 'Free shipping for LATAM region orders over $100',
    promo_code: 'FREESHIP', promotion_type: 'free_shipping', status: 'active', priority: 70, is_combinable: true,
    valid_from: '2024-01-01', max_uses_total: 1000,
    current_uses: 321, conditions: [], discounts: [], regions: [
      { region_type: 'territory', region_code: 'LATAM', region_name: 'Latin America' },
    ],
    created_at: '2024-01-01', updated_at: '2024-01-01'
  },
  {
    id: 4, name: 'Buy 2 Get 1 Free', description: 'Purchase 2 items and get 1 free',
    promotion_type: 'buy_x_get_y', status: 'draft', priority: 60, is_combinable: false,
    valid_from: '2024-02-01', valid_to: '2024-02-29', max_uses_total: 200,
    current_uses: 0, conditions: [], discounts: [], regions: [],
    created_at: '2024-01-20', updated_at: '2024-01-20'
  },
  {
    id: 5, name: 'New Customer $50 Off', description: 'First-time customer discount',
    promo_code: 'WELCOME50', promotion_type: 'fixed_amount', status: 'active', priority: 85, is_combinable: false,
    valid_from: '2024-01-01', current_uses: 892, conditions: [], discounts: [], regions: [],
    created_at: '2024-01-01', updated_at: '2024-01-01'
  },
  {
    id: 6, name: 'Tiered Volume Discount', description: 'Volume-based tiered discounts',
    promotion_type: 'tiered', status: 'paused', priority: 50, is_combinable: true,
    valid_from: '2024-01-01', valid_to: '2024-06-30',
    current_uses: 134, conditions: [], discounts: [], regions: [],
    created_at: '2023-12-01', updated_at: '2024-02-15'
  },
]

function PromotionTypeChip({ type }: { type: PromotionType }) {
  const config = PROMO_TYPE_CONFIG[type]
  return (
    <span className={clsx('badge font-medium flex items-center gap-1', config.color)}>
      {config.icon}
      {config.label}
    </span>
  )
}

function UsageBar({ current, max }: { current: number; max?: number }) {
  if (!max) return <span className="text-slate-500 text-sm">{current} uses</span>
  const pct = Math.min((current / max) * 100, 100)
  const color = pct >= 90 ? 'bg-red-500' : pct >= 70 ? 'bg-amber-500' : 'bg-brand-500'
  return (
    <div className="flex items-center gap-2 min-w-[100px]">
      <div className="flex-1 bg-slate-200 rounded-full h-1.5">
        <div className={`${color} h-1.5 rounded-full transition-all`} style={{ width: `${pct}%` }} />
      </div>
      <span className="text-xs text-slate-500 shrink-0">{current}/{max}</span>
    </div>
  )
}

export function PromotionsPage() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState<string>('all')
  const [typeFilter, setTypeFilter] = useState('')
  const [simulatorOpen, setSimulatorOpen] = useState(false)

  const { data, isLoading } = useQuery({
    queryKey: ['promotions', { search, statusFilter, typeFilter }],
    queryFn: () => promotionsApi.list({ search, status: statusFilter !== 'all' ? statusFilter : undefined, promotion_type: typeFilter || undefined }),
    retry: false,
  })

  const activateMutation = useMutation({
    mutationFn: (id: number) => promotionsApi.activate(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['promotions'] }),
  })

  const pauseMutation = useMutation({
    mutationFn: (id: number) => promotionsApi.pause(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['promotions'] }),
  })

  const deleteMutation = useMutation({
    mutationFn: (id: number) => promotionsApi.delete(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['promotions'] }),
  })

  const promotions = data?.items ?? mockPromotions
  const filteredMock = mockPromotions.filter(p => {
    const matchSearch = !search || p.name.toLowerCase().includes(search.toLowerCase())
    const matchStatus = statusFilter === 'all' || p.status === statusFilter
    const matchType = !typeFilter || p.promotion_type === typeFilter
    return matchSearch && matchStatus && matchType
  })
  const displayData = data ? promotions : filteredMock

  return (
    <div className="space-y-6">
      <PageHeader
        title="Promotions"
        subtitle="Manage discount rules, promotional campaigns and pricing strategies"
        actions={
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSimulatorOpen(true)}
              className="btn-secondary btn-sm"
            >
              <TrendingUp size={16} />
              Simulator
            </button>
            <button
              onClick={() => navigate('/promotions/create')}
              className="btn-primary btn-sm"
            >
              <Plus size={16} />
              Create Promotion
            </button>
          </div>
        }
      />

      {/* Stats row */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        {[
          { label: 'Total Active', value: mockPromotions.filter(p => p.status === 'active').length, color: 'text-emerald-600' },
          { label: 'Draft', value: mockPromotions.filter(p => p.status === 'draft').length, color: 'text-slate-600' },
          { label: 'Total Uses Today', value: '1,579', color: 'text-brand-600' },
          { label: 'Discount Given (MTD)', value: '$42,300', color: 'text-violet-600' },
        ].map(stat => (
          <div key={stat.label} className="card p-4">
            <p className="text-xs text-slate-500 font-medium">{stat.label}</p>
            <p className={`text-xl font-bold mt-1 ${stat.color}`}>{stat.value}</p>
          </div>
        ))}
      </div>

      {/* Filters */}
      <div className="flex flex-col lg:flex-row gap-4">
        <div className="relative flex-1 max-w-sm">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            placeholder="Search promotions..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="input pl-9"
          />
        </div>
        <div className="flex gap-1 bg-slate-100 rounded-lg p-1 overflow-x-auto">
          {STATUS_FILTERS.map((s) => (
            <button
              key={s}
              onClick={() => setStatusFilter(s)}
              className={`px-3 py-1.5 rounded-md text-sm font-medium capitalize transition-colors whitespace-nowrap ${statusFilter === s ? 'bg-white shadow-sm text-slate-900' : 'text-slate-600 hover:text-slate-900'}`}
            >
              {s}
            </button>
          ))}
        </div>
        <div className="flex items-center gap-2">
          <Filter size={16} className="text-slate-400" />
          <select
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
            className="select w-auto text-sm"
          >
            <option value="">All types</option>
            {Object.entries(PROMO_TYPE_CONFIG).map(([key, cfg]) => (
              <option key={key} value={key}>{cfg.label}</option>
            ))}
          </select>
        </div>
      </div>

      {/* Table */}
      <div className="card overflow-hidden">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-200 bg-slate-50">
              {['Name', 'Type', 'Status', 'Priority', 'Valid Period', 'Usage', 'Regions', 'Actions'].map(h => (
                <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider first:pl-6">{h}</th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {isLoading ? (
              Array.from({ length: 4 }).map((_, i) => (
                <tr key={i}>
                  {Array.from({ length: 8 }).map((_, j) => (
                    <td key={j} className="px-4 py-3"><div className="h-4 bg-slate-200 rounded animate-pulse" /></td>
                  ))}
                </tr>
              ))
            ) : displayData.map((promo) => (
              <tr key={promo.id} className="hover:bg-slate-50 transition-colors">
                <td className="px-4 py-3 pl-6">
                  <div>
                    <div className="font-medium text-slate-900 flex items-center gap-2">
                      <Tag size={14} className="text-violet-500" />
                      {promo.name}
                      {promo.is_combinable && (
                        <span className="text-xs bg-blue-50 text-blue-600 px-1.5 py-0.5 rounded font-normal border border-blue-200">Combinable</span>
                      )}
                    </div>
                    {promo.promo_code && (
                      <div className="text-xs font-mono text-slate-500 mt-0.5 bg-slate-100 inline-block px-1.5 py-0.5 rounded">{promo.promo_code}</div>
                    )}
                  </div>
                </td>
                <td className="px-4 py-3">
                  <PromotionTypeChip type={promo.promotion_type} />
                </td>
                <td className="px-4 py-3">
                  <StatusBadge status={promo.status} />
                </td>
                <td className="px-4 py-3">
                  <div className="flex items-center gap-1">
                    <div className="w-8 h-1.5 bg-slate-200 rounded-full overflow-hidden">
                      <div className="bg-brand-500 h-full rounded-full" style={{ width: `${promo.priority}%` }} />
                    </div>
                    <span className="text-xs text-slate-600 font-medium">{promo.priority}</span>
                  </div>
                </td>
                <td className="px-4 py-3 text-xs text-slate-500">
                  <div>{promo.valid_from ? promo.valid_from : '∞'}</div>
                  <div>{promo.valid_to ? `→ ${promo.valid_to}` : '→ No end'}</div>
                </td>
                <td className="px-4 py-3">
                  <UsageBar current={promo.current_uses} max={promo.max_uses_total} />
                </td>
                <td className="px-4 py-3">
                  {promo.regions.length > 0 ? (
                    <div className="flex flex-wrap gap-1">
                      {promo.regions.slice(0, 2).map((r, i) => (
                        <span key={i} className="badge bg-slate-100 text-slate-600 text-xs">{r.region_code}</span>
                      ))}
                      {promo.regions.length > 2 && (
                        <span className="badge bg-slate-100 text-slate-500 text-xs">+{promo.regions.length - 2}</span>
                      )}
                    </div>
                  ) : (
                    <span className="text-xs text-slate-400">Global</span>
                  )}
                </td>
                <td className="px-4 py-3">
                  <div className="flex items-center gap-1">
                    {promo.status === 'active' ? (
                      <button
                        onClick={() => pauseMutation.mutate(promo.id)}
                        className="p-1.5 rounded-lg text-amber-600 hover:bg-amber-50 transition-colors"
                        title="Pause"
                      >
                        <Pause size={14} />
                      </button>
                    ) : promo.status !== 'expired' && (
                      <button
                        onClick={() => activateMutation.mutate(promo.id)}
                        className="p-1.5 rounded-lg text-emerald-600 hover:bg-emerald-50 transition-colors"
                        title="Activate"
                      >
                        <Play size={14} />
                      </button>
                    )}
                    <button
                      onClick={() => navigate(`/promotions/${promo.id}/analytics`)}
                      className="p-1.5 rounded-lg text-brand-600 hover:bg-brand-50 transition-colors"
                      title="Analytics"
                    >
                      <TrendingUp size={14} />
                    </button>
                    <DropdownMenu.Root>
                      <DropdownMenu.Trigger asChild>
                        <button className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 transition-colors">
                          <MoreHorizontal size={14} />
                        </button>
                      </DropdownMenu.Trigger>
                      <DropdownMenu.Portal>
                        <DropdownMenu.Content className="bg-white rounded-xl shadow-lg border border-slate-200 p-1 min-w-[140px] z-50 animate-fade-in" align="end">
                          <DropdownMenu.Item
                            className="flex items-center gap-2 px-3 py-2 text-sm text-slate-700 rounded-lg hover:bg-slate-100 cursor-pointer outline-none"
                            onSelect={() => navigate(`/promotions/${promo.id}/edit`)}
                          >
                            <Edit size={14} />
                            Edit
                          </DropdownMenu.Item>
                          <DropdownMenu.Item
                            className="flex items-center gap-2 px-3 py-2 text-sm text-red-600 rounded-lg hover:bg-red-50 cursor-pointer outline-none"
                            onSelect={() => { if (confirm('Delete this promotion?')) deleteMutation.mutate(promo.id) }}
                          >
                            <Trash2 size={14} />
                            Delete
                          </DropdownMenu.Item>
                        </DropdownMenu.Content>
                      </DropdownMenu.Portal>
                    </DropdownMenu.Root>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {displayData.length === 0 && (
          <div className="py-16 text-center text-slate-400">
            <Tag size={40} className="mx-auto mb-3 opacity-40" />
            <p>No promotions found</p>
          </div>
        )}
      </div>

      <PromotionSimulator open={simulatorOpen} onClose={() => setSimulatorOpen(false)} />
    </div>
  )
}
