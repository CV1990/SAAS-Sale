import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { crmApi } from '@/api/crm'
import { PageHeader } from '@/shared/components/PageHeader'
import { DataTable, Column } from '@/shared/components/DataTable'
import { StatusBadge } from '@/shared/components/StatusBadge'
import { Lead } from '@/api/types'
import { Search, Plus, TrendingUp } from 'lucide-react'

const mockLeads: Lead[] = [
  { id: 1, title: 'Enterprise Software License', contact_name: 'John Smith', contact_email: 'john@acme.com', expected_value: 85000, probability: 75, stage: 'proposal', close_date: '2024-02-28', assigned_to_name: 'Alice Johnson', created_at: '2024-01-01', updated_at: '2024-01-15' },
  { id: 2, title: 'Annual Maintenance Contract', contact_name: 'Maria Garcia', contact_email: 'maria@techsol.mx', expected_value: 24000, probability: 90, stage: 'negotiation', close_date: '2024-02-15', assigned_to_name: 'Bob Chen', created_at: '2024-01-02', updated_at: '2024-01-14' },
  { id: 3, title: 'Cloud Migration Project', contact_name: 'Pierre Dupont', contact_email: 'pierre@globalret.fr', expected_value: 150000, probability: 45, stage: 'qualified', close_date: '2024-03-31', assigned_to_name: 'Alice Johnson', created_at: '2024-01-03', updated_at: '2024-01-13' },
  { id: 4, title: 'ERP Implementation', contact_name: 'Yuki Tanaka', contact_email: 'yuki@startup.jp', expected_value: 220000, probability: 30, stage: 'new', close_date: '2024-04-30', assigned_to_name: 'Carol White', created_at: '2024-01-04', updated_at: '2024-01-12' },
  { id: 5, title: 'Retail POS System', contact_name: 'Carlos Rivas', contact_email: 'carlos@megamart.br', expected_value: 45000, probability: 95, stage: 'won', close_date: '2024-01-31', assigned_to_name: 'Bob Chen', created_at: '2024-01-05', updated_at: '2024-01-11' },
  { id: 6, title: 'HR Management Software', contact_name: 'Sarah Johnson', contact_email: 'sarah@innovate.ca', expected_value: 18500, probability: 20, stage: 'lost', close_date: '2024-01-20', assigned_to_name: 'Carol White', created_at: '2024-01-06', updated_at: '2024-01-10' },
]

function ProbabilityBar({ value }: { value: number }) {
  const color = value >= 70 ? 'bg-emerald-500' : value >= 40 ? 'bg-amber-500' : 'bg-red-400'
  return (
    <div className="flex items-center gap-2">
      <div className="flex-1 bg-slate-200 rounded-full h-1.5 w-16">
        <div className={`${color} h-1.5 rounded-full transition-all`} style={{ width: `${value}%` }} />
      </div>
      <span className="text-xs text-slate-600 w-8">{value}%</span>
    </div>
  )
}

export function LeadsPage() {
  const [search, setSearch] = useState('')
  const [stageFilter, setStageFilter] = useState('')
  const [page, setPage] = useState(1)

  const { data, isLoading } = useQuery({
    queryKey: ['leads', { search, stageFilter, page }],
    queryFn: () => crmApi.leads.list({
      search: search || undefined,
      stage: stageFilter || undefined,
      page,
      size: 20,
    }),
    retry: false,
  })

  const leads = data?.items ?? mockLeads
  const total = data?.total ?? mockLeads.length
  const totalPages = data?.pages ?? 1

  const filteredMock = mockLeads.filter(l => {
    const matchesSearch = !search || l.title.toLowerCase().includes(search.toLowerCase()) || (l.contact_name?.toLowerCase().includes(search.toLowerCase()) ?? false)
    const matchesStage = !stageFilter || l.stage === stageFilter
    return matchesSearch && matchesStage
  })

  const displayData = data ? leads : filteredMock

  const columns: Column<Lead>[] = [
    {
      key: 'title',
      header: 'Title',
      render: (row) => (
        <div className="flex items-center gap-2">
          <TrendingUp size={14} className="text-brand-400 shrink-0" />
          <span className="font-medium text-slate-900">{row.title}</span>
        </div>
      ),
    },
    {
      key: 'contact_name',
      header: 'Contact',
      render: (row) => (
        <div>
          <div className="font-medium text-slate-700">{row.contact_name || '—'}</div>
          {row.contact_email && <div className="text-xs text-slate-500">{row.contact_email}</div>}
        </div>
      ),
    },
    {
      key: 'expected_value',
      header: 'Expected Value',
      render: (row) => (
        <span className="font-semibold text-slate-900">
          {row.expected_value ? `$${row.expected_value.toLocaleString()}` : '—'}
        </span>
      ),
    },
    {
      key: 'probability',
      header: 'Probability',
      render: (row) => <ProbabilityBar value={row.probability ?? 0} />,
    },
    {
      key: 'stage',
      header: 'Stage',
      render: (row) => <StatusBadge status={row.stage} />,
    },
    {
      key: 'close_date',
      header: 'Close Date',
      render: (row) => <span className="text-slate-500 text-sm">{row.close_date || '—'}</span>,
    },
    {
      key: 'assigned_to_name',
      header: 'Assigned To',
      render: (row) => <span className="text-slate-600 text-sm">{row.assigned_to_name || '—'}</span>,
    },
  ]

  const stages = ['new', 'qualified', 'proposal', 'negotiation', 'won', 'lost']

  return (
    <div className="space-y-6">
      <PageHeader
        title="Leads"
        subtitle="Track and manage sales leads through your pipeline"
        actions={
          <button className="btn-primary btn-sm">
            <Plus size={16} />
            Add Lead
          </button>
        }
      />

      <div className="flex flex-col sm:flex-row gap-4">
        <div className="relative flex-1 max-w-sm">
          <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            placeholder="Search leads..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1) }}
            className="input pl-9"
          />
        </div>
        <select
          value={stageFilter}
          onChange={(e) => { setStageFilter(e.target.value); setPage(1) }}
          className="select w-auto"
        >
          <option value="">All stages</option>
          {stages.map(s => <option key={s} value={s} className="capitalize">{s.charAt(0).toUpperCase() + s.slice(1)}</option>)}
        </select>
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
