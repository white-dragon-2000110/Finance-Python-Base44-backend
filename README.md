# Python API (FastAPI) — Railway Ready
## Run locally
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m uvicorn app.main:app --reload --port 8080
```
## Endpoints
- GET /health
- GET /metrics
- POST /auth/login  # returns demo JWT
- GET /users        # reads from Postgres (header: x-tenant: A|B)
- POST /tenants     # admin-only (stub)
