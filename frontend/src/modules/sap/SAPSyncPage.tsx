import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { apiClient } from '@/api/client'
import { PageHeader } from '@/shared/components/PageHeader'
import { StatusBadge } from '@/shared/components/StatusBadge'
import { SAPSyncLog } from '@/api/types'
import {
  Database, RefreshCw, CheckCircle, XCircle, Users, Package,
  Boxes, ShoppingCart, AlertTriangle, ChevronDown, ChevronRight,
  Clock, Loader2, Wifi, WifiOff, Play
} from 'lucide-react'
import { clsx } from 'clsx'
import { formatDistanceToNow } from 'date-fns'

const mockSyncLogs: SAPSyncLog[] = [
  { id: 1, entity_type: 'customers', sync_type: 'incremental', started_at: '2024-01-15T10:30:00Z', completed_at: '2024-01-15T10:30:45Z', duration_seconds: 45, records_processed: 234, records_success: 234, records_failed: 0, status: 'success' },
  { id: 2, entity_type: 'products', sync_type: 'full', started_at: '2024-01-15T09:00:00Z', completed_at: '2024-01-15T09:05:32Z', duration_seconds: 332, records_processed: 1842, records_success: 1839, records_failed: 3, status: 'partial', error_message: '3 products had invalid SKUs' },
  { id: 3, entity_type: 'stock', sync_type: 'incremental', started_at: '2024-01-15T08:00:00Z', completed_at: '2024-01-15T08:00:12Z', duration_seconds: 12, records_processed: 89, records_success: 89, records_failed: 0, status: 'success' },
  { id: 4, entity_type: 'sales_orders', sync_type: 'manual', started_at: '2024-01-14T16:22:00Z', completed_at: '2024-01-14T16:22:08Z', duration_seconds: 8, records_processed: 15, records_success: 15, records_failed: 0, status: 'success' },
  { id: 5, entity_type: 'customers', sync_type: 'full', started_at: '2024-01-14T02:00:00Z', completed_at: '2024-01-14T02:08:18Z', duration_seconds: 498, records_processed: 5621, records_success: 5618, records_failed: 3, status: 'partial', error_message: 'Connection timeout for 3 records' },
  { id: 6, entity_type: 'products', sync_type: 'incremental', started_at: '2024-01-13T10:00:00Z', completed_at: null, duration_seconds: undefined, records_processed: 0, records_success: 0, records_failed: 0, status: 'running' },
]

const ENTITY_CONFIG = [
  { key: 'customers', label: 'Customers', icon: <Users size={18} />, last_sync: '2024-01-15T10:30:00Z', color: 'bg-blue-100 text-blue-700' },
  { key: 'products', label: 'Products', icon: <Package size={18} />, last_sync: '2024-01-15T09:00:00Z', color: 'bg-violet-100 text-violet-700' },
  { key: 'stock', label: 'Stock Levels', icon: <Boxes size={18} />, last_sync: '2024-01-15T08:00:00Z', color: 'bg-emerald-100 text-emerald-700' },
  { key: 'sales_orders', label: 'Sales Orders', icon: <ShoppingCart size={18} />, last_sync: '2024-01-14T16:22:00Z', color: 'bg-amber-100 text-amber-700' },
]

