import { useQuery } from '@tanstack/react-query'
import { apiClient } from '@/api/client'
import { PageHeader } from '@/shared/components/PageHeader'
import { StatusBadge } from '@/shared/components/StatusBadge'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Area, AreaChart
} from 'recharts'
import { TrendingUp, ShoppingCart, Tag, Package, ArrowUpRight, ArrowDownRight } from 'lucide-react'
import { format, subDays } from 'date-fns'

// Mock data for graceful fallback
const mockSalesData = Array.from({ length: 30 }, (_, i) => ({
  date: format(subDays(new Date(), 29 - i), 'MMM dd'),
  revenue: Math.floor(Math.random() * 50000 + 20000),
  orders: Math.floor(Math.random() * 100 + 30),
}))

const mockOrders = [
  { id: 1, order_number: 'SO-2024-001', customer_name: 'Acme Corp', total: 12500, status: 'confirmed', order_date: '2024-01-15' },
  { id: 2, order_number: 'SO-2024-002', customer_name: 'TechSolutions SA', total: 8750, status: 'shipped', order_date: '2024-01-14' },
  { id: 3, order_number: 'SO-2024-003', customer_name: 'Global Retail', total: 23100, status: 'delivered', order_date: '2024-01-13' },
  { id: 4, order_number: 'SO-2024-004', customer_name: 'StartupXYZ', total: 4200, status: 'draft', order_date: '2024-01-12' },
  { id: 5, order_number: 'SO-2024-005', customer_name: 'MegaMart', total: 67800, status: 'confirmed', order_date: '2024-01-11' },
]

interface KPICardProps {
  title: string
  value: string
  change: number
  icon: React.ReactNode
  color: string
}

