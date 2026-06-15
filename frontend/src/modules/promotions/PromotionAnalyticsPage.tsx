import { useParams, useNavigate } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'
import { promotionsApi } from '@/api/promotions'
import { PageHeader } from '@/shared/components/PageHeader'
import { StatusBadge } from '@/shared/components/StatusBadge'
import {
  LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Legend
} from 'recharts'
import { ArrowLeft, DollarSign, Users, Tag, ShoppingCart } from 'lucide-react'
import { format, subDays } from 'date-fns'

// Mock analytics data
const generateMockAnalytics = (id: string) => {
  const usesOverTime = Array.from({ length: 30 }, (_, i) => ({
    date: format(subDays(new Date(), 29 - i), 'MMM dd'),
    uses: Math.floor(Math.random() * 30 + 5),
    discount_amount: Math.floor(Math.random() * 5000 + 500),
  }))

  return {
    total_discount: 42300,
    total_uses: 187,
    unique_customers: 142,
    avg_discount_per_order: 226.2,
    uses_over_time: usesOverTime,
    recent_applications: [
      { date: '2024-01-15', customer_name: 'Acme Corp', order_number: 'SO-2024-001', discount_amount: 500 },
      { date: '2024-01-14', customer_name: 'TechSolutions SA', order_number: 'SO-2024-002', discount_amount: 250 },
      { date: '2024-01-13', customer_name: 'Global Retail', order_number: 'SO-2024-003', discount_amount: 1200 },
      { date: '2024-01-12', customer_name: 'StartupXYZ', order_number: 'SO-2024-004', discount_amount: 80 },
      { date: '2024-01-11', customer_name: 'MegaMart Brazil', order_number: 'SO-2024-005', discount_amount: 3500 },
    ],
    _id: id,
  }
}

const mockPromotion = {
  name: 'Summer Sale 20% Off',
  status: 'active',
  promotion_type: 'percentage',
  promo_code: 'SUMMER20',
  valid_from: '2024-06-01',
  valid_to: '2024-08-31',
  current_uses: 187,
  max_uses_total: 500,
}

interface KPICardProps {
  title: string
  value: string
  icon: React.ReactNode
  color: string
  sub?: string
}

function KPICard({ title, value, icon, color, sub }: KPICardProps) {
  return (
    <div className="card p-6">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-slate-500 font-medium">{title}</p>
          <p className="text-2xl font-bold text-slate-900 mt-1">{value}</p>
          {sub && <p className="text-xs text-slate-400 mt-1">{sub}</p>}
        </div>
        <div className={`w-11 h-11 rounded-xl flex items-center justify-center ${color}`}>
          {icon}
        </div>
      </div>
    </div>
  )
}

