# Swirrl — OpenAPI Skeleton

> Statut : **validated v1 — source contract before FastAPI implementation**
> Source : `schema.md` v4, `stack.md`, `decisions.md`
> Ce document définit le contrat API public. Les types TS seront générés depuis l'OpenAPI FastAPI via `openapi-typescript`.

---

## Conventions générales

### Versioning

Tous les endpoints API sont préfixés `/api/v1/`.
`/health` est au root (pas de préfixe `/api/v1/`).

### Auth

- Session cookie : `HttpOnly`, `Secure` (prod), `SameSite=Lax`, `max_age=86400`
- Endpoints protégés : renvoient `401` si cookie absent ou invalide
- Endpoints admin : renvoient `403` si `user.is_admin = false`
- `Auth required` dans ce document = cookie de session valide

### CSRF

- v1 : validation `Origin`/`Referer` côté serveur sur toutes les méthodes unsafe (`POST`, `PUT`, `PATCH`, `DELETE`)
- Pas de CSRF token dédié en v1 (SameSite=Lax + Origin check suffisant)
- v2 : CSRF token si cross-origin, reverse proxy complexe ou API publique

### Format d'erreur

```json
{
  "error": "string",     // code machine : "not_found", "conflict", "forbidden"...
  "message": "string",   // message lisible
  "details": {}          // optionnel — détails validation Pydantic (422)
}
```

Codes HTTP utilisés :
- `400` — requête invalide (logique métier)
- `401` — non authentifié
- `403` — authentifié mais non autorisé
- `404` — ressource introuvable
- `409` — conflit d'état (ex: session active, décision déjà résolue)
- `422` — validation Pydantic (format FastAPI standard)
- `500` — erreur serveur inattendue

### Pagination

**Listes paginées** (releases, sessions, batches, relay lists, users, profiles, destinations, integrations) :
- Query params : `?page=1&page_size=50` (page_size max: 200)
- Réponse enveloppée :
```json
{
  "items": [...],
  "total": 0,
  "page": 1,
  "page_size": 50
}
```

**Curseur** (logs append-only — ExecutionLog, EventLog, AuditLog, WorkflowEvent) :
- Query params : `?before=<uuid>&limit=100` (limit max: 500)
- Réponse : liste simple, pas d'enveloppe (pas de `total` — tables volumineuses)

### SSE (Server-Sent Events)

Format événement :
```
id: <event-uuid>
event: <event-type>
data: <JSON payload>
```

