import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { salesApi } from '@/api/sales'
import { PageHeader } from '@/shared/components/PageHeader'
import { DataTable, Column } from '@/shared/components/DataTable'
import { Customer } from '@/api/types'
import { Search, Plus, Building2 } from 'lucide-react'

const SEGMENTS = ['All', 'VIP', 'Premium', 'Standard', 'New']

const mockCustomers: Customer[] = [
  { id: 1, name: 'Acme Corp', email: 'billing@acme.com', phone: '+1 555-0100', city: 'New York', region: 'North America', country: 'US', customer_type: 'B2B', segment: 'VIP', credit_limit: 500000, balance: 12500, is_active: true, created_at: '2023-06-01' },
  { id: 2, name: 'TechSolutions SA', email: 'accounts@techsol.mx', phone: '+52 55 1234-5000', city: 'Mexico City', region: 'LATAM', country: 'MX', customer_type: 'B2B', segment: 'Premium', credit_limit: 200000, balance: 8750, is_active: true, created_at: '2023-07-15' },
  { id: 3, name: 'Global Retail', email: 'finance@globalret.fr', phone: '+33 1 23 45 67 00', city: 'Paris', region: 'EMEA', country: 'FR', customer_type: 'B2B', segment: 'VIP', credit_limit: 1000000, balance: 23100, is_active: true, created_at: '2023-05-01' },
  { id: 4, name: 'StartupXYZ', email: 'ceo@startup.jp', phone: '+81 3-1234-0000', city: 'Tokyo', region: 'APAC', country: 'JP', customer_type: 'B2B', segment: 'New', credit_limit: 50000, balance: 4200, is_active: true, created_at: '2024-01-01' },
  { id: 5, name: 'MegaMart Brazil', email: 'compras@megamart.br', phone: '+55 11 9876-0000', city: 'São Paulo', region: 'LATAM', country: 'BR', customer_type: 'B2B', segment: 'Premium', credit_limit: 750000, balance: 67800, is_active: true, created_at: '2023-08-20' },
  { id: 6, name: 'InnovateCo CA', email: 'ap@innovate.ca', phone: '+1 416-555-0100', city: 'Toronto', region: 'North America', country: 'CA', customer_type: 'B2B', segment: 'Standard', credit_limit: 100000, balance: 16350, is_active: true, created_at: '2023-10-05' },
  { id: 7, name: 'Jane Doe', email: 'jane.doe@email.com', phone: '+1 555-9876', city: 'Chicago', region: 'North America', country: 'US', customer_type: 'B2C', segment: 'Standard', is_active: true, created_at: '2024-01-10' },
]

function SegmentBadge({ segment }: { segment?: string }) {
  const colors: Record<string, string> = {
    VIP: 'bg-amber-100 text-amber-700 border border-amber-200',
    Premium: 'bg-violet-100 text-violet-700 border border-violet-200',
    Standard: 'bg-slate-100 text-slate-600',
    New: 'bg-blue-100 text-blue-700',
  }
  return (
    <span className={`badge font-medium ${colors[segment || ''] || 'bg-slate-100 text-slate-600'}`}>
      {segment || 'Standard'}
    </span>
  )
}

export function CustomersPage() {
  const [search, setSearch] = useState('')
  const [segment, setSegment] = useState('All')
  const [page, setPage] = useState(1)

  const { data, isLoading } = useQuery({
    queryKey: ['customers', { search, segment, page }],
    queryFn: () => salesApi.customers.list({ search, segment: segment !== 'All' ? segment : '', page, size: 20 }),
    retry: false,
  })

  const customers = data?.items ?? mockCustomers
  const total = data?.total ?? mockCustomers.length
  const totalPages = data?.pages ?? 1

  const filteredMock = mockCustomers.filter(c => {
    const matchSearch = !search || c.name.toLowerCase().includes(search.toLowerCase()) || c.email.toLowerCase().includes(search.toLowerCase())
    const matchSeg = segment === 'All' || c.segment === segment
    return matchSearch && matchSeg
  })

  const displayData = data ? customers : filteredMock

  const columns: Column<Customer>[] = [
    {
      key: 'name',
      header: 'Customer',
      render: (row) => (
        <div className="flex items-center gap-3">
          <div className="w-9 h-9 bg-brand-100 rounded-lg flex items-center justify-center shrink-0">
            <Building2 size={16} className="text-brand-600" />
          </div>
          <div>
            <div className="font-medium text-slate-900">{row.name}</div>
            <div className="text-xs text-slate-500">{row.email}</div>
          </div>
        </div>
      ),
    },
    {
      key: 'customer_type',
      header: 'Type',
      render: (row) => (
        <span className={`badge font-medium ${row.customer_type === 'B2B' ? 'bg-indigo-100 text-indigo-700' : 'bg-pink-100 text-pink-700'}`}>
          {row.customer_type}
        </span>
      ),
    },
    {
      key: 'segment',
      header: 'Segment',
      render: (row) => <SegmentBadge segment={row.segment} />,
    },
    {
      key: 'region',
      header: 'Region',
      render: (row) => (
        <div>
          <div className="text-sm text-slate-700">{row.region || '—'}</div>
          <div className="text-xs text-slate-500">{row.city}{row.country ? `, ${row.country}` : ''}</div>
        </div>
      ),
    },
    {
      key: 'balance',
      header: 'Balance',
      render: (row) => (
        <div>
          <div className="font-medium text-slate-900">{row.balance ? `$${row.balance.toLocaleString()}` : '—'}</div>
          {row.credit_limit && <div className="text-xs text-slate-500">Limit: ${row.credit_limit.toLocaleString()}</div>}
        </div>
      ),
    },
    {
      key: 'is_active',
      header: 'Status',
      render: (row) => (
        <span className={`badge ${row.is_active ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-100 text-slate-500'}`}>
          {row.is_active ? 'Active' : 'Inactive'}
        </span>
      ),
    },
    {
      key: 'actions',
      header: 'Actions',
      render: () => (
        <button className="btn-ghost btn-sm px-2 py-1 text-xs">View</button>
      ),
    },
  ]

  return (
    <div className="space-y-6">
      <PageHeader
        title="Customers"
        subtitle="Manage customer accounts and relationships"
        actions={
          <button className="btn-primary btn-sm">
            <Plus size={16} />
            Add Customer
          </button>
        }
      />

      <div className="flex flex-col sm:flex-row gap-4">
        <div className="relative flex-1 max-w-sm">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            placeholder="Search customers..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1) }}
            className="input pl-9"
          />
        </div>
        <div className="flex gap-1 bg-slate-100 rounded-lg p-1">
          {SEGMENTS.map((seg) => (
            <button
              key={seg}
              onClick={() => { setSegment(seg); setPage(1) }}
              className={`px-3 py-1.5 rounded-md text-sm font-medium transition-colors ${segment === seg ? 'bg-white shadow-sm text-slate-900' : 'text-slate-600 hover:text-slate-900'}`}
            >
              {seg}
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
