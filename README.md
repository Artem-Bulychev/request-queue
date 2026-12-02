# Request Queue

Fullstack application for the asynchronous request queue. It includes a Vue 3
frontend, FastAPI API, PostgreSQL persistence, Alembic migration, and Celery
worker.

## Run

Docker Compose starts PostgreSQL, Redis, applies migrations, and starts the API,
worker, and frontend:

```bash
docker compose up --build
```

The frontend is available at `http://localhost:5173`; the API is available at
`http://localhost:8000` and OpenAPI docs are at `http://localhost:8000/docs`.
Compose starts PostgreSQL and Redis first, then the backend waits for both
healthchecks, applies Alembic migrations in its entrypoint, and starts FastAPI.
The worker and frontend start after the backend healthcheck passes. Compose
defaults are for local development only; override them with environment
variables or a local `.env` file. `.env.example` lists the supported variables
and contains a local-only placeholder password, not a production secret.

Run backend tests and lint:

```bash
cd backend
python -m pip install -e '.[dev]'
python -m pytest
python -m ruff check app tests alembic
```

Run frontend checks:

```bash
cd frontend
npm ci
npm test
npm run build
```

## API

- `POST /api/requests` creates an item with `title` and `description`.
- `GET /api/requests?status=queued&limit=20&offset=0` returns a page, newest
  first.
- `GET /api/requests/{id}` returns one item.

Creation persists the item before publishing a Celery task. If enqueueing fails,
the item is returned as `failed` with the error recorded. The worker claims a
queued item atomically, simulates processing for two to five seconds, then marks
it `done`. Failures retry up to three times with exponential backoff; exhausted
attempts become `failed`. Late acknowledgements and Redis redelivery
(60-second visibility timeout) allow a worker-lost task to reclaim an item left
in `processing`.

## Decisions and limitations

- PostgreSQL is the source of truth; Redis is only the Celery broker.
- The composite `(status, created_at)` index supports status filtering and
  descending timestamp scans via a backward B-tree scan. Listing uses a separate
  count query and one page query; there are no related collections or N+1 loads.
- Task delivery is at-least-once. The atomic status claim prevents duplicate
  processing under ordinary duplicate delivery: PostgreSQL serializes
  conditional updates to the same row, and only the task changing `queued` to
  `processing` may proceed. External side effects would need their own
  idempotency key.
- Persistence and Redis publication are not one transaction. A failed publish
  is made visible as `failed`; a transactional outbox is deferred for this
  single-process test assignment.
- The frontend proxies `/api` to FastAPI through Vite. In Compose, the proxy
  targets the `backend` service on the Compose network; local Vite development
  defaults to `http://localhost:8000`.
- No production authentication, manual retry endpoint, CI, metrics, or external
  processing integration is included.