function ConnectionStatusCard({ connected, lastCheck, error }: { connected: boolean; lastCheck: string; error?: string }) {
  return (
    <div className={clsx('card p-6 border-l-4', connected ? 'border-l-emerald-500' : 'border-l-red-500')}>
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-3">
          <div className={clsx('w-12 h-12 rounded-xl flex items-center justify-center', connected ? 'bg-emerald-100' : 'bg-red-100')}>
            {connected
              ? <Wifi size={22} className="text-emerald-600" />
              : <WifiOff size={22} className="text-red-600" />
            }
          </div>
          <div>
            <h3 className="font-semibold text-slate-900">SAP Connection Status</h3>
            <div className={clsx('flex items-center gap-2 mt-1', connected ? 'text-emerald-600' : 'text-red-600')}>
              <div className={clsx('w-2 h-2 rounded-full animate-pulse', connected ? 'bg-emerald-500' : 'bg-red-500')} />
              <span className="text-sm font-medium">{connected ? 'Connected' : 'Disconnected'}</span>
            </div>
          </div>
        </div>
        <div className="text-right">
          <div className="text-xs text-slate-500">Last checked</div>
          <div className="text-sm font-medium text-slate-700">
            {formatDistanceToNow(new Date(lastCheck), { addSuffix: true })}
          </div>
        </div>
      </div>
      {error && (
        <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg flex gap-2">
          <AlertTriangle size={14} className="text-red-500 shrink-0 mt-0.5" />
          <p className="text-xs text-red-700">{error}</p>
        </div>
      )}
      <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
        <div className="bg-slate-50 rounded-lg p-3">
          <span className="text-slate-500 text-xs">SAP System</span>
          <div className="font-mono font-medium text-slate-900">PRD-100</div>
        </div>
        <div className="bg-slate-50 rounded-lg p-3">
          <span className="text-slate-500 text-xs">SAP Client</span>
          <div className="font-mono font-medium text-slate-900">800</div>
        </div>
      </div>
    </div>
  )
}

interface EntitySyncCardProps {
  entity: typeof ENTITY_CONFIG[0]
  onSync: (key: string) => void
  isSyncing: boolean
}

function EntitySyncCard({ entity, onSync, isSyncing }: EntitySyncCardProps) {
  return (
    <div className="card p-4 flex items-center gap-4">
      <div className={clsx('w-10 h-10 rounded-lg flex items-center justify-center shrink-0', entity.color)}>
        {entity.icon}
      </div>
      <div className="flex-1 min-w-0">
        <div className="font-medium text-slate-900">{entity.label}</div>
        <div className="flex items-center gap-1 text-xs text-slate-500 mt-0.5">
          <Clock size={11} />
          Last sync: {formatDistanceToNow(new Date(entity.last_sync), { addSuffix: true })}
        </div>
      </div>
      <button
        onClick={() => onSync(entity.key)}
        disabled={isSyncing}
        className={clsx('btn-secondary btn-sm flex items-center gap-1.5', isSyncing && 'opacity-60')}
      >
        {isSyncing ? (
          <><Loader2 size={13} className="animate-spin" />Syncing...</>
        ) : (
          <><RefreshCw size={13} />Sync Now</>
        )}
      </button>
    </div>
  )
}

