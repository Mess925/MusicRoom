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

   Where tests go and how to write them is in `backend-testing.md`.

4. **Warnings are errors** (`filterwarnings = ["error"]`). Fix the cause instead of silencing the warning, unless it comes from a third-party package. In that case, filter it narrowly and add a comment.

5. **Never skip hooks** (`--no-verify`). If a pre-commit or pre-push hook fails, fix the problem.

6. **Images that get deployed are built by CI:** label the pull request into `dev` with `Build & Push Image`. Build and push by hand only to test, with `make image-build` and `make image-push` from `MusicRoomBackend/`. The Makefile picks the next `YYYYMMDD-NN` tag from Artifact Registry; don't tag images by hand.
   *Why:* every image gets a unique, dated tag, with no version file for pull requests to clash over.

7. **Release the backend with `make prepare-release TITLE="..."`.** Review the changelog in the pull request it opens, add the label `ready for release`, and merge it with a merge commit. Don't deploy by hand with `gcloud`.
   *Why:* every deployment is tested and migrated first, and gets a `backend-*` tag that the next changelog starts from.

8. **Put code changes into `dev`, never straight into `main`.** Release pull requests carry no file changes.
   *Why:* the nightly release is what tests changes and brings them to `main`.

9. **To get `dev` into `main` by hand, use `make sync-main`,** never a pull request from `dev` into `main`.
   *Why:* it leaves `main` and `dev` on the same commit, so the release check passes straight away.
