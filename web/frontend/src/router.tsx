import { createRootRoute, createRoute, createRouter } from '@tanstack/react-router'
import { Shell } from './layouts/shell'
import { BatchesPage } from './routes/batches'
import { DashboardPage } from './routes/dashboard'
import { ObservePage } from './routes/observe'
import { RelayPage } from './routes/relay'
import { ReleasesPage } from './routes/releases'
import { SettingsPage } from './routes/settings'

const rootRoute = createRootRoute({ component: Shell })

const indexRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/',
  component: DashboardPage,
})

const releasesRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/releases',
  component: ReleasesPage,
})

const batchesRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/batches',
  component: BatchesPage,
})

const relayRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/relay',
  component: RelayPage,
})

const observeRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/observe',
  component: ObservePage,
})

const settingsRoute = createRoute({
  getParentRoute: () => rootRoute,
  path: '/settings',
  component: SettingsPage,
})

const routeTree = rootRoute.addChildren([
  indexRoute,
  releasesRoute,
  batchesRoute,
  relayRoute,
  observeRoute,
  settingsRoute,
])

export const router = createRouter({ routeTree })

declare module '@tanstack/react-router' {
  interface Register {
    router: typeof router
  }
}
