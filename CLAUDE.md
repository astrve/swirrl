# Swirrl — Instructions pour Claude Code

## Règles absolues

- Lire ce fichier ET `docs/architecture/` avant toute modification de code
- Ne jamais modifier le schéma de données sans mettre à jour `docs/architecture/schema.md`
- Toute I/O disque/réseau dans la couche worker/executor (Prefect tasks, services workers), **jamais** dans les endpoints FastAPI
- Ne jamais logger `IntegrationAccount.config_encrypted`, credentials déchiffrés, tokens, passkeys, API keys, ou toute commande contenant des secrets
- `Profile` est snapshoté de façon immuable au lancement du job — ne jamais lire le profil courant pendant l'exécution
- `WorkflowExecutor` est une abstraction — ne pas coupler Prefect directement au domaine métier
- Les types API viennent de `openapi-typescript` — ne pas créer de types manuels pour les réponses API

## Mantra architectural

```
Swirrl décide.
Postgres garde la vérité.
Prefect exécute.
Redis transporte les événements.
Frontend observe et contrôle.
```

## Stack

Voir `docs/architecture/stack.md` pour le détail complet.

### Frontend
- React + Vite + TypeScript strict
- TanStack Router + Query + Table
- React Hook Form + Zod (validation UI/forms uniquement)
- Radix UI + shadcn (composants owned, pas de lib imposée)
- Tailwind v4
- Recharts
- SSE + REST (WebSocket uniquement si besoin bidirectionnel réel avéré)
- openapi-typescript (types générés depuis FastAPI)
- MSW (mocks dev/test)
- Ladle (design system)
- Biome + Vitest + Playwright + pnpm

### Backend
- FastAPI + Pydantic v2 + SQLAlchemy 2 + Alembic
- PostgreSQL en production, SQLite WAL en dev/solo
- Redis (pub/sub + locks + événements temps réel)
- Prefect local (derrière `WorkflowExecutor`, pas câblé directement)
- structlog
- ruff + mypy + uv

### Intégrations (workers uniquement)
- rclone (transferts SFTP/S3/réseau)
- apprise (notifications Discord/Telegram/mail)
- qbittorrent-api + deluge-client
- mediainfo, ffmpeg/ffprobe, mkvmerge, unrar, torf

## Structure du repo

```
swirrl/
  CLAUDE.md                  ← ce fichier
  docs/
    architecture/
      stack.md
      schema.md
      decisions.md
      openapi-skeleton.md
    product/
      wireframes.md
  web/
    frontend/                ← React + Vite
    backend/                 ← FastAPI
      app/
        api/routes/
        domain/
        models/
        schemas/
        services/
        repos/
        workers/
        pipelines/           ← Prefect flows (pas dans workers/)
        realtime/
        auth/
        db/
        settings/
      alembic/
      tests/
```

## Navigation produit

```
/                    → Dashboard (home, synthèse globale)
/releases            → Release Studio
/batches             → Batch Studio
/relay               → Relay Studio (transfers + uploads + seeding)
/observe             → Observe (logs, events, audit)
/settings            → Settings
```

## Décisions architecturales clés

### Modèle produit (voir schema.md pour le détail)
- `Release` → entité centrale, peut avoir N `WorkflowSession`
- `WorkflowSession` → une exécution de pipeline sur une release (relance = nouvelle session)
- `Step` / `Decision` / `Artifact` → liés à la `WorkflowSession`, pas à la `Release`
- `Profile` → strictement personnel (`owner_id` obligatoire), snapshoté à chaque lancement
- `BatchRun` → orchestration N releases ; `BatchItem` → (BatchRun → Release → WorkflowSession)
- `SeedActivity` → cache worker des états seed (source live = clients torrent, jamais appelés depuis FastAPI)
- `EventLog` / `WorkflowEvent` / `ExecutionLog` → append-only, jamais modifiés

### WorkflowExecutor
```python
class WorkflowExecutor(Protocol):
    async def submit(self, session: WorkflowSession) -> ExecutionHandle: ...
    async def cancel(self, handle: ExecutionHandle) -> None: ...
    async def status(self, handle: ExecutionHandle) -> ExecutionStatus: ...
```
Implémenter `PrefectExecutor` en premier. `LocalExecutor` uniquement pour les tests.

### SQLite WAL (dev)
```python
@event.listens_for(engine, "connect")
def set_sqlite_pragma(dbapi_conn, _):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA synchronous=NORMAL")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()
```

### Cookies de session
```python
response.set_cookie(
    key="session", value=token,
    httponly=True,
    secure=settings.COOKIE_SECURE,  # True en prod HTTPS, False en dev HTTP local
    samesite="lax",
    max_age=86400,
)
```

### Workers et Prefect — passer des IDs, jamais des objets
```python
# ❌ Passer un objet domaine sérialisé
await executor.submit(release_object)

# ✅ Passer uniquement des IDs — le worker recharge depuis Postgres
await executor.submit(session_id=session.id)
```
Les Prefect tasks et workers reçoivent des IDs et rechargent l'état depuis Postgres. Jamais de gros objets domaine sérialisés dans la queue ou les flow inputs.

## Ordre de travail actuel

* [x] Stack décidée et validée
* [x] Réponses aux questions structurantes
* [x] Schéma de données complet (`docs/architecture/schema.md`)
* [x] OpenAPI skeleton (`docs/architecture/openapi-skeleton.md`)
* [x] Wireframes (`docs/product/wireframes.md`)
* [x] Phase 1 : setup web app (squelette frontend + backend)
* [x] Phase 1.1 : stabilisation checks/outillage
* [x] Phase 2 : design system shell
* [x] Phase 3 : API client + MSW mocks + OpenAPI workflow
* [x] Phase 4 : backend data foundation
* [x] Phase 4.1 : stabilisation DB

## Dernier état Phase 4.1

Phase 4.1 a ajouté :

* tests Alembic réels,
* vérification de `uq_profile_default_per_user`,
* correction de `alembic/env.py` pour respecter l’URL SQLAlchemy de la config,
* passage des modèles à `DateTime(timezone=True)` avec stratégie UTC-aware.

Checks verts :

* `uv run pytest`
* `uv run mypy app`
* `uv run ruff check .`
* `uv run ruff format --check .`

Point à vérifier avant Phase 5 :

* la migration initiale Alembic doit utiliser `sa.DateTime(timezone=True)` pour les colonnes datetime. Si elle utilise encore `sa.DateTime()`, corriger la migration initiale manuellement avant d’aller plus loin.

## Prochaine étape recommandée

Phase 5 : backend schemas + repositories + safe serialization.

Objectifs Phase 5 :

* créer les Pydantic schemas publics sans fuite de champs internes,
* créer une base repository/service propre,
* protéger explicitement `config_encrypted`, `prefect_flow_run_id`, `internal_run_id`,
* préparer les vrais endpoints sans encore implémenter toute la logique métier,
* ne pas faire auth complète, workers, Prefect ou frontend lourd dans cette phase.

## Questions non résolues

Aucune — toutes les décisions structurantes sont figées.
