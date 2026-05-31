# Swirrl — Data Model

> Statut : **v4 — ajouts Batch + Relay Studio**
> Règle : ce fichier est la source de vérité du modèle. Toute modification impacte l'API et le frontend.

---

## Vue d'ensemble des entités

```
User
 ├── Profile (N, owner)
 ├── Destination (N, owner)
 ├── IntegrationAccount (N, owner)
 ├── Release (N, created_by)
 │    └── WorkflowSession (N)
 │         ├── profile_snapshot (JSON, copie immuable du Profile au lancement)
 │         ├── Step (N, ordered)
 │         │    └── Decision (N — interaction pending/resolved)
 │         ├── Execution (N)
 │         │    └── ExecutionLog (N, append-only)
 │         ├── Artifact (N)
 │         └── WorkflowEvent (N, append-only)
 └── BatchRun (N, created_by)
      └── BatchItem (N)
           ├── release_id → Release
           └── session_id → WorkflowSession (nullable)

SeedActivity  (par release × tracker, mis à jour par workers)
EventLog      (global, append-only)
AuditLog      (global, append-only, lié à User)
```

---

## Entités détaillées

### User

| Champ | Type | Contraintes |
|---|---|---|
| id | UUID | PK |
| username | str | UNIQUE, NOT NULL |
| email | str | UNIQUE, nullable |
| hashed_password | str | NOT NULL |
| is_active | bool | DEFAULT true |
| is_admin | bool | DEFAULT false |
| created_at | datetime | NOT NULL |
| last_login_at | datetime | nullable |

**Notes** :
- First-user setup : premier User créé = admin automatiquement
- Pas de `role` complexe en v1 — juste `is_admin`
- OIDC v2 : ajouter `auth_provider` + `external_id` sans casser ce modèle

---

### Profile

Template de pipeline réutilisable, strictement personnel.

| Champ | Type | Contraintes |
|---|---|---|
| id | UUID | PK |
| owner_id | UUID | FK User NOT NULL, ON DELETE CASCADE |
| name | str | NOT NULL |
| description | str | nullable |
| is_default | bool | DEFAULT false |
| steps_config | JSON | NOT NULL — liste ordonnée de StepConfig |
| notification_config | JSON | nullable — règles d'événements + IDs vers IntegrationAccount, jamais de secrets/URI |
| created_at | datetime | NOT NULL |
| updated_at | datetime | NOT NULL |

**Contraintes DB** :
```sql
UNIQUE (owner_id, name)
-- Un seul profil défaut par user (partial unique index) :
CREATE UNIQUE INDEX uq_profile_default_per_user
  ON profile (owner_id) WHERE is_default = true;
```

**StepConfig (JSON schema)** :
```json
{
  "steps": [
    {
      "module_key": "cleanmkv",
      "category": "media_processing",
      "enabled": true,
      "order": 1,
      "config": {},
      "retry_policy": { "max_attempts": 3, "backoff_seconds": [10, 30, 60] },
      "on_failure": "stop | skip | continue",
      "requires_decision": false
    }
  ]
}
```

**Notes** :
- `module_key` est une string libre — pas d'enum en DB, extensible sans migration
- `category` est une enum souple pour grouper dans l'UI
- Le profil n'est **jamais lu pendant l'exécution** — snapshoté dans `WorkflowSession.profile_snapshot`
- `notification_config` référence des `IntegrationAccount.id`, jamais des URI ou secrets directs :
```json
{
  "on_session_completed": ["<integration_account_id>"],
  "on_session_failed": ["<integration_account_id>"],
  "on_decision_required": []
}
```

---

### Destination

Cible de transfert (seedbox, archive, etc.).

| Champ | Type | Contraintes |
|---|---|---|
| id | UUID | PK |
| owner_id | UUID | FK User NOT NULL, ON DELETE CASCADE |
| name | str | NOT NULL |
| type | enum | `sftp \| s3 \| webdav \| local \| rclone_remote` |
| rclone_remote | str | nullable — nom du remote rclone |
| base_path | str | NOT NULL — chemin de destination |
| is_active | bool | DEFAULT true |
| created_at | datetime | NOT NULL |

**Notes** :
- Credentials jamais en DB — dans la config rclone montée en volume
- `rclone_remote:base_path` = cible rclone complète

