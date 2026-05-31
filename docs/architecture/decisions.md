# Swirrl — Architecture Decision Records

Toutes les décisions structurantes prises avant le début du code.
Format : contexte → décision → justification → conséquences.

---

## ADR-001 — SPA React/Vite plutôt que meta-framework

**Contexte** : Choix entre Next.js/Remix/SvelteKit et une SPA pure.

**Décision** : React + Vite, SPA pure, backend FastAPI séparé.

**Justification** : Swirrl est un dashboard opératoire self-hosted sans enjeu SEO. Les meta-frameworks apportent SSR, loaders/actions, hooks serveur — aucune valeur pour ce cas. La séparation UI/API est plus claire avec une SPA.

**Conséquences** : Pas de rendu serveur, pas de route handlers framework. Tout passe par l'API FastAPI.

---

## ADR-002 — TanStack Router plutôt que React Router

**Contexte** : Choix du routeur React.

**Décision** : TanStack Router.

**Justification** : Search params typés et validés par schéma, route context, intégration native avec TanStack Query. Critique pour un dashboard dense en filtres, états d'écran et URL-driven navigation.

**Conséquences** : File-based routing recommandé, types de routes générés automatiquement.

---

## ADR-003 — openapi-typescript comme contrat API

**Contexte** : Risque de divergence entre types frontend et backend.

**Décision** : FastAPI génère OpenAPI → openapi-typescript génère les types TS → utilisés dans TanStack Query.

**Justification** : Zod reste pour la validation UI/forms. Les types API sont générés, jamais écrits manuellement.

**Conséquences** : Étape de génération dans le build/dev workflow. Types à régénérer après chaque changement de schéma backend.

---

## ADR-004 — Prefect derrière WorkflowExecutor

**Contexte** : Pipelines configurables de A à Z par l'utilisateur, point de douleur sur la tentative précédente.

**Décision** : Prefect local comme moteur d'exécution, mais derrière une interface `WorkflowExecutor`.

**Justification** : Un orchestrateur maison avec RQ force à réimplémenter la gestion d'état par étape (if/else + DB manuelle). Prefect gère retry par étape, DAG conditionnel, historique d'exécution. L'abstraction protège le modèle produit de Prefect.

```python
class WorkflowExecutor(Protocol):
    async def submit(self, session: WorkflowSession) -> ExecutionHandle: ...
    async def cancel(self, handle: ExecutionHandle) -> None: ...
    async def status(self, handle: ExecutionHandle) -> ExecutionStatus: ...
```

**Règle d'isolation absolue** :
- Les concepts Prefect (`flow_run_id`, `task_run_id`) ne doivent jamais apparaître dans l'API publique ni dans l'UI
- Swirrl expose `session_id`, `execution_id`, `step_id`, `artifact_id` — jamais les identifiants internes Prefect
- Prefect exécute. Swirrl décide. Postgres garde la vérité.

**Conséquences** : Ne pas câbler Prefect avant que le schéma et l'API skeleton soient figés. `PrefectExecutor` en premier, `LocalExecutor` uniquement pour les tests.

---

## ADR-005 — Profile snapshoté au lancement

**Contexte** : "Les settings ne suivaient pas" sur la tentative précédente.

**Décision** : Au lancement d'un job, le `Profile` courant est sérialisé en JSON et stocké dans `WorkflowSession.profile_snapshot`. L'exécution utilise ce snapshot, jamais le profil courant.

**Justification** : Évite la race condition entre modification du profil et exécution en cours.

**Conséquences** : `profile_snapshot` est immuable après création de la `WorkflowSession`. Les modifications de profil n'affectent que les futures sessions.

---

## ADR-006 — Une Release peut avoir N WorkflowSessions

**Contexte** : Que se passe-t-il quand un pipeline échoue et est relancé ?

**Décision** : Relancer = créer une nouvelle `WorkflowSession` sur la même `Release`. Pas de nouvelle `Release`.

**Justification** : Une release est une entité métier stable (le contenu). Une session est une tentative d'exécution. Les deux ont des cycles de vie différents.

**Conséquences** : `Release` a un `status` agrégé calculé depuis ses sessions. L'historique des tentatives est visible dans l'UI.

---

## ADR-007 — Artifacts liés à WorkflowSession

**Contexte** : À quelle entité attacher les artifacts (screenshots, NFO, .torrent...) ?

**Décision** : `Artifact` → `WorkflowSession`, pas `Release`.

