# CareCloud voice integration — Windows setup

This is an update to the existing project, not a replacement repository. The ZIP
contains changed files only; extract at the repository root. Your existing
`.env`, local PostgreSQL volume, Docker Compose file and Git history are NOT included.
Back up/commit your current local changes first (never commit secrets).

## 1. Environment
Keep your working DATABASE_URL and POSTGRES_PASSWORD. Add the following to your
existing .env, with separate random secrets (generate each using the command below).
Do not replace your working database connection.

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

```dotenv
REVIEWER_USERNAME=reviewer
REVIEWER_PASSWORD=YOUR_RANDOM_REVIEWER_PASSWORD
VAPI_WEBHOOK_SECRET=YOUR_DIFFERENT_RANDOM_WEBHOOK_SECRET
```

No OpenAI API key is required for this managed Vapi configuration. Do not paste
the webhook secret in public files, screenshots or the repository. The reviewer
username/password is separate and can be delivered privately to reviewers.

## 2. Local verification
Stop the previous Uvicorn process (Ctrl+C) and use the existing activated venv.

```powershell
docker compose up -d db
alembic upgrade head
alembic current
python -m pytest -q
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Expected migration: 0002 (head). Open http://127.0.0.1:8000/dashboard and
authenticate using the reviewer credentials. Swagger at /docs provides Basic
authentication for the patient routes. /health checks database connectivity.
The webhook requires its own Bearer token and is fail-closed if missing.

In a second terminal in the project root with the venv activated:

```powershell
python scripts/smoke_voice.py
```

This creates a synthetic patient via the actual webhook, checks the REST API,
checks retry idempotency and soft-deletes the test record. Do not use real data.

## 3. Public development tunnel (only after local checks)
Install cloudflared using the official Windows instructions:
https://developers.cloudflare.com/cloudflare-one/networks/connectors/cloudflare-tunnel/downloads/
Then run this in a separate terminal:

```powershell
cloudflared tunnel --url http://127.0.0.1:8000
```

Copy the generated HTTPS URL. Test /health and /dashboard (the latter must request
credentials). No database port should be exposed. Only synthetic data is allowed.
Quick Tunnels are temporary and have no uptime guarantee; Windows, Docker,
FastAPI and cloudflared must remain running. Restarting the tunnel may change
the URL, requiring a Vapi configuration update. Do not enable automatic billing
on Vapi if your budget is zero.

## 4. Vapi configuration
Use the existing Casey assistant. Replace the system prompt with
`vapi/system_prompt.txt`; keep the existing native end-call tool attached.
Create three **Function** tools using the individual JSON files in `vapi/`.
These files are tool-create request examples; in the dashboard enter the
function name, description and parameters from each file. Set each tool's
Server URL to the same HTTPS endpoint: YOUR_TUNNEL/voice/webhook.
Create a custom **Bearer Token** credential in Vapi whose token matches
VAPI_WEBHOOK_SECRET. Select that credential in each function tool's server
configuration (or use the equivalent Authorization: Bearer header if supported).
Do not use the reviewer password for this. Do not include the token in the URL.
Attach the three tools to the Casey assistant, publish, and confirm the
number is attached. Keep the existing managed model, voice and transcriber
unless they fail live tool calling. If necessary choose a tool-capable alternative.
For assistant-level server message configuration, enable tool-calls if required;
use the tool-specific server URL to avoid forwarding unrelated events.

Docs: https://docs.vapi.ai/tools/custom-tools
Authentication: https://docs.vapi.ai/server-url/server-authentication

## 5. Live review checklist
- Use synthetic data only; one brief browser voice test before a real call.
- Test normal registration; see the new patient on /dashboard.
- Test a correction, invalid DOB or ZIP, and a restart.
- Check Vapi call logs for tool results and duration/cost.
- Verify the provisioned US number actually answers calls.
- Keep the reviewer API base URL and dashboard URL current.

## Design decisions and limitations
- prepare_registration validates all fields and returns normalized data and a
  call-scoped token; only a keyed digest, expiry and call metadata are stored
  before confirmation. No patient record is created by prepare.
- register_patient requires the exact validated data, the latest token and
  confirmed=true; one registration per call, atomic save with a durable receipt.
  A repeated successful confirmation returns the same patient ID. A correction
  or reset invalidates the old token. Pending digests expire in 15 minutes;
  metadata rows remain until explicitly cleaned up.
- Explicit confirmation is attested by the LLM/tool request and governed by the
  prompt. The backend checks token/state/data but does not independently verify
  the caller's spoken words; live conversation quality must be tested.
- No caller-facing lookup/update tools: phone number alone is not reliable
  identity verification. Reviewer REST CRUD remains available. Duplicates
  across separate calls are not blocked (shared phone numbers are possible).
- Database migration and test suite were exercised with SQLite in the coding
  workspace; run the migration/smoke test against your actual PostgreSQL.
- Basic auth is suitable for this HTTPS synthetic-data demo, not a production
  patient registration service. No rate limiting, production privacy compliance,
  or permanent hosting is provided. Rotate the webhook secret only outside
  active calls. No real patient data or call transcripts should be collected.