function ErrorAccordion({ log }: { log: SAPSyncLog }) {
  const [open, setOpen] = useState(false)
  if (!log.error_message && !log.error_details) return null

  return (
    <div className="mt-2 border border-red-200 rounded-lg overflow-hidden">
      <button
        onClick={() => setOpen(!open)}
        className="w-full flex items-center gap-2 px-3 py-2 bg-red-50 text-red-700 text-xs font-medium hover:bg-red-100 transition-colors"
      >
        <AlertTriangle size={12} />
        {open ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
        View Error Details
      </button>
      {open && (
        <div className="p-3 bg-white text-xs">
          <p className="text-red-700 font-medium mb-1">{log.error_message}</p>
          {log.error_details && (
            <pre className="text-slate-600 bg-slate-50 p-2 rounded font-mono overflow-x-auto">
              {JSON.stringify(log.error_details, null, 2)}
            </pre>
          )}
        </div>
      )}
    </div>
  )
}

export function SAPSyncPage() {
  const queryClient = useQueryClient()
  const [syncingEntity, setSyncingEntity] = useState<string | null>(null)
  const [fullSyncConfirm, setFullSyncConfirm] = useState(false)

  const { data: connectionStatus } = useQuery({
    queryKey: ['sap-status'],
    queryFn: async () => {
      const { data } = await apiClient.get('/sap/status')
      return data
    },
    refetchInterval: 30000,
    retry: false,
  })

  const { data: syncLogs, isLoading: logsLoading } = useQuery({
    queryKey: ['sap-logs'],
    queryFn: async () => {
      const { data } = await apiClient.get('/sap/logs?size=20')
      return data.items as SAPSyncLog[]
    },
    refetchInterval: 10000,
    retry: false,
  })

  const syncMutation = useMutation({
    mutationFn: async ({ entity, fullSync }: { entity: string; fullSync?: boolean }) => {
      const { data } = await apiClient.post(`/sap/sync/${entity}`, { full_sync: fullSync || false })
      return data
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sap-logs'] })
      setSyncingEntity(null)
    },
    onError: () => setSyncingEntity(null),
  })

  const handleSync = (entity: string, fullSync = false) => {
    setSyncingEntity(entity)
    syncMutation.mutate({ entity, fullSync })
  }

  const connectionData = connectionStatus ?? { connected: true, last_check: new Date().toISOString(), sap_system: 'PRD-100' }
  const logs = syncLogs ?? mockSyncLogs

  const formatDuration = (secs?: number): string => {
    if (!secs) return '—'
    if (secs < 60) return `${secs}s`
    return `${Math.floor(secs / 60)}m ${secs % 60}s`
  }

  return (
    <div className="space-y-6">
      <PageHeader
        title="SAP Integration"
        subtitle="Manage SAP data synchronization and monitor sync status"
        actions={
          <div className="flex items-center gap-3">
            <button
              onClick={() => queryClient.invalidateQueries({ queryKey: ['sap-status', 'sap-logs'] })}
              className="btn-secondary btn-sm"
            >
              <RefreshCw size={15} />
              Refresh
            </button>
            {!fullSyncConfirm ? (
              <button onClick={() => setFullSyncConfirm(true)} className="btn-primary btn-sm">
                <Database size={15} />
                Full Sync
              </button>
            ) : (
              <div className="flex items-center gap-2 bg-amber-50 border border-amber-300 rounded-lg px-3 py-2">
                <AlertTriangle size={14} className="text-amber-600" />
                <span className="text-xs text-amber-800 font-medium">Full sync takes 15-30 min</span>
                <button
                  onClick={() => { handleSync('all', true); setFullSyncConfirm(false) }}
                  className="btn-primary btn-sm py-1 px-2 text-xs"
                >
                  <Play size={12} />
                  Confirm
                </button>
                <button onClick={() => setFullSyncConfirm(false)} className="text-xs text-slate-500 hover:text-slate-700">
                  Cancel
                </button>
              </div>
            )}
          </div>
        }
      />

      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Left column */}
        <div className="xl:col-span-1 space-y-4">
          <ConnectionStatusCard
            connected={connectionData.connected}
            lastCheck={connectionData.last_check}
            error={connectionData.error}
          />

          {/* Entity sync cards */}
          <div>
            <h3 className="font-semibold text-slate-800 mb-3">Manual Sync by Entity</h3>
            <div className="space-y-3">
              {ENTITY_CONFIG.map(entity => (
                <EntitySyncCard
                  key={entity.key}
                  entity={entity}
                  onSync={handleSync}
                  isSyncing={syncingEntity === entity.key}
                />
              ))}
            </div>
          </div>
        </div>

        {/* Right column - Sync History */}
        <div className="xl:col-span-2">
          <div className="card overflow-hidden">
            <div className="flex items-center justify-between p-6 border-b border-slate-200">
              <div>
                <h3 className="font-semibold text-slate-900">Sync History</h3>
                <p className="text-sm text-slate-500 mt-0.5">Recent synchronization log</p>
              </div>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-200 bg-slate-50">
                    {['Entity', 'Type', 'Started', 'Duration', 'Records', 'Status'].map(h => (
                      <th key={h} className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase tracking-wider">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {logsLoading ? (
                    Array.from({ length: 5 }).map((_, i) => (
                      <tr key={i}>
                        {Array.from({ length: 6 }).map((_, j) => (
                          <td key={j} className="px-4 py-3">
                            <div className="h-4 bg-slate-200 rounded animate-pulse" />
                          </td>
                        ))}
                      </tr>
                    ))
                  ) : logs.map(log => (
                    <tr key={log.id} className="hover:bg-slate-50 transition-colors">
                      <td className="px-4 py-3">
                        <div className="flex items-center gap-2">
                          {ENTITY_CONFIG.find(e => e.key === log.entity_type)?.icon || <Database size={16} />}
                          <span className="font-medium text-slate-900 capitalize">{log.entity_type.replace(/_/g, ' ')}</span>
                        </div>
                      </td>
                      <td className="px-4 py-3">
                        <span className="badge bg-slate-100 text-slate-600 capitalize">{log.sync_type}</span>
                      </td>
                      <td className="px-4 py-3 text-slate-500 text-xs">
                        {formatDistanceToNow(new Date(log.started_at), { addSuffix: true })}
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-slate-600">
                        {log.status === 'running' ? (
                          <Loader2 size={14} className="animate-spin text-blue-500" />
                        ) : formatDuration(log.duration_seconds)}
                      </td>
                      <td className="px-4 py-3">
                        <div className="text-xs">
                          <span className="text-emerald-600 font-medium">{log.records_success}</span>
                          {log.records_failed > 0 && (
                            <span className="text-red-500 font-medium"> / {log.records_failed} failed</span>
                          )}
                          <span className="text-slate-400"> of {log.records_processed}</span>
                        </div>
                        {log.records_processed > 0 && log.records_failed === 0 && (
                          <div className="mt-1 w-16 bg-slate-200 rounded-full h-1">
                            <div className="bg-emerald-500 h-1 rounded-full w-full" />
                          </div>
                        )}
                        {log.records_failed > 0 && (
                          <div className="mt-1 w-16 bg-red-200 rounded-full h-1">
                            <div className="bg-emerald-500 h-1 rounded-full" style={{ width: `${(log.records_success / log.records_processed) * 100}%` }} />
                          </div>
                        )}
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge status={log.status} />
                        {(log.status === 'failed' || log.status === 'partial') && (
                          <ErrorAccordion log={log} />
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            {logs.length === 0 && (
              <div className="py-16 text-center text-slate-400">
                <Database size={40} className="mx-auto mb-3 opacity-40" />
                <p>No sync history yet</p>
              </div>
            )}
          </div>

          {/* Stats summary */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-4">
            {[
              { label: 'Today\'s Syncs', value: logs.filter(l => l.started_at.startsWith('2024-01-15')).length, icon: <RefreshCw size={16} />, color: 'text-brand-600', bg: 'bg-brand-50' },
              { label: 'Records Synced', value: logs.reduce((s, l) => s + l.records_success, 0).toLocaleString(), icon: <CheckCircle size={16} />, color: 'text-emerald-600', bg: 'bg-emerald-50' },
              { label: 'Failed Records', value: logs.reduce((s, l) => s + l.records_failed, 0), icon: <XCircle size={16} />, color: 'text-red-600', bg: 'bg-red-50' },
              { label: 'Running Now', value: logs.filter(l => l.status === 'running').length, icon: <Loader2 size={16} className="animate-spin" />, color: 'text-blue-600', bg: 'bg-blue-50' },
            ].map(stat => (
              <div key={stat.label} className="card p-4">
                <div className={clsx('w-8 h-8 rounded-lg flex items-center justify-center mb-2', stat.bg, stat.color)}>
                  {stat.icon}
                </div>
                <div className="text-lg font-bold text-slate-900">{stat.value}</div>
                <div className="text-xs text-slate-500">{stat.label}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
