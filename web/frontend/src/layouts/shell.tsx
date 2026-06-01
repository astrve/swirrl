import { useQuery } from '@tanstack/react-query'
import { Link, Outlet } from '@tanstack/react-router'
import { apiClient } from '../api/client'
import { queryKeys } from '../lib/query-keys'

const NAV_LINKS = [
  { to: '/' as const, label: 'Dashboard', exact: true },
  { to: '/releases' as const, label: 'Release Studio', exact: false },
  { to: '/batches' as const, label: 'Batch Studio', exact: false },
  { to: '/relay' as const, label: 'Relay Studio', exact: false },
  { to: '/observe' as const, label: 'Observe', exact: false },
  { to: '/settings' as const, label: 'Settings', exact: false },
]

export function Shell() {
  const { data: me } = useQuery({
    queryKey: queryKeys.auth.me(),
    queryFn: async () => {
      const { data, error } = await apiClient.GET('/api/v1/auth/me')
      if (error) throw error
      return data
    },
    retry: false,
    staleTime: 5 * 60_000,
  })

  const { data: decisions } = useQuery({
    queryKey: queryKeys.decisions.pending(),
    queryFn: async () => {
      const { data, error } = await apiClient.GET('/api/v1/decisions', {
        params: { query: { status: 'pending' } },
      })
      if (error) throw error
      return data
    },
    refetchInterval: 30_000,
  })

  const pendingCount = decisions?.total ?? 0
  const initial = me?.username?.charAt(0).toUpperCase() ?? '?'

  return (
    <div className="flex min-h-screen flex-col bg-bg text-fg">
      <header className="sticky top-0 z-50 flex h-12 shrink-0 items-center border-b border-border bg-surface px-4">
        <Link to="/" className="mr-6 text-sm font-semibold tracking-tight text-fg">
          Swirrl
        </Link>

        <nav className="flex items-center gap-0.5">
          {NAV_LINKS.map((link) => (
            <Link
              key={link.to}
              to={link.to}
              className="rounded px-3 py-1.5 text-sm text-muted transition-colors hover:bg-raised hover:text-fg"
              activeProps={{
                className: 'rounded px-3 py-1.5 text-sm font-medium text-fg bg-raised',
              }}
              activeOptions={{ exact: link.exact }}
            >
              {link.label}
            </Link>
          ))}
        </nav>

        <div className="ml-auto flex items-center gap-2">
          {pendingCount > 0 && (
            <div className="flex h-7 items-center gap-1 rounded-full bg-amber-500/15 px-2.5 text-xs font-medium text-amber-400">
              ⚠ {pendingCount}
            </div>
          )}
          <div className="flex h-7 w-7 items-center justify-center rounded-full bg-raised text-xs font-medium text-muted">
            {initial}
          </div>
        </div>
      </header>

      <main className="flex-1 overflow-auto p-6">
        <Outlet />
      </main>
    </div>
  )
}
