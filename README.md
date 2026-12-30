# Vapi integration update

The current backend adds authenticated Vapi tools, a confirmation state migration, and regression tests. Follow [VAPI_INTEGRATION.md](VAPI_INTEGRATION.md) for the current Windows setup, Vapi configuration and testing. The original setup notes below are retained for context; live calls and public deployment still need verification.

# CareCloud Voice Agent

A voice AI patient registration system: a caller dials a phone number, a conversational
voice agent collects standard U.S. patient demographics, persists the record to
PostgreSQL, and a REST API exposes the stored records.

## Architecture

```
Phone Call (Caller) <-> Voice AI Agent (LLM + Telephony) <-> Database (Postgres)
                                |
                                v
                         Web Service (REST API)
```

- **Telephony + LLM**: a voice platform (Vapi recommended — see "Voice agent" below)
  handles STT/TTS/call handling and runs the conversation against an LLM with
  function/tool calling.
- **Backend**: FastAPI (`app/`), layered as `api` (HTTP routing) -> `services`
  (business logic) -> `models` (SQLAlchemy ORM) -> `database` (engine/session). The
  voice agent's tool calls will invoke the same `services` layer the REST API uses,
  so there's a single source of truth for validation and persistence.
- **Database**: PostgreSQL, schema managed via Alembic migrations (`alembic/`).

## Tech stack justification

- **FastAPI**: async-capable, built-in request validation via Pydantic, automatic
  OpenAPI docs — a good fit for a small REST API under time pressure.
- **PostgreSQL**: the assessment's data model (UUID primary keys, enums, soft-delete
  timestamps) maps cleanly onto a relational schema, and Postgres is explicitly listed
  as an accepted option.
- **SQLAlchemy + Alembic**: typed ORM models double as the single schema definition;
  Alembic gives an auditable migration history instead of ad-hoc `create_all` calls.
- **Vapi** (planned): the assessment doc itself flags it as the fastest path to a
  working, natural-sounding voice agent within the time constraint, since it
  abstracts STT/TTS/telephony and leaves just the prompt + tool definitions to build.

## Setup

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

## Database

A local PostgreSQL 18 service is used directly (no Docker required, though
`docker-compose.yml` is provided as an alternative). One-time setup, run as the
`postgres` superuser:

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -h localhost -c "CREATE USER carecloud WITH PASSWORD 'carecloud' CREATEDB; CREATE DATABASE carecloud OWNER carecloud;"
```

Apply migrations:

```
alembic upgrade head
```

## Run

```
uvicorn app.main:app --reload
```

API docs available at `http://localhost:8000/docs`.

## API

All responses use the envelope `{ "data": ..., "error": ... }`.

| Method | Endpoint         | Description                                                        |
|--------|------------------|----------------------------------------------------------------------|
| GET    | /patients        | List patients. Filters: `?last_name=`, `?date_of_birth=`, `?phone_number=` |
| GET    | /patients/{id}   | Get one patient by `patient_id` (UUID)                              |
| POST   | /patients        | Create a patient                                                    |
| PUT    | /patients/{id}   | Partial update                                                      |
| DELETE | /patients/{id}   | Soft-delete (sets `deleted_at`; row is not removed)                  |

## Voice agent

The conversational design lives in `app/voice/`:

- `system_prompt.py` — the assistant's persona, field-collection order, confirmation
  flow, correction/interruption handling, and re-prompt rules for invalid input.
- `tools.py` — provider-agnostic function-calling schemas (`lookup_patient_by_phone`,
  `register_patient`, `update_patient`) mirroring the API's Pydantic schemas field
  for field.

**Historical status before the Vapi integration update:** not yet wired to a live telephony provider. These two files are
provider-agnostic and ready to hand to Vapi/Retell/OpenAI once an account exists. What's
still needed once a provider is chosen: a webhook adapter endpoint that translates that
provider's specific tool-call request/response shape into calls against
`app/services/patient_service.py`, provisioning of the phone number, and deployment
somewhere publicly reachable (the webhook URL must be internet-accessible).

## Test

```
pytest
```

Runs against SQLite in-memory — no Postgres required for the test suite.

## Known limitations / trade-offs

- Voice agent is designed but not yet connected to a live telephony provider (see above).
- No deployment yet — everything runs locally.
- `last_name` filtering on `GET /patients` is exact (case-insensitive) match, not
  substring search.
- No rate limiting or auth on the API — acceptable for this assessment's scope, not
  for a real system handling PHI.

## Next steps

- Pick a telephony provider, provision a number, wire the tool-call webhook adapter.
- Deploy the API somewhere reachable (Railway/Render/Fly) with a managed Postgres.
- Add call transcript logging (per the assessment's observability requirement).
