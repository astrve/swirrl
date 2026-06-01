import { Card, CardContent, CardHeader } from '../components/ui/card'
import { Separator } from '../components/ui/separator'
import { cn } from '../lib/cn'

const NAV_SECTIONS = [
  { id: 'account', label: 'My account' },
  { id: 'profiles', label: 'Profiles' },
  { id: 'destinations', label: 'Destinations' },
  { id: 'integrations', label: 'Integrations' },
] as const

const ADMIN_SECTIONS = [{ id: 'users', label: 'Users' }] as const

type SectionId = (typeof NAV_SECTIONS)[number]['id'] | (typeof ADMIN_SECTIONS)[number]['id']

const SECTION_LABELS: Record<SectionId, string> = {
  account: 'My account',
  profiles: 'Profiles',
  destinations: 'Destinations',
  integrations: 'Integrations',
  users: 'Users',
}

export function SettingsPage() {
  // Phase 3: replace with URL-based section via TanStack Router nested routes
  const active: SectionId = 'account'

  return (
    <div className="flex gap-6">
      {/* Sidebar */}
      <nav className="w-44 shrink-0 space-y-0.5">
        {NAV_SECTIONS.map((s) => (
          <div
            key={s.id}
            className={cn(
              'rounded px-3 py-2 text-sm',
              active === s.id
                ? 'bg-raised font-medium text-fg'
                : 'cursor-pointer text-muted hover:bg-raised hover:text-fg'
            )}
          >
            {s.label}
          </div>
        ))}

        <Separator className="my-1" />

        {ADMIN_SECTIONS.map((s) => (
          <div
            key={s.id}
            className="cursor-pointer rounded px-3 py-2 text-sm text-muted hover:bg-raised hover:text-fg"
          >
            {s.label}
          </div>
        ))}
      </nav>

      {/* Content */}
      <div className="flex-1">
        <Card>
          <CardHeader>
            <span className="text-sm font-medium">{SECTION_LABELS[active]}</span>
          </CardHeader>
          <CardContent>
            <p className="text-sm text-muted">— coming soon</p>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
