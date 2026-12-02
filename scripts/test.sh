#!/bin/sh
set -eu

(
    cd backend
    python3 -m pytest -q
    python3 -m ruff check app tests alembic
)

(
    cd frontend
    npm test -- --reporter=dot
    npm run build
)
