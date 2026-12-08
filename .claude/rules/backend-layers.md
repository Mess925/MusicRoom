---
paths:
  - "MusicRoomBackend/src/**/*.py"
  - "MusicRoomBackend/tests/**/*.py"
---

# Backend layers: database models vs API schemas

The backend has two separate layers:

- **Database layer:** SQLAlchemy models in `src/app/models/`, which subclass `Base(DeclarativeBase)` from `src/app/db/base.py`. They describe tables and nothing else.
- **API layer:** Pydantic `BaseModel` schemas in `src/app/schemas/`. They describe exactly what a client sends and receives.

## Rules

1. **Never return an ORM object from a route.** Fetch the model, convert it to a response schema, and return the schema. Declare the route's return type as the schema (`-> RoomDetail`), never as the model (`-> Room`).
   *Why:* what reaches the client should be decided in our code, not left to FastAPI's `response_model` filtering.

2. **A response schema lists only the fields the client may see.** Secrets and internal fields (such as `access_code`, or later password hashes and owner tokens) are simply not fields on it. If a value may be shown only once (like `RoomCreated.access_code` at creation), give that its own schema.
   *Why:* a field that doesn't exist can't leak by accident.

3. **Convert with `Schema.model_validate(orm_obj)`** on a schema with `model_config = ConfigDict(from_attributes=True)`. Building the schema by hand is fine when the response combines values from several places.

4. **Request bodies are their own schemas** (`RoomCreate`, `RoomJoinRequest`, ...). Never reuse a response schema as an input, and never build an ORM model straight from `payload.model_dump()`. Copy each field over explicitly.
   *Why:* a client must not be able to set columns such as `id`, `access_code`, or `created_at`.

5. **Load every relationship a response schema reads together with the query** (`selectinload(...)` / `joinedload(...)`), or leave it out of the schema.
   *Why:* sessions are async, so reading a relationship that wasn't loaded during `model_validate` raises `MissingGreenlet`.

6. **Shared enums** (such as `RoomVisibility(str, Enum)`) live with the model and are imported by the schemas. The database stores the enum's string value, and a `CheckConstraint` enforces it.

7. **Schemas live in `src/app/schemas/<resource>.py`,** not in route files. (`HealthResponse` in `routes/health.py` predates this rule; move it when that file is next touched.)
