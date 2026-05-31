# Swirrl — Functional Wireframes

> Statut : **validated v1 — product contract before implementation**
> Source : `docs/architecture/openapi-skeleton.md` (validated v1), `docs/architecture/schema.md` v4
> Objectif : définir la structure produit et le modèle d'interaction, pas le style visuel final.

---
## Conventions de lecture

```
[ Zone ]          zone de layout
< data >          donnée affichée
{action}          action utilisateur
→ GET /path       endpoint appelé
▶ SSE event       événement temps réel consommé
(v2)              hors scope v1
```

---
## Global Shell

### Layout

```
┌───────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ TOPBAR                                                                                                    │
│ [Swirrl] [Dashboard] [Release Studio] [Batch Studio] [Relay Studio] [Observe] [Settings] [⚠ N] [avatar]   │
└───────────────────────────────────────────────────────────────────────────────────────────────────────────┘
│                                                                                                           │
│  PAGE CONTENT (scroll indépendant)                                                                        │
│                                                                                                           │
└───────────────────────────────────────────────────────────────────────────────────────────────────────────┘
```

### Topbar — données et comportement

| Élément | Donnée | Endpoint | Comportement |
|---|---|---|---|
| Logo/nom | statique | — | retour Dashboard (`/`) |
| Dashboard | lien nav | — | actif si route `/` |
| Release Studio | lien nav | — | actif si route `/releases` |
| Batch Studio | lien nav | — | actif si route `/batches` |
| Relay Studio | lien nav | — | actif si route `/relay` |
| Observe | lien nav | — | actif si route `/observe` |
| Settings | lien nav | — | actif si route `/settings` |
| Badge `⚠ N` | `total` decisions pending | `GET /api/v1/decisions?status=pending` | poll toutes les 30s OU update via SSE `decision.required` ; N=0 → badge masqué |
| Avatar menu | `username` | `GET /api/v1/auth/me` (au boot) | Dropdown : « Mon compte » → Settings/Account, « Déconnexion » → POST logout |

### Connexion SSE globale

- Une connexion `GET /api/v1/observe/stream` ouverte dès login, maintenue toute la session
- Reconnexion automatique (exponential backoff) avec `Last-Event-ID`
- `execution.progress` : pas de replay après reconnexion — UI affiche barre indéterminée

### États globaux

| État | Comportement |
|---|---|
| **Chargement initial** | Skeleton topbar, pas de navigation jusqu'à `auth/me` résolu |
| **Non authentifié** | Redirect `/login` sur 401 depuis n'importe quel call |
| **SSE déconnecté** | Toast discret « Connexion temps réel perdue — reconnexion... » ; données peuvent être stales |
| **Admin** | Badge « ADMIN » visible dans avatar menu |

### Sécurité

- Cookie session posé côté serveur ; le frontend ne lit ni ne stocke le token
- Si 401 : vider le state TanStack Query + redirect login (pas de retry silencieux)

---
## 0. Dashboard (Home)

```
┌─────────────────────────────────────────────────────────────────┐
│ TOPBAR                                                          │
├──────────────────┬──────────────────┬──────────────────────────┤
│ RELEASES         │ BATCH            │ RELAY                    │
│ 3 actives        │ 1 actif          │ 2 transferts · 5 seeds   │
│ [→ Release Studio]│ [→ Batch Studio] │ [→ Relay Studio]         │
├──────────────────┴──────────────────┴──────────────────────────┤
│ DÉCISIONS EN ATTENTE                                            │
│ ⚠ 2 décisions requises                   [→ Voir decisions]    │
├─────────────────────────────────────────────────────────────────┤
│ RELEASES RÉCENTES                                               │
│ Release A  processing  Session #3 running  [→]                  │
│ Release B  completed   Session #2 done     [→]                  │
│ Release C  failed      Session #1 failed   [→]                  │
├─────────────────────────────────────────────────────────────────┤
│ BATCHS RÉCENTS                                                  │
│ Batch "Semaine 22"  running  4/10 items  [→]                    │
├─────────────────────────────────────────────────────────────────┤
│ SANTÉ SYSTÈME                                                   │
│ DB ✓   Redis ✓   Workers ✓   Erreurs récentes : 0              │
└─────────────────────────────────────────────────────────────────┘
```

**Endpoint unique** : `GET /api/v1/dashboard`

**Données affichées** :
- Compteurs releases actives, batchs actifs, relay (transferts + seeds)
- Badge décisions pending (même donnée que badge nav)
- 5 dernières releases actives ou récemment terminées
- 3 derniers batchs actifs ou récents
- Santé système (DB, Redis, workers)
- Nombre d'erreurs récentes (relay + observe)

**Temps réel** :
- ▶ `session.status_changed` → mise à jour compteur releases actives
- ▶ `decision.required` → mise à jour badge décisions

**États** :

| État | Affichage |
|---|---|
| Tout ok, rien en cours | « Aucune activité en cours. Lancez une release ou un batch. » + CTA |
| Workers down | Bannière rouge « Workers indisponibles » |
| Erreurs récentes | Badge rouge sur compteur Relay |

**Navigation** :
- Dashboard est la page d'accueil (`/`)
- Chaque section a un lien direct vers le studio concerné
- Dashboard ne remplace pas les studios — il les résume

---
## 1. Release Studio

### 1.1 Vue d'ensemble (Release List)

```
┌───────────────────────────────────────────────────────────────┐
│ RELEASE STUDIO                               [+ Nouvelle release] │
├──────────────────────────────────────────────────────────────┤
│ [Tous▾] [Status▾] [Type▾] [Recherche________________] [⟳]   │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  RELEASE CARD × N                                            │
│  ┌──────────────────────────────────────────────────────┐    │
│  │ <name>                  <media_type>   <status pill> │    │
│  │ <source_path (tronqué)>              <created_at>   │    │
│  │ <session_count> sessions · <latest_session.status>  │    │
│  └──────────────────────────────────────────────────────┘    │
│  ...                                                         │
│                                                              │
│  [← page précédente]  page 1/N  [page suivante →]           │
└───────────────────────────────────────────────────────────────┘
```

**Données affichées par card :**
- `release.name`, `release.media_type`, `release.status` (pill colorée)
- `release.source_path` tronqué à 60 chars
- `release.created_at` (relatif : "il y a 2h")
- `latest_session.status` + nombre total de sessions

**Endpoints :**
- `GET /api/v1/releases?page=&page_size=50&status=&media_type=&q=&order_by=created_at&order=desc`

**Temps réel :**
- ▶ `session.status_changed` → mise à jour de la pill status sur la card concernée sans re-fetch

**Actions utilisateur :**
- `{clic card}` → ouvre Release Detail (§ 1.2)
- `{+ Nouvelle release}` → ouvre modale Create Release (§ 1.4)
- `{filtres}` → met à jour query params URL → re-fetch
- `{⟳}` → force re-fetch (si SSE déconnecté)

**États :**

