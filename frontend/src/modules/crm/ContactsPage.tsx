import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { crmApi } from '@/api/crm'
import { PageHeader } from '@/shared/components/PageHeader'
import { DataTable, Column } from '@/shared/components/DataTable'
import { StatusBadge } from '@/shared/components/StatusBadge'
import { Contact } from '@/api/types'
import { Search, Plus, Mail, Phone } from 'lucide-react'

const CONTACT_TYPES = ['all', 'lead', 'customer', 'partner', 'supplier'] as const

// Mock data for when API is unavailable
const mockContacts: Contact[] = [
  { id: 1, name: 'John Smith', email: 'john@acme.com', phone: '+1 555-0101', company: 'Acme Corp', region: 'North America', country: 'US', contact_type: 'customer', status: 'active', assigned_to_name: 'Alice Johnson', created_at: '2024-01-01', updated_at: '2024-01-15' },
  { id: 2, name: 'Maria Garcia', email: 'maria@techsol.mx', phone: '+52 55 1234-5678', company: 'TechSolutions MX', region: 'LATAM', country: 'MX', contact_type: 'customer', status: 'active', assigned_to_name: 'Bob Chen', created_at: '2024-01-02', updated_at: '2024-01-14' },
  { id: 3, name: 'Pierre Dupont', email: 'pierre@globalret.fr', phone: '+33 1 23 45 67 89', company: 'Global Retail', region: 'EMEA', country: 'FR', contact_type: 'partner', status: 'active', assigned_to_name: 'Alice Johnson', created_at: '2024-01-03', updated_at: '2024-01-13' },
  { id: 4, name: 'Yuki Tanaka', email: 'yuki@startup.jp', phone: '+81 3-1234-5678', company: 'StartupXYZ', region: 'APAC', country: 'JP', contact_type: 'lead', status: 'prospect', assigned_to_name: 'Carol White', created_at: '2024-01-04', updated_at: '2024-01-12' },
  { id: 5, name: 'Carlos Rivas', email: 'carlos@megamart.br', phone: '+55 11 9876-5432', company: 'MegaMart', region: 'LATAM', country: 'BR', contact_type: 'customer', status: 'active', assigned_to_name: 'Bob Chen', created_at: '2024-01-05', updated_at: '2024-01-11' },
  { id: 6, name: 'Sarah Johnson', email: 'sarah@innovate.ca', phone: '+1 416-555-0199', company: 'InnovateCo', region: 'North America', country: 'CA', contact_type: 'lead', status: 'prospect', assigned_to_name: 'Carol White', created_at: '2024-01-06', updated_at: '2024-01-10' },
  { id: 7, name: 'Ahmed Hassan', email: 'ahmed@techco.ae', phone: '+971 50 123 4567', company: 'TechCo AE', region: 'EMEA', country: 'AE', contact_type: 'supplier', status: 'active', assigned_to_name: 'Alice Johnson', created_at: '2024-01-07', updated_at: '2024-01-09' },
]

export function ContactsPage() {
  const [search, setSearch] = useState('')
  const [typeFilter, setTypeFilter] = useState<string>('all')
  const [page, setPage] = useState(1)

  const { data, isLoading } = useQuery({
    queryKey: ['contacts', { search, typeFilter, page }],
    queryFn: () => crmApi.contacts.list({
      search: search || undefined,
      contact_type: typeFilter !== 'all' ? typeFilter : undefined,
      page,
      size: 20,
    }),
    retry: false,
  })

  const contacts = data?.items ?? mockContacts
  const total = data?.total ?? mockContacts.length
  const totalPages = data?.pages ?? 1

  const filteredMock = mockContacts.filter(c => {
    const matchesSearch = !search || c.name.toLowerCase().includes(search.toLowerCase()) || c.email.toLowerCase().includes(search.toLowerCase())
    const matchesType = typeFilter === 'all' || c.contact_type === typeFilter
    return matchesSearch && matchesType
  })

  const displayData = data ? contacts : filteredMock

  const columns: Column<Contact>[] = [
    {
      key: 'name',
      header: 'Name',
      render: (row) => (
        <div>
          <div className="font-medium text-slate-900">{row.name}</div>
          {row.company && <div className="text-xs text-slate-500">{row.company}</div>}
        </div>
      ),
    },
    {
      key: 'email',
      header: 'Email',
      render: (row) => (
        <a href={`mailto:${row.email}`} className="flex items-center gap-1 text-brand-600 hover:underline text-sm" onClick={e => e.stopPropagation()}>
          <Mail size={13} />
          {row.email}
        </a>
      ),
    },
    {
      key: 'phone',
      header: 'Phone',
      render: (row) => row.phone ? (
        <a href={`tel:${row.phone}`} className="flex items-center gap-1 text-slate-600 hover:text-slate-900 text-sm" onClick={e => e.stopPropagation()}>
          <Phone size={13} />
          {row.phone}
        </a>
      ) : <span className="text-slate-400">—</span>,
    },
    {
      key: 'region',
      header: 'Region',
      render: (row) => (
        <div>
          <div className="text-sm">{row.region || '—'}</div>
          {row.country && <div className="text-xs text-slate-500">{row.country}</div>}
        </div>
      ),
    },
    {
      key: 'contact_type',
      header: 'Type',
      render: (row) => (
        <span className="badge bg-slate-100 text-slate-700 capitalize">{row.contact_type}</span>
      ),
    },
    {
      key: 'status',
      header: 'Status',
      render: (row) => <StatusBadge status={row.status} />,
    },
    {
      key: 'assigned_to_name',
      header: 'Assigned To',
      render: (row) => (
        <span className="text-slate-600 text-sm">{row.assigned_to_name || '—'}</span>
      ),
    },
    {
      key: 'actions',
      header: 'Actions',
      render: (row) => (
        <div className="flex items-center gap-2" onClick={e => e.stopPropagation()}>
          <button className="btn-ghost btn-sm px-2 py-1 text-xs">Edit</button>
          <button className="btn-ghost btn-sm px-2 py-1 text-xs text-red-600 hover:bg-red-50">Delete</button>
        </div>
      ),
    },
  ]

  return (
    <div className="space-y-6">
      <PageHeader
        title="Contacts"
        subtitle="Manage your contacts, leads, partners and suppliers"
        actions={
          <button className="btn-primary btn-sm">
            <Plus size={16} />
            Add Contact
          </button>
        }
      />

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-4">
        <div className="relative flex-1 max-w-sm">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            placeholder="Search contacts..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1) }}
            className="input pl-9"
          />
        </div>
        <div className="flex gap-1 bg-slate-100 rounded-lg p-1">
          {CONTACT_TYPES.map((type) => (
            <button
              key={type}
              onClick={() => { setTypeFilter(type); setPage(1) }}
              className={`px-3 py-1.5 rounded-md text-sm font-medium capitalize transition-colors ${typeFilter === type ? 'bg-white shadow-sm text-slate-900' : 'text-slate-600 hover:text-slate-900'}`}
            >
              {type}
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
