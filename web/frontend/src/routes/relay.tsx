import { useState } from 'react'
import { Card, CardContent } from '../components/ui/card'
import { cn } from '../lib/cn'

const TABS = [
  { id: 'overview', label: 'Overview' },
  { id: 'transfers', label: 'Transfers' },
  { id: 'seeding', label: 'Seeding' },
  { id: 'errors', label: 'Errors' },
] as const

type TabId = (typeof TABS)[number]['id']

export function RelayPage() {
  const [activeTab, setActiveTab] = useState<TabId>('overview')

  return (
    <div className="space-y-6">
      <h1 className="text-lg font-semibold">Relay Studio</h1>

      <div className="border-b border-border">
        <div className="flex">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTab(tab.id)}
              className={cn(
                '-mb-px border-b-2 px-4 py-2 text-sm transition-colors',
                activeTab === tab.id
                  ? 'border-accent font-medium text-fg'
                  : 'border-transparent text-muted hover:text-fg'
              )}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      <Card>
        <CardContent>
          <p className="text-sm text-muted">{activeTab} — coming soon</p>
        </CardContent>
      </Card>
    </div>
  )
}