| État | Affichage |
|---|---|
| **Loading** | Skeleton 5 cards |
| **Empty (aucune release)** | Illustration + « Aucune release. Commencez par en créer une. » + bouton CTA |
| **Empty (filtres actifs)** | « Aucun résultat pour ces filtres. » + lien « Effacer les filtres » |
| **Erreur réseau** | Toast erreur + bouton retry |

**Status pills — couleurs sémantiques :**

| Status | Sens |
|---|---|
| `pending` | Gris — créée, pipeline pas encore lancé |
| `processing` | Bleu — session active |
| `seeding` | Vert clair — en cours de seed |
| `completed` | Vert — terminé avec succès |
| `failed` | Rouge — dernière session échouée |
| `archived` | Gris foncé — archivée |

**Sécurité :** chaque user voit uniquement ses propres releases ; admin voit tout (filtre implicite côté serveur).

**v2 :** multi-select pour actions bulk (archiver, supprimer), tags/collections.

---

### 1.2 Release Detail

```
┌──────────────────────────────────────────────────────────────────┐
│ ← Releases    <name>                            <status pill>    │
│               <media_type> · <source_path tronqué>              │
│               <sessions_count> sessions · <created_at>          │
│                                    [Archiver] [Supprimer] [···]  │
├──────────────────────────────────────────────────────────────────┤
│ SESSION ACTIVE ou DERNIÈRE SESSION                               │
│ ┌────────────────────────────────────────────────────────────┐   │
│ │ Session #N — <status>  Lancée il y a <durée>              │   │
│ │ Profil : <profile_name ou "(profil supprimé)">            │   │
│ │                        [Pause] [Annuler] [Voir détail →]  │   │
│ │                                                            │   │
│ │ STEP TIMELINE (condensée, 5 steps max)                     │   │
│ │ ✓ unpack  ✓ cleanmkv  ⏳ upload  ○ seed  ○ notify        │   │
│ └────────────────────────────────────────────────────────────┘   │
│                                                                  │
│ [▶ Lancer nouveau pipeline]  (si status ∉ processing)           │
│                                                                  │
├──────────────────────────────────────────────────────────────────┤
│ HISTORIQUE DES SESSIONS                                          │
│ Session #3 — completed — 2026-05-31 14:23 — 12m35s             │
│ Session #2 — failed     — 2026-05-30 09:11 — 3m12s             │
│ Session #1 — cancelled  — 2026-05-29 22:07 — 0m41s             │
└──────────────────────────────────────────────────────────────────┘
```

**Endpoints :**
- `GET /api/v1/releases/{release_id}` → release + `latest_session` + `sessions_count`
- `GET /api/v1/releases/{release_id}/sessions?page=1&page_size=10` → historique

**Temps réel :**
- ▶ `session.status_changed` → met à jour le bloc session active
- ▶ `step.status_changed` → met à jour la timeline condensée
- ▶ `decision.required` → déclenche le Decision Panel (§ 1.3) par-dessus cette vue

**Actions utilisateur :**
- `{Voir détail →}` → ouvre Session Detail (§ 1.2.1)
- `{Pause}` → `POST .../sessions/{session_id}/pause`
- `{Annuler}` → `POST .../sessions/{session_id}/cancel` (confirmation requise)
- `{▶ Lancer nouveau pipeline}` → ouvre Launch Session (§ 1.5)
- `{Archiver}` → `POST /api/v1/releases/{release_id}/archive` (confirmation si `sessions_count > 0`)
- `{Supprimer}` → `DELETE /api/v1/releases/{release_id}` (confirmation destructive obligatoire)
- `{clic session historique}` → ouvre Session Detail pour cette session

**États session active :**

| Status session | Bloc session active |
|---|---|
| `pending` | « Pipeline en attente de démarrage... » + spinner |
| `running` | Timeline + [Pause] [Annuler] |
| `waiting_input` | **Decision Panel s'ouvre immédiatement (§ 1.3)** |
| `blocked` | Banner erreur (§ 1.6) + [Annuler] |
| `paused` | « Pipeline en pause » + [Reprendre] [Annuler] |
| `cancelling` | « Annulation en cours... » (boutons désactivés) |
| `cancelled` | « Session annulée » + [▶ Relancer] |
| `completed` | « Terminé avec succès » + lien artifacts |
| `failed` | Banner échec (§ 1.6) + [▶ Relancer] |

**États release :**

| État | Affichage |
|---|---|
| **Loading** | Skeleton header + skeleton session |
| **Not found** | « Release introuvable » + lien retour liste |
| **Pas de sessions** | Bloc « Aucune session. » + [▶ Lancer pipeline] |

**Sécurité :**
- `{Annuler}` désactivé si status ∉ `{running, waiting_input, blocked, paused}`
- `{Supprimer}` désactivé si session active → `409 active_session` affiché
- Suppression : dialogue confirmation avec nom de la release à retaper

---

### 1.2.1 Session Detail (vue complète)

```
┌──────────────────────────────────────────────────────────────────┐
│ ← <release name>    Session #N — <status>     [Pause] [Annuler] │
│                     Profil : <name>  Démarré : <datetime>        │
├──────────────────────────┬───────────────────────────────────────┤
│ STEPS                    │ DETAIL STEP / LOGS / ARTIFACTS        │
│                          │                                       │
│ 1 ✓ unpack               │ (vide si aucun step sélectionné)     │
│   2.1s                   │                                       │
│ 2 ✓ hash                 │ [Step sélectionné : "upload"]         │
│   0.4s                   │                                       │
│ 3 ✓ mediainfo            │ STATUS : running  Tentative : 1       │
│   1.2s                   │ Démarré : 14:23:01                   │
│ 4 ⏳ upload — running    │                                       │
│   45%  ████████░░        │ EXECUTIONS                            │
│ 5 ○ seed                 │ #1  rclone  running                   │
│ 6 ○ notify               │ Exit: —  Durée: 34s                   │
│                          │                                       │
│ [voir artifacts]         │ LOGS (stdout/stderr)                  │
│                          │ ┌─────────────────────────────────┐  │
│                          │ │ Transferring file.mkv           │  │
│                          │ │ 45% of 12.3 GiB, 234 MiB/s     │  │
│                          │ │ ...                     [↓]     │  │
│                          │ └─────────────────────────────────┘  │
│                          │ [stdout] [stderr] [les deux]         │
├──────────────────────────┴───────────────────────────────────────┤
│ ARTIFACTS   (onglet séparé)                                      │
│  file.torrent   42 KB  [⬇ télécharger]                          │
│  mediainfo.xml  8 KB   [⬇ télécharger]                          │
│  screen01.png   180 KB [⬇ télécharger]                          │
└──────────────────────────────────────────────────────────────────┘
```

**Endpoints :**
- `GET .../sessions/{session_id}` → `WorkflowSessionDetailResponse`
- `GET .../sessions/{session_id}/steps` → liste steps
- `GET .../steps/{step_id}/executions` → executions du step sélectionné
- `GET .../executions/{execution_id}/logs?limit=200` → logs initiaux (curseur avant vers le haut)
- `GET .../sessions/{session_id}/artifacts` → liste artifacts
- `GET .../artifacts/{artifact_id}/download` → téléchargement (stream)