---

### IntegrationAccount

Connexions vers des clients/services externes (torrent clients, trackers, etc.).

| Champ | Type | Contraintes |
|---|---|---|
| id | UUID | PK |
| owner_id | UUID | FK User NOT NULL, ON DELETE CASCADE |
| name | str | NOT NULL |
| type | enum | `qbittorrent \| deluge \| tracker \| notification` |
| config_encrypted | bytes | NOT NULL — envelope AES-256-GCM : nonce + tag + ciphertext |
| key_version | int | DEFAULT 1 — permet la rotation de clé sans re-chiffrer tout |
| is_active | bool | DEFAULT true |
| last_tested_at | datetime | nullable |
| last_test_ok | bool | nullable |
| created_at | datetime | NOT NULL |
| updated_at | datetime | NOT NULL |

**Stratégie de chiffrement** :
- Clé dérivée de `SECRET_KEY` (settings) via HKDF-SHA256
- Envelope stockée : `nonce (12 bytes) || ciphertext || tag (16 bytes)`
- `key_version` permet la rotation : re-chiffrer seulement les envelopes de version N lors de la migration
- **Jamais** de credentials en clair en DB, dans les logs, ni dans les réponses API

**Config JSON déchiffrée (selon type)** :
```json
// qbittorrent
{ "host": "...", "port": 8080, "username": "...", "password": "..." }

// deluge
{ "host": "...", "port": 58846, "username": "...", "password": "..." }

// tracker
{ "name": "...", "announce_url": "...", "api_key": "...", "passkey": "..." }

// notification (apprise URI — stocké ici uniquement)
{ "uri": "discord://webhook_id/token" }
```

**Notes** :
- `last_test_ok` : état de connexion affiché dans Settings sans re-tester à chaque appel
- `imagehost` hors scope — ajout possible en v2 sans migration de schéma (nouveau type enum)

**Index** :
```sql
CREATE INDEX idx_integration_owner_type ON integration_account(owner_id, type);
```

---

### Release

Entité métier centrale. Représente un contenu à traiter/distribuer.

| Champ | Type | Contraintes |
|---|---|---|
| id | UUID | PK |
| created_by | UUID | FK User NOT NULL |
| name | str | NOT NULL |
| source_path | str | NOT NULL |
| size_bytes | int | nullable |
| media_type | enum | `movie \| series \| music \| software \| other` |
| status | enum | voir ci-dessous |
| nfo_path | str | nullable |
| notes | str | nullable |
| created_at | datetime | NOT NULL |
| updated_at | datetime | NOT NULL |

**Statuts Release** :
```
pending      → créée, aucune session lancée
processing   → au moins une session active (running/waiting_input)
seeding      → uploadée et en cours de seed
completed    → pipeline terminé avec succès
failed       → dernière session échouée, aucune active
archived     → archivée manuellement
```

**Index** :
```sql
CREATE INDEX idx_release_status ON release(status);
CREATE INDEX idx_release_created_by ON release(created_by);
CREATE INDEX idx_release_created_at ON release(created_at DESC);
```

**Notes** :
- `status` est dénormalisé pour la lisibilité UI — source de vérité = sessions
- Une Release peut avoir N WorkflowSessions

---

### WorkflowSession

Une tentative d'exécution d'un pipeline sur une Release.

| Champ | Type | Contraintes |
|---|---|---|
| id | UUID | PK |
| release_id | UUID | FK Release NOT NULL, ON DELETE CASCADE |
| created_by | UUID | FK User NOT NULL |
| profile_id | UUID | FK Profile nullable, **ON DELETE SET NULL** |
| profile_snapshot | JSON | NOT NULL — copie immuable au lancement |
| status | enum | voir ci-dessous |
| prefect_flow_run_id | str | nullable — **interne, jamais exposé en API/UI** |
| started_at | datetime | nullable |
| ended_at | datetime | nullable |
| error_message | str | nullable |
| created_at | datetime | NOT NULL |

**Statuts WorkflowSession** :
```
pending        → créée, pas encore démarrée
running        → en cours d'exécution
waiting_input  → pipeline en pause, attend une décision utilisateur
blocked        → pipeline bloqué sur erreur non-fatale, intervention requise
paused         → mise en pause manuelle par l'user
cancelling     → annulation en cours
cancelled      → annulée
completed      → tous les steps enabled terminés avec succès
failed         → au moins un step critique a échoué sans recovery
```

