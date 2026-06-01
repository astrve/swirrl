import { http, HttpResponse } from 'msw'
import {
  mockBatches,
  mockDashboard,
  mockDecisions,
  mockRelayOverview,
  mockReleases,
  mockUser,
} from './data'

export const handlers = [
  http.get('/api/v1/auth/me', () => HttpResponse.json(mockUser)),

  http.get('/api/v1/dashboard', () => HttpResponse.json(mockDashboard)),

  http.get('/api/v1/releases', () => HttpResponse.json(mockReleases)),

  http.get('/api/v1/batches', () => HttpResponse.json(mockBatches)),

  http.get('/api/v1/relay/overview', () => HttpResponse.json(mockRelayOverview)),

  http.get('/api/v1/decisions', () => HttpResponse.json(mockDecisions)),
]