**Temps réel :**
- ▶ `step.status_changed` → met à jour le step dans la liste gauche
- ▶ `execution.log` → append ligne dans le panneau logs (auto-scroll si en bas)
- ▶ `execution.progress` → met à jour la barre de progression ; si non reçu après reconnexion → barre indéterminée
- ▶ `decision.required` → ouvre Decision Panel (§ 1.3)

**Logs :**
- Scroll infini vers le haut (curseur `before`) pour charger les logs plus anciens
- Auto-scroll activé si l'utilisateur est en bas ; désactivé si scroll manuel vers le haut
- Filtre `[stdout] [stderr] [les deux]`

**Step icons :**

| Status | Icône |
|---|---|
| `pending` | ○ gris |
| `running` | ⏳ bleu + barre progression |
| `waiting_input` | ⚠ orange |
| `blocked` | ⛔ rouge |
| `skipped` | ⊘ gris |
| `completed` | ✓ vert |
| `failed` | ✕ rouge |
| `cancelled` | — gris |

**Sécurité :**
- Téléchargement artifact : GET authentifié (cookie) ; server valide ownership avant de streamer
- Logs : ne jamais afficher de ligne contenant des credentials (garantie worker)

**Actions step (panneau droit) :**
- Step `failed` ou `blocked` → boutons `[Retry step]` et `[Skip step]` visibles
- `[Retry step]` désactivé si session non active ; `[Skip step]` désactivé si step `running`

**v2 :** re-run depuis un step arbitraire, comparaison entre sessions.

---

### 1.3 Decision Panel (waiting_input)

**Déclencheur :** SSE `decision.required` OU `session.status == waiting_input` au chargement.

**Présentation :** overlay plein-écran ou side-sheet large. Non-dismissible si `required=true`.

```
┌─────────────────────────────────────────────────────────────────┐
│  ⚠ ACTION REQUISE — Pipeline en attente                        │
│                                                                 │
│  <decision.prompt>                                              │
│  ex: « Quel format de sortie souhaitez-vous ? »               │
│                                                                 │
│  CONTEXTE (repliable)                                           │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │ { "codec": "H.265", "resolution": "2160p", ... }       │   │
│  │ (decision.context — JSON formaté, read-only)            │   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                 │
│  RÉPONSE                                                        │
│  Si options définies :                                          │
│   ○ MKV  ○ MP4  ○ AVI   (radio buttons)                        │
│  Si options = null :                                            │
│   [_________________________]  (champ texte libre)             │
│                                                                 │
│  [Passer]   (visible uniquement si required=false)              │
│  [Confirmer]                                                    │
└─────────────────────────────────────────────────────────────────┘
```

**Endpoints :**
- `GET .../sessions/{session_id}/decisions?status=pending` → charge la décision pending
- `POST .../decisions/{decision_id}/resolve` → `{ "outcome": { "value": "mkv" } }`
- `POST .../decisions/{decision_id}/skip` → si `required=false`

**Temps réel :**
- ▶ `session.status_changed` (status=`running`) → ferme le panel, pipeline a repris

**Payload outcome selon type :**

| Format | Condition | UI |
|---|---|---|
| `{ "value": "x" }` | `options` non null, choix unique | Radio buttons |
| `{ "value": "<texte>" }` | `options` null | Input texte libre |
| `{ "values": [...] }` | (v2) multi-select | Checkboxes |
| `{ "audio": "fr", "sub": "en" }` | (v2) mapping | Paires clé-valeur |

**États :**

| État | Comportement |
|---|---|
| `required=true` | Panel non-dismissible, fond grisé, pas d'échap |
| `required=false` | Bouton [Passer] visible |
| `expires_at` défini | Countdown affiché ; si expiré → message « Décision expirée », decision auto-skipped |
| Submission en cours | Boutons désactivés, spinner |
| `409 already_resolved` | « Cette décision a déjà été résolue » + ferme panel |
| Plusieurs décisions pending | Une à la fois, indicateur « 1/2 » |

**Sécurité :** `resolved_by` défini côté serveur depuis le cookie ; pas de champ user dans le body.

**v2 :** historique des décisions résolues dans la session (audit trail visible).

---

### 1.4 Create Release (modale)

```
┌─────────────────────────────────────────────────────────┐
│  Nouvelle release                                  [✕]  │
│                                                         │
│  Nom *                                                  │
│  [_________________________________]                    │
│                                                         │
│  Chemin source (serveur) *                              │
│  [/data/media/release-name/       ]                     │
│  Note : chemin sur le système de fichiers du serveur   │
│                                                         │
│  Type de média *                                        │
│  [Movie ▾]                                              │
│                                                         │
│  Fichier NFO (optionnel)                                │
│  [_________________________________]                    │
│                                                         │
│  Notes (optionnel)                                      │
│  [_________________________________]                    │
│                                                         │
│  ☐ Lancer le pipeline immédiatement après création     │
│    Profil : [Mon profil (défaut) ▾]                    │
│                                                         │
│                          [Annuler]  [Créer la release]  │
└─────────────────────────────────────────────────────────┘
```

**Endpoints :**
- `POST /api/v1/releases` → crée la release
- Si « Lancer immédiatement » coché : `POST /api/v1/releases/{release_id}/sessions`
- `GET /api/v1/profiles` → populer le dropdown profil (`is_default` en premier)

**Actions :**
- `{Créer la release}` → POST ; si succès → redirect vers Release Detail
- `{Annuler}` → ferme modale sans effet

**Validation Zod (client) :**
- `name` : non vide
- `source_path` : non vide
- `media_type` : requis

**États :**

| État | Comportement |
|---|---|
| Soumission en cours | Bouton désactivé + spinner |
| `422 no_profile` | Toast « Aucun profil par défaut. Configurez un profil dans Settings. » |
| Erreur serveur | Toast erreur, modale reste ouverte |

**v2 :** import batch, détection automatique du `media_type` depuis le nom.

---

### 1.5 Launch Session (modale)

```
┌──────────────────────────────────────────────┐
│  Lancer le pipeline                    [✕]   │
│                                              │
│  Release : <name>                            │
│                                              │
│  Profil *                                    │
│  [Mon profil (défaut) ▾]                    │
│  <description du profil sélectionné>        │
│  <N steps configurés>                        │
│                                              │
│  Une nouvelle session sera créée.            │
│  L'historique des sessions précédentes       │
│  est conservé.                               │
│                                              │
│                    [Annuler]  [▶ Lancer]    │
└──────────────────────────────────────────────┘
```

**Endpoints :**
- `GET /api/v1/profiles` → liste des profils de l'utilisateur
- `POST /api/v1/releases/{release_id}/sessions` → `{ "profile_id": "uuid" }`

**États :**

| État | Comportement |
|---|---|
| `409 active_session` | Toast « Une session est déjà active sur cette release » |
| `422 no_profile` | Message inline + lien Settings |
| Aucun profil disponible | Dropdown vide + message |