**Index** :
```sql
CREATE INDEX idx_session_release ON workflow_session(release_id);
CREATE INDEX idx_session_status ON workflow_session(status);
CREATE INDEX idx_session_created_at ON workflow_session(created_at DESC);
CREATE INDEX idx_session_release_created ON workflow_session(release_id, created_at DESC);
```

**Notes** :
- `profile_id ON DELETE SET NULL` : si le profil est supprimé, les sessions historiques conservent leur `profile_snapshot` — la FK devient NULL mais le snapshot reste intact
- `prefect_flow_run_id` : colonne technique interne, exclue de tous les schémas Pydantic publics

---

### Step

Une étape dans l'exécution d'une WorkflowSession.

| Champ | Type | Contraintes |
|---|---|---|
| id | UUID | PK |
| session_id | UUID | FK WorkflowSession NOT NULL, ON DELETE CASCADE |
| module_key | str | NOT NULL — ex: `cleanmkv`, `upload`, `hash` |
| category | enum | `unpack \| media_processing \| transfer \| seeding \| archive \| notification \| other` |
| order | int | NOT NULL |
| status | enum | voir ci-dessous |
| config_snapshot | JSON | NOT NULL — config de cette step au lancement |
| started_at | datetime | nullable |
| ended_at | datetime | nullable |
| attempt_count | int | DEFAULT 0 |
| error_message | str | nullable |

**Contrainte DB** :
```sql
UNIQUE (session_id, order)
```

**Statuts Step** :
```
pending        → pas encore atteinte
running        → en cours
waiting_input  → attend une décision utilisateur avant de continuer
blocked        → erreur non-fatale, intervention requise
skipped        → désactivée ou sautée sur on_failure=skip
cancelled      → annulée (session annulée)
completed      → succès
failed         → échec après tous les retries
```

**Modules connus (module_key non exhaustif)** :
```
unpack, hash, mediainfo, ffprobe
screenshot, nfo, torrent
rename, cleanmkv, remux
encode, extract, subtitles, chapters
upload, seed, archive
notify
```

**Index** :
```sql
CREATE INDEX idx_step_session ON step(session_id);
```

---

### Decision

Point d'interaction utilisateur dans un pipeline.
Peut être une décision à prendre (pending) ou une décision déjà prise (resolved).

| Champ | Type | Contraintes |
|---|---|---|
| id | UUID | PK |
| session_id | UUID | FK WorkflowSession NOT NULL |
| step_id | UUID | FK Step nullable |
| type | str | ex: `format_choice`, `quality_check`, `conflict_resolution`, `user_confirm` |
| prompt | str | NOT NULL — question posée à l'user |
| options | JSON | nullable — liste de choix possibles |
| context | JSON | nullable — données contextuelles (ex: résultats mediainfo) |
| status | enum | `pending \| resolved \| skipped \| expired` |
| required | bool | DEFAULT true — si false, pipeline peut continuer sans réponse |
| outcome | JSON | nullable — payload de la décision retenue (choix simple, mapping, options multiples...) |
| resolved_by | UUID | FK User nullable |
| resolved_at | datetime | nullable |
| expires_at | datetime | nullable — timeout optionnel |
| created_at | datetime | NOT NULL |

**Notes** :
- Quand `status=pending` et `required=true` → WorkflowSession passe en `waiting_input`
- L'UI polling/SSE sur les sessions `waiting_input` pour afficher le prompt
- `options` nullable : si null, l'user saisit une valeur libre ; si présent, c'est un choix parmi une liste
- `outcome` JSON : supporte choix simple `{"value": "mkv"}`, mapping `{"audio": "fr", "sub": "en"}`, ou multi-select

**Index** :
```sql
CREATE INDEX idx_decision_session_status ON decision(session_id, status);
CREATE INDEX idx_decision_step_status ON decision(step_id, status);
```

---

### Execution

Trace technique d'une exécution d'outil externe dans une Step.

