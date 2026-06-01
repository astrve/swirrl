import type { components } from '../api/schema.gen'

type UserResponse = components['schemas']['UserResponse']
type DashboardResponse = components['schemas']['DashboardResponse']
type PaginatedReleaseResponse = components['schemas']['PaginatedReleaseResponse']
type PaginatedBatchRunResponse = components['schemas']['PaginatedBatchRunResponse']
type RelayOverviewResponse = components['schemas']['RelayOverviewResponse']
type DecisionListResponse = components['schemas']['DecisionListResponse']

export const mockUser: UserResponse = {
  id: '00000000-0000-0000-0000-000000000001',
  username: 'admin',
  email: null,
  is_active: true,
  is_admin: true,
  created_at: '2026-01-01T00:00:00Z',
  last_login_at: '2026-06-01T12:00:00Z',
}

export const mockDashboard: DashboardResponse = {
  releases_active: 2,
  releases_recent: [
    {
      id: '10000000-0000-0000-0000-000000000001',
      created_by: mockUser.id,
      name: 'Show.S01E01.2160p.BluRay',
      source_path: '/data/media/show-s01e01',
      size_bytes: 42_000_000_000,
      media_type: 'series',
      status: 'processing',
      nfo_path: null,
      notes: null,
      created_at: '2026-06-01T10:00:00Z',
      updated_at: '2026-06-01T10:30:00Z',
    },
    {
      id: '10000000-0000-0000-0000-000000000002',
      created_by: mockUser.id,
      name: 'Movie.2024.2160p.HDR',
      source_path: '/data/media/movie-2024',
      size_bytes: 28_000_000_000,
      media_type: 'movie',
      status: 'seeding',
      nfo_path: null,
      notes: null,
      created_at: '2026-05-31T14:00:00Z',
      updated_at: '2026-05-31T16:00:00Z',
    },
    {
      id: '10000000-0000-0000-0000-000000000003',
      created_by: mockUser.id,
      name: 'Album.FLAC.2024',
      source_path: '/data/media/album-flac',
      size_bytes: 1_200_000_000,
      media_type: 'music',
      status: 'completed',
      nfo_path: null,
      notes: null,
      created_at: '2026-05-30T09:00:00Z',
      updated_at: '2026-05-30T09:45:00Z',
    },
  ],
  batches_active: 1,
  batches_recent: [
    {
      id: '20000000-0000-0000-0000-000000000001',
      created_by: mockUser.id,
      name: 'Week 22 — HD releases',
      description: null,
      status: 'running',
      profile_id: null,
      on_item_failure: 'continue',
      concurrency: 2,
      started_at: '2026-06-01T08:00:00Z',
      ended_at: null,
      created_at: '2026-06-01T07:55:00Z',
      updated_at: '2026-06-01T10:30:00Z',
    },
  ],
  relay: {
    transfers_active: 1,
    seeds_active: 4,
    errors: 0,
  },
  decisions_pending: 0,
  system_health: {
    db: true,
    redis: true,
    workers_alive: true,
  },
  errors_recent: 0,
}

export const mockReleases: PaginatedReleaseResponse = {
  items: mockDashboard.releases_recent,
  total: 3,
  page: 1,
  page_size: 50,
}

export const mockBatches: PaginatedBatchRunResponse = {
  items: mockDashboard.batches_recent,
  total: 1,
  page: 1,
  page_size: 20,
}

export const mockRelayOverview: RelayOverviewResponse = {
  transfers_active: 1,
  transfers_failed: 0,
  uploads_active: 0,
  uploads_failed: 0,
  seeds_active: 4,
  seeds_error: 0,
  seeds_stale: 0,
  decisions_pending: 0,
}

export const mockDecisions: DecisionListResponse = {
  items: [],
  total: 0,
}