---

### 1.6 États bloquants de session

#### `blocked` (erreur non-fatale)

```
┌────────────────────────────────────────────────────────────┐
│  ⛔ Pipeline bloqué                                        │
│                                                            │
│  <session.error_message>                                   │
│  Step bloqué : <module_key>                               │
│  <step.error_message>                                      │
│                                                            │
│  [Voir les logs]  [Retry step]  [Skip step]  [Annuler le pipeline] │
└────────────────────────────────────────────────────────────┘
```

**Règles des actions step :**
- `[Retry step]` → `POST .../steps/{step_id}/retry` — disponible si step `failed` ou `blocked`
- `[Skip step]` → `POST .../steps/{step_id}/skip` — disponible si step non `running` (arrêter/cancel d'abord si running)
- `[Annuler le pipeline]` → `POST .../sessions/{session_id}/cancel` (confirmation requise)

#### `failed` (échec terminal)

```
┌────────────────────────────────────────────────────────────┐
│  ✕ Pipeline échoué                                         │
│                                                            │
│  <session.error_message>                                   │
│  Durée : <ended_at - started_at>                           │
│                                                            │
│  [Voir les logs]   [▶ Relancer avec ce profil]            │
└────────────────────────────────────────────────────────────┘
```

`{▶ Relancer avec ce profil}` → ouvre Launch Session (§ 1.5) pré-rempli avec le `profile_id` de la session échouée.

---
## 2. Batch Studio

### 2.1 Vue d'ensemble (Batch List)

```
┌──────────────────────────────────────────────────────────────────┐
│ BATCH STUDIO                                    [+ Nouveau batch] │
├──────────────────────────────────────────────────────────────────┤
│ [Status▾]  [Recherche________________]                           │
├──────────────────────────────────────────────────────────────────┤
│ BATCH CARD × N                                                   │
│ ┌────────────────────────────────────────────────────────────┐   │
│ │ <name>                          <status pill>  <created_at>│   │
│ │ <items_completed>/<items_total> items · <on_item_failure>  │   │
│ │ [████████░░ 40%]                                           │   │
│ └────────────────────────────────────────────────────────────┘   │
│ ...                                                              │
└──────────────────────────────────────────────────────────────────┘
```

**Endpoint** : `GET /api/v1/batches?page=&page_size=20&status=`

**Temps réel** : ▶ SSE `session.status_changed` → recalcul progression des items

**Actions** :
- `{clic card}` → Batch Detail (§ 2.2)
- `{+ Nouveau batch}` → Create Batch (§ 2.3)

---

### 2.2 Batch Detail

```
┌──────────────────────────────────────────────────────────────────┐
│ ← Batches   <name>                              <status pill>    │
│             <items_completed>/<items_total>  [Pause] [Annuler]  │
├──────────────────────────────────────────────────────────────────┤
│ [████████████░░░░ 60%]  6/10 items terminés                     │
│ Profil commun : <profile_name>  · on_item_failure: continue     │
├──────────────────────────────────────────────────────────────────┤
│ ITEMS                                                            │
│ #1  Release A  ✓ completed   12m  [→ session]                   │
│ #2  Release B  ✓ completed   8m   [→ session]                   │
│ #3  Release C  ⏳ running    4m   [→ session] [voir logs]       │
│ #4  Release D  ⚠ waiting    —    [→ résoudre décision]         │
│ #5  Release E  ○ pending    —                                   │
│ #6  Release F  ✕ failed     2m   [Retry] [Skip] [→ session]    │
│ ...                                                              │
├──────────────────────────────────────────────────────────────────┤
│ HISTORIQUE EVENTS BATCH                                          │
│ 14:23  item #3 step upload started                              │
│ 14:20  item #2 completed                                        │
└──────────────────────────────────────────────────────────────────┘
```

**Endpoints** :
- `GET /api/v1/batches/{batch_id}` → `BatchRunDetailResponse`
- `GET /api/v1/batches/{batch_id}/items` → liste items

**Actions** :
- `[Pause]` → `POST .../batches/{batch_id}/pause`
- `[Annuler]` → `POST .../batches/{batch_id}/cancel` (confirmation)
- `[→ session]` → Session Detail de la release concernée
- `[→ résoudre décision]` → Decision Panel
- `[Retry]` → `POST .../items/{item_id}/retry` (item `failed` uniquement)
- `[Skip]` → `POST .../items/{item_id}/skip` (item non `running`/`completed`)

**Temps réel** :
- ▶ `session.status_changed` → mise à jour status item
- ▶ `step.status_changed` → mise à jour step courant item
- ▶ `decision.required` → badge ⚠ sur l'item concerné

**Status pills items** :

| Status | Icône |
|---|---|
| `pending` | ○ gris |
| `waiting` | ⏸ gris clair |
| `running` | ⏳ bleu |
| `completed` | ✓ vert |
| `failed` | ✕ rouge |
| `skipped` | ⊘ gris |
| `cancelled` | — gris |

---

### 2.3 Create Batch (modale ou page)

```
┌──────────────────────────────────────────────────────────────────┐
│ Nouveau batch                                              [✕]   │
├──────────────────────────────────────────────────────────────────┤
│ Nom *          [Semaine 22 — HD releases___________]             │
│ Description    [optionnel____________________]                   │
│ Profil commun  [Mon profil HD (défaut) ▾]                        │
│ Si item échoue [continuer ▾]  (stop / skip / continue)          │
│ Parallélisme   [1 ▾]  (1 = séquentiel)                         │
├──────────────────────────────────────────────────────────────────┤
│ RELEASES À TRAITER                                               │
│ ┌──────────────────────────────────────────────────────────┐    │
│ │ #1  Release A  [profil: commun ▾]  [✕ retirer]          │    │
│ │ #2  Release B  [profil: commun ▾]  [✕ retirer]          │    │
│ │ #3  Release C  [profil: Archive▾]  [✕ retirer]          │    │
│ └──────────────────────────────────────────────────────────┘    │
│ [+ Ajouter une release]                                          │
├──────────────────────────────────────────────────────────────────┤
│                              [Annuler]  [Créer et démarrer]     │
└──────────────────────────────────────────────────────────────────┘
```

**Endpoint** : `POST /api/v1/batches`

**Comportement** :
- Chaque item peut surcharger le profil commun (`profile_id` par item)
- `[+ Ajouter une release]` → picker sur `GET /api/v1/releases?status=pending`
- `[Créer et démarrer]` → POST batches puis POST `.../start`

**Validation Zod** :
- `name` non vide
- Au moins 1 item
- Pas de doublon de `release_id`

---
## 3. Relay Studio

### 3.1 Overview

```
┌──────────────────────────────────────────────────────────────────┐
│ RELAY STUDIO                                                     │
├────────────────────────────────────────────────────────────────┤
│ [Overview] [Transfers] [Uploads] [Seeding / Clients] [⚠ Errors] │
├──────────────────────────────────────────────────────────────────┤
│ SUMMARY BAR                                                      │
│  Transferts actifs : 2   Uploads actifs : 1   Seeds actifs : 5  │
│  Erreurs : ⚠ 1           Données stale : 0                       │
├────────────────────┬─────────────────────┬───────────────────────┤
│ TRANSFERTS ACTIFS  │ SEEDS               │ CLIENTS               │
│                    │                     │                        │
│ Release A          │ Release A  ratio 1.2│ qBit "Seedbox1" ✓     │
│ rclone upload      │ Release B  ratio 0.8│ qBit "Seedbox2" ✗ err │
│ ████░░  67%        │ Release C  seeding  │                        │
│ [→ release]        │ ...                 │ [Tester]               │
└────────────────────┴─────────────────────┴───────────────────────┘
```

**Endpoints** :
- `GET /api/v1/relay/overview` → compteurs
- `GET /api/v1/relay/transfers?status=running` → transferts actifs
- `GET /api/v1/relay/seeds?status=seeding` → seeds actifs

**Temps réel** :
- ▶ `execution.progress` → mise à jour barres transfert
- ▶ `session.status_changed` → mise à jour statuts

---

### 3.2 Onglet Transfers

```
┌──────────────────────────────────────────────────────────────────┐
│ [Status▾ : running]  [Release▾]                                  │
├──────────────────────────────────────────────────────────────────┤
│ Release A · Session #3 · Step "upload"                          │
│ rclone copy → seedbox:releases/  ████████░░ 78%  234 MiB/s     │
│ Démarré il y a 4m                              [→ session]       │
│                                                                  │
│ Release B · Session #1 · Step "archive"                         │
│ rclone copy → archive:2024/       ██░░░░░░░░ 20%  89 MiB/s     │
│ Démarré il y a 1m                              [→ session]       │
└──────────────────────────────────────────────────────────────────┘
```

**Endpoint** : `GET /api/v1/relay/transfers?status=running|completed|failed&page=`

---

### 3.3 Onglet Seeding / Clients

```
┌──────────────────────────────────────────────────────────────────┐
│ [Client▾]  [Status▾]  [Stale▾]            [⟳ Sync manuel]      │
├────────────────────────────────────────────────────────────────┤
│ Release A   qBit Seedbox1  seeding  ratio: 2.4  ↑ 45 GB       │
│ Release B   qBit Seedbox1  seeding  ratio: 0.8  ↑ 8 GB        │
│ Release C   qBit Seedbox2  error    ⚠ tracker unreachable [→]  │
│ Release D   Deluge1        stopped  ratio: 1.1                 │
│                                                                  │
│ Données à jour : il y a 2 min   [⟳ Sync manuel]                │
└──────────────────────────────────────────────────────────────────┘
```

**Endpoints** :
- `GET /api/v1/relay/seeds?integration_id=&status=&stale=`
- `POST /api/v1/relay/seeds/sync` → 202 + `sync_id`
- `GET /api/v1/relay/sync-status/{sync_id}` → résultat

**Comportement stale** :
- `stale=true` → ligne grisée + « données à jour il y a Xm »
- Si client offline → toutes ses lignes en `unknown` + badge stale

---

### 3.4 Onglet Errors / Attention needed

```
┌──────────────────────────────────────────────────────────────────┐
│ [Type▾ : all]                                                    │
├──────────────────────────────────────────────────────────────────┤
│ ⚠ seed    Release C · Seedbox2 · tracker unreachable  [→]       │
│ ✕ transfer Release F · upload échoué · exit code 1   [→ logs]   │
└──────────────────────────────────────────────────────────────────┘
```

**Endpoint** : `GET /api/v1/relay/errors?type=seed|transfer|upload`

---
## 4. Observe

### 4.1 Vue principale

```
┌───────────────────────────────────────────────────────────────┐
│ OBSERVE                                                       │
├──────────────────────────────────────────────────────────────┤
│ SUMMARY BAR                                                   │
│  Sessions actives : 2    En attente décision : 1    Échecs (24h) : 0  │
├────────────────────────────────┬─────────────────────────────┤
│ SESSIONS ACTIVES               │ FLUX D'ÉVÉNEMENTS            │
│                                │                              │
│ <release_name>                 │ 14:23:12  upload started     │
│ ████████░░ 45%  waiting_input  │ 14:22:59  hash completed     │
│ Step : upload · rclone         │ 14:22:44  mediainfo ok       │
│ [→ voir]  [→ résoudre ⚠]      │ 14:20:01  session started    │
│                                │ ...                          │
│ <release_name>                 │ [Charger plus]               │
│ ██████████ running             │                              │
│ Step : cleanmkv                │ Filtres :                    │
│ [→ voir]                       │ [Toutes sessions▾]           │
│                                │ [Tous types▾]                │
├────────────────────────────────┴─────────────────────────────┤
│ [Sessions actives] [Historique] [Événements système*] [Audit*] │
│ (* admin uniquement)                                          │
└───────────────────────────────────────────────────────────────┘
```

---

### 4.2 Summary Bar

**Données :**
- « Sessions actives » : count des releases en status `processing` — via `GET /api/v1/releases?status=processing` total
- « En attente décision » : `GET /api/v1/decisions?status=pending` → `total` (même donnée que badge nav)
- « Échecs (24h) » : (v2) nécessite filtre `since` ou endpoint stats dédié

**Temps réel :**
- ▶ `session.status_changed`, `decision.required` → met à jour les compteurs

---

### 4.3 Sessions Actives

**Données par card :**
- `release.name` (lien vers Release Detail)
- `session.status` pill
- Barre de progression (% depuis `execution.progress`, indéterminée si SSE perdu)
- Step courant : `step.module_key` + `execution.tool`
- Si `waiting_input` : lien « → résoudre » → ouvre Decision Panel (§ 1.3)

**Endpoints :**
- `GET /api/v1/releases?status=processing` → releases avec `latest_session`

**Temps réel :**
- ▶ `session.status_changed` → mise à jour ou retrait de la card si terminal
- ▶ `step.status_changed` → mise à jour du step courant
- ▶ `execution.progress` → barre de progression
- ▶ `decision.required` → pill `waiting_input` + lien résoudre

**États :**

| État | Affichage |
|---|---|
| Aucune session active | « Aucun pipeline en cours. » + lien Release Studio |
| SSE déconnecté | Barre indéterminée + timestamp dernière mise à jour |

---

### 4.4 Flux d'Événements (WorkflowEvents)

**Données par ligne :**
- `workflow_event.created_at` (heure)
- `workflow_event.event_type`
- `workflow_event.session_id` → lien release associée
- `workflow_event.payload` (résumé lisible, pas le JSON brut complet)

**Endpoints :**
- `GET .../sessions/{session_id}/events?limit=50` → par session sélectionnée
- Curseur : `?before=<uuid>&limit=50`

**Note v1 :** pas d'endpoint global `GET /api/v1/observe/workflow-events`. En v1, flux = sessions actives via SSE. L'affichage REST est par session.

**Temps réel :**
- ▶ tous les events SSE → prepend en haut du flux

**Actions :**
- `{Charger plus}` → curseur before
- `[Toutes sessions▾]` → filtre sur release/session spécifique
- `[Tous types▾]` → filtre `event_type`

---

### 4.5 Onglet Historique

```
┌────────────────────────────────────────────────────────────┐
│ [Status▾] [Release▾] [Du____ Au____]                      │
├────────────────────────────────────────────────────────────┤
│ Release A  Session #3  completed  31/05 14:23  12m35s  [→] │
│ Release B  Session #1  failed     31/05 09:11   3m12s  [→] │
│ Release A  Session #2  cancelled  30/05 22:07   0m41s  [→] │
│ ...                              [← page]  1/N  [page →]   │
└────────────────────────────────────────────────────────────┘
```

**Note v1 :** agrégation côté client depuis `GET /api/v1/releases` + `latest_session`. Vue cross-sessions nécessite un endpoint dédié (v2).

**v2 :** endpoint `GET /api/v1/sessions?status=&release_id=&since=` global.

---

### 4.6 Onglet Événements Système (admin only)

```
┌────────────────────────────────────────────────────────────┐
│ [Level▾] [Source▾] [Depuis____]                           │
├─────────────┬──────────────────────────────────────────────┤
│ timestamp   │ LEVEL    MESSAGE                             │
│ 14:23:12    │ ERROR    [api] Worker timeout session abc    │
│ 14:22:59    │ INFO     [prefect] Flow run completed        │
│ 14:20:01    │ WARNING  [redis] Reconnect after 3s          │
└─────────────┴──────────────────────────────────────────────┘
```

**Endpoint :** `GET /api/v1/observe/events?level=&source=&before=&limit=100`
**Auth :** admin uniquement — onglet masqué si `user.is_admin=false`

---

### 4.7 Onglet Audit (admin only)

```
┌────────────────────────────────────────────────────────────┐
│ [User▾] [Action▾] [Entité▾]                               │
├──────────────┬──────────────────────┬──────────────────────┤
│ utilisateur  │ action               │ entité               │
│ alice        │ session_created      │ Release / abc123     │
│ alice        │ decision_resolved    │ Decision / def456    │
│ admin        │ profile_deleted      │ Profile / ghi789     │
└──────────────┴──────────────────────┴──────────────────────┘
```

**Endpoint :** `GET /api/v1/observe/audit?user_id=&action=&entity_type=&before=&limit=100`
**Auth :** admin uniquement

**v2 :** export CSV.

---
## 5. Settings / Profiles

### 5.1 Structure générale

```
┌─────────────────────────────────────────────────────────────────┐
│ SETTINGS                                                        │
├─────────────────────┬───────────────────────────────────────────┤
│ NAVIGATION LATÉRALE │ CONTENU SECTION                           │
│                     │                                           │
│ Mon compte          │ (section sélectionnée)                    │
│ Profils             │                                           │
│ Destinations        │                                           │
│ Intégrations        │                                           │
│ ─────────────       │                                           │
│ Utilisateurs *      │                                           │
│   (* admin)         │                                           │
└─────────────────────┴───────────────────────────────────────────┘
```

Route : `/settings/:section`. Section par défaut : `account`.

---

### 5.2 Section — Mon compte

```
┌──────────────────────────────────────────────┐
│ Mon compte                                   │
├──────────────────────────────────────────────┤
│ Nom d'utilisateur                            │
│ [alice_________________]                    │
│                                              │
│ Email                                        │
│ [alice@example.com_____]                    │
│                                              │
│              [Enregistrer les modifications] │
├──────────────────────────────────────────────┤
│ Changer le mot de passe                      │
│                                              │
│ Mot de passe actuel                          │
│ [••••••••••••••]                            │
│                                              │
│ Nouveau mot de passe                         │
│ [••••••••••••••]                            │
│                                              │
│                    [Changer le mot de passe] │
└──────────────────────────────────────────────┘
```

**Endpoint :** `PATCH /api/v1/users/me`

**Validation Zod (client) :**
- `username` : min 2 chars, max 50, pas d'espaces
- `email` : format email valide ou vide
- `new_password` : min 8 chars

**États :**

| État | Comportement |
|---|---|
| `409 username_taken` | Inline error sous le champ username |
| `401 wrong_password` | Inline error « Mot de passe actuel incorrect » |
| Succès | Toast « Modifications enregistrées » |

---

### 5.3 Section — Profils

#### Liste

```
┌──────────────────────────────────────────────────────────────────┐
│ Profils                                         [+ Nouveau profil] │
├──────────────────────────────────────────────────────────────────┤
│ ┌────────────────────────────────────────────────────────────┐   │
│ │ ★ Mon profil HD (défaut)     4 steps      [Modifier] [⋯]  │   │
│ └────────────────────────────────────────────────────────────┘   │
│ ┌────────────────────────────────────────────────────────────┐   │
│ │   Archive légère             2 steps      [Modifier] [⋯]  │   │
│ └────────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────────┘
```

**Endpoint :** `GET /api/v1/profiles`

**Actions `[⋯]` :** Définir par défaut (`POST .../set-default`), Supprimer (`DELETE`)

#### Éditeur profil

```
┌──────────────────────────────────────────────────────────────────┐
│ ← Profils    Modifier "Mon profil HD"        [Définir par défaut] │
├──────────────────────────────────────────────────────────────────┤
│ Nom *          [Mon profil HD_______________]                    │
│ Description    [Workflow HD complet : unpack → cleanmkv → seed] │
├──────────────────────────────────────────────────────────────────┤
│ ÉTAPES DU PIPELINE                                               │
│ ┌──────────────────────────────────────────────────────────┐    │
│ │ 1  unpack     [✓ activé]  [on_failure: stop ▾]  [décision: non▾] │
│ │ 2  hash       [✓ activé]  [stop ▾]  [non▾]               │
│ │ 3  mediainfo  [✓ activé]  [skip ▾]  [non▾]               │
│ │ 4  cleanmkv   [✓ activé]  [stop ▾]  [oui▾]   [config ▾] │
│ │ 5  upload     [✓ activé]  [stop ▾]  [non▾]               │
│ │ 6  seed       [✓ activé]  [stop ▾]  [non▾]               │
│ └──────────────────────────────────────────────────────────┘    │
│ (v2 : drag-and-drop ordre, ajout/suppression de steps)          │
├──────────────────────────────────────────────────────────────────┤
│ NOTIFICATIONS                                                    │
│ Session terminée   [Mon Discord ▾]                               │
│ Session échouée    [Mon Discord ▾]                               │
│ Décision requise   [aucun ▾]                                     │
├──────────────────────────────────────────────────────────────────┤
│                        [Supprimer]  [Enregistrer]                │
└──────────────────────────────────────────────────────────────────┘
```

**Endpoints :**
- `GET /api/v1/profiles/{profile_id}` → chargement
- `POST /api/v1/profiles` / `PATCH /api/v1/profiles/{profile_id}` → save
- `DELETE /api/v1/profiles/{profile_id}` → suppression (confirmation)
- `POST /api/v1/profiles/{profile_id}/set-default`
- `GET /api/v1/integrations?type=notification` → dropdowns notifications
- `GET /api/v1/modules` → catalogue modules (labels, catégories, config_schema, requires_decision, experimental)
- `GET /api/v1/modules/{module_key}` → config_schema complet au clic sur [config ▾]

**Section Étapes (v1) :**
- Liste des modules chargée depuis `GET /api/v1/modules` — jamais hardcodée côté frontend
- Affichage par catégorie (unpack, media_processing, transfer...) avec labels du catalogue
- Champs par step : `enabled` toggle, `on_failure` (stop/skip/continue), `requires_decision` toggle (pré-rempli depuis `module.requires_decision`)
- `config` par step : expand → formulaire généré depuis `module.config_schema` (JSON Schema) — JSON brut en fallback si schema absent
- `retry_policy` : champs numériques (`max_attempts`, `backoff_seconds` comma-separated)
- Modules `experimental=true` : badge « expérimental » affiché

**Section Notifications :**
- Dropdowns remplis avec les IntegrationAccounts de type `notification` de l'utilisateur
- Stocke les IDs dans `notification_config.on_session_completed` etc.
- Pas d'URI visible (config write-only dans l'integration account)

