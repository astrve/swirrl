import { cn } from '../../lib/cn'

export type SessionStatus =
  | 'pending'
  | 'running'
  | 'waiting_input'
  | 'blocked'
  | 'paused'
  | 'cancelling'
  | 'cancelled'
  | 'completed'
  | 'failed'

const CONFIG: Record<SessionStatus, { label: string; className: string }> = {
  pending: { label: 'Pending', className: 'bg-zinc-800 text-zinc-400' },
  running: { label: 'Running', className: 'bg-blue-500/15 text-blue-400' },
  waiting_input: { label: 'Waiting', className: 'bg-amber-500/15 text-amber-400' },
  blocked: { label: 'Blocked', className: 'bg-amber-500/15 text-amber-500' },
  paused: { label: 'Paused', className: 'bg-zinc-800 text-zinc-300' },
  cancelling: { label: 'Cancelling', className: 'bg-zinc-800 text-zinc-400' },
  cancelled: { label: 'Cancelled', className: 'bg-zinc-800 text-zinc-500' },
  completed: { label: 'Completed', className: 'bg-green-500/15 text-green-400' },
  failed: { label: 'Failed', className: 'bg-red-500/15 text-red-400' },
}

interface SessionStatusBadgeProps {
  status: SessionStatus
  className?: string
}

export function SessionStatusBadge({ status, className }: SessionStatusBadgeProps) {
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