| Champ | Type | Contraintes |
|---|---|---|
| id | UUID | PK |
| session_id | UUID | FK WorkflowSession NOT NULL |
| step_id | UUID | FK Step NOT NULL |
| tool | str | NOT NULL — ex: `ffmpeg`, `rclone`, `mediainfo` |
| command | str | NOT NULL — commande complète (sans secrets) |
| status | enum | `pending \| running \| completed \| failed \| cancelled` |
| exit_code | int | nullable |
| attempt | int | DEFAULT 1 |
| internal_run_id | str | nullable — id interne Prefect, jamais exposé publiquement |
| started_at | datetime | nullable — NOT NULL seulement si status ∈ {running, completed, failed, cancelled} |
| ended_at | datetime | nullable — NOT NULL seulement si status ∈ {completed, failed, cancelled} |
| duration_ms | int | nullable |

**Index** :
```sql
CREATE INDEX idx_execution_session ON execution(session_id);
CREATE INDEX idx_execution_step ON execution(step_id);
```

---

### ExecutionLog

Sortie stdout/stderr d'une Execution. Append-only, jamais modifié.

| Champ | Type | Contraintes |
|---|---|---|
| id | UUID | PK |
| execution_id | UUID | FK Execution NOT NULL, ON DELETE CASCADE |
| stream | enum | `stdout \| stderr` |
| line | str | NOT NULL |
| timestamp | datetime | NOT NULL |

**Notes** :
- Insert par batch, pas ligne par ligne
- Politique de rétention : 30 jours ou 10 dernières sessions par release

**Index** :
```sql
CREATE INDEX idx_exec_log_execution ON execution_log(execution_id);
CREATE INDEX idx_exec_log_timestamp ON execution_log(timestamp DESC);
```

---

### Artifact

Fichier produit par une WorkflowSession.

| Champ | Type | Contraintes |
|---|---|---|
| id | UUID | PK |
| session_id | UUID | FK WorkflowSession NOT NULL, ON DELETE CASCADE |
| step_id | UUID | FK Step nullable |
| type | enum | `torrent \| nfo \| screenshot \| mediainfo_xml \| log \| other` |
| name | str | NOT NULL |
| path | str | NOT NULL — chemin relatif depuis data_dir |
| size_bytes | int | nullable |
| checksum_sha256 | str | nullable |
| created_at | datetime | NOT NULL |

**Index** :
```sql
CREATE INDEX idx_artifact_session ON artifact(session_id);
```

---

### WorkflowEvent

Transitions d'état du pipeline. Append-only.

| Champ | Type | Contraintes |
|---|---|---|
| id | UUID | PK |
| session_id | UUID | FK WorkflowSession NOT NULL |
| step_id | UUID | FK Step nullable |
| event_type | str | ex: `session_started`, `step_completed`, `step_failed`, `decision_required`, `session_cancelled` |
| payload | JSON | nullable |
| created_at | datetime | NOT NULL |

**Index** :
```sql
CREATE INDEX idx_workflow_event_session ON workflow_event(session_id, created_at DESC);
```

---

### EventLog

Journal global système. Append-only.

| Champ | Type | Contraintes |
|---|---|---|
| id | UUID | PK |
| level | enum | `debug \| info \| warning \| error \| critical` |
| source | str | ex: `api`, `worker`, `prefect`, `scheduler` |
| message | str | NOT NULL |
| context | JSON | nullable |
| created_at | datetime | NOT NULL |

**Index** :
```sql
CREATE INDEX idx_event_log_created ON event_log(created_at DESC);
CREATE INDEX idx_event_log_level ON event_log(level, created_at DESC);
```

---

### AuditLog

Actions utilisateur traçables. Append-only.

| Champ | Type | Contraintes |
|---|---|---|
| id | UUID | PK |
| user_id | UUID | FK User nullable, ON DELETE SET NULL |
| action | str | ex: `session_created`, `profile_deleted`, `decision_resolved` |
| entity_type | str | ex: `Release`, `WorkflowSession`, `Profile` |
| entity_id | UUID | nullable |
| payload | JSON | nullable — snapshot avant/après si pertinent |
| ip_address | str | nullable |
| created_at | datetime | NOT NULL |

**Index** :
```sql
CREATE INDEX idx_audit_log_user ON audit_log(user_id, created_at DESC);
CREATE INDEX idx_audit_log_entity ON audit_log(entity_type, entity_id);
```

---

### BatchRun

Orchestration de N releases traitées ensemble.