**États :**

| État | Comportement |
|---|---|
| Aucun profil | Message + [+ Créer mon premier profil] |
| Suppression profil par défaut | Avertissement + confirmation |
| Suppression profil avec sessions | Autorisée ; avertissement « Les sessions existantes conservent leur snapshot » |
| `409 name_taken` | Inline error champ Nom |

**v2 :** import/export JSON, profil partagé (`is_shared`), step builder drag-and-drop.

---

### 5.4 Section — Destinations

#### Liste

```
┌──────────────────────────────────────────────────────────────────┐
│ Destinations                               [+ Nouvelle destination] │
├──────────────────────────────────────────────────────────────────┤
│ Seedbox SFTP        sftp   actif    [Tester] [⋯]                │
│ Archive S3          s3     actif    [Tester] [⋯]                │
└──────────────────────────────────────────────────────────────────┘
```

#### Modale création/édition

```
┌────────────────────────────────────────────────┐
│ Nouvelle destination                     [✕]   │
│                                                │
│ Nom *         [Seedbox principale___]          │
│ Type *        [sftp ▾]                         │
│ Remote rclone [seedbox_______________]          │
│ Chemin base * [/data/complete/________]         │
│ Actif         [✓]                              │
│                                                │
│              [Annuler]  [Enregistrer]          │
└────────────────────────────────────────────────┘
```

