import { clsx } from 'clsx'

const statusConfig: Record<string, { label: string; className: string }> = {
  // Generic
  active: { label: 'Active', className: 'bg-emerald-100 text-emerald-700' },
  inactive: { label: 'Inactive', className: 'bg-slate-100 text-slate-600' },
  draft: { label: 'Draft', className: 'bg-slate-100 text-slate-600' },
  expired: { label: 'Expired', className: 'bg-red-100 text-red-700' },
  paused: { label: 'Paused', className: 'bg-amber-100 text-amber-700' },
  scheduled: { label: 'Scheduled', className: 'bg-blue-100 text-blue-700' },
  // Orders
  confirmed: { label: 'Confirmed', className: 'bg-blue-100 text-blue-700' },
  shipped: { label: 'Shipped', className: 'bg-purple-100 text-purple-700' },
  delivered: { label: 'Delivered', className: 'bg-emerald-100 text-emerald-700' },
  cancelled: { label: 'Cancelled', className: 'bg-red-100 text-red-700' },
  // Leads
  new: { label: 'New', className: 'bg-blue-100 text-blue-700' },
  qualified: { label: 'Qualified', className: 'bg-indigo-100 text-indigo-700' },
  proposal: { label: 'Proposal', className: 'bg-violet-100 text-violet-700' },
  negotiation: { label: 'Negotiation', className: 'bg-amber-100 text-amber-700' },
  won: { label: 'Won', className: 'bg-emerald-100 text-emerald-700' },
  lost: { label: 'Lost', className: 'bg-red-100 text-red-700' },
  // Contacts
  prospect: { label: 'Prospect', className: 'bg-sky-100 text-sky-700' },
  // SAP
  success: { label: 'Success', className: 'bg-emerald-100 text-emerald-700' },
  failed: { label: 'Failed', className: 'bg-red-100 text-red-700' },
  running: { label: 'Running', className: 'bg-blue-100 text-blue-700 animate-pulse' },
  partial: { label: 'Partial', className: 'bg-amber-100 text-amber-700' },
  pending: { label: 'Pending', className: 'bg-slate-100 text-slate-600' },
  synced: { label: 'Synced', className: 'bg-emerald-100 text-emerald-700' },
  error: { label: 'Error', className: 'bg-red-100 text-red-700' },
}

interface StatusBadgeProps {
  status: string
  className?: string
}

export function StatusBadge({ status, className }: StatusBadgeProps) {
  const config = statusConfig[status.toLowerCase()] || {
    label: status,
    className: 'bg-slate-100 text-slate-600',
  }

  return (
    <span className={clsx('badge font-medium', config.className, className)}>
      {config.label}
    </span>
  )
}