| Champ | Type | Contraintes |
|---|---|---|
| id | UUID | PK |
| created_by | UUID | FK User NOT NULL, ON DELETE RESTRICT |
| name | str | NOT NULL |
| description | str | nullable |
| status | enum | voir ci-dessous |
| profile_id | UUID | FK Profile nullable, ON DELETE SET NULL — profil commun par défaut |
| on_item_failure | enum | `stop \| skip \| continue` DEFAULT `continue` |
| concurrency | int | DEFAULT 1 — nombre d'items traités en parallèle |
| started_at | datetime | nullable |
| ended_at | datetime | nullable |
| created_at | datetime | NOT NULL |
| updated_at | datetime | NOT NULL |

**Statuts BatchRun** :
```
pending     → créé, pas encore démarré
running     → items en cours de traitement
paused      → mis en pause manuellement
cancelling  → annulation en cours
cancelled   → annulé
completed   → tous les items terminés (success ou skip)
failed      → arrêté sur item critique (on_item_failure=stop)
```

**Index** :
```sql
CREATE INDEX idx_batch_run_created_by ON batch_run(created_by);
CREATE INDEX idx_batch_run_status ON batch_run(status);
CREATE INDEX idx_batch_run_created_at ON batch_run(created_at DESC);
```

**Notes** :
- `profile_id` : profil commun appliqué à tous les items sauf override par item
- `on_item_failure=stop` → arrête le batch dès le premier item en erreur définitive
- `on_item_failure=skip` → marque l'item `skipped`, puis passe au suivant
- `on_item_failure=continue` → conserve l'item `failed`, mais continue le batch

---

### BatchItem

Un item dans un BatchRun — pointe vers une Release et sa session associée.

| Champ | Type | Contraintes |
|---|---|---|
| id | UUID | PK |
| batch_run_id | UUID | FK BatchRun NOT NULL, ON DELETE CASCADE |
| release_id | UUID | FK Release NOT NULL |
| session_id | UUID | FK WorkflowSession nullable, ON DELETE SET NULL |
| profile_id | UUID | FK Profile nullable, ON DELETE SET NULL — override profil par item |
| order | int | NOT NULL — position dans le batch |
| status | enum | voir ci-dessous |
| error_message | str | nullable |
| created_at | datetime | NOT NULL |
| updated_at | datetime | NOT NULL |

**Contrainte DB** :
```sql
UNIQUE (batch_run_id, order)
UNIQUE (batch_run_id, release_id)  -- une release ne peut apparaître qu'une fois par batch
```

**Statuts BatchItem** :
```
pending    → en attente de lancement
running    → session active
waiting    → attend la fin de l'item précédent (si concurrency=1)
completed  → session terminée avec succès
failed     → session échouée (définitivement)
skipped    → sauté manuellement ou sur on_item_failure=skip
cancelled  → annulé (batch annulé)
```

**Index** :
```sql
CREATE INDEX idx_batch_item_batch_run ON batch_item(batch_run_id);
CREATE INDEX idx_batch_item_release ON batch_item(release_id);
CREATE INDEX idx_batch_item_status ON batch_item(batch_run_id, status);
```

**Notes** :
- Si `profile_id` non null → override le profil du BatchRun pour cet item uniquement
- `session_id` null tant que l'item n'a pas démarré
- La Release est créée avant ou pendant la création du BatchItem

---

### SeedActivity

Cache/snapshot de l'état de seed d'une release sur un tracker, alimenté par les workers. La source de vérité live est le client torrent (qBittorrent/Deluge) ; cette table évite de requêter les clients depuis les endpoints FastAPI.

| Champ | Type | Contraintes |
|---|---|---|
| id | UUID | PK |
| release_id | UUID | FK Release NOT NULL, ON DELETE CASCADE |
| session_id | UUID | FK WorkflowSession nullable, ON DELETE SET NULL |
| integration_id | UUID | FK IntegrationAccount NOT NULL, ON DELETE CASCADE |
| torrent_hash | str | NOT NULL |
| tracker_url | str | nullable |
| status | enum | `seeding \| stopped \| error \| unknown` |
| ratio | float | nullable |
| uploaded_bytes | int | nullable |
| downloaded_bytes | int | nullable |
| num_seeds | int | nullable |
| num_leechers | int | nullable |
| error_message | str | nullable |
| last_seen_at | datetime | NOT NULL — dernière sync worker réussie |
| created_at | datetime | NOT NULL |
| updated_at | datetime | NOT NULL |

