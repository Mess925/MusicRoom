---
paths:
  - "MusicRoomBackend/**"
  - ".pre-commit-config.yaml"
  - ".github/workflows/**"
---

# Backend tooling: uv, ruff, tests, CI

## Rules

1. **Manage dependencies with `uv`.** Add packages with `uv add` (or `uv add --group dev`) and commit `uv.lock` in the same change.
   *Why:* the pre-commit hook `uv lock --check` and CI's `uv sync --frozen` both fail when the lock is out of sync.

2. **The code must pass ruff with no errors:** `uv run ruff check .` and `uv run ruff format --check .`, with line length 100. Both run in pre-commit and CI.

3. **Run tests with `./test.sh`,** from `MusicRoomBackend/`:
   - `./test.sh`: unit tests only. No Postgres or Redis needed.
   - `./test.sh --integration` / `--all`: these need the docker compose stack running.

4. **Unit tests never touch real services.** Swap in `FakeSession` / `FakeRedis` from `tests/fakes.py` through FastAPI dependency overrides. A test that needs real Postgres or Redis goes in `tests/integration/` and carries `@pytest.mark.integration`.

5. **Warnings are errors** (`filterwarnings = ["error"]`). Fix the cause instead of silencing the warning, unless it comes from a third-party package. In that case, filter it narrowly and add a comment.

6. **Every new endpoint gets unit tests** for its success path and each error response it documents (404, 403, 422, ...).

7. **Never skip hooks** (`--no-verify`). If a pre-commit or pre-push hook fails, fix the problem.