**Justification** : Un artifact est produit par une exécution spécifique. Si la session est annulée ou échoue, ses artifacts restent traçables mais marqués comme tels.

**Conséquences** : Pour afficher "les artifacts de la release", on agrège depuis les sessions. L'UI peut distinguer les artifacts par session.

---

## ADR-008 — Profile strictement personnel

**Contexte** : Un profil peut-il être partagé entre utilisateurs ?

**Décision** : Non. `Profile.owner_id` obligatoire, pas de profils globaux en v1.

**Justification** : Usage solo ou multi-users isolés. Chaque user configure ses propres pipelines.

**Conséquences** : Pas de notion de "profil système" en v1. Si besoin de partage futur, ajouter `is_shared` flag sans casser le modèle.

---

## ADR-009 — SSE + REST, pas de WebSocket en v1

**Contexte** : Temps réel pour progression des jobs, logs, status.

**Décision** : SSE pour flux serveur → client. REST pour commandes client → serveur.

**Justification** : Le flux est quasi-exclusivement unidirectionnel pour ce cas d'usage. Les commandes (pause, cancel, priorité) sont rares et latence-tolérantes. WebSocket = over-engineering.

**Contrainte** : Throttling obligatoire côté serveur : 1 update/sec max par job avant émission SSE.

**Conséquences** : WebSocket réservé v2 si besoin console distante ou interactions temps réel fréquentes.

---

## ADR-010 — SQLite WAL en dev/solo, PostgreSQL en prod

**Contexte** : Base de données pour un outil self-hosted, usage principalement solo avec workers parallèles.

**Décision** :
- SQLite WAL = dev / solo / installation quickstart (fichier unique, zéro infra)
- PostgreSQL = prod recommandée pour tout déploiement Docker durable
- PostgreSQL obligatoire si : plusieurs users, workers multiples, historique volumineux, ou filesystem réseau

**Contrainte critique** : WAL SQLite incompatible avec NFS/SMB/NAS — passer directement à PostgreSQL dans ce cas.

**Pragmas obligatoires au boot SQLite** :
```sql
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;
PRAGMA foreign_keys=ON;
```

**Trajectoire** : SQLAlchemy abstrait la différence. La migration SQLite → PostgreSQL doit être documentée et testée avant tout déploiement prod durable.

---

## ADR-011 — Modèle événementiel append-only

**Contexte** : Besoin d'un écran Observe exploitable et d'une traçabilité complète.

**Décision** : Quatre tables d'événements immuables, jamais modifiées après insertion.

```
EventLog       → tous les événements système
AuditLog       → actions utilisateur (qui a fait quoi, quand)
WorkflowEvent  → transitions d'état pipeline (step started, step failed...)
ExecutionLog   → stdout/stderr des outils externes (ffmpeg, rclone...)
```

**Justification** : Permet une timeline d'activité complète dans Observe. Facilite le debug post-mortem. Pattern event-sourcing léger sans la complexité full CQRS.

**Conséquences** : Ces tables grossissent. Prévoir une politique de rétention (TTL ou archivage) dès le schéma.

---

## ADR-012 — Responsabilités Redis / Prefect / Postgres

**Contexte** : Risque d'avoir quatre niveaux qui veulent tous être "la vérité" : WorkflowSession, Execution, RQ Job, Prefect FlowRun.

**Décision** : RQ est supprimé. Trois couches aux responsabilités strictement séparées.

```
Postgres  → source de vérité produit (WorkflowSession, Execution, Step, Artifact...)
Prefect   → orchestration des workflows longs (DAG, retry par étape, scheduling)
Redis     → transport temps réel uniquement (pub/sub SSE, locks, cancel signal, progress)
```

**Règles strictes** :
- Redis ne stocke pas d'état produit durable — tout ce qui doit survivre à un restart est dans Postgres
- Prefect ne dicte pas le schéma produit — ses identifiants internes ne sont jamais exposés
- Aucun statut métier principal ne vit dans Redis ou Prefect — uniquement dans Postgres
- Si Prefect ou Redis tombent, Postgres contient toujours l'état cohérent de la dernière session

**Justification** : RQ comme couche intermédiaire entre Redis et Prefect crée un troisième moteur d'état sans valeur ajoutée. Prefect peut être déclenché directement via son API Python sans passer par RQ.

**Conséquences** : Le déclenchement d'un workflow se fait via `WorkflowExecutor.submit()` → `PrefectExecutor` → Prefect flow. Redis reçoit les événements publiés par les tasks Prefect via pub/sub.
