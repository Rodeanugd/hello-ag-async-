# hello-ag-async

Multi-service async app used to demonstrate ArchGen deploying a non-trivial
topology to DigitalOcean App Platform: a web API, a background worker, and a
Postgres database. The `jobs` table doubles as the work queue (a
SELECT ... FOR UPDATE SKIP LOCKED pattern), so no separate broker is needed.

## Topology

```
client → web (FastAPI)  ──INSERT job (status=queued)──▶  Postgres
                                                            │
                                                            │ SELECT ... FOR UPDATE
                                                            ▼ SKIP LOCKED
                                          worker claims → processes → writes result
```

## Endpoints

- `GET /healthcheck` → `{"ok": true}`
- `POST /jobs` body `{"text": "..."}` → `202 {"id": N, "status": "queued"}`
- `GET /jobs/{id}` → `{"id": N, "input": "...", "status": "queued|processing|done", "result": "..."}`

The worker polls the jobs table for `status="queued"` rows, claims one with
`FOR UPDATE SKIP LOCKED`, marks it `processing`, simulates ~2s of work, then
writes the result and marks it `done`. Polling `GET /jobs/{id}` shows the
async state transition — that's the smoke test.

## Environment

- `DATABASE_URL` — Postgres connection (DO injects from the `db` component)
- `SENTRY_DSN` — optional; tolerated whether real or bogus

## Local run

```bash
docker compose up --build
# enqueue + poll (see docker-compose.yml header for PowerShell form)
curl -X POST localhost:8000/jobs -H 'content-type: application/json' -d '{"text":"hello"}'
curl localhost:8000/jobs/1
```
