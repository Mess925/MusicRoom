# Music Room — Backend

FastAPI backend for the Music Room platform. PostgreSQL for persistence, Redis
for caching/real-time state, [uv](https://docs.astral.sh/uv/) for dependencies,
Docker Compose for the dev environment.

> **Status: early.** Accounts, profiles and rooms work. Tracks, votes and
> real-time updates are not built yet. See
> [What's included](#whats-included) for the inventory,
> [Not built yet](#not-built-yet) for what's missing and
> [Deploying](#deploying) for how it is released.

---

## Prerequisites

| Tool           | Version              | Notes                                        |
| -------------- | -------------------- | -------------------------------------------- |
| Docker Engine  | 24+ with Compose v2  | Runs the dev stack and builds images          |
| `uv`           | 0.9+                 | Migrations, changing deps, running on host    |
| `gcloud`, `gh`, `make` | any recent   | Only for [deploying](#deploying)              |

The API, Postgres and Redis all run in containers.

---

## Running in dev

### 1. Create your `.env`

```sh
cp .env.example .env
```

Then add a secret for signing access tokens. The API will not start without it:

```sh
echo "JWT_SECRET=$(openssl rand -hex 32)" >> .env
```

`.env` is git-ignored and holds all configuration. The other defaults work as-is;
edit the port variables if `8000`, `5432` or `6379` are already taken on your machine
(see [Port conflicts](#port-conflicts)).

### 2. Start the stack

```sh
docker compose up --build
```

First run pulls the Postgres/Redis images and builds the API image (~1–2 min).
Compose waits for the Postgres and Redis healthchecks to pass before starting
the API, so there is no start-order race.

Add `-d` to run detached: `docker compose up --build -d`.

Then create the tables (the room routes need them):

```sh
uv run alembic upgrade head
```

### 3. Check it came up

```sh
curl localhost:8000/health
```

```json
{
  "status": "ok",
  "service": "Music Room API",
  "version": "0.1.0",
  "environment": "development",
  "database": "ok",
  "redis": "ok"
}
```

`"database"` and `"redis"` both reading `ok` means the API reached both
containers. Then open the interactive docs:

| URL                                  | What it is                            |
| ------------------------------------ | ------------------------------------- |
| http://localhost:8000/docs           | Swagger UI — try endpoints in-browser  |
| http://localhost:8000/redoc          | ReDoc — read-only reference            |
| http://localhost:8000/openapi.json   | Raw OpenAPI 3.1 schema                 |

### 4. Write code

`./src` is bind-mounted into the API container and Uvicorn runs with `--reload`.
**Save a file and the server restarts automatically — no rebuild, no restart.**
Watch it happen with `docker compose logs -f api`.

You only need to rebuild when dependencies change (see
[Adding a dependency](#adding-a-dependency)).

### 5. Stop

```sh
docker compose down       # stop; Postgres and Redis data survive
docker compose down -v    # stop and wipe the data volumes
```

---

## Everyday commands

```sh
docker compose up -d                # start in the background
docker compose logs -f api          # tail API logs (reload messages, tracebacks)
docker compose ps                   # what's running and healthy
docker compose restart api          # force-restart the API
docker compose build api            # rebuild after a dependency change
docker compose down                 # stop everything

./test.sh                           # run the tests (see Testing)

# Shell into a service
docker compose exec api bash
docker compose exec postgres psql -U musicroom -d musicroom
docker compose exec redis redis-cli
```

### Port conflicts

Every published port is a variable, so nothing needs editing in
`docker-compose.yaml`. If Compose fails with `port is already allocated`, change
the value in `.env` and re-run `docker compose up -d`:

```sh
API_PORT=8001
POSTGRES_PORT=5433
REDIS_PORT=6380
```

These only affect access **from your host**. Container-to-container traffic uses
the internal service names (`postgres:5432`, `redis:6379`) and is unaffected.

### Adding a dependency

```sh
uv add <package>              # updates pyproject.toml + uv.lock
docker compose build api      # reinstall inside the image
docker compose up -d
```

No local `uv`? Run it through a container instead:

```sh
docker run --rm -v "$PWD":/w -w /w ghcr.io/astral-sh/uv:0.9.9-python3.13-bookworm-slim uv add <package>
```

The image installs with `uv sync --frozen`, so **`uv.lock` must be committed and
in sync with `pyproject.toml`** or the build fails.

### Running without Docker (optional)

You still need Postgres and Redis somewhere — easiest is to run just those:

```sh
docker compose up -d postgres redis
uv sync
# point .env at localhost (this is what .env.example ships)
uv run uvicorn app.main:app --reload --app-dir src
```

---

## Testing

`pytest` + `pytest-asyncio`, driven by one script, `test.sh`, in `MusicRoomBackend/`:

```sh
./test.sh                    # unit tests
./test.sh --cov              # unit tests + coverage report
./test.sh --integration      # only the integration tests
./test.sh --all              # unit + integration
./test.sh -- -k health -vv   # anything after `--` is passed to pytest
./test.sh --help             # all options
```

The script picks its own runner: **host** if you have `uv` installed, otherwise
the **`api` container** — reusing the running one when the stack is up, or
starting a throwaway one when it is not. Force either with `--host` / `--docker`.

### Two kinds of test

| Kind            | Needs Postgres/Redis? | How                                                                       |
| --------------- | --------------------- | ------------------------------------------------------------------------- |
| **unit**        | No                    | In `test/unit/`. `get_session` / `get_redis` are replaced with the fakes in `test/fakes.py` via `app.dependency_overrides` |
| **integration** | Yes                   | In `test/it/`. Marked `@pytest.mark.integration`; talk to the real engine and Redis pool  |

Both trees mirror `src/app/`: tests for `src/app/<path>/<module>.py` go in
`test/unit/<path>/test_<module>.py` (or `test/it/...`). Every directory gets
an `__init__.py`.

Integration tests are **deselected by default** (`-m "not integration"`), so the
default run needs nothing running and finishes in well under a second.
`--integration` / `--all` bring up Postgres and Redis first (Compose waits for
their healthchecks).

### Writing a test

Request the `client` fixture — it is an `httpx.AsyncClient` bound to the real
app in-process, with healthy fake backends already installed. `asyncio_mode` is
`auto`, so `async def` tests need no marker:

```python
async def test_rooms_are_listed(client):
    response = await client.get("/rooms")

    assert response.status_code == 200
```

To exercise a failure path, swap in a failing fake before the request:

```python
from test.fakes import FakeRedis

async def test_degrades_without_cache(client, override):
    override(redis=FakeRedis(fail=True))

    assert (await client.get("/health")).status_code == 503
```

Fixtures live in `test/conftest.py`:

| Fixture      | What it gives you                                                        |
| ------------ | ------------------------------------------------------------------------ |
| `client`     | `AsyncClient` on the app, with healthy fake Postgres + Redis              |
| `raw_client` | `AsyncClient` on the app with **no** overrides — real services (integration) |
| `app`        | The `FastAPI` instance; overrides are cleared after each test             |
| `session`    | The healthy `FakeSession` behind `client` — inspect `.statements`          |
| `redis`      | The healthy `FakeRedis` behind `client` — inspect `.pings` / `.store`      |
| `override`   | `override(session=..., redis=...)` to install different fakes             |

`test/conftest.py` pins `APP_NAME`, `API_VERSION`, `ENVIRONMENT`, `DEBUG` and
`DOCS_ENABLED` in the environment **before** importing `app`, because
`Settings` is built and cached at import time — so results do not depend on your
local `.env`. `DATABASE_URL` and `REDIS_URL` are left alone: unit tests never
connect, and integration tests should use the real ones.

The whole suite shares **one event loop**
(`asyncio_default_test_loop_scope = "session"`). The async engine and Redis
connection pool are module-level singletons that bind to the loop that first
uses them, so per-test loops would hand later tests connections from a closed
loop.

As the fakes only implement what the routes currently call, extend
`test/fakes.py` as routes start committing, flushing or querying models — a
fake that lags behind the real client is worse than no fake at all.

---

## What's included

### Services

| Service    | Image / build            | Host port | Purpose                              |
| ---------- | ------------------------ | --------- | ------------------------------------ |
| `api`      | local build, `development` target | `8000` | FastAPI + Uvicorn with `--reload` |
| `postgres` | `postgres:17-alpine`     | `5432`    | Primary datastore, volume `postgres_data` |
| `redis`    | `redis:8-alpine`         | `6379`    | Cache / real-time state, volume `redis_data`, AOF persistence on |

Postgres and Redis both declare healthchecks; `api` has
`depends_on: condition: service_healthy` on both.

### Endpoints

| Method | Path             | Description                                              |
| ------ | ---------------- | -------------------------------------------------------- |
| `GET`  | `/`              | Service banner: name, version, environment, doc links    |
| `GET`  | `/health`        | Pings Postgres (`SELECT 1`) and Redis (`PING`)           |
| `POST` | `/rooms/public`  | Create a public room                                     |
| `POST` | `/rooms/private` | Create a private room; returns its access code           |
| `POST` | `/rooms/{room_id}/join` | Join a room; private rooms need the access code   |
| `DELETE` | `/rooms/{room_id}` | Delete a room; needs a confirmation code             |
| `POST` | `/auth/signup`   | Create an email and password account; returns tokens     |
| `POST` | `/auth/signin`   | Sign in; returns tokens. Rate limited per email          |
| `POST` | `/auth/refresh`  | Exchange a refresh token for a new pair                  |
| `POST` | `/auth/signout`  | Revoke a refresh token                                   |
| `GET`  | `/users/me`      | My profile (needs an access token)                       |
| `PATCH` | `/users/me`     | Set display name and preset avatar (needs an access token) |
| `GET`  | `/docs`          | Swagger UI                                               |
| `GET`  | `/redoc`         | ReDoc                                                    |
| `GET`  | `/openapi.json`  | OpenAPI 3.1 schema                                       |

`/health` returns **200** when both dependencies answer and **503** when either
does not, with the failing one marked `"error"`:

```json
{ "status": "error", "database": "ok", "redis": "error", ... }
```

It opens no transactions and writes nothing, so it is safe to poll from an
orchestrator or uptime monitor.

### Authentication

Sign up and sign in return an `access_token` (a JWT, 15 minutes) and a
`refresh_token` (30 days). Send the access token as
`Authorization: Bearer <access_token>`. When it expires, post the refresh token
to `/auth/refresh` for a new pair.

Clients must store both tokens securely (the Keychain on iOS) and **never run two
refreshes at once**: each refresh token works once, and presenting a used one
signs the account out everywhere.

| Threat | Protection |
| ------ | ---------- |
| Password guessing | 10 sign-in attempts per email per 15 minutes, then 429 |
| Leaked database | Argon2id password hashes; only SHA-256 of refresh tokens is stored |
| Stolen token | Short-lived access tokens; single-use refresh tokens with reuse detection |
| Injection and malformed input | Pydantic validation and parameterised SQLAlchemy queries |

Known gaps: emails are not verified, there is no password reset, sign up is not
rate limited, anyone can use up an email's sign-in attempts to block it for 15
minutes, and signing out leaves the access token valid until it expires. Sign up
also reveals whether an email has an account.

### Key dependencies

| Package             | Version   | Role                                    |
| ------------------- | --------- | --------------------------------------- |
| `fastapi`           | 0.141.1   | Web framework, OpenAPI generation       |
| `uvicorn[standard]` | 0.52.4    | ASGI server                             |
| `sqlalchemy[asyncio]` | 2.0.52  | ORM — async engine and sessions         |
| `asyncpg`           | 0.31.0    | Async PostgreSQL driver                 |
| `alembic`           | 1.19.1    | Database migrations                     |
| `redis`             | 8.1.0     | Async Redis client                      |
| `pydantic`          | 2.13.4    | Schemas and validation                  |
| `pydantic-settings` | 2.15.0    | Env-driven configuration                |
| `email-validator`   | 2.x       | Email checking for Pydantic schemas     |
| `argon2-cffi`       | 25.1.0    | Password hashing                        |
| `pyjwt`             | 2.15.1    | Access tokens                           |
| `ruff`              | 0.16.3    | Lint + format (dev group)               |
| `pytest`            | 9.1.1     | Test runner (dev group)                 |
| `pytest-asyncio`    | 1.4.0     | `async def` tests, `asyncio_mode = auto` (dev group) |
| `pytest-cov`        | 7.1.0     | Coverage reporting (dev group)           |
| `httpx`             | 0.28.1    | In-process ASGI test client (dev group)  |

Python 3.13 on `python:3.13-slim`. Exact pins live in `uv.lock`.

### Project layout

```
.
├── docker-compose.yaml     # api + postgres + redis, healthchecks, volumes
├── Dockerfile              # multi-stage: base → development / production
├── Makefile                # prepare-release, image-build, image-push
├── scripts/                # prepare_release.py (release pull request), sync_main.sh
├── cleanup-policy.json     # Artifact Registry: keep the 5 newest images
├── alembic.ini             # migration config
├── alembic/versions/       # one file per migration
├── pyproject.toml          # dependencies (uv)
├── uv.lock                 # resolved versions — committed, used with --frozen
├── .env.example            # every configurable value, with defaults
├── REQUIREMENT.md          # the project spec this backend implements
├── test.sh                 # test runner — host or container, unit or integration
├── test/
│   ├── conftest.py         # env pinning, fake-backed client, override helper
│   ├── fakes.py            # FakeSession / FakeRedis stand-ins
│   ├── unit/               # fakes only — mirrors src/app/ (test_<module>.py)
│   │   ├── test_main.py    #   app wiring, OpenAPI schema, docs pages, GET /
│   │   ├── api/routes/     #   test_health.py, test_room.py
│   │   └── core/           #   test_config.py
│   └── it/                 # marked `integration` — real Postgres + Redis, mirrors src/app/
│       ├── conftest.py     #   closes the real engine / Redis pool at session end
│       ├── api/routes/     #   test_health.py, test_room.py
│       ├── core/           #   test_redis.py
│       └── db/             #   test_session.py
└── src/app/
    ├── main.py             # FastAPI app, OpenAPI wiring, lifespan cleanup
    ├── api/
    │   ├── router.py       # aggregate router — mount new routers here
    │   ├── deps.py         # shared dependencies, including the signed-in user
    │   └── routes/
    │       ├── auth.py     # sign up, sign in, refresh, sign out
    │       ├── user.py     # my profile
    │       ├── health.py   # GET /health
    │       └── room.py     # create, join, delete rooms
    ├── core/
    │   ├── config.py       # Settings, loaded from env / .env
    │   ├── openapi.py      # API description, tags, servers, Swagger UI options
    │   ├── redis.py        # connection pool + get_redis dependency
    │   ├── security.py     # password hashing, access and refresh tokens
    │   ├── rate_limit.py   # attempt counting in Redis
    │   └── tokens.py       # room access codes
    ├── models/             # one file per table: rooms, users, refresh_tokens
    ├── schemas/            # request / response bodies: auth, user, room
    └── db/
        ├── base.py         # DeclarativeBase — ORM models subclass this
        └── session.py      # async engine + get_session dependency
```

### How to use the wiring

Both a database session and a Redis client are available as FastAPI
dependencies — no manual connection handling in routes:

```python
from typing import Annotated
from fastapi import APIRouter, Depends
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.redis import get_redis
from app.db.session import get_session

router = APIRouter(tags=["rooms"])

@router.get("/rooms")
async def list_rooms(
    session: Annotated[AsyncSession, Depends(get_session)],
    redis: Annotated[Redis, Depends(get_redis)],
): ...
```

New ORM models subclass `app.db.base.Base`. New routers get included in
`app/api/router.py`. New tags get a description in `app/core/openapi.py` so they
render as a described group in Swagger UI.

### Configuration

All settings come from the environment via `app.core.config.Settings`, with
`.env` as the local source. `.env` is git-ignored — **never commit secrets**.
`.env.example` is the documented template; keep it updated when you add a
variable.

| Variable                                       | Default              | Notes                                    |
| ---------------------------------------------- | -------------------- | ---------------------------------------- |
| `APP_NAME`, `ENVIRONMENT`, `DEBUG`             | Music Room API, development, true | Banner and error verbosity  |
| `API_PORT`, `POSTGRES_PORT`, `REDIS_PORT`      | 8000, 5432, 6379     | Host-side ports only                     |
| `POSTGRES_USER` / `_PASSWORD` / `_DB`          | musicroom ×3         | Also seed the Postgres container         |
| `DATABASE_URL`, `REDIS_URL`                    | localhost URLs       | Compose overrides these for the `api` service to use the internal hostnames |
| `DB_ECHO`                                      | false                | Log every SQL statement                  |
| `DB_POOL_SIZE`, `DB_MAX_OVERFLOW`              | 5, 10                | SQLAlchemy connection pool sizing        |
| `JWT_SECRET`                                   | none (required)      | Signs access tokens; 32+ characters. Changing it expires all access tokens |
| `ACCESS_TOKEN_TTL_MINUTES`, `REFRESH_TOKEN_TTL_DAYS` | 15, 30         | Token lifetimes                          |
| `SIGNIN_MAX_ATTEMPTS`, `SIGNIN_WINDOW_SECONDS` | 10, 900              | Sign-in rate limit per email             |
| `DOCS_ENABLED`, `DOCS_URL`, `REDOC_URL`, `OPENAPI_URL` | true, `/docs`, `/redoc`, `/openapi.json` | `DOCS_ENABLED=false` makes all three 404 |

---

## Deploying

The backend runs on Cloud Run, from images in Google Artifact Registry, in the
GCP project `projects-42`, region `asia-southeast1`. Diagrams of every workflow are in
[`docs/workflows.md`](../docs/workflows.md).

### Releasing

Releasing takes two steps: build an image on the way into `dev`, then deploy it
from `main`.

**1. Build.** Label your pull request into `dev` with `Build & Push Image`
**before you merge it**; adding the label afterwards builds nothing. On merge,
`.github/workflows/build-image.yml` tests the commit, pushes the image and records
its commit in an `image-<tag>` git tag.

**2. Deploy.** The image's commit has to be on `main`. The nightly release brings
it there; to do it sooner, run `make sync-main`. Then:

```sh
make prepare-release TITLE="Add room search"
```

1. The command opens a pull request into `main` titled `RELEASE: Add room search`,
   holding one empty commit. Its description names the image and lists what is new
   in it since the last release. Your branch and uncommitted files are not
   touched. Add `DRY_RUN=1` to preview it without creating anything.
2. Review the changelog, add the label `ready for release`, and merge **with a
   merge commit**. The label must be on it before you merge.
3. `.github/workflows/deploy-backend.yml` takes the latest image, runs
   `alembic upgrade head` from it (Cloud Run job `musicroom-migrate`), deploys
   `musicroom-api`, and tags the commit `backend-<image tag>`.
4. It also brings `main` back into `dev`, so the nightly can keep fast-forwarding.

The deploy stops if the latest image's commit is not on `main` yet. If a newer
image is built while the pull request is open, run `make prepare-release` again
to refresh the changelog before you merge: the merge deploys the latest image.

If a deploy fails, fix the cause and re-run it, or go to Actions →
**Deploy backend** → Run workflow on `main`. To roll back, send traffic to an
earlier revision in the Cloud Run console. Migrations are not rolled back.

### Getting `dev` into `main` by hand

```sh
make sync-main     # shows the commits, asks, then fast-forwards main to dev
```

Use this, not a pull request from `dev` into `main`: a merge, squash or rebase
there gives `main` commits that `dev` lacks. `make sync-main` and the nightly
release both repair that by merging `main` back into `dev`, but until then the
branches differ. `make sync-main` runs no tests, unlike the nightly release.

### Images

CI builds the images. To build or push one yourself, for testing:

```sh
make image-build   # production target, linux/amd64
make image-push    # push the image just built
```

Images pushed by hand have no `image-*` git tag, so they are never deployed.

The image is
`asia-southeast1-docker.pkg.dev/projects-42/musicroom/musicroom-api:<tag>`. Tags
are `YYYYMMDD-NN`: one more than the highest already in the registry for that day
(Singapore time). `cleanup-policy.json` keeps the 5 newest images; cleanup takes
effect within about a day.

### One-time setup

> Already done for `projects-42`, except the `jwt-secret` secret and its access
> binding. Otherwise you only need this for a new project. Postgres is
> hosted on Neon (version 17) and Redis on Upstash, both in Singapore. Their URLs
> are in Secret Manager, in this form (Neon's direct host, not the pooled one):
> `postgresql+asyncpg://USER:PASSWORD@HOST/DB?ssl=require` and
> `rediss://default:PASSWORD@HOST:6379`. Cloud SQL or Memorystore would need extra
> connection flags in the workflow.

Run from `MusicRoomBackend/`:

```sh
P=projects-42
R=asia-southeast1
API=musicroom-api@$P.iam.gserviceaccount.com
DEPLOYER=github-deployer@$P.iam.gserviceaccount.com
BUILDER=github-builder@$P.iam.gserviceaccount.com

gcloud services enable artifactregistry.googleapis.com run.googleapis.com \
  secretmanager.googleapis.com iamcredentials.googleapis.com sts.googleapis.com --project=$P

# Image repository (skip "create" if it exists)
gcloud artifacts repositories create musicroom --repository-format=docker --location=$R --project=$P
gcloud artifacts repositories set-cleanup-policies musicroom --project=$P --location=$R \
  --policy=cleanup-policy.json --no-dry-run
gcloud auth configure-docker $R-docker.pkg.dev

# Service accounts: one the app runs as, one GitHub builds with, one it deploys with
gcloud iam service-accounts create musicroom-api --project=$P
gcloud iam service-accounts create github-deployer --project=$P
gcloud iam service-accounts create github-builder --project=$P

# Secrets (paste your real URLs; never commit them)
read -rs DB_URL && printf '%s' "$DB_URL" | gcloud secrets create database-url --data-file=- --project=$P
read -rs REDIS && printf '%s' "$REDIS" | gcloud secrets create redis-url --data-file=- --project=$P
openssl rand -hex 32 | tr -d '\n' | gcloud secrets create jwt-secret --data-file=- --project=$P
for s in database-url redis-url jwt-secret; do
  gcloud secrets add-iam-policy-binding $s --project=$P \
    --member=serviceAccount:$API --role=roles/secretmanager.secretAccessor
done

# The builder may only push images
gcloud artifacts repositories add-iam-policy-binding musicroom --location=$R --project=$P \
  --member=serviceAccount:$BUILDER --role=roles/artifactregistry.writer

# What the deployer may do
gcloud projects add-iam-policy-binding $P --condition=None \
  --member=serviceAccount:$DEPLOYER --role=roles/run.developer
gcloud artifacts repositories add-iam-policy-binding musicroom --location=$R --project=$P \
  --member=serviceAccount:$DEPLOYER --role=roles/artifactregistry.reader
gcloud iam service-accounts add-iam-policy-binding $API --project=$P \
  --member=serviceAccount:$DEPLOYER --role=roles/iam.serviceAccountUser

# Let GitHub sign in without a key file, only from this repository's main and dev
gcloud iam workload-identity-pools create github --location=global --project=$P
gcloud iam workload-identity-pools providers create-oidc musicroom --project=$P \
  --location=global --workload-identity-pool=github \
  --issuer-uri=https://token.actions.githubusercontent.com \
  --attribute-mapping=google.subject=assertion.sub,attribute.repository=assertion.repository,attribute.ref=assertion.ref \
  --attribute-condition="assertion.repository=='Mess925/MusicRoom' && assertion.ref in ['refs/heads/main','refs/heads/dev']"
NUMBER=$(gcloud projects describe $P --format='value(projectNumber)')
# dev may act only as the builder, main only as the deployer
POOL=principalSet://iam.googleapis.com/projects/$NUMBER/locations/global/workloadIdentityPools/github
gcloud iam service-accounts add-iam-policy-binding $BUILDER --project=$P \
  --role=roles/iam.workloadIdentityUser --member="$POOL/attribute.ref/refs/heads/dev"
gcloud iam service-accounts add-iam-policy-binding $DEPLOYER --project=$P \
  --role=roles/iam.workloadIdentityUser --member="$POOL/attribute.ref/refs/heads/main"

# GitHub side
gh variable set GCP_WORKLOAD_IDENTITY_PROVIDER \
  --body "projects/$NUMBER/locations/global/workloadIdentityPools/github/providers/musicroom"
gh variable set GCP_DEPLOY_SERVICE_ACCOUNT --body "$DEPLOYER"
gh variable set GCP_BUILD_SERVICE_ACCOUNT --body "$BUILDER"
gh label create "Build & Push Image" --description "Build an image when this merges into dev"
gh label create "ready for release" --description "Deploy when this RELEASE: pull request merges"
```

After the first release:

```sh
# Only if the API should be public. The room routes need no sign-in yet, so anyone
# could create or delete rooms.
gcloud run services add-iam-policy-binding musicroom-api --project=projects-42 \
  --region=asia-southeast1 --member=allUsers --role=roles/run.invoker
```

---

## Not built yet

- **The rest of auth.** Email verification, password reset, social login and
  account linking.
- **Room ownership.** The room routes need no sign-in, and deleting a room relies
  on a confirmation code as a stand-in. For a public room that code is its id.
- **Most domain endpoints.** The services in `REQUIREMENT.md` (track vote,
  control delegation, playlist editor) do not exist.
- **Real-time transport.** No WebSocket layer yet.
- **A live deployment.** The setup is in place, but nothing has been released yet.

## Troubleshooting

| Symptom                                       | Fix                                                                 |
| --------------------------------------------- | ------------------------------------------------------------------- |
| `port is already allocated`                   | Change the port in `.env`, `docker compose up -d`                    |
| `/health` returns 503 with `"database":"error"` | `docker compose ps` — is Postgres healthy? `docker compose logs postgres` |
| Code edits do nothing                         | Confirm the `./src:/app/src` mount and check `docker compose logs -f api` for reload lines |
| Build fails on `uv sync --frozen`             | `uv.lock` is stale — re-run `uv lock` and rebuild                    |
| `/docs` loads blank                           | Swagger UI/ReDoc fetch their JS/CSS from the jsDelivr CDN; the browser needs outbound internet |
| `./test.sh` says `no module named pytest`     | The image predates the dev deps — `docker compose build api` |
| Integration tests fail with `database: error` | Postgres/Redis are not up: `docker compose up -d postgres redis` |