function KPICard({ title, value, change, icon, color }: KPICardProps) {
  const positive = change >= 0
  return (
    <div className="card p-6">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-slate-500 font-medium">{title}</p>
          <p className="text-2xl font-bold text-slate-900 mt-1">{value}</p>
        </div>
        <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${color}`}>
          {icon}
        </div>
      </div>
      <div className={`flex items-center gap-1 mt-3 text-sm font-medium ${positive ? 'text-emerald-600' : 'text-red-600'}`}>
        {positive ? <ArrowUpRight size={16} /> : <ArrowDownRight size={16} />}
        <span>{Math.abs(change)}% vs last month</span>
      </div>
    </div>
  )
}

export function DashboardPage() {
  const { data: dashboardData } = useQuery({
    queryKey: ['dashboard'],
    queryFn: async () => {
      const { data } = await apiClient.get('/dashboard/stats')
      return data
    },
    retry: false,
  })

  const salesData = dashboardData?.sales_chart || mockSalesData
  const recentOrders = dashboardData?.recent_orders || mockOrders

  return (
    <div className="space-y-6">
      <PageHeader
        title="Dashboard"
        subtitle={`Welcome back! Here's what's happening today, ${format(new Date(), 'MMMM d, yyyy')}.`}
      />

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <KPICard
          title="Total Revenue"
          value="$284,500"
          change={12.5}
          icon={<TrendingUp size={22} className="text-brand-600" />}
          color="bg-brand-50"
        />
        <KPICard
          title="Active Orders"
          value="142"
          change={8.2}
          icon={<ShoppingCart size={22} className="text-emerald-600" />}
          color="bg-emerald-50"
        />
        <KPICard
          title="Active Promotions"
          value="18"
          change={-3.1}
          icon={<Tag size={22} className="text-violet-600" />}
          color="bg-violet-50"
        />
        <KPICard
          title="Inventory Value"
          value="$1.2M"
          change={5.7}
          icon={<Package size={22} className="text-amber-600" />}
          color="bg-amber-50"
        />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="card p-6 xl:col-span-2">
          <div className="flex items-center justify-between mb-6">
            <div>
              <h3 className="font-semibold text-slate-900">Revenue Overview</h3>
              <p className="text-sm text-slate-500">Sales revenue over the last 30 days</p>
            </div>
            <select className="text-sm border border-slate-200 rounded-lg px-3 py-1.5 text-slate-600 focus:outline-none focus:ring-2 focus:ring-brand-500">
              <option>Last 30 days</option>
              <option>Last 90 days</option>
              <option>This year</option>
            </select>
          </div>
          <ResponsiveContainer width="100%" height={280}>
            <AreaChart data={salesData}>
              <defs>
                <linearGradient id="colorRevenue" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#3b82f6" stopOpacity={0.15} />
                  <stop offset="95%" stopColor="#3b82f6" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="date" tick={{ fontSize: 11, fill: '#94a3b8' }} tickLine={false} axisLine={false} interval={4} />
              <YAxis tick={{ fontSize: 11, fill: '#94a3b8' }} tickLine={false} axisLine={false} tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} />
              <Tooltip
                formatter={(value: number) => [`$${value.toLocaleString()}`, 'Revenue']}
                contentStyle={{ borderRadius: '8px', border: '1px solid #e2e8f0', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
              />
              <Area type="monotone" dataKey="revenue" stroke="#3b82f6" strokeWidth={2} fill="url(#colorRevenue)" dot={false} />
            </AreaChart>
          </ResponsiveContainer>
        </div>

        {/* Active Promotions Widget */}
        <div className="card p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-semibold text-slate-900">Active Promotions</h3>
            <a href="/promotions" className="text-xs text-brand-600 hover:underline font-medium">View all</a>
          </div>
          <div className="space-y-3">
            {[
              { name: 'Summer Sale 20%', type: 'percentage', uses: 45, max: 100 },
              { name: 'VIP Bundle Deal', type: 'bundle', uses: 12, max: 50 },
              { name: 'LATAM Free Ship', type: 'free_shipping', uses: 88, max: 200 },
              { name: 'Buy 2 Get 1', type: 'buy_x_get_y', uses: 31, max: 100 },
            ].map((promo) => (
              <div key={promo.name} className="flex items-center gap-3 p-3 rounded-lg bg-slate-50 hover:bg-slate-100 transition-colors">
                <div className="w-8 h-8 rounded-lg bg-violet-100 flex items-center justify-center shrink-0">
                  <Tag size={14} className="text-violet-600" />
                </div>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-slate-900 truncate">{promo.name}</p>
                  <div className="mt-1 flex items-center gap-2">
                    <div className="flex-1 bg-slate-200 rounded-full h-1.5">
                      <div
                        className="bg-brand-500 h-1.5 rounded-full"
                        style={{ width: `${(promo.uses / promo.max) * 100}%` }}
                      />
                    </div>
                    <span className="text-xs text-slate-500 shrink-0">{promo.uses}/{promo.max}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Recent Orders */}
      <div className="card">
        <div className="flex items-center justify-between p-6 border-b border-slate-200">
          <div>
            <h3 className="font-semibold text-slate-900">Recent Orders</h3>
            <p className="text-sm text-slate-500 mt-0.5">Latest 5 sales orders</p>
          </div>
          <a href="/sales/orders" className="btn-secondary btn-sm">View all orders</a>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-slate-100 bg-slate-50">
                {['Order #', 'Customer', 'Date', 'Total', 'Status'].map((h) => (
                  <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {recentOrders.map((order: { id: number; order_number: string; customer_name: string; order_date: string; total: number; status: string }) => (
                <tr key={order.id} className="hover:bg-slate-50 transition-colors cursor-pointer">
                  <td className="px-4 py-3 font-medium text-brand-600">{order.order_number}</td>
                  <td className="px-4 py-3 text-slate-700">{order.customer_name}</td>
                  <td className="px-4 py-3 text-slate-500">{order.order_date}</td>
                  <td className="px-4 py-3 font-medium text-slate-900">${order.total.toLocaleString()}</td>
                  <td className="px-4 py-3"><StatusBadge status={order.status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  )
}