**Endpoints :**
- `GET /api/v1/destinations`, `POST`, `PATCH .../destinations/{id}`, `DELETE`
- `POST /api/v1/destinations/{id}/test` → `202 { test_id, status: "pending" }`
- `GET /api/v1/destination-tests/{test_id}` → poll résultat (`pending | ok | failed`)

**Comportement bouton "Tester" :**
1. `POST .../test` → 202, bouton passe en spinner « Test en cours... »
2. Poll `GET .../destination-tests/{test_id}` toutes les 2s
3. Résultat affiché : `ok` → ✓ vert, `failed` → ✕ rouge + message générique

**Résultat test :**
- Succès : toast vert « Connexion réussie »
- Échec : toast rouge + message générique (jamais de credentials dans le message)

**Note :** credentials rclone non stockés en DB. Pas de champ credentials dans le formulaire. Le test valide l'accessibilité du remote via la config rclone montée en volume.

---

### 5.5 Section — Intégrations

#### Liste

```
┌──────────────────────────────────────────────────────────────────┐
│ Intégrations                                 [+ Nouvelle intégration] │
├──────────────────────────────────────────────────────────────────┤
│ [Tous▾]                                                          │
│ qBittorrent local   qbittorrent   actif   ✓ testé (13h)  [Tester] [⋯] │
│ Mon Discord         notification  actif   — (jamais)     [Tester] [⋯] │
└──────────────────────────────────────────────────────────────────┘
```

