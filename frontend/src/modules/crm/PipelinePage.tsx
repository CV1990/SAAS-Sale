import { useState, useRef } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { crmApi } from '@/api/crm'
import { PageHeader } from '@/shared/components/PageHeader'
import { Lead } from '@/api/types'
import { Plus, DollarSign, User } from 'lucide-react'
import { clsx } from 'clsx'

const STAGES = [
  { id: 'new', label: 'New', color: 'bg-blue-500' },
  { id: 'qualified', label: 'Qualified', color: 'bg-indigo-500' },
  { id: 'proposal', label: 'Proposal', color: 'bg-violet-500' },
  { id: 'negotiation', label: 'Negotiation', color: 'bg-amber-500' },
  { id: 'won', label: 'Won', color: 'bg-emerald-500' },
  { id: 'lost', label: 'Lost', color: 'bg-red-500' },
]

const mockLeads: Lead[] = [
  { id: 1, title: 'Enterprise License', contact_name: 'John Smith', expected_value: 85000, probability: 75, stage: 'proposal', assigned_to_name: 'Alice', created_at: '', updated_at: '' },
  { id: 2, title: 'Maintenance Contract', contact_name: 'Maria Garcia', expected_value: 24000, probability: 90, stage: 'negotiation', assigned_to_name: 'Bob', created_at: '', updated_at: '' },
  { id: 3, title: 'Cloud Migration', contact_name: 'Pierre Dupont', expected_value: 150000, probability: 45, stage: 'qualified', assigned_to_name: 'Alice', created_at: '', updated_at: '' },
  { id: 4, title: 'ERP Implementation', contact_name: 'Yuki Tanaka', expected_value: 220000, probability: 30, stage: 'new', assigned_to_name: 'Carol', created_at: '', updated_at: '' },
  { id: 5, title: 'Retail POS System', contact_name: 'Carlos Rivas', expected_value: 45000, probability: 95, stage: 'won', assigned_to_name: 'Bob', created_at: '', updated_at: '' },
  { id: 6, title: 'HR Management', contact_name: 'Sarah Johnson', expected_value: 18500, probability: 20, stage: 'lost', assigned_to_name: 'Carol', created_at: '', updated_at: '' },
  { id: 7, title: 'Analytics Platform', contact_name: 'Ahmed Hassan', expected_value: 67000, probability: 60, stage: 'new', assigned_to_name: 'Alice', created_at: '', updated_at: '' },
  { id: 8, title: 'Mobile App Dev', contact_name: 'Emma Wilson', expected_value: 35000, probability: 55, stage: 'qualified', assigned_to_name: 'Bob', created_at: '', updated_at: '' },
]

function LeadCard({ lead, onDragStart }: { lead: Lead; onDragStart: (e: React.DragEvent, lead: Lead) => void }) {
  const prob = lead.probability ?? 0
  const probColor = prob >= 70 ? 'text-emerald-600' : prob >= 40 ? 'text-amber-600' : 'text-red-500'

  return (
    <div
      draggable
      onDragStart={(e) => onDragStart(e, lead)}
      className="bg-white rounded-lg border border-slate-200 p-3 shadow-sm hover:shadow-md transition-all cursor-grab active:cursor-grabbing active:opacity-60 select-none"
    >
      <div className="font-medium text-slate-900 text-sm mb-2 leading-snug">{lead.title}</div>
      {lead.contact_name && (
        <div className="flex items-center gap-1 text-xs text-slate-500 mb-2">
          <User size={11} />
          {lead.contact_name}
        </div>
      )}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-1 text-sm font-semibold text-slate-800">
          <DollarSign size={13} />
          {lead.expected_value ? lead.expected_value.toLocaleString() : '—'}
        </div>
        <span className={`text-xs font-medium ${probColor}`}>{prob}%</span>
      </div>
      {lead.assigned_to_name && (
        <div className="mt-2 pt-2 border-t border-slate-100">
          <span className="text-xs text-slate-400">@{lead.assigned_to_name}</span>
        </div>
      )}
    </div>
  )
}

export function PipelinePage() {
  const queryClient = useQueryClient()
  const { data } = useQuery({
    queryKey: ['leads', 'all'],
    queryFn: () => crmApi.leads.list({ size: 100 }),
    retry: false,
  })

  const [localLeads, setLocalLeads] = useState<Lead[]>(mockLeads)
  const leads = data?.items ?? localLeads
  const draggedLead = useRef<Lead | null>(null)

  const updateStageMutation = useMutation({
    mutationFn: ({ id, stage }: { id: number; stage: string }) =>
      crmApi.leads.updateStage(id, stage),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['leads'] }),
  })

  const handleDragStart = (e: React.DragEvent, lead: Lead) => {
    draggedLead.current = lead
    e.dataTransfer.effectAllowed = 'move'
  }

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault()
    e.dataTransfer.dropEffect = 'move'
  }

  const handleDrop = (e: React.DragEvent, targetStage: string) => {
    e.preventDefault()
    const lead = draggedLead.current
    if (!lead || lead.stage === targetStage) return

    // Optimistic update for mock data
    setLocalLeads(prev => prev.map(l => l.id === lead.id ? { ...l, stage: targetStage as Lead['stage'] } : l))

    // Real API update
    updateStageMutation.mutate({ id: lead.id, stage: targetStage })
    draggedLead.current = null
  }

  const getStageLeads = (stageId: string) =>
    leads.filter((l) => l.stage === stageId)

  const getStageValue = (stageId: string) =>
    getStageLeads(stageId).reduce((sum, l) => sum + (l.expected_value ?? 0), 0)

  return (
    <div className="space-y-6">
      <PageHeader
        title="Sales Pipeline"
        subtitle="Drag and drop leads between stages to update their status"
        actions={
          <button className="btn-primary btn-sm">
            <Plus size={16} />
            Add Lead
          </button>
        }
      />

      <div className="flex gap-4 overflow-x-auto pb-4">
        {STAGES.map((stage) => {
          const stageLeads = getStageLeads(stage.id)
          const stageValue = getStageValue(stage.id)

          return (
            <div
              key={stage.id}
              className="flex-none w-64 flex flex-col"
              onDragOver={handleDragOver}
              onDrop={(e) => handleDrop(e, stage.id)}
            >
              {/* Stage header */}
              <div className="flex items-center gap-2 mb-3">
                <div className={`w-2.5 h-2.5 rounded-full ${stage.color}`} />
                <span className="font-semibold text-slate-700 text-sm">{stage.label}</span>
                <span className="ml-auto bg-slate-100 text-slate-600 text-xs px-2 py-0.5 rounded-full font-medium">
                  {stageLeads.length}
                </span>
              </div>
              <div className="text-xs text-slate-500 mb-3 font-medium">
                ${stageValue.toLocaleString()}
              </div>

              {/* Drop zone */}
              <div
                className={clsx(
                  'flex-1 min-h-[120px] rounded-xl p-2 space-y-2 transition-colors border-2 border-dashed',
                  'border-slate-200 hover:border-brand-300 hover:bg-brand-50/30'
                )}
              >
                {stageLeads.map((lead) => (
                  <LeadCard key={lead.id} lead={lead} onDragStart={handleDragStart} />
                ))}
                {stageLeads.length === 0 && (
                  <div className="h-20 flex items-center justify-center text-xs text-slate-400">
                    Drop here
                  </div>
                )}
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
