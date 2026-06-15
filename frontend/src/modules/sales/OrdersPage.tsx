import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { salesApi } from '@/api/sales'
import { PageHeader } from '@/shared/components/PageHeader'
import { DataTable, Column } from '@/shared/components/DataTable'
import { StatusBadge } from '@/shared/components/StatusBadge'
import { SalesOrder } from '@/api/types'
import { Search, Plus, FileText } from 'lucide-react'

const ORDER_STATUSES = ['all', 'draft', 'confirmed', 'shipped', 'delivered', 'cancelled'] as const

const mockOrders: SalesOrder[] = [
  { id: 1, order_number: 'SO-2024-001', customer_id: 1, customer_name: 'Acme Corp', order_date: '2024-01-15', status: 'confirmed', subtotal: 11250, discount_total: 0, tax_total: 1250, total: 12500, currency: 'USD', lines: [], created_at: '2024-01-15' },
  { id: 2, order_number: 'SO-2024-002', customer_id: 2, customer_name: 'TechSolutions SA', order_date: '2024-01-14', status: 'shipped', subtotal: 8000, discount_total: 250, tax_total: 1000, total: 8750, currency: 'USD', lines: [], created_at: '2024-01-14' },
  { id: 3, order_number: 'SO-2024-003', customer_id: 3, customer_name: 'Global Retail', order_date: '2024-01-13', status: 'delivered', subtotal: 21000, discount_total: 1000, tax_total: 3100, total: 23100, currency: 'USD', lines: [], created_at: '2024-01-13' },
  { id: 4, order_number: 'SO-2024-004', customer_id: 4, customer_name: 'StartupXYZ', order_date: '2024-01-12', status: 'draft', subtotal: 4200, discount_total: 0, tax_total: 0, total: 4200, currency: 'USD', lines: [], created_at: '2024-01-12' },
  { id: 5, order_number: 'SO-2024-005', customer_id: 5, customer_name: 'MegaMart Brazil', order_date: '2024-01-11', status: 'confirmed', subtotal: 62000, discount_total: 5000, tax_total: 10800, total: 67800, currency: 'USD', lines: [], created_at: '2024-01-11' },
  { id: 6, order_number: 'SO-2024-006', customer_id: 1, customer_name: 'Acme Corp', order_date: '2024-01-10', status: 'cancelled', subtotal: 3500, discount_total: 0, tax_total: 0, total: 3500, currency: 'USD', lines: [], created_at: '2024-01-10' },
  { id: 7, order_number: 'SO-2024-007', customer_id: 6, customer_name: 'InnovateCo CA', order_date: '2024-01-09', status: 'delivered', subtotal: 15000, discount_total: 750, tax_total: 2100, total: 16350, currency: 'USD', lines: [], created_at: '2024-01-09' },
]

export function OrdersPage() {
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('all')
  const [page, setPage] = useState(1)

  const { data, isLoading } = useQuery({
    queryKey: ['orders', { search, statusFilter, page }],
    queryFn: () => salesApi.orders.list({
      search: search || '',
      status: statusFilter !== 'all' ? statusFilter : '',
      page,
      size: 20,
    }),
    retry: false,
  })

  const orders = data?.items ?? mockOrders
  const total = data?.total ?? mockOrders.length
  const totalPages = data?.pages ?? 1

  const filteredMock = mockOrders.filter(o => {
    const matchesSearch = !search || o.order_number.toLowerCase().includes(search.toLowerCase()) || o.customer_name.toLowerCase().includes(search.toLowerCase())
    const matchesStatus = statusFilter === 'all' || o.status === statusFilter
    return matchesSearch && matchesStatus
  })

  const displayData = data ? orders : filteredMock

  const columns: Column<SalesOrder>[] = [
    {
      key: 'order_number',
      header: 'Order #',
      render: (row) => (
        <div className="flex items-center gap-2">
          <FileText size={14} className="text-brand-400 shrink-0" />
          <span className="font-medium text-brand-600">{row.order_number}</span>
        </div>
      ),
    },
    {
      key: 'customer_name',
      header: 'Customer',
      render: (row) => <span className="font-medium text-slate-900">{row.customer_name}</span>,
    },
    {
      key: 'order_date',
      header: 'Date',
      render: (row) => <span className="text-slate-500 text-sm">{row.order_date}</span>,
    },
    {
      key: 'total',
      header: 'Total',
      render: (row) => (
        <div>
          <div className="font-semibold text-slate-900">${row.total.toLocaleString()}</div>
          {row.discount_total > 0 && (
            <div className="text-xs text-emerald-600">-${row.discount_total.toLocaleString()} disc.</div>
          )}
        </div>
      ),
    },
    {
      key: 'status',
      header: 'Status',
      render: (row) => <StatusBadge status={row.status} />,
    },
    {
      key: 'actions',
      header: 'Actions',
      render: (row) => (
        <div className="flex items-center gap-1" onClick={e => e.stopPropagation()}>
          <button className="btn-ghost btn-sm px-2 py-1 text-xs">View</button>
          {row.status === 'draft' && <button className="btn-primary btn-sm px-2 py-1 text-xs">Confirm</button>}
        </div>
      ),
    },
  ]

  return (
    <div className="space-y-6">
      <PageHeader
        title="Sales Orders"
        subtitle="Manage and track all sales orders"
        actions={
          <button className="btn-primary btn-sm">
            <Plus size={16} />
            New Order
          </button>
        }
      />

      <div className="flex flex-col sm:flex-row gap-4">
        <div className="relative flex-1 max-w-sm">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            placeholder="Search orders..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1) }}
            className="input pl-9"
          />
        </div>
        <div className="flex gap-1 bg-slate-100 rounded-lg p-1 overflow-x-auto">
          {ORDER_STATUSES.map((status) => (
            <button
              key={status}
              onClick={() => { setStatusFilter(status); setPage(1) }}
              className={`px-3 py-1.5 rounded-md text-sm font-medium capitalize transition-colors whitespace-nowrap ${statusFilter === status ? 'bg-white shadow-sm text-slate-900' : 'text-slate-600 hover:text-slate-900'}`}
            >
              {status}
            </button>
          ))}
        </div>
      </div>

      <DataTable
        columns={columns as Column<Record<string, unknown>>[]}
        data={displayData as unknown as Record<string, unknown>[]}
        isLoading={isLoading}
        page={page}
        totalPages={totalPages}
        total={total}
        pageSize={20}
        onPageChange={setPage}
        keyExtractor={(_, i) => String(i)}
      />
    </div>
  )
}
