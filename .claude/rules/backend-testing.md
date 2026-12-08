---
paths:
  - "MusicRoomBackend/test/**"
  - "MusicRoomBackend/src/**"
---

# Backend testing: where tests go and how they are written

```
MusicRoomBackend/
├── src/app/
│   ├── main.py
│   ├── api/routes/room.py
│   └── core/redis.py
└── test/
    ├── conftest.py              # shared fixtures (client, raw_client, override, ...)
    ├── fakes.py                 # FakeSession / FakeRedis
    ├── unit/                    # fakes only, no services
    │   ├── test_main.py
    │   └── api/routes/test_room.py
    └── it/                      # real Postgres + Redis
        ├── conftest.py
        ├── api/routes/test_room.py
        └── core/test_redis.py
```

## Rules

1. **Test files mirror `src/app/`.** The tests for `src/app/<path>/<module>.py` live in `test/unit/<path>/test_<module>.py` and/or `test/it/<path>/test_<module>.py`. Leave the `app/` level out: tests for `src/app/main.py` go in `test/unit/test_main.py`.
   *Why:* there is one obvious place to find, and add, the tests for any module.

2. **One test file per source module, named after that module.** Use the module's name as it is, without plurals or synonyms (`room.py` → `test_room.py`). Put a test in the file of the module whose code it exercises. Wiring tests (mounted routes, the OpenAPI schema) belong to the module that does the wiring, `test_main.py`.
   *Why:* if a module has no matching test file, that shows at a glance it is untested.

3. **Choose the tree by what the test touches.**
   - `test/unit/` never touches real services. It swaps in `FakeSession` / `FakeRedis` through FastAPI dependency overrides (the `client` / `override` fixtures).
   - `test/it/` uses real Postgres or Redis (`raw_client`, `SessionLocal`, `get_redis_client()`). Each file sets `pytestmark = pytest.mark.integration`.
   *Why:* `./test.sh` deselects the `integration` marker, so a test in the wrong tree either fails without the stack or silently never runs.

4. **Every test directory has an `__init__.py`.** When you create a mirrored folder such as `test/unit/models/`, add one.
   *Why:* `unit/` and `it/` hold files with the same names (`test_room.py`), and package paths keep their module names apart.

5. **Fixtures go at the narrowest level that covers every test using them.** Fixtures for both trees go in `test/conftest.py`. Fixtures for one tree go in `test/unit/conftest.py` or `test/it/conftest.py`. Fixtures for one file stay in that file. Fakes go in `test/fakes.py`, and grow as the routes do.
   *Why:* a fixture defined far from where it is used is hard to find and easy to break.

6. **Move or rename the tests with the module.** When a source module moves, is renamed, or is split, its test files change in the same commit, with `git mv` so history follows.
   *Why:* a stale mirror breaks rule 1 for everyone after you.

7. **Every new endpoint gets unit tests** for its success path and for each error response it documents (404, 403, 422, ...). Add an integration test when the behaviour depends on the real database, such as constraints, persistence across requests, or deletes.
   *Why:* fakes prove the routing and contracts, but only Postgres proves the SQL.

8. **Integration tests clean up what they create** in a `try` / `finally`, as `test/it/api/routes/test_room.py` does.
   *Why:* they run against the developer's real database, and leftover rows break later runs.
