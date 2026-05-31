# Swirrl — Stack technique

> Décidée et validée après consultation de plusieurs sources (deep research report, revue critique).
> Ne pas modifier sans mettre à jour `decisions.md`.

## Frontend

| Outil | Rôle | Remarques |
|---|---|---|
| React 19 + Vite | SPA + bundler | Pas de SSR, pas de meta-framework |
| TanStack Router | Routing typé | Search params typés, nested routes, intégration Query |
| TanStack Query | Server state + cache | Polling fallback, optimistic updates, invalidation ; SSE alimente/invalide le cache |
| TanStack Table | Tables headless | Tri, filtres, pagination, grouping |
| Zustand | UI state local | Uniquement état pur UI (sidebar, sélections) — pas de server state |
| React Hook Form | Formulaires | useFieldArray pour steps dynamiques, useFormContext |
| Zod | Validation schémas | Forms et UI uniquement — types API viennent d'openapi-typescript |
| Radix UI | Primitives accessibles | WAI-ARIA natif, headless |
| shadcn/ui | Source de composants | Owned — copiés et modifiés, pas importés comme lib |
| Tailwind v4 | Styling | Tokens via CSS variables, dark mode natif |
| Recharts | Charts | Métriques opérationnelles, timeseries seed activity |
| openapi-typescript | Contrat API | Génération types TS depuis OpenAPI FastAPI |
| MSW | Mocks dev/test | Développement frontend sans backend fini |
| Ladle | Design system | Composants isolés, plus léger que Storybook |
| Biome | Lint + format | Remplace ESLint + Prettier |
| Vitest | Tests unitaires | |
| Playwright | Tests e2e | Flows critiques |
| pnpm | Package manager | |

### Ce qui n'est pas dans la stack (et pourquoi)

- **Next.js / Remix / SvelteKit** — SSR inutile pour un dashboard self-hosted sans SEO
- **Socket.IO** — SSE unidirectionnel suffit, commandes via REST
- **Redux / XState** — état important vit côté backend, pas dans le navigateur
- **MUI / Mantine / Chakra / AntD** — imposent une esthétique "kit" incompatible avec l'ambition UI
- **AG Grid** — overkill pour v1, TanStack Table suffit
- **ECharts** — overkill pour des métriques opérationnelles simples

---

## Backend

| Outil | Rôle | Remarques |
|---|---|---|
| FastAPI | API REST + SSE | OpenAPI auto, WebSockets si besoin v2 |
| Pydantic v2 | Validation + sérialisation | Strict mode, JSON Schema natif |
| SQLAlchemy 2 | ORM + Core | Pas SQLModel — sync vs async à décider après data model |
| Alembic | Migrations | Auto-run au boot en dev, manuel en prod |
| PostgreSQL | Base de données production | Défaut recommandé dès que multi-user |
| SQLite WAL | Base de données dev/solo | PRAGMA WAL + synchronous=NORMAL + foreign_keys |
| Redis | Pub/sub + locks + realtime | Événements SSE, cancel/progress — pas de queue applicative |
| Prefect local | Orchestration workflows | Derrière WorkflowExecutor — concepts Prefect jamais exposés dans l'API ni l'UI |
| structlog | Logging structuré | JSON logs, contexte job_id/release_name par requête |
| ruff | Linter Python | Remplace flake8 + isort + pyupgrade |
| mypy | Type checking | strict = true |
| uv | Package manager Python | Gère ruff, mypy, virtualenv |

### Ce qui n'est pas dans la stack (et pourquoi)

- **Celery** — trop complexe pour le volume (15-50 releases/semaine)
- **Dramatiq / ARQ / RQ** — Prefect derrière WorkflowExecutor couvre le besoin sans double moteur d'état
- **SQLModel** — fine couche sur SQLAlchemy, préférer le contrôle explicite
- **JWT navigateur** — OWASP déconseille localStorage/sessionStorage pour tokens

## Base de données — modes de déploiement

**Dev / quickstart / solo :**
- SQLite WAL — zéro service externe, fichier unique
- Idéal pour développement local, test, usage personnel léger
- Pragmas obligatoires : `WAL + synchronous=NORMAL + foreign_keys=ON`
- **Incompatible avec filesystem réseau (NFS/SMB/NAS)** — passer directement à PostgreSQL dans ce cas

**Prod recommandée :**
- PostgreSQL — recommandé pour tout déploiement Docker durable
- Meilleur choix dès que Swirrl est une installation que tu veux garder longtemps

**PostgreSQL obligatoire si :**
- Plusieurs utilisateurs actifs
- Plusieurs workers en parallèle
- Gros volume EventLog / ExecutionLog
- Base de données sur NAS / NFS / SMB
- Besoin de fiabilité long terme

---

## Intégrations externes

Toutes appelées **uniquement depuis les workers**, jamais depuis les endpoints FastAPI.

| Outil | Rôle |
|---|---|
| rclone | Transferts unifiés SFTP/S3/WebDAV/NFS |
| apprise | Notifications Discord + Telegram + mail (80+ services) |
| qbittorrent-api | Contrôle qBittorrent via API Python |
| deluge-client | Contrôle Deluge via RPC async |
| mediainfo | Métadonnées vidéo/audio |
| ffmpeg / ffprobe | Screenshots, probing, encode |
| mkvmerge (mkvtoolnix) | Remux, chapitres MKV |
| unrar / 7z | Extraction archives RAR/ZIP |
| torf | Création fichiers .torrent |

---

## Temps réel

```
Serveur → Client : SSE (progression jobs, logs, status)
Client → Serveur : REST POST/PATCH (commandes : pause, cancel, priorité)
```

Throttling obligatoire : 1 update/sec max par job côté serveur avant d'émettre sur SSE.

WebSocket uniquement si besoin bidirectionnel fréquent apparaît (pas prévu en v1).

---

## Auth

- Sessions cookie : `HttpOnly + Secure + SameSite=Lax + max_age=86400`
- CSRF : Origin/Referer check sur méthodes unsafe (POST/PUT/PATCH/DELETE), pas de CORS wildcard, SameSite=Lax
- CSRF token dédié si cross-origin, reverse proxy complexe ou API publique (v2)
- First-user setup : premier démarrage crée le compte admin
- OIDC/OAuth : optionnel v2, via Authelia devant le reverse proxy

---

## Ops

| Outil | Rôle |
|---|---|
| Docker multi-stage | Build frontend → copié dans image backend |
| Docker Compose profiles | `dev` (SQLite + Vite), `prod` (PostgreSQL + build statique) |
| Caddy | Reverse proxy, HTTPS automatique |
| volumes Compose | `data/`, `config/`, `cache/`, `media/` explicites |
| healthchecks | `/health` : DB ping + Redis ping + workers alive |

---

## Évolutions futures (non activées au départ)

Portes ouvertes architecturalement, à activer selon les besoins :

- WebSocket (si console distante ou interactions collaboratives temps réel)
- AG Grid / ECharts (si Observe devient un outil d'exploitation avancé)
- OIDC complet (si déploiement multi-tenant ou SSO d'entreprise)
- OpenTelemetry + Prometheus (si monitoring avancé nécessaire)
- `imagehost` dans IntegrationAccount
- Full-text search (PostgreSQL `pg_trgm` ou SQLite FTS5)
