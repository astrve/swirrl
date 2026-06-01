import { cn } from '../../lib/cn'

export type StepStatus =
  | 'pending'
  | 'running'
  | 'waiting_input'
  | 'blocked'
  | 'skipped'
  | 'completed'
  | 'failed'
  | 'cancelled'

const CONFIG: Record<StepStatus, { icon: string; label: string; className: string }> = {
  pending: { icon: '○', label: 'Pending', className: 'text-zinc-600' },
  running: { icon: '●', label: 'Running', className: 'text-blue-400' },
  waiting_input: { icon: '⚠', label: 'Waiting', className: 'text-amber-400' },
  blocked: { icon: '⊗', label: 'Blocked', className: 'text-amber-500' },
  skipped: { icon: '⊘', label: 'Skipped', className: 'text-zinc-600' },
  completed: { icon: '✓', label: 'Completed', className: 'text-green-400' },
  failed: { icon: '✕', label: 'Failed', className: 'text-red-400' },
  cancelled: { icon: '—', label: 'Cancelled', className: 'text-zinc-600' },
}

interface StepStatusIconProps {
  status: StepStatus
  showLabel?: boolean
  className?: string
}

export function StepStatusIcon({ status, showLabel = false, className }: StepStatusIconProps) {
  const { icon, label, className: variantClass } = CONFIG[status]
  return (
    <span
      className={cn('inline-flex items-center gap-1.5 text-sm', variantClass, className)}
      title={label}
    >
      <span aria-hidden="true">{icon}</span>
      {showLabel && <span>{label}</span>}
    </span>
  )
}
