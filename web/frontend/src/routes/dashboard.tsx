import { useQuery } from '@tanstack/react-query'
import { apiClient } from '../api/client'
import { ReleaseStatusBadge } from '../components/status/release-status'
import { Card, CardContent, CardHeader } from '../components/ui/card'
import { queryKeys } from '../lib/query-keys'

export function DashboardPage() {
  const { data: dashboard, isLoading } = useQuery({
    queryKey: queryKeys.dashboard(),
    queryFn: async () => {
      const { data, error } = await apiClient.GET('/api/v1/dashboard')
      if (error) throw error
      return data
    },
  })

  return (
    <div className="space-y-6">
      <h1 className="text-lg font-semibold">Dashboard</h1>

      <div className="grid grid-cols-3 gap-4">
        <Card>
          <CardHeader>
            <span className="text-sm font-medium">Releases</span>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <p className="text-xs text-muted">Loading…</p>
            ) : (
              <p className="text-2xl font-semibold">{dashboard?.releases_active ?? 0}</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <span className="text-sm font-medium">Batches</span>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <p className="text-xs text-muted">Loading…</p>
            ) : (
              <p className="text-2xl font-semibold">{dashboard?.batches_active ?? 0}</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <span className="text-sm font-medium">Relay</span>
          </CardHeader>
          <CardContent>
            {isLoading ? (
              <p className="text-xs text-muted">Loading…</p>
            ) : (
              <p className="text-2xl font-semibold">{dashboard?.relay.seeds_active ?? 0}</p>
            )}
            <p className="mt-1 text-xs text-muted">seeds active</p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <span className="text-sm font-medium">Recent releases</span>
        </CardHeader>
        <CardContent className="p-0">
          {isLoading && <p className="p-4 text-xs text-muted">Loading…</p>}
          {!isLoading && !dashboard?.releases_recent.length && (
            <p className="p-4 text-xs text-muted">No releases yet</p>
          )}
          {dashboard?.releases_recent.map((release) => (
            <div
              key={release.id}
              className="flex items-center justify-between border-b border-border px-4 py-3 last:border-0"
            >
              <div className="min-w-0 flex-1">
                <p className="truncate text-sm font-medium">{release.name}</p>
                <p className="text-xs text-muted">{release.media_type}</p>
              </div>
              <ReleaseStatusBadge status={release.status} />
            </div>
          ))}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <span className="text-sm font-medium">System health</span>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <p className="text-xs text-muted">Loading…</p>
          ) : (
            <div className="flex gap-4 text-xs">
              <span className={dashboard?.system_health.db ? 'text-green-400' : 'text-red-400'}>
                DB {dashboard?.system_health.db ? '✓' : '✕'}
              </span>
              <span className={dashboard?.system_health.redis ? 'text-green-400' : 'text-red-400'}>
                Redis {dashboard?.system_health.redis ? '✓' : '✕'}
              </span>
              <span
                className={
                  dashboard?.system_health.workers_alive ? 'text-green-400' : 'text-red-400'
                }
              >
                Workers {dashboard?.system_health.workers_alive ? '✓' : '✕'}
              </span>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  )
}