export function PromotionAnalyticsPage() {
  const { id } = useParams<{ id: string }>()
  const navigate = useNavigate()

  const { data: analytics } = useQuery({
    queryKey: ['promotion-analytics', id],
    queryFn: () => promotionsApi.getAnalytics(Number(id)),
    retry: false,
  })

  const { data: promo } = useQuery({
    queryKey: ['promotion', id],
    queryFn: () => promotionsApi.get(Number(id)),
    retry: false,
  })

  const analyticsData = analytics ?? generateMockAnalytics(id || '1')
  const promotionData = promo ?? mockPromotion

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-4">
        <button onClick={() => navigate('/promotions')} className="btn-ghost btn-sm p-2">
          <ArrowLeft size={18} />
        </button>
        <PageHeader
          title={`Analytics: ${promotionData.name}`}
          subtitle={`Promotion performance and usage statistics`}
          actions={
            <div className="flex items-center gap-3">
              <StatusBadge status={promotionData.status} />
              {(promotionData as { promo_code?: string }).promo_code && (
                <span className="font-mono text-sm bg-slate-100 px-3 py-1.5 rounded-lg border border-slate-200">
                  {(promotionData as { promo_code?: string }).promo_code}
                </span>
              )}
            </div>
          }
        />
      </div>

      {/* Promotion details */}
      <div className="card p-4 flex flex-wrap gap-6">
        <div>
          <span className="text-xs text-slate-500">Valid From</span>
          <p className="text-sm font-medium text-slate-800">{(promotionData as { valid_from?: string }).valid_from || '∞'}</p>
        </div>
        <div>
          <span className="text-xs text-slate-500">Valid To</span>
          <p className="text-sm font-medium text-slate-800">{(promotionData as { valid_to?: string }).valid_to || 'No end date'}</p>
        </div>
        <div>
          <span className="text-xs text-slate-500">Usage</span>
          <p className="text-sm font-medium text-slate-800">{promotionData.current_uses} / {(promotionData as { max_uses_total?: number }).max_uses_total ?? '∞'}</p>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <KPICard
          title="Total Discount Given"
          value={`$${analyticsData.total_discount.toLocaleString()}`}
          icon={<DollarSign size={20} className="text-emerald-600" />}
          color="bg-emerald-50"
          sub="All time"
        />
        <KPICard
          title="Total Uses"
          value={analyticsData.total_uses.toLocaleString()}
          icon={<Tag size={20} className="text-brand-600" />}
          color="bg-brand-50"
          sub="Applications"
        />
        <KPICard
          title="Unique Customers"
          value={analyticsData.unique_customers.toLocaleString()}
          icon={<Users size={20} className="text-violet-600" />}
          color="bg-violet-50"
          sub="Used this promo"
        />
        <KPICard
          title="Avg Discount / Order"
          value={`$${analyticsData.avg_discount_per_order.toFixed(2)}`}
          icon={<ShoppingCart size={20} className="text-amber-600" />}
          color="bg-amber-50"
          sub="Per application"
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <div className="card p-6">
          <h3 className="font-semibold text-slate-900 mb-4">Uses Over Time</h3>
          <ResponsiveContainer width="100%" height={240}>
            <LineChart data={analyticsData.uses_over_time}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#94a3b8' }} tickLine={false} axisLine={false} interval={4} />
              <YAxis tick={{ fontSize: 11, fill: '#94a3b8' }} tickLine={false} axisLine={false} />
              <Tooltip contentStyle={{ borderRadius: '8px', border: '1px solid #e2e8f0' }} />
              <Line type="monotone" dataKey="uses" stroke="#3b82f6" strokeWidth={2} dot={false} name="Uses" />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="card p-6">
          <h3 className="font-semibold text-slate-900 mb-4">Discount Amount Over Time</h3>
          <ResponsiveContainer width="100%" height={240}>
            <BarChart data={analyticsData.uses_over_time}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#94a3b8' }} tickLine={false} axisLine={false} interval={4} />
              <YAxis tick={{ fontSize: 11, fill: '#94a3b8' }} tickLine={false} axisLine={false} tickFormatter={(v) => `$${(v / 1000).toFixed(1)}k`} />
              <Tooltip formatter={(v: number) => [`$${v.toLocaleString()}`, 'Discount']} contentStyle={{ borderRadius: '8px', border: '1px solid #e2e8f0' }} />
              <Bar dataKey="discount_amount" fill="#8b5cf6" radius={[3, 3, 0, 0]} name="Discount" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Recent Applications */}
      <div className="card">
        <div className="p-6 border-b border-slate-200">
          <h3 className="font-semibold text-slate-900">Recent Applications</h3>
          <p className="text-sm text-slate-500 mt-0.5">Last orders that used this promotion</p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-100 bg-slate-50">
                {['Date', 'Customer', 'Order #', 'Discount Amount'].map(h => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {analyticsData.recent_applications.map((app, i) => (
                <tr key={i} className="hover:bg-slate-50 transition-colors">
                  <td className="px-4 py-3 text-slate-500">{app.date}</td>
                  <td className="px-4 py-3 font-medium text-slate-900">{app.customer_name}</td>
                  <td className="px-4 py-3 text-brand-600 font-medium">{app.order_number}</td>
                  <td className="px-4 py-3 font-semibold text-emerald-700">${app.discount_amount.toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
