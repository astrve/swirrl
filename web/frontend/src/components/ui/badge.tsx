import type { ReactNode } from 'react'
import { cn } from '../../lib/cn'

type BadgeVariant = 'default' | 'outline' | 'ghost'

interface BadgeProps {
  children: ReactNode
  variant?: BadgeVariant
  className?: string
}

export function Badge({ children, variant = 'default', className }: BadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center rounded px-1.5 py-0.5 text-xs font-medium',
        variant === 'default' && 'bg-raised text-muted',
        variant === 'outline' && 'border border-border text-fg',
        variant === 'ghost' && 'text-muted',
        className
      )}
    >
      {children}
    </span>
  )
}
