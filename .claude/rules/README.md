# Project rules

The rules for working in this repo: one topic per file, short, and each rule explains why it exists.

Claude Code loads every `.md` file in this folder automatically. A file whose front matter has `paths:` is loaded only when files matching those globs are in play. A file without `paths:` applies to the whole repo.

| File | Covers |
|---|---|
| `architecture.md` | Staying inside the architecture in `docs/architecture.md`, and keeping that diagram current |
| `backend-layers.md` | How SQLAlchemy models and Pydantic schemas are kept apart |
| `backend-database.md` | Models, migrations, and Alembic |
| `backend-tooling.md` | uv, ruff, running tests, pre-commit, CI, image builds, releases, syncing `dev` and `main` |
| `backend-testing.md` | Test layout (`test/unit/`, `test/it/` mirroring `src/app/`), fixtures, what to test |

To add a rule, put it in the file for its topic, or start a new file and list it here. Write each rule as an instruction and give its reason in one line, so later readers can tell whether it still applies.
