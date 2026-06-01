export const queryKeys = {
  auth: {
    me: () => ['auth', 'me'] as const,
  },
  dashboard: () => ['dashboard'] as const,
  releases: {
    list: (params?: { page?: number; page_size?: number; status?: string; q?: string }) =>
      ['releases', 'list', params] as const,
  },
  batches: {
    list: (params?: { page?: number; page_size?: number; status?: string }) =>
      ['batches', 'list', params] as const,
  },
  relay: {
    overview: () => ['relay', 'overview'] as const,
  },
  decisions: {
    pending: () => ['decisions', 'pending'] as const,
  },
}