#### Modale création

```
┌────────────────────────────────────────────────┐
│ Nouvelle intégration                     [✕]   │
│                                                │
│ Nom *    [Mon qBittorrent_______________]       │
│ Type *   [qbittorrent ▾]                       │
│                                                │
│ — Configuration (chiffrée côté serveur) ——    │
│ Hôte *   [192.168.1.10_________________]       │
│ Port *   [8080___]                             │
│ Login *  [admin__________________________]     │
│ Mot de passe * [••••••••••••••]               │
│                                                │
│  Ces informations sont chiffrées (AES-256).   │
│  Elles ne seront jamais affichées à nouveau.  │
│                                                │
│              [Annuler]  [Enregistrer]          │
└────────────────────────────────────────────────┘
```

#### Modale édition (config write-only)

```
┌────────────────────────────────────────────────┐
│ Modifier "Mon qBittorrent"               [✕]   │
│                                                │
│ Nom *    [Mon qBittorrent_______________]       │
│ Actif    [✓]                                   │
│                                                │
│ ☐ Mettre à jour les identifiants de connexion │
│   (si coché → formulaire config apparaît)      │
│                                                │
│              [Annuler]  [Enregistrer]          │
└────────────────────────────────────────────────┘
```

**Endpoints :**
- `GET /api/v1/integrations?type=`, `POST`, `PATCH .../integrations/{id}`, `DELETE`
- `POST /api/v1/integrations/{id}/test` → `202 { test_id, status: "pending" }`
- `GET /api/v1/integration-tests/{test_id}` → poll résultat (`pending | ok | failed`)

**Comportement bouton "Tester" :**
1. `POST .../test` → 202, bouton passe en spinner « Test en cours... »
2. Poll `GET .../integration-tests/{test_id}` toutes les 2s
3. Résultat : `ok` → ✓ vert, `failed` → ✕ rouge + message générique (jamais de credentials dans le message)

**Champs config par type :**

| Type | Champs formulaire |
|---|---|
| `qbittorrent` / `deluge` | Hôte, Port, Login, Mot de passe |
| `tracker` | Nom, Announce URL, API key, Passkey |
| `notification` | URI apprise (ex: `discord://webhook_id/token`) |

**Affichage `last_test_ok` :**
- `true` → « ✓ testé (il y a 13h) » vert
- `false` → « ✕ échec (il y a 2h) » rouge
- `null` → « — (jamais testé) » gris

**Sécurité critique :**
- Aucune valeur de config pré-remplie dans le formulaire d'édition
- Message explicite « Ces informations ne sont jamais affichées à nouveau »
- En mode édition : checkbox opt-in pour modifier la config (intentionnel — évite les resets accidentels)
- Ne jamais logger ou afficher l'URI notification ni les credentials

**États :**

| État | Comportement |
|---|---|
| Test en cours | Bouton désactivé + spinner (I/O worker, 3-5s) |
| `422` config invalide | Erreurs inline sur les champs |
| Intégration supprimée référencée dans un profil | Profil affiche « (intégration supprimée) » dans les dropdowns notification |

