# af-demo-backend

A small notes API built with FastAPI and SQLite. Users register, log in to get a JWT,
and manage their own private notes.

## Quick start

Requires Python 3.12.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env            # then set JWT_SECRET
export $(grep -v '^#' .env | xargs)
uvicorn --factory app.main:create_app --reload
```

The API is served at `http://localhost:8000/api`, with interactive docs at
`http://localhost:8000/docs`.

## Configuration

| Variable | Required | Default | Purpose |
|---|---|---|---|
| `JWT_SECRET` | yes | (none) | HMAC secret for signing access tokens |
| `JWT_EXPIRE_MINUTES` | no | `60` | Access token lifetime |
| `DATABASE_PATH` | no | `notes.db` | SQLite file location |
| `CORS_ORIGINS` | no | `http://localhost:5173` | Comma-separated allowed origins |

## API

All endpoints live under `/api` and speak JSON. Authenticated endpoints expect
`Authorization: Bearer <token>`.

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | Liveness check |
| POST | `/api/auth/register` | Create an account (`username`, `email`, `password`) |
| POST | `/api/auth/login` | Exchange credentials for an access token |
| GET | `/api/users/me` | Current user |
| GET | `/api/notes?limit=20&offset=0` | List your notes (`limit` 1-100) |
| GET | `/api/notes/search?q=` | Case-insensitive search over your note titles and bodies |
| POST | `/api/notes` | Create a note (`title`, `body`) |
| GET | `/api/notes/{id}` | Read one of your notes |
| PUT | `/api/notes/{id}` | Update one of your notes |
| DELETE | `/api/notes/{id}` | Delete one of your notes |

Errors are returned as `{"detail": "<message>"}`.

## Development

```bash
ruff check . && ruff format --check .
mypy
pytest
```

## Docker

```bash
docker build -t af-demo-backend .
docker run -p 8000:8000 -e JWT_SECRET=$(openssl rand -hex 32) -v notes-data:/data af-demo-backend
```
