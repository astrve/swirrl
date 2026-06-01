import { cn } from '../../lib/cn'

export type ReleaseStatus =
  | 'pending'
  | 'processing'
  | 'seeding'
  | 'completed'
  | 'failed'
  | 'archived'

const CONFIG: Record<ReleaseStatus, { label: string; className: string }> = {
  pending: { label: 'Pending', className: 'bg-zinc-800 text-zinc-400' },
  processing: { label: 'Processing', className: 'bg-blue-500/15 text-blue-400' },
  seeding: { label: 'Seeding', className: 'bg-emerald-500/15 text-emerald-400' },
  completed: { label: 'Completed', className: 'bg-green-500/15 text-green-400' },
  failed: { label: 'Failed', className: 'bg-red-500/15 text-red-400' },
  archived: { label: 'Archived', className: 'bg-zinc-700/40 text-zinc-500' },
}

interface ReleaseStatusBadgeProps {
  status: ReleaseStatus
  className?: string
}

export function ReleaseStatusBadge({ status, className }: ReleaseStatusBadgeProps) {
  const { label, className: variantClass } = CONFIG[status]
  return (
    <span
      className={cn(
        'inline-flex items-center rounded px-1.5 py-0.5 text-xs font-medium',
        variantClass,
        className
      )}
    >
      {label}
    </span>
  )
}