Reconnexion : le client envoie `Last-Event-ID` header. Sémantique de reprise :
- **WorkflowEvent** (transitions d'état) : persistés en Postgres → replay possible depuis l'ID donné
- **ExecutionLog** (logs stdout/stderr) : persistés en Postgres → récupérables via REST (`GET .../logs`)
- **execution.progress** (pourcentage) : volatile Redis → **non garanti après reconnexion**, le frontend doit gérer l'absence gracieusement
Throttling serveur : 1 update/sec max par session avant émission.

---

## Schemas communs (shapes de réponse)

> `prefect_flow_run_id` et `internal_run_id` : **jamais exposés**.
> `config_encrypted`, credentials, tokens, passkeys, API keys : **jamais exposés**.
> `Artifact.path` (chemin serveur interne) : **jamais exposé** — accès via endpoint dédié.

### UserResponse

```json
{
  "id": "uuid",
  "username": "string",
  "email": "string | null",
  "is_active": "bool",
  "is_admin": "bool",
  "created_at": "datetime",
  "last_login_at": "datetime | null"
}
```

### ProfileResponse

```json
{
  "id": "uuid",
  "owner_id": "uuid",
  "name": "string",
  "description": "string | null",
  "is_default": "bool",
  "steps_config": {
    "steps": [
      {
        "module_key": "string",
        "category": "string",
        "enabled": "bool",
        "order": "int",
        "config": {},
        "retry_policy": { "max_attempts": "int", "backoff_seconds": ["int"] },
        "on_failure": "stop | skip | continue",
        "requires_decision": "bool"
      }
    ]
  },
  "notification_config": {
    "on_session_completed": ["uuid"],
    "on_session_failed": ["uuid"],
    "on_decision_required": ["uuid"]
  },
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

### DestinationResponse

```json
{
  "id": "uuid",
  "owner_id": "uuid",
  "name": "string",
  "type": "sftp | s3 | webdav | local | rclone_remote",
  "rclone_remote": "string | null",
  "base_path": "string",
  "is_active": "bool",
  "created_at": "datetime"
}
```

### IntegrationAccountResponse

Config jamais retournée (write-only). Pas de `key_version` exposé.

```json
{
  "id": "uuid",
  "owner_id": "uuid",
  "name": "string",
  "type": "qbittorrent | deluge | tracker | notification",
  "is_active": "bool",
  "last_tested_at": "datetime | null",
  "last_test_ok": "bool | null",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

### ReleaseResponse

```json
{
  "id": "uuid",
  "created_by": "uuid",
  "name": "string",
  "source_path": "string",
  "size_bytes": "int | null",
  "media_type": "movie | series | music | software | other",
  "status": "pending | processing | seeding | completed | failed | archived",
  "nfo_path": "string | null",
  "notes": "string | null",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

### WorkflowSessionResponse (liste)

```json
{
  "id": "uuid",
  "release_id": "uuid",
  "created_by": "uuid",
  "profile_id": "uuid | null",
  "status": "pending | running | waiting_input | blocked | paused | cancelling | cancelled | completed | failed",
  "started_at": "datetime | null",
  "ended_at": "datetime | null",
  "error_message": "string | null",
  "created_at": "datetime"
}
```

### WorkflowSessionDetailResponse (détail)

Étend `WorkflowSessionResponse` :
```json
{
  "...": "WorkflowSessionResponse fields",
  "profile_snapshot": { "steps": [...] },
  "steps": ["StepResponse"],
  "pending_decisions_count": "int"
}
```

### StepResponse

```json
{
  "id": "uuid",
  "session_id": "uuid",
  "module_key": "string",
  "category": "unpack | media_processing | transfer | seeding | archive | notification | other",
  "order": "int",
  "status": "pending | running | waiting_input | blocked | skipped | cancelled | completed | failed",
  "config_snapshot": {},
  "started_at": "datetime | null",
  "ended_at": "datetime | null",
  "attempt_count": "int",
  "error_message": "string | null"
}
```

### DecisionResponse

```json
{
  "id": "uuid",
  "session_id": "uuid",
  "step_id": "uuid | null",
  "type": "string",
  "prompt": "string",
  "options": ["any"],
  "context": {},
  "status": "pending | resolved | skipped | expired",
  "required": "bool",
  "outcome": {},
  "resolved_by": "uuid | null",
  "resolved_at": "datetime | null",
  "expires_at": "datetime | null",
  "created_at": "datetime"
}
```

### ExecutionResponse

`internal_run_id` jamais exposé.
`command` doit être enregistrée sans secrets (garantie au niveau worker).

```json
{
  "id": "uuid",
  "session_id": "uuid",
  "step_id": "uuid",
  "tool": "string",
  "command": "string",
  "status": "pending | running | completed | failed | cancelled",
  "exit_code": "int | null",
  "attempt": "int",
  "started_at": "datetime | null",
  "ended_at": "datetime | null",
  "duration_ms": "int | null"
}
```

### ExecutionLogResponse

```json
{
  "id": "uuid",
  "execution_id": "uuid",
  "stream": "stdout | stderr",
  "line": "string",
  "timestamp": "datetime"
}
```

### ArtifactResponse

`path` jamais exposé. Téléchargement via endpoint dédié.

```json
{
  "id": "uuid",
  "session_id": "uuid",
  "step_id": "uuid | null",
  "type": "torrent | nfo | screenshot | mediainfo_xml | log | other",
  "name": "string",
  "size_bytes": "int | null",
  "checksum_sha256": "string | null",
  "created_at": "datetime"
}
```

### WorkflowEventResponse

```json
{
  "id": "uuid",
  "session_id": "uuid",
  "step_id": "uuid | null",
  "event_type": "string",
  "payload": {},
  "created_at": "datetime"
}
```

### EventLogResponse

```json
{
  "id": "uuid",
  "level": "debug | info | warning | error | critical",
  "source": "string",
  "message": "string",
  "context": {},
  "created_at": "datetime"
}
```

### AuditLogResponse

```json
{
  "id": "uuid",
  "user_id": "uuid | null",
  "action": "string",
  "entity_type": "string",
  "entity_id": "uuid | null",
  "payload": {},
  "ip_address": "string | null",
  "created_at": "datetime"
}
```

---

## Endpoints

---

### 1. Health

#### `GET /health`

**Objectif** : Vérification d'état de l'instance (DB, Redis, workers). Utilisé par Docker healthcheck et monitoring.
**Auth** : Aucune
**Request body** : —
**Response** `200` :
```json
{
  "status": "ok | degraded | error",
  "db": true,
  "redis": true,
  "workers_alive": true
}
```
**Erreurs** : Retourne toujours `200` avec `status=error` plutôt qu'un 5xx (pour que les healthchecks Docker lisent le body).
**Notes de sécurité** : Ne pas exposer de version de dépendances ni de stack trace dans ce endpoint.

---

### 2. Setup (first-user)

#### `GET /api/v1/setup/status`

**Objectif** : Indique si le premier utilisateur a déjà été créé. Permet au frontend d'afficher l'écran de setup au premier démarrage.
**Auth** : Aucune
**Request body** : —
**Response** `200` :
```json
{ "setup_required": true }
```
**Notes de sécurité** : Ce endpoint n'expose aucune info utilisateur.

---

#### `POST /api/v1/setup/init`

**Objectif** : Crée le premier compte admin. Callable une seule fois : désactivé si un utilisateur existe déjà.
**Auth** : Aucune
**Request body** :
```json
{
  "username": "string",
  "password": "string",
  "email": "string | null"
}
```
**Response** `201` : `UserResponse`
**Erreurs** :
- `409` `already_initialized` — un utilisateur existe déjà

**Notes de sécurité** :
- Vérifie `COUNT(User) == 0` en transaction avant création
- Le premier utilisateur créé reçoit `is_admin=true` automatiquement
- Si `SWIRRL_SETUP_TOKEN` est défini dans la config, ce token doit être fourni dans le header `X-Setup-Token` — protection pour les instances exposées avant setup
- Sans `SWIRRL_SETUP_TOKEN`, protection uniquement par `COUNT(User) == 0` (acceptable en local/dev)
- Rate-limit recommandé sur cet endpoint (même règle que `/auth/login`)

---

### 3. Auth / Session

#### `POST /api/v1/auth/login`

**Objectif** : Authentifie un utilisateur et pose le cookie de session.
**Auth** : Aucune
**Request body** :
```json
{
  "username": "string",
  "password": "string"
}
```
**Response** `200` : `UserResponse`
Headers : `Set-Cookie: session=<token>; HttpOnly; SameSite=Lax; Max-Age=86400`
**Erreurs** :
- `401` `invalid_credentials` — identifiants incorrects (même message pour username invalide et password incorrect — pas de timing oracle)
- `403` `account_inactive` — compte désactivé

**Notes de sécurité** :
- Retourner `401` indistinctement pour username invalide et password incorrect (pas d'énumération de comptes)
- Logger l'événement d'échec sans logger le password
- Rate-limit obligatoire sur cet endpoint avant mise en production (ex: 10 tentatives / 15 min / IP)
- Implémentation : middleware app-level (candidat : `slowapi`) ou reverse proxy (Caddy) — choix à faire à l'implémentation backend

---

#### `POST /api/v1/auth/logout`

**Objectif** : Invalide la session courante et supprime le cookie.
**Auth** : Required
**Request body** : —
**Response** `204`
Headers : `Set-Cookie: session=; Max-Age=0`
**Erreurs** : —
**Notes de sécurité** : Invalide le token côté serveur (ne pas se fier uniquement à l'expiration du cookie).

---

#### `GET /api/v1/auth/me`

**Objectif** : Retourne l'utilisateur actuellement authentifié.
**Auth** : Required
**Request body** : —
**Response** `200` : `UserResponse`
**Erreurs** :
- `401` — cookie absent ou invalide

---

### 4. Users

#### `PATCH /api/v1/users/me`

**Objectif** : Mise à jour du profil courant (username, email, changement de password).
**Auth** : Required
**Request body** (tous les champs optionnels) :
```json
{
  "username": "string",
  "email": "string | null",
  "current_password": "string",
  "new_password": "string"
}
```
**Response** `200` : `UserResponse`
**Erreurs** :
- `400` `current_password_required` — `new_password` fourni sans `current_password`
- `401` `wrong_password` — `current_password` incorrect
- `409` `username_taken` — username déjà utilisé

**Notes de sécurité** :
- `current_password` requis pour changer le password
- Ne jamais retourner `hashed_password`

---

#### `GET /api/v1/users`

**Objectif** : Liste tous les utilisateurs. Admin uniquement.
**Auth** : Required + admin
**Query params** : `?page=1&page_size=50`
**Response** `200` : `PaginatedResponse<UserResponse>`
**Erreurs** :
- `403` — non admin

---

#### `POST /api/v1/users`

**Objectif** : Crée un nouvel utilisateur. Admin uniquement.
**Auth** : Required + admin
**Request body** :
```json
{
  "username": "string",
  "password": "string",
  "email": "string | null",
  "is_admin": false
}
```
**Response** `201` : `UserResponse`
**Erreurs** :
- `403` — non admin
- `409` `username_taken` — username déjà utilisé

---

#### `GET /api/v1/users/{user_id}`

**Objectif** : Détail d'un utilisateur. Admin uniquement.
**Auth** : Required + admin
**Response** `200` : `UserResponse`
**Erreurs** : `403`, `404`

---

#### `PATCH /api/v1/users/{user_id}`

**Objectif** : Mise à jour d'un utilisateur (activation, admin, email). Admin uniquement.
**Auth** : Required + admin
**Request body** (tous optionnels) :
```json
{
  "email": "string | null",
  "is_active": "bool",
  "is_admin": "bool"
}
```
**Response** `200` : `UserResponse`
**Erreurs** :
- `403` — non admin
- `404` — user introuvable
- `409` `cannot_demote_last_admin` — dernier admin, impossible de retirer `is_admin`

**Notes de sécurité** : Un admin ne peut pas se retirer ses propres droits admin via cet endpoint (utiliser `PATCH /users/me`).

---

#### `DELETE /api/v1/users/{user_id}`

**Objectif** : Supprime un utilisateur. Admin uniquement.
**Auth** : Required + admin
**Response** `204`
**Erreurs** :
- `403` — non admin
- `404` — user introuvable
- `409` `has_releases` — l'utilisateur possède des releases (ON DELETE RESTRICT en DB)
- `409` `cannot_delete_last_admin` — dernier admin

**Notes de sécurité** : Ne pas permettre à un admin de se supprimer lui-même.

---

### 5. Profiles

#### `GET /api/v1/profiles`

**Objectif** : Liste les profils de l'utilisateur courant.
**Auth** : Required
**Query params** : `?page=1&page_size=50`
**Response** `200` : `PaginatedResponse<ProfileResponse>`

---

#### `POST /api/v1/profiles`

**Objectif** : Crée un nouveau profil.
**Auth** : Required
**Request body** :
```json
{
  "name": "string",
  "description": "string | null",
  "is_default": false,
  "steps_config": { "steps": [...] },
  "notification_config": {
    "on_session_completed": ["uuid"],
    "on_session_failed": ["uuid"],
    "on_decision_required": []
  }
}
```
**Response** `201` : `ProfileResponse`
**Erreurs** :
- `409` `name_taken` — un profil avec ce nom existe déjà pour cet owner

**Notes de sécurité** :
- `owner_id` est défini côté serveur à partir de la session — jamais depuis le body
- `notification_config` référence des `IntegrationAccount.id` — le serveur vérifie que ces IDs appartiennent à l'owner

---

#### `GET /api/v1/profiles/{profile_id}`

**Objectif** : Détail d'un profil.
**Auth** : Required (owner uniquement)
**Response** `200` : `ProfileResponse`
**Erreurs** : `403`, `404`

---

#### `PATCH /api/v1/profiles/{profile_id}`

**Objectif** : Mise à jour partielle d'un profil.
**Auth** : Required (owner uniquement)
**Request body** (tous optionnels) :
```json
{
  "name": "string",
  "description": "string | null",
  "steps_config": { "steps": [...] },
  "notification_config": {}
}
```
**Response** `200` : `ProfileResponse`
**Erreurs** :
- `403` — non owner
- `404`
- `409` `name_taken`

---

#### `DELETE /api/v1/profiles/{profile_id}`

**Objectif** : Supprime un profil. Les sessions qui référencent ce profil conservent leur `profile_snapshot` (FK `SET NULL`).
**Auth** : Required (owner uniquement)
**Response** `204`
**Erreurs** : `403`, `404`

---

#### `POST /api/v1/profiles/{profile_id}/set-default`

**Objectif** : Définit ce profil comme profil par défaut de l'utilisateur. Retire le flag `is_default` de l'ancien profil par défaut.
**Auth** : Required (owner uniquement)
**Request body** : —
**Response** `200` : `ProfileResponse`
**Erreurs** : `403`, `404`

---

### 6. Destinations

#### `GET /api/v1/destinations`

**Objectif** : Liste les destinations de l'utilisateur courant.
**Auth** : Required
**Query params** : `?page=1&page_size=50&is_active=true`
**Response** `200` : `PaginatedResponse<DestinationResponse>`

---

#### `POST /api/v1/destinations`

**Objectif** : Crée une destination.
**Auth** : Required
**Request body** :
```json
{
  "name": "string",
  "type": "sftp | s3 | webdav | local | rclone_remote",
  "rclone_remote": "string | null",
  "base_path": "string",
  "is_active": true
}
```
**Response** `201` : `DestinationResponse`

**Notes de sécurité** :
- Credentials non stockés ici (dans config rclone montée en volume)
- `owner_id` défini côté serveur

---

#### `GET /api/v1/destinations/{destination_id}`

**Auth** : Required (owner uniquement)
**Response** `200` : `DestinationResponse`
**Erreurs** : `403`, `404`

---

#### `PATCH /api/v1/destinations/{destination_id}`

**Auth** : Required (owner uniquement)
**Request body** (tous optionnels) :
```json
{
  "name": "string",
  "type": "string",
  "rclone_remote": "string | null",
  "base_path": "string",
  "is_active": "bool"
}
```
**Response** `200` : `DestinationResponse`
**Erreurs** : `403`, `404`

---

#### `DELETE /api/v1/destinations/{destination_id}`

**Auth** : Required (owner uniquement)
**Response** `204`
**Erreurs** : `403`, `404`

---

#### `POST /api/v1/destinations/{destination_id}/test`

**Objectif** : Déclenche un test d'accessibilité de la destination via rclone. I/O exécutée dans le layer worker.
**Auth** : Required (owner uniquement)
**Request body** : —
**Response** `202` :
```json
{
  "test_id": "uuid",
  "status": "pending"
}
```
**Erreurs** : `403`, `404`

**Notes de sécurité** : Ne jamais retourner de détails d'authentification rclone dans les résultats.

---

#### `GET /api/v1/destination-tests/{test_id}`

**Objectif** : Résultat d'un test de destination lancé en async.
**Auth** : Required (owner uniquement)
**Response** `200` :
```json
{
  "test_id": "uuid",
  "status": "pending | ok | failed",
  "message": "string | null",
  "tested_at": "datetime | null"
}
```
**Erreurs** : `403`, `404`

**Notes de sécurité** : `message` ne doit pas contenir de credentials rclone ni de chemin interne.

---

### 7. Integration Accounts

> Config toujours **write-only** : jamais retournée dans aucune réponse.

#### `GET /api/v1/integrations`

**Objectif** : Liste les integration accounts de l'utilisateur.
**Auth** : Required
**Query params** : `?page=1&page_size=50&type=qbittorrent&is_active=true`
**Response** `200` : `PaginatedResponse<IntegrationAccountResponse>`

---

#### `POST /api/v1/integrations`

**Objectif** : Crée une integration account. La config est chiffrée côté serveur.
**Auth** : Required
**Request body** :
```json
{
  "name": "string",
  "type": "qbittorrent | deluge | tracker | notification",
  "config": {}
}
```
Config selon le type :
```json
// qbittorrent / deluge
{ "host": "string", "port": "int", "username": "string", "password": "string" }

// tracker
{ "name": "string", "announce_url": "string", "api_key": "string", "passkey": "string" }

// notification
{ "uri": "string" }
```
**Response** `201` : `IntegrationAccountResponse` (sans `config`)
**Erreurs** :
- `422` — config invalide pour le type déclaré

**Notes de sécurité** :
- `config` chiffrée AES-256-GCM avant persistance
- Le champ `config` n'est **jamais** inclus dans la réponse
- Logger uniquement `name` et `type`, jamais le contenu de `config`

---

#### `GET /api/v1/integrations/{integration_id}`

**Auth** : Required (owner uniquement)
**Response** `200` : `IntegrationAccountResponse` (sans `config`)
**Erreurs** : `403`, `404`

---

#### `PATCH /api/v1/integrations/{integration_id}`

**Objectif** : Mise à jour partielle (métadonnées et/ou config).
**Auth** : Required (owner uniquement)
**Request body** (tous optionnels) :
```json
{
  "name": "string",
  "is_active": "bool",
  "config": {}
}
```
**Response** `200` : `IntegrationAccountResponse`
**Erreurs** : `403`, `404`

**Notes de sécurité** : Si `config` est fourni, re-chiffrer l'intégralité de l'envelope. Ne jamais retourner `config` dans la réponse.

---

#### `DELETE /api/v1/integrations/{integration_id}`

**Auth** : Required (owner uniquement)
**Response** `204`
**Erreurs** : `403`, `404`

---

#### `POST /api/v1/integrations/{integration_id}/test`

**Objectif** : Déclenche un test de connexion. I/O exécutée dans le layer worker. Met à jour `last_tested_at` et `last_test_ok` à la fin du test.
**Auth** : Required (owner uniquement)
**Request body** : —
**Response** `202` :
```json
{
  "test_id": "uuid",
  "status": "pending"
}
```
**Erreurs** : `403`, `404`

---

#### `GET /api/v1/integration-tests/{test_id}`

**Objectif** : Résultat d'un test d'intégration lancé en async.
**Auth** : Required (owner uniquement)
**Response** `200` :
```json
{
  "test_id": "uuid",
  "status": "pending | ok | failed",
  "message": "string | null",
  "tested_at": "datetime | null"
}
```
**Erreurs** : `403`, `404`

**Notes de sécurité** : `message` ne contient pas de credentials ni d'URI avec secrets. En cas d'erreur, retourner un message générique.

---

### 8. Releases

#### `GET /api/v1/releases`

**Objectif** : Liste paginée des releases de l'utilisateur (admin voit toutes les releases).
**Auth** : Required
**Query params** :
- `page`, `page_size`
- `status` : `pending | processing | seeding | completed | failed | archived`
- `media_type` : `movie | series | music | software | other`
- `q` : recherche sur `name` (contient)
- `order_by` : `created_at | updated_at | name` (default: `created_at`)
- `order` : `asc | desc` (default: `desc`)

**Response** `200` : `PaginatedResponse<ReleaseResponse>`

---

#### `POST /api/v1/releases`

**Objectif** : Crée une nouvelle release (sans lancer de session).
**Auth** : Required
**Request body** :
```json
{
  "name": "string",
  "source_path": "string",
  "media_type": "movie | series | music | software | other",
  "nfo_path": "string | null",
  "notes": "string | null"
}
```
**Response** `201` : `ReleaseResponse` (status initial = `pending`)

**Notes de sécurité** :
- `created_by` défini côté serveur depuis la session
- `source_path` est un chemin serveur interne — ne pas valider son existence dans l'endpoint (validation dans le worker)

---

#### `GET /api/v1/releases/{release_id}`

**Objectif** : Détail d'une release avec résumé de la dernière session active.
**Auth** : Required (owner ou admin)
**Response** `200` :
```json
{
  "...": "ReleaseResponse fields",
  "latest_session": "WorkflowSessionResponse | null",
  "sessions_count": "int"
}
```
**Erreurs** : `403`, `404`

---

#### `PATCH /api/v1/releases/{release_id}`

**Objectif** : Mise à jour des métadonnées d'une release.
**Auth** : Required (owner ou admin)
**Request body** (tous optionnels) :
```json
{
  "name": "string",
  "notes": "string | null",
  "media_type": "string",
  "nfo_path": "string | null"
}
```
**Response** `200` : `ReleaseResponse`
**Erreurs** : `403`, `404`

**Notes de sécurité** : `source_path` non modifiable après création (intégrité des sessions historiques).

---

#### `DELETE /api/v1/releases/{release_id}`

**Objectif** : Supprime une release et toutes ses sessions (cascade).
**Auth** : Required (owner ou admin)
**Response** `204`
**Erreurs** :
- `403` — non owner non admin
- `404`
- `409` `active_session` — une session est en cours (`running`, `waiting_input`, `blocked`, `paused`, `cancelling`)

**Notes de sécurité** : Confirmer l'absence de sessions actives avant DELETE.

---

#### `POST /api/v1/releases/{release_id}/archive`

**Objectif** : Passe la release en status `archived`.
**Auth** : Required (owner ou admin)
**Request body** : —
**Response** `200` : `ReleaseResponse`
**Erreurs** :
- `403`
- `404`
- `409` `active_session` — session active présente

---

### 9. Workflow Sessions

#### `GET /api/v1/releases/{release_id}/sessions`

**Objectif** : Liste toutes les sessions d'une release, ordre chronologique décroissant (session la plus récente en premier).
**Auth** : Required (owner ou admin)
**Query params** : `?page=1&page_size=20&status=running`
**Response** `200` : `PaginatedResponse<WorkflowSessionResponse>` (trié par `created_at DESC`)
**Erreurs** : `403`, `404` (release introuvable)

---

#### `POST /api/v1/releases/{release_id}/sessions`

**Objectif** : Lance une nouvelle session sur la release. Crée la `WorkflowSession`, snapshote le profil, soumet via `WorkflowExecutor`.
**Auth** : Required (owner ou admin)
**Request body** :
```json
{
  "profile_id": "uuid | null"
}
```
Si `profile_id` est null, utilise le profil par défaut (`is_default=true`) de l'utilisateur.

**Response** `201` : `WorkflowSessionResponse`
**Erreurs** :
- `403` — non owner non admin
- `404` — release introuvable
- `409` `active_session` — une session `running | waiting_input | blocked | paused | cancelling` existe déjà
- `422` `no_profile` — `profile_id` null et pas de profil par défaut
- `422` `profile_not_found` — `profile_id` inconnu ou n'appartient pas à l'owner

**Notes de sécurité** :
- `prefect_flow_run_id` jamais retourné
- `profile_snapshot` non inclus dans la réponse création (récupérable via le détail)
- `created_by` défini côté serveur

---

#### `GET /api/v1/releases/{release_id}/sessions/{session_id}`

**Objectif** : Détail complet d'une session : steps, pending decisions count, profile_snapshot.
**Auth** : Required (owner ou admin)
**Response** `200` : `WorkflowSessionDetailResponse`
**Erreurs** : `403`, `404`

---

#### `POST /api/v1/releases/{release_id}/sessions/{session_id}/cancel`

**Objectif** : Annule une session en cours. Passe à `cancelling`, puis `cancelled` après confirmation du worker.
**Auth** : Required (owner ou admin)
**Request body** : —
**Response** `200` : `WorkflowSessionResponse` (status=`cancelling`)
**Erreurs** :
- `403`
- `404`
- `409` `not_cancellable` — session déjà `completed`, `cancelled`, ou `failed`

---

#### `POST /api/v1/releases/{release_id}/sessions/{session_id}/pause`

**Objectif** : Met la session en pause manuelle.
**Auth** : Required (owner ou admin)
**Request body** : —
**Response** `200` : `WorkflowSessionResponse` (status=`paused`)
**Erreurs** :
- `403`
- `404`
- `409` `not_pausable` — session non `running`

---

#### `POST /api/v1/releases/{release_id}/sessions/{session_id}/resume`

**Objectif** : Reprend une session en pause.
**Auth** : Required (owner ou admin)
**Request body** : —
**Response** `200` : `WorkflowSessionResponse` (status=`running`)
**Erreurs** :
- `403`
- `404`
- `409` `not_paused` — session non `paused`

---

### 10. Steps

#### `GET /api/v1/releases/{release_id}/sessions/{session_id}/steps`

**Objectif** : Liste les steps d'une session, triés par `order` ASC.
**Auth** : Required (owner ou admin)
**Response** `200` : `list[StepResponse]` (pas de pagination — nombre borné par la config du profil)
**Erreurs** : `403`, `404`

---

#### `GET /api/v1/releases/{release_id}/sessions/{session_id}/steps/{step_id}`

**Objectif** : Détail d'un step avec ses executions et decisions associées.
**Auth** : Required (owner ou admin)
**Response** `200` :
```json
{
  "...": "StepResponse fields",
  "executions": ["ExecutionResponse"],
  "decisions": ["DecisionResponse"]
}
```
**Erreurs** : `403`, `404`

---

#### `POST /api/v1/releases/{release_id}/sessions/{session_id}/steps/{step_id}/retry`

**Objectif** : Force un retry manuel d'un step en état `failed` ou `blocked`. Planifie une nouvelle tentative sans supprimer les executions ni les logs précédents.
**Auth** : Required (owner ou admin)
**Request body** : —
**Response** `200` : `StepResponse` (status=`pending` ou `running` selon l'implémentation worker)
**Erreurs** :
- `403`
- `404`
- `409` `not_retryable` — step non `failed` ni `blocked`
- `409` `session_not_active` — session non `running`, `blocked`, ou `waiting_input`

**Notes** : Distinct du retry automatique géré par `retry_policy` dans le profil. Les executions et logs des tentatives précédentes sont conservés pour l'observabilité.

---

#### `POST /api/v1/releases/{release_id}/sessions/{session_id}/steps/{step_id}/skip`

**Objectif** : Force le passage d'un step en `skipped`. Le pipeline continue sur le step suivant.
**Auth** : Required (owner ou admin)
**Request body** : —
**Response** `200` : `StepResponse` (status=`skipped`)
**Erreurs** :
- `403`
- `404`
- `409` `not_skippable` — step `completed`, `cancelled`, ou `running` (arrêter/cancel le step en cours avant de pouvoir skip)
- `409` `session_not_active` — session non active

**Notes** : `rerun` (rejouer depuis un step arbitraire) hors scope — complexité Prefect non justifiée en v1.

---

### 11. Decisions

#### `GET /api/v1/releases/{release_id}/sessions/{session_id}/decisions`

**Objectif** : Liste les décisions d'une session.
**Auth** : Required (owner ou admin)
**Query params** : `?status=pending`
**Response** `200` : `list[DecisionResponse]`
**Erreurs** : `403`, `404`

---

#### `GET /api/v1/decisions`

**Objectif** : Liste toutes les décisions `pending` de l'utilisateur courant, toutes releases confondues. Utilisé pour le badge "actions requises" dans la nav.
**Auth** : Required
**Query params** : `?status=pending` (default: `pending`)
**Response** `200` :
```json
{
  "items": ["DecisionResponse"],
  "total": "int"
}
```

---

#### `GET /api/v1/releases/{release_id}/sessions/{session_id}/decisions/{decision_id}`

**Auth** : Required (owner ou admin)
**Response** `200` : `DecisionResponse`
**Erreurs** : `403`, `404`

---

#### `POST /api/v1/releases/{release_id}/sessions/{session_id}/decisions/{decision_id}/resolve`

**Objectif** : Soumet la réponse à une décision. Débloque le pipeline si `required=true`.
**Auth** : Required (owner ou admin)
**Request body** :
```json
{
  "outcome": {}
}
```
Exemples d'outcome :
```json
// Choix simple
{ "value": "mkv" }

// Mapping
{ "audio": "fr", "sub": "en" }

// Multi-select
{ "values": ["hdr", "atmos"] }
```
**Response** `200` : `DecisionResponse` (status=`resolved`)
**Erreurs** :
- `403`
- `404`
- `409` `already_resolved` — status != `pending`
- `409` `expired` — `expires_at` dépassé
- `422` `invalid_outcome` — outcome hors des options valides (si `options` défini)

**Notes de sécurité** : `resolved_by` défini côté serveur depuis la session.

---

#### `POST /api/v1/releases/{release_id}/sessions/{session_id}/decisions/{decision_id}/skip`

**Objectif** : Passe une décision non-requise (`required=false`).
**Auth** : Required (owner ou admin)
**Request body** : —
**Response** `200` : `DecisionResponse` (status=`skipped`)
**Erreurs** :
- `403`
- `404`
- `409` `already_resolved`
- `409` `decision_required` — `required=true`, impossible de passer

---

### 12. Executions

#### `GET /api/v1/releases/{release_id}/sessions/{session_id}/steps/{step_id}/executions`

**Objectif** : Liste les executions d'un step (toutes les tentatives).
**Auth** : Required (owner ou admin)
**Response** `200` : `list[ExecutionResponse]` (triées par `attempt` ASC)
**Erreurs** : `403`, `404`

---

#### `GET /api/v1/releases/{release_id}/sessions/{session_id}/steps/{step_id}/executions/{execution_id}`

**Auth** : Required (owner ou admin)
**Response** `200` : `ExecutionResponse`
**Erreurs** : `403`, `404`

---

#### `GET /api/v1/releases/{release_id}/sessions/{session_id}/steps/{step_id}/executions/{execution_id}/logs`

**Objectif** : Retourne les logs stdout/stderr d'une execution (REST, curseur). Pour streaming temps réel utiliser SSE.
**Auth** : Required (owner ou admin)
**Query params** :
- `stream` : `stdout | stderr` (optionnel — les deux si absent)
- `before` : UUID du dernier log reçu (curseur)
- `limit` : int (default: 200, max: 500)

**Response** `200` : `list[ExecutionLogResponse]`
**Erreurs** : `403`, `404`

**Notes de sécurité** : Les logs sont filtrés au niveau du worker pour ne jamais contenir de secrets. Ce filtrage est une garantie du layer worker, pas de l'API.

---

### 13. Artifacts

#### `GET /api/v1/releases/{release_id}/sessions/{session_id}/artifacts`

**Objectif** : Liste les artifacts produits par une session.
**Auth** : Required (owner ou admin)
**Query params** : `?type=torrent`
**Response** `200` : `list[ArtifactResponse]`
**Erreurs** : `403`, `404`

---

#### `GET /api/v1/releases/{release_id}/sessions/{session_id}/artifacts/{artifact_id}`

**Auth** : Required (owner ou admin)
**Response** `200` : `ArtifactResponse`
**Erreurs** : `403`, `404`

---

#### `GET /api/v1/releases/{release_id}/sessions/{session_id}/artifacts/{artifact_id}/download`

**Objectif** : Télécharge le fichier artifact. Le serveur résout `Artifact.path` depuis `data_dir` (chemin interne jamais exposé au client).
**Auth** : Required (owner ou admin)
**Request body** : —
**Response** `200` :
- `Content-Type` selon le type d'artifact (`application/x-bittorrent`, `text/plain`, `image/png`...)
- `Content-Disposition: attachment; filename="<artifact.name>"`
- Body : stream du fichier

**Erreurs** :
- `403`
- `404`
- `410` `file_missing` — artifact référencé mais fichier absent du disque

**Notes de sécurité** :
- `path` jamais exposé dans la réponse
- Validation que le path résolu reste dans `data_dir` (path traversal protection)
- Accès limité à l'owner de la release (ou admin)

---

### 14. Observe

#### `GET /api/v1/observe/stream` (SSE)

**Objectif** : Flux d'événements temps réel du pipeline. Utilisé par le frontend pour mettre à jour les statuts sans polling.
**Auth** : Required
**Query params** :
- `session_id` : UUID (optionnel — filtre sur une session)
- `release_id` : UUID (optionnel — filtre sur une release et ses sessions)

**Response** : `text/event-stream`

Types d'événements émis :

```
event: session.status_changed
data: {"session_id": "uuid", "release_id": "uuid", "status": "running", "ts": "datetime"}

event: step.status_changed
data: {"session_id": "uuid", "step_id": "uuid", "status": "completed", "ts": "datetime"}

event: decision.required
data: {"session_id": "uuid", "step_id": "uuid", "decision_id": "uuid", "ts": "datetime"}

event: execution.log
data: {"session_id": "uuid", "execution_id": "uuid", "stream": "stdout", "line": "string", "ts": "datetime"}

event: execution.progress
data: {"session_id": "uuid", "execution_id": "uuid", "percent": 45, "ts": "datetime"}

event: session.completed
data: {"session_id": "uuid", "release_id": "uuid", "status": "completed", "ts": "datetime"}

event: session.failed
data: {"session_id": "uuid", "release_id": "uuid", "status": "failed", "error": "string", "ts": "datetime"}

event: keepalive
data: {}
```

**Erreurs** :
- `401` — non authentifié (retourné avant l'upgrade SSE)
- Connexion fermée si le cookie expire en cours de stream

**Notes de sécurité** :
- L'utilisateur reçoit uniquement les événements de ses propres sessions (ou toutes si admin)
- `execution.log` : logs filtrés, jamais de secrets
- Les IDs Prefect internes ne sont jamais dans les payloads SSE

---

#### `GET /api/v1/releases/{release_id}/sessions/{session_id}/events`

**Objectif** : Historique des `WorkflowEvent` d'une session (transitions d'état pipeline). REST, curseur.
**Auth** : Required (owner ou admin)
**Query params** : `?before=<uuid>&limit=100`
**Response** `200` : `list[WorkflowEventResponse]` (ordre chronologique décroissant)
**Erreurs** : `403`, `404`

---

#### `GET /api/v1/observe/events`

**Objectif** : Journal global système (`EventLog`). Admin uniquement.
**Auth** : Required + admin
**Query params** :
- `level` : `debug | info | warning | error | critical`
- `source` : string (filtre sur `EventLog.source`)
- `before` : UUID curseur
- `limit` : int (default: 100, max: 500)

**Response** `200` : `list[EventLogResponse]`
**Erreurs** : `403`

---

#### `GET /api/v1/observe/audit`

**Objectif** : Journal des actions utilisateur (`AuditLog`). Admin uniquement.
**Auth** : Required + admin
**Query params** :
- `user_id` : UUID
- `action` : string (ex: `session_created`)
- `entity_type` : string (ex: `Release`)
- `before` : UUID curseur
- `limit` : int (default: 100, max: 500)

**Response** `200` : `list[AuditLogResponse]`
**Erreurs** : `403`

---

### 15. Module Catalogue

#### `GET /api/v1/modules`

**Objectif** : Liste tous les modules disponibles sur cette instance. Utilisé par l'UI pour construire les Profile editors et Release Studio sans hardcoder les modules.
**Auth** : Required
**Query params** : `?category=media_processing`
**Response** `200` : `list[ModuleResponse]`

```json
[
  {
    "module_key": "cleanmkv",
    "category": "media_processing",
    "label": "CleanMKV",
    "description": "string",
    "config_schema": {},
    "requires_decision": true,
    "experimental": false
  }
]
```

**Notes** : Les modules sont définis côté serveur (registry statique ou découverte dynamique). Le frontend ne hardcode aucun `module_key`.

---

#### `GET /api/v1/modules/{module_key}`

**Objectif** : Détail d'un module avec son `config_schema` complet (JSON Schema pour le form builder de l'UI).
**Auth** : Required
**Response** `200` : `ModuleResponse`
**Erreurs** : `404` — module inconnu

---

### ModuleResponse

```json
{
  "module_key": "string",
  "category": "unpack | media_processing | transfer | seeding | archive | notification | other",
  "label": "string",
  "description": "string | null",
  "config_schema": {},
  "requires_decision": "bool",
  "experimental": "bool"
}
```


## Décisions d’implémentation à garder en tête

1. **`Execution.command` dans les logs** : garantie au niveau worker, pas API — à documenter dans les instructions worker (hors scope OpenAPI).
2. **Rate-limiting auth** : obligatoire sur `/auth/login` et `/setup/init`. Implémentation à choisir à l'étape backend (candidat : `slowapi`, alternative : Caddy).
3. **`GET /decisions` sans pagination** : acceptable — volume normalement faible. À réévaluer si besoin.
4. **`source_path` non modifiable** : confirmé — bloqué après création pour intégrité des sessions historiques.
5. **Artifact path traversal** : validation `data_dir` critique à implémenter dans le layer de téléchargement.
6. **SSE auth mid-stream** : fermeture propre si cookie expire — le client reconnecte avec `Last-Event-ID`.
7. **`/api/v1/auth/me` vs `/api/v1/users/me`** : **résolu** — `GET /auth/me` conservé, `GET /users/me` supprimé. Seul `PATCH /users/me` reste dans le groupe Users.

---

## Récapitulatif des endpoints (mis à jour)

| # | Méthode | Path | Auth | Groupe |
|---|---------|------|------|--------|
| 1 | GET | `/health` | — | Health |
| 2 | GET | `/api/v1/setup/status` | — | Setup |
| 3 | POST | `/api/v1/setup/init` | — | Setup |
| 4 | POST | `/api/v1/auth/login` | — | Auth |
| 5 | POST | `/api/v1/auth/logout` | Required | Auth |
| 6 | GET | `/api/v1/auth/me` | Required | Auth |
| 7 | PATCH | `/api/v1/users/me` | Required | Users |
| 8 | GET | `/api/v1/users` | Admin | Users |
| 9 | POST | `/api/v1/users` | Admin | Users |
| 10 | GET | `/api/v1/users/{user_id}` | Admin | Users |
| 11 | PATCH | `/api/v1/users/{user_id}` | Admin | Users |
| 12 | DELETE | `/api/v1/users/{user_id}` | Admin | Users |
| 13 | GET | `/api/v1/profiles` | Required | Profiles |
| 14 | POST | `/api/v1/profiles` | Required | Profiles |
| 15 | GET | `/api/v1/profiles/{profile_id}` | Required | Profiles |
| 16 | PATCH | `/api/v1/profiles/{profile_id}` | Required | Profiles |
| 17 | DELETE | `/api/v1/profiles/{profile_id}` | Required | Profiles |
| 18 | POST | `/api/v1/profiles/{profile_id}/set-default` | Required | Profiles |
| 19 | GET | `/api/v1/destinations` | Required | Destinations |
| 20 | POST | `/api/v1/destinations` | Required | Destinations |
| 21 | GET | `/api/v1/destinations/{destination_id}` | Required | Destinations |
| 22 | PATCH | `/api/v1/destinations/{destination_id}` | Required | Destinations |
| 23 | DELETE | `/api/v1/destinations/{destination_id}` | Required | Destinations |
| 24 | POST | `/api/v1/destinations/{destination_id}/test` | Required | Destinations |
| 25 | GET | `/api/v1/destination-tests/{test_id}` | Required | Destinations |
| 26 | GET | `/api/v1/integrations` | Required | Integrations |
| 27 | POST | `/api/v1/integrations` | Required | Integrations |
| 28 | GET | `/api/v1/integrations/{integration_id}` | Required | Integrations |
| 29 | PATCH | `/api/v1/integrations/{integration_id}` | Required | Integrations |
| 30 | DELETE | `/api/v1/integrations/{integration_id}` | Required | Integrations |
| 31 | POST | `/api/v1/integrations/{integration_id}/test` | Required | Integrations |
| 32 | GET | `/api/v1/integration-tests/{test_id}` | Required | Integrations |
| 33 | GET | `/api/v1/releases` | Required | Releases |
| 34 | POST | `/api/v1/releases` | Required | Releases |
| 35 | GET | `/api/v1/releases/{release_id}` | Required | Releases |
| 36 | PATCH | `/api/v1/releases/{release_id}` | Required | Releases |
| 37 | DELETE | `/api/v1/releases/{release_id}` | Required | Releases |
| 38 | POST | `/api/v1/releases/{release_id}/archive` | Required | Releases |
| 39 | GET | `/api/v1/releases/{release_id}/sessions` | Required | Sessions |
| 40 | POST | `/api/v1/releases/{release_id}/sessions` | Required | Sessions |
| 41 | GET | `.../sessions/{session_id}` | Required | Sessions |
| 42 | POST | `.../sessions/{session_id}/cancel` | Required | Sessions |
| 43 | POST | `.../sessions/{session_id}/pause` | Required | Sessions |
| 44 | POST | `.../sessions/{session_id}/resume` | Required | Sessions |
| 45 | GET | `.../sessions/{session_id}/steps` | Required | Steps |
| 46 | GET | `.../sessions/{session_id}/steps/{step_id}` | Required | Steps |
| 47 | POST | `.../steps/{step_id}/retry` | Required | Steps |
| 48 | POST | `.../steps/{step_id}/skip` | Required | Steps |
| 49 | GET | `.../sessions/{session_id}/decisions` | Required | Decisions |
| 50 | GET | `/api/v1/decisions` | Required | Decisions |
| 51 | GET | `.../decisions/{decision_id}` | Required | Decisions |
| 52 | POST | `.../decisions/{decision_id}/resolve` | Required | Decisions |
| 53 | POST | `.../decisions/{decision_id}/skip` | Required | Decisions |
| 54 | GET | `.../steps/{step_id}/executions` | Required | Executions |
| 55 | GET | `.../steps/{step_id}/executions/{execution_id}` | Required | Executions |
| 56 | GET | `.../executions/{execution_id}/logs` | Required | Executions |
| 57 | GET | `.../sessions/{session_id}/artifacts` | Required | Artifacts |
| 58 | GET | `.../sessions/{session_id}/artifacts/{artifact_id}` | Required | Artifacts |
| 59 | GET | `.../artifacts/{artifact_id}/download` | Required | Artifacts |
| 60 | GET | `/api/v1/observe/stream` (SSE) | Required | Observe |
| 61 | GET | `.../sessions/{session_id}/events` | Required | Observe |
| 62 | GET | `/api/v1/observe/events` | Admin | Observe |
| 63 | GET | `/api/v1/observe/audit` | Admin | Observe |
| 64 | GET | `/api/v1/modules` | Required | Modules |
| 65 | GET | `/api/v1/modules/{module_key}` | Required | Modules |
| 66 | GET | `/api/v1/batches` | Required | Batch |
| 67 | POST | `/api/v1/batches` | Required | Batch |
| 68 | GET | `/api/v1/batches/{batch_id}` | Required | Batch |
| 69 | PATCH | `/api/v1/batches/{batch_id}` | Required | Batch |
| 70 | DELETE | `/api/v1/batches/{batch_id}` | Required | Batch |
| 71 | POST | `/api/v1/batches/{batch_id}/start` | Required | Batch |
| 72 | POST | `/api/v1/batches/{batch_id}/pause` | Required | Batch |
| 73 | POST | `/api/v1/batches/{batch_id}/resume` | Required | Batch |
| 74 | POST | `/api/v1/batches/{batch_id}/cancel` | Required | Batch |
| 75 | GET | `/api/v1/batches/{batch_id}/items` | Required | Batch |
| 76 | POST | `.../items/{item_id}/retry` | Required | Batch |
| 77 | POST | `.../items/{item_id}/skip` | Required | Batch |
| 78 | GET | `/api/v1/relay/overview` | Required | Relay |
| 79 | GET | `/api/v1/relay/transfers` | Required | Relay |
| 80 | GET | `/api/v1/relay/seeds` | Required | Relay |
| 81 | GET | `/api/v1/relay/seeds/{seed_activity_id}` | Required | Relay |
| 82 | POST | `/api/v1/relay/seeds/sync` | Required | Relay |
| 83 | GET | `/api/v1/relay/sync-status/{sync_id}` | Required | Relay |
| 84 | GET | `/api/v1/relay/errors` | Required | Relay |
| 85 | GET | `/api/v1/dashboard` | Required | Dashboard |

**Total : 85 endpoints**

---

### 16. Batch

#### Schemas

**BatchRunResponse** :
```json
{
  "id": "uuid",
  "created_by": "uuid",
  "name": "string",
  "description": "string | null",
  "status": "pending | running | paused | cancelling | cancelled | completed | failed",
  "profile_id": "uuid | null",
  "on_item_failure": "stop | skip | continue",
  "concurrency": "int",
  "started_at": "datetime | null",
  "ended_at": "datetime | null",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

**BatchRunDetailResponse** (étend BatchRunResponse) :
```json
{
  "...": "BatchRunResponse fields",
  "items": ["BatchItemResponse"],
  "items_total": "int",
  "items_completed": "int",
  "items_failed": "int",
  "items_pending": "int"
}
```

**BatchItemResponse** :
```json
{
  "id": "uuid",
  "batch_run_id": "uuid",
  "release_id": "uuid",
  "session_id": "uuid | null",
  "profile_id": "uuid | null",
  "order": "int",
  "status": "pending | running | waiting | completed | failed | skipped | cancelled",
  "error_message": "string | null",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

---

#### `GET /api/v1/batches`

**Objectif** : Liste les BatchRuns de l'utilisateur.
**Auth** : Required
**Query params** : `?page=1&page_size=20&status=running`
**Response** `200` : `PaginatedResponse<BatchRunResponse>` (trié par `created_at DESC`)

---

#### `POST /api/v1/batches`

**Objectif** : Crée un nouveau BatchRun avec ses items.
**Auth** : Required
**Request body** :
```json
{
  "name": "string",
  "description": "string | null",
  "profile_id": "uuid | null",
  "on_item_failure": "stop | skip | continue",
  "concurrency": 1,
  "items": [
    {
      "release_id": "uuid",
      "profile_id": "uuid | null",
      "order": 1
    }
  ]
}
```
**Response** `201` : `BatchRunDetailResponse`
**Erreurs** :
- `422` `no_profile` — `profile_id` null et pas de profil par défaut, et aucun item n'a de profil override
- `422` `duplicate_release` — une même release apparaît deux fois dans les items
- `404` `release_not_found` — un `release_id` inconnu ou n'appartient pas à l'owner

---

#### `GET /api/v1/batches/{batch_id}`

**Auth** : Required (owner ou admin)
**Response** `200` : `BatchRunDetailResponse`
**Erreurs** : `403`, `404`

---

#### `PATCH /api/v1/batches/{batch_id}`

**Objectif** : Mise à jour des métadonnées (nom, description) avant démarrage.
**Auth** : Required (owner ou admin)
**Request body** :
```json
{
  "name": "string",
  "description": "string | null"
}
```
**Response** `200` : `BatchRunResponse`
**Erreurs** :
- `403`, `404`
- `409` `batch_already_started` — batch non `pending`

---

#### `DELETE /api/v1/batches/{batch_id}`

**Auth** : Required (owner ou admin)
**Response** `204`
**Erreurs** :
- `403`, `404`
- `409` `batch_active` — batch en cours (`running | paused | cancelling`)

---

#### `POST /api/v1/batches/{batch_id}/start`

**Objectif** : Démarre un batch en état `pending`.
**Auth** : Required (owner ou admin)
**Request body** : —
**Response** `200` : `BatchRunResponse` (status=`running`)
**Erreurs** :
- `403`, `404`
- `409` `not_startable` — batch non `pending`

---

#### `POST /api/v1/batches/{batch_id}/pause`

**Auth** : Required (owner ou admin)
**Response** `200` : `BatchRunResponse` (status=`paused`)
**Erreurs** : `403`, `404`, `409 not_pausable`

---

#### `POST /api/v1/batches/{batch_id}/resume`

**Auth** : Required (owner ou admin)
**Response** `200` : `BatchRunResponse` (status=`running`)
**Erreurs** : `403`, `404`, `409 not_paused`

---

#### `POST /api/v1/batches/{batch_id}/cancel`

**Auth** : Required (owner ou admin)
**Response** `200` : `BatchRunResponse` (status=`cancelling`)
**Erreurs** : `403`, `404`, `409 not_cancellable`

---

#### `GET /api/v1/batches/{batch_id}/items`

**Objectif** : Liste les items d'un batch.
**Auth** : Required (owner ou admin)
**Query params** : `?status=pending`
**Response** `200` : `list[BatchItemResponse]` (trié par `order ASC`)
**Erreurs** : `403`, `404`

---

#### `POST /api/v1/batches/{batch_id}/items/{item_id}/retry`

**Objectif** : Force le retry d'un item `failed`.
**Auth** : Required (owner ou admin)
**Response** `200` : `BatchItemResponse`
**Erreurs** : `403`, `404`, `409 not_retryable`

---

#### `POST /api/v1/batches/{batch_id}/items/{item_id}/skip`

**Objectif** : Passe un item en `skipped`. Le batch continue.
**Auth** : Required (owner ou admin)
**Response** `200` : `BatchItemResponse`
**Erreurs** : `403`, `404`, `409 not_skippable` (item `running` ou `completed`)

---

### 17. Relay Studio

> Relay Studio est le cockpit opérationnel cross-releases : transferts rclone, uploads trackers, seeds actifs.
> FastAPI ne contacte jamais directement les clients torrent — il lit `SeedActivity` mis à jour par les workers.

#### Schemas

**SeedActivityResponse** :
```json
{
  "id": "uuid",
  "release_id": "uuid",
  "release_name": "string",
  "session_id": "uuid | null",
  "integration_id": "uuid",
  "integration_name": "string",
  "torrent_hash": "string",
  "tracker_url": "string | null",
  "status": "seeding | stopped | error | unknown",
  "ratio": "float | null",
  "uploaded_bytes": "int | null",
  "downloaded_bytes": "int | null",
  "num_seeds": "int | null",
  "num_leechers": "int | null",
  "error_message": "string | null",
  "last_seen_at": "datetime",
  "stale": "bool"
}
```

`stale=true` si `NOW() - last_seen_at > 5 minutes` (seuil configurable).

---

#### `GET /api/v1/relay/overview`

**Objectif** : Résumé Relay Studio — compteurs pour le Dashboard et l'Overview Relay.
**Auth** : Required
**Response** `200` :
```json
{
  "transfers_active": "int",
  "transfers_failed": "int",
  "uploads_active": "int",
  "uploads_failed": "int",
  "seeds_active": "int",
  "seeds_error": "int",
  "seeds_stale": "int",
  "decisions_pending": "int"
}
```

---

#### `GET /api/v1/relay/transfers`

**Objectif** : Transferts rclone en cours / récents (Executions de type `upload`/`transfer` step).
**Auth** : Required
**Query params** :
- `status` : `running | completed | failed`
- `page`, `page_size`

**Response** `200` : `PaginatedResponse<ExecutionResponse>` enrichi avec `release_name` et `session_id`

---

#### `GET /api/v1/relay/seeds`

**Objectif** : État de seed de toutes les releases de l'utilisateur.
**Auth** : Required
**Query params** :
- `status` : `seeding | stopped | error | unknown`
- `integration_id` : UUID (filtre par client torrent)
- `stale` : `true | false`
- `page`, `page_size`

**Response** `200` : `PaginatedResponse<SeedActivityResponse>`

---

#### `GET /api/v1/relay/seeds/{seed_activity_id}`

**Auth** : Required (owner ou admin)
**Response** `200` : `SeedActivityResponse`
**Erreurs** : `403`, `404`

---

#### `POST /api/v1/relay/seeds/sync`

**Objectif** : Déclenche une resynchronisation manuelle des seeds depuis les clients torrent. Délégué aux workers.
**Auth** : Required
**Request body** :
```json
{
  "integration_id": "uuid | null"
}
```
Si `integration_id` null → sync tous les clients actifs de l'utilisateur.
**Response** `202` :
```json
{ "sync_id": "uuid", "status": "pending" }
```

---

#### `GET /api/v1/relay/sync-status/{sync_id}`

**Objectif** : Résultat d'une sync manuelle.
**Auth** : Required
**Response** `200` :
```json
{
  "sync_id": "uuid",
  "status": "pending | completed | failed",
  "synced_count": "int | null",
  "error": "string | null",
  "completed_at": "datetime | null"
}
```
**Erreurs** : `403`, `404`

---

#### `GET /api/v1/relay/errors`

**Objectif** : Erreurs opérationnelles cross-releases nécessitant attention (seeds en error, transfers failed, uploads failed).
**Auth** : Required
**Query params** :
- `type` : `seed | transfer | upload`
- `page`, `page_size`

**Response** `200` : `PaginatedResponse` d'items hétérogènes avec `type`, `release_id`, `release_name`, `error_message`, `occurred_at`

---

### 18. Dashboard

#### `GET /api/v1/dashboard`

**Objectif** : Résumé global actionnable pour la page d'accueil. Un seul appel pour tout le Dashboard.
**Auth** : Required
**Response** `200` :
```json
{
  "releases_active": "int",
  "releases_recent": ["ReleaseResponse"],
  "batches_active": "int",
  "batches_recent": ["BatchRunResponse"],
  "relay": {
    "transfers_active": "int",
    "seeds_active": "int",
    "errors": "int"
  },
  "decisions_pending": "int",
  "system_health": {
    "db": "bool",
    "redis": "bool",
    "workers_alive": "bool"
  },
  "errors_recent": "int"
}
```

**Notes** :
- `releases_recent` : 5 dernières releases actives ou récemment terminées
- `batches_recent` : 3 derniers batchs actifs ou récents
- Données calculées côté serveur — pas d'agrégation côté frontend
- Cet endpoint est read-only, léger, et peut être mis en cache côté serveur (TTL 10s)