**Contrainte DB** :
```sql
UNIQUE (release_id, integration_id, torrent_hash)
```

**Index** :
```sql
CREATE INDEX idx_seed_activity_release ON seed_activity(release_id);
CREATE INDEX idx_seed_activity_integration ON seed_activity(integration_id);
CREATE INDEX idx_seed_activity_status ON seed_activity(status);
CREATE INDEX idx_seed_activity_last_seen ON seed_activity(last_seen_at DESC);
```

**Règles worker** :
- Workers appellent qBittorrent/Deluge API périodiquement et upsert cette table
- Si client torrent offline : `last_seen_at` reste à la dernière valeur, `status=unknown`
- FastAPI lit uniquement cette table — jamais d'appels directs aux clients torrent depuis les endpoints
- L'UI affiche « données à jour il y a Xs » basé sur `last_seen_at`

---

## Récapitulatif des contraintes ON DELETE

| Table | FK | ON DELETE |
|---|---|---|
| Profile | owner_id → User | CASCADE |
| Destination | owner_id → User | CASCADE |
| IntegrationAccount | owner_id → User | CASCADE |
| Release | created_by → User | RESTRICT |
| WorkflowSession | release_id → Release | CASCADE |
| WorkflowSession | profile_id → Profile | SET NULL |
| Step | session_id → WorkflowSession | CASCADE |
| Decision | session_id → WorkflowSession | CASCADE |
| Execution | session_id → WorkflowSession | CASCADE |
| ExecutionLog | execution_id → Execution | CASCADE |
| Artifact | session_id → WorkflowSession | CASCADE |
| WorkflowEvent | session_id → WorkflowSession | CASCADE |
| AuditLog | user_id → User | SET NULL |
| BatchRun | created_by → User | RESTRICT |
| BatchItem | batch_run_id → BatchRun | CASCADE |
| BatchItem | release_id → Release | RESTRICT (ne pas supprimer une release dans un batch actif) |
| BatchItem | session_id → WorkflowSession | SET NULL |
| BatchItem | profile_id → Profile | SET NULL |
| SeedActivity | release_id → Release | CASCADE |
| SeedActivity | session_id → WorkflowSession | SET NULL |
| SeedActivity | integration_id → IntegrationAccount | CASCADE |

---

## Politique de rétention

| Table | Stratégie |
|---|---|
| ExecutionLog | 30 jours ou 10 dernières sessions par release |
| EventLog | 90 jours |
| AuditLog | Indéfiniment (volume faible) |
| WorkflowEvent | Indéfiniment (volume modéré) |
| Artifact | Jamais supprimé automatiquement |
| SeedActivity | Upsert — une ligne par (release, integration, torrent_hash) |

---

## Données dérivées vs source de vérité

| Donnée | Source de vérité | Dérivé de |
|---|---|---|
| `Release.status` | Non — dénormalisé | WorkflowSession.status (latest active) |
| Durée d'une session | Non — calculé | `ended_at - started_at` |
| Nombre d'artifacts | Non — calculé | COUNT(Artifact) WHERE session_id |
| Logs d'une release | Non — agrégé | ExecutionLog via Session → Execution |
| Dernière activité | Non — calculé | MAX(WorkflowEvent.created_at) |
| Session en attente | Non — dénormalisé | `Decision WHERE status=pending AND required=true` → Session.status=waiting_input |
| `BatchRun.status` | Oui — calculé | BatchItem.status (agrégation) |
| Seed ratio / stats | Non — cache worker | SeedActivity (source live = client torrent) |
| Stale seed data | Non — calculé | `NOW() - SeedActivity.last_seen_at > threshold` |

---

## Hors scope initial (évolutions futures documentées)

- Tags / collections sur les Releases
- Scheduled releases (lancement différé)
- Partage de profils entre users (`Profile.is_shared`)
- Full-text search sur métadonnées (PostgreSQL `pg_trgm` ou SQLite FTS5)
- `imagehost` dans `IntegrationAccount.type`
- Webhooks entrants (trigger release depuis système externe)
- Historique SeedActivity (actuellement upsert — timeseries v2)
