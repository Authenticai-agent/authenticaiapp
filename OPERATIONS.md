# Operations notes

Short runbook for running AuthenticAI at its current size (tens of users, one
Railway service, one Supabase project, Netlify frontend).

## Health and monitoring

- `GET /health` is liveness: the process is up. Railway and the Docker
  `HEALTHCHECK` use it.
- `GET /health/ready` is readiness: it also queries the database and returns
  503 when Supabase does not answer within 5 seconds.
- Point a free uptime monitor (UptimeRobot, Better Stack, or similar) at
  `https://authenticaiapp-production.up.railway.app/health/ready`, every 5
  minutes, alerting by email. That one check covers "backend down" and
  "database down".
- Logs are one line per event (`level= logger= ...`) with keys, tokens and
  DB passwords masked. Errors returned to users carry a short `ref`; search
  the Railway logs for that ref to find the full error.

## Backups

- Supabase **Free** plan has no automatic backups. **Pro** keeps 7 days of
  daily backups (Database > Backups in the dashboard); point-in-time
  recovery is a paid add-on.
- Until the project is on Pro, take a manual dump at least monthly and
  before any migration:

  ```bash
  supabase db dump --db-url "$DATABASE_URL" -f backup-$(date +%F).sql
  supabase db dump --db-url "$DATABASE_URL" --data-only -f backup-data-$(date +%F).sql
  ```

  Store the files somewhere private (they contain health data). Never commit
  them, and never run backups from GitHub Actions in this repo: it is public
  and workflow artifacts would be downloadable.

## Disaster recovery

| What broke | Fix |
|---|---|
| Bad deploy | Railway > Deployments > redeploy the previous build. |
| Bad migration | Run its rollback (see `backend/migrations/README.md`), or restore the dump taken before it. |
| Leaked key | Rotate in the provider, update Railway variables, redeploy. Supabase: create a new `sb_secret_` key, then delete the old one. |
| Supabase project paused or lost | Restore from the dashboard backup (Pro) or create a project and load the latest dump with `psql "$NEW_DATABASE_URL" -f backup.sql`, then update `SUPABASE_URL`, keys and `DATABASE_URL` on Railway. |

## Database

- Schema changes live in `backend/migrations/` as numbered SQL files, applied
  by hand in the Supabase SQL editor, in order. See that folder's README.
- The backend talks to Supabase two ways: the supabase-py client (HTTP, one
  shared client per process) and direct `psycopg2` for the wellness routes,
  which share a pool of 1-5 connections (`backend/db/pg_pool.py`).
- Indexes: the Supabase linter reports no missing indexes on foreign keys
  that matter at this size; the one duplicate index is dropped by
  migration 0006. Re-run Database > Advisors after schema changes.

## API versioning

All routes are under `/api/v1`. Keep additive changes (new optional fields,
new routes) in v1. If a response shape must break, add the new route under
`/api/v2` and keep v1 until the frontend has moved over.

## Dependencies

Dependabot (`.github/dependabot.yml`) opens grouped weekly PRs for backend
pip, frontend npm and GitHub Actions. CI runs the backend tests on each PR;
merge when green. `requirements.txt` uses bounded ranges (`>=x,<next major`)
so updates never jump a major version silently.

## Deliberately not done

These topics are on generic backend checklists but cost more than they
return at this scale. Revisit if traffic grows by about 100x.

- Kubernetes, service mesh, autoscaling: one Railway container is enough.
- Sharding, read replicas, multi-region: one small Postgres handles this load.
- Message queues, event sourcing, CQRS: background work is a single async loop.
- Terraform or other infrastructure as code: three hosted services, set up once.
- Redis or a CDN cache for the API: the in-process cache covers outside API calls.
- Distributed rate limiting: one instance, so the in-memory limiter is correct.
- Blue-green or canary deploys: Railway's redeploy-previous is the rollback.
- Load testing, chaos testing: no load to test against yet.
- Formal on-call, SLOs, postmortem process: one uptime alert to email is enough.
