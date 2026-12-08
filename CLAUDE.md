# Music Room

A monorepo with two parts:

- `MusicRoom/`: the iOS app (SwiftUI and SwiftData).
- `MusicRoomBackend/`: the API (FastAPI, async SQLAlchemy 2 on PostgreSQL 17, Redis, Alembic, managed with `uv`).
- `docs/architecture.md`: the architecture diagram (Mermaid, previews on GitHub). See `.claude/rules/architecture.md`.
- `docs/workflows.md`: diagrams of CI, image builds, releases and the `dev` to `main` sync.

## Rules: required

The project's rules are in `.claude/rules/`. **Follow every rule there strictly.** They are requirements, not suggestions.

- Before changing any file, read the rules that apply to it. Each rule file's `paths:` front matter says which files it covers; a file without `paths:` covers the whole repo.
- If a request would break a rule, stop. Name the rule and ask before going ahead. Do not quietly work around it.
- If existing code breaks a rule, point it out. Fix it when the change already touches that code; otherwise mention it instead of rewriting unrelated code.
- If a rule looks wrong, out of date, or contradicts another one, say so and suggest a change to the rule file. Until the rule file changes, the rule still applies.
- When we agree on a new convention, add it to the right file in `.claude/rules/` (and list any new file in `.claude/rules/README.md`), not only to this conversation.

## Common commands (from `MusicRoomBackend/`)

```bash
docker compose up -d          # API + Postgres + Redis
uv run alembic upgrade head   # apply migrations
./test.sh                     # unit tests (no services needed)
./test.sh --all               # unit + integration (needs the stack)
uv run ruff check . && uv run ruff format --check .
make image-build              # production image, next YYYYMMDD-NN tag (needs gcloud)
make image-push               # push it to Artifact Registry
make sync-main                # fast-forward main to dev by hand
make prepare-release TITLE="..."  # open the release pull request (deploys when merged)
```
