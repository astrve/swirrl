from fastapi import APIRouter

from app.api.routes import (
    auth,
    batches,
    dashboard,
    destinations,
    health,
    integrations,
    modules,
    observe,
    profiles,
    relay,
    releases,
    sessions,
    setup,
    users,
)

api_router = APIRouter()

api_router.include_router(health.router, tags=["health"])
api_router.include_router(setup.router, prefix="/api/v1/setup", tags=["setup"])
api_router.include_router(auth.router, prefix="/api/v1/auth", tags=["auth"])
api_router.include_router(users.router, prefix="/api/v1/users", tags=["users"])
api_router.include_router(profiles.router, prefix="/api/v1/profiles", tags=["profiles"])
api_router.include_router(destinations.router, prefix="/api/v1/destinations", tags=["destinations"])
api_router.include_router(integrations.router, prefix="/api/v1/integrations", tags=["integrations"])
api_router.include_router(releases.router, prefix="/api/v1/releases", tags=["releases"])
api_router.include_router(sessions.router, tags=["sessions"])
api_router.include_router(batches.router, prefix="/api/v1/batches", tags=["batches"])
api_router.include_router(relay.router, prefix="/api/v1/relay", tags=["relay"])
api_router.include_router(observe.router, prefix="/api/v1/observe", tags=["observe"])
api_router.include_router(dashboard.router, prefix="/api/v1", tags=["dashboard"])
api_router.include_router(modules.router, prefix="/api/v1/modules", tags=["modules"])