---

### 5.6 Section — Utilisateurs (admin only)

```
┌──────────────────────────────────────────────────────────────────┐
│ Utilisateurs                                [+ Créer utilisateur] │
├──────────────────────────────────────────────────────────────────┤
│ alice    alice@ex.com   ADMIN   actif    connecté il y a 2h  [⋯] │
│ bob      bob@ex.com     user    actif    connecté il y a 1j  [⋯] │
│ carol    —              user    inactif  jamais connecté     [⋯] │
└──────────────────────────────────────────────────────────────────┘
```

**Données :** `username`, `email`, `is_admin`, `is_active`, `last_login_at`

**Endpoints :** `GET /api/v1/users`, `POST`, `PATCH .../users/{id}`, `DELETE`

**Actions `[⋯]` :** Désactiver/Activer, Promouvoir admin/Rétrograder, Supprimer

**Règles :**
- `{Supprimer}` désactivé si l'utilisateur a des releases (`409 has_releases`)
- `{Supprimer}` désactivé si dernier admin (`409 cannot_delete_last_admin`)
- Un admin ne peut pas agir sur lui-même via ce tableau (utiliser Mon compte)
- Tab masqué et endpoint retourne `403` si `user.is_admin=false`

**v2 :** invitation par email, désactivation par inactivité, OIDC via Authelia.

---
## 6. Écrans hors-session

### 6.1 Login

```
┌────────────────────────────────────────────┐
│                                            │
│            Swirrl                          │
│                                            │
│  Nom d'utilisateur                         │
│  [_______________________________]         │
│                                            │
│  Mot de passe                              │
│  [_______________________________]         │
│                                            │
│                  [Se connecter]            │
│                                            │
└────────────────────────────────────────────┘
```

**Endpoint :** `POST /api/v1/auth/login`

**États :**

| État | Comportement |
|---|---|
| `401 invalid_credentials` | « Identifiants incorrects » (pas de distinction username/password) |
| `403 account_inactive` | « Ce compte est désactivé. Contactez un administrateur. » |
| Loading | Bouton désactivé + spinner |

**Si `GET /api/v1/setup/status` → `setup_required=true` :** redirect Setup au lieu de Login.

---

### 6.2 First-User Setup

```
┌────────────────────────────────────────────┐
│                                            │
│  Bienvenue sur Swirrl                      │
│  Créez le compte administrateur            │
│                                            │
│  Nom d'utilisateur *                       │
│  [_______________________________]         │
│                                            │
│  Mot de passe *                            │
│  [_______________________________]         │
│                                            │
│  Email (optionnel)                         │
│  [_______________________________]         │
│                                            │
│                    [Créer le compte]       │
│                                            │
└────────────────────────────────────────────┘
```

**Endpoint :** `POST /api/v1/setup/init`
- `409 already_initialized` → redirect Login

---
## Synthèse — Endpoints par écran

| Écran | Endpoints principaux | SSE |
|---|---|---|
| Dashboard | `GET /dashboard` | `session.status_changed`, `decision.required` |
| Batch Studio | `GET /batches`, `GET /batches/{id}`, `GET .../items`, `POST .../start/cancel/pause`, `POST .../items/{id}/retry`, `POST .../items/{id}/skip` | `session.*`, `step.*`, `decision.required` |
| Relay Studio | `GET /relay/overview`, `GET /relay/transfers`, `GET /relay/seeds`, `GET /relay/errors`, `POST /relay/seeds/sync` | `execution.progress`, `session.status_changed` |
| Release List | `GET /releases` | `session.status_changed` |
| Release Detail | `GET /releases/{id}`, `GET .../sessions` | `session.*`, `step.*`, `decision.required` |
| Session Detail | `GET .../sessions/{id}`, `GET .../steps`, `GET .../executions`, `GET .../logs`, `GET .../artifacts` | `step.status_changed`, `execution.log`, `execution.progress` |
| Decision Panel | `GET .../decisions?status=pending`, `POST .../resolve`, `POST .../skip` | `session.status_changed` |
| Create Release | `POST /releases`, `GET /profiles` | — |
| Launch Session | `POST .../sessions`, `GET /profiles` | — |
| Observe Main | `GET /releases?status=processing`, `GET /decisions` | tous events |
| Observe Events | `GET .../sessions/{id}/events` | events SSE |
| Observe System | `GET /observe/events` (admin) | — |
| Observe Audit | `GET /observe/audit` (admin) | — |
| Settings Account | `GET /auth/me`, `PATCH /users/me` | — |
| Settings Profiles | `GET /profiles`, `POST/PATCH/DELETE .../profiles/{id}`, `POST .../set-default`, `GET /integrations?type=notification`, `GET /modules`, `GET /modules/{key}` | — |
| Settings Destinations | `GET /destinations`, `POST/PATCH/DELETE .../destinations/{id}`, `POST .../test` (202), `GET /destination-tests/{test_id}` | — |
| Settings Integrations | `GET /integrations`, `POST/PATCH/DELETE .../integrations/{id}`, `POST .../test` (202), `GET /integration-tests/{test_id}` | — |
| Settings Users | `GET /users`, `POST/PATCH/DELETE .../users/{id}` (admin) | — |
| Login | `POST /auth/login` | — |
| Setup | `GET /setup/status`, `POST /setup/init` | — |

---
## Synthèse navigation

```
/                    → Dashboard
/releases            → Release Studio (liste)
/releases/:id        → Release Detail
/releases/:id/sessions/:sid → Session Detail
/batches             → Batch Studio (liste)
/batches/:id         → Batch Detail
/relay               → Relay Studio (overview)
/relay/transfers     → Onglet Transfers
/relay/seeding       → Onglet Seeding / Clients
/relay/errors        → Onglet Errors
/observe             → Observe (sessions actives)
/observe/events      → Observe Événements
/observe/system      → Observe Système (admin)
/observe/audit       → Observe Audit (admin)
/settings            → Settings Account
/settings/profiles   → Settings Profiles
/settings/destinations → Settings Destinations
/settings/integrations → Settings Integrations
/settings/users      → Settings Users (admin)
/login               → Login
/setup               → First-user setup
```

---
## Limites v1 / reports v2

1. **Observe — flux d'événements global :** pas d'endpoint `GET /api/v1/observe/workflow-events` cross-sessions en v1. En v1, flux = events SSE + consultation par session. Endpoint global dédié documenté pour v2.

2. **Progression % après reconnexion SSE :** `execution.progress` volatile (Redis), non garanti. UI affiche barre indéterminée après reconnexion. Comportement documenté et accepté.

3. **steps_config — form builder v1 :** les champs `config` par step sont générés depuis `module.config_schema` (JSON Schema via `GET /api/v1/modules/{key}`). JSON brut en fallback si schema absent. Step builder drag-and-drop (ajout/suppression d'ordre) reporté en v2.

4. **Sessions historique cross-releases dans Observe :** nécessite un endpoint dédié (v2). En v1, l'onglet Historique est limité aux releases de l'utilisateur avec leur `latest_session`.
