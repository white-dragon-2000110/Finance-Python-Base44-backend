import os, time, jwt
from fastapi import FastAPI, Header, HTTPException, Depends
from fastapi.responses import PlainTextResponse
from prometheus_client import CollectorRegistry, generate_latest, CONTENT_TYPE_LATEST, ProcessCollector, PlatformCollector
import psycopg
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()
app = FastAPI(title="Python API (FastAPI)")

PORT = int(os.getenv("PORT", "8080"))
JWT_SECRET = os.getenv("JWT_SECRET", "dev_secret")

registry = CollectorRegistry()
ProcessCollector(registry=registry)
PlatformCollector(registry=registry)

def get_pool(tenant: str):
    dsn = os.getenv(f"TENANT_{tenant.upper()}_DATABASE_URL")
    if not dsn:
        raise HTTPException(status_code=500, detail=f"missing DSN for tenant {tenant}")
    return psycopg.connect(dsn)

class LoginBody(BaseModel):
    email: str

@app.get("/health")
def health(x_tenant: str | None = Header(default="A")):
    try:
        with get_pool(x_tenant) as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT 1")
        return {"ok": True, "tenant": x_tenant}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    data = generate_latest(registry)
    return PlainTextResponse(content=data.decode("utf-8"), media_type=CONTENT_TYPE_LATEST)

@app.post("/auth/login")
def login(body: LoginBody):
    token = jwt.encode({"sub": body.email, "role": "admin" if body.email.startswith("admin") else "user"}, JWT_SECRET, algorithm="HS256")
    return {"token": token}

def require_admin(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="missing token")
    token = authorization[len("Bearer "):]
    try:
        claims = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        if claims.get("role") != "admin":
            raise HTTPException(status_code=403, detail="forbidden")
    except Exception:
        raise HTTPException(status_code=401, detail="invalid token")

@app.get("/users")
def users(x_tenant: str | None = Header(default="A")):
    try:
        with get_pool(x_tenant) as conn, conn.cursor() as cur:
            cur.execute("SELECT id, email, role, created_at FROM users ORDER BY created_at DESC LIMIT 50")
            cols = [d[0] for d in cur.description]
            rows = [dict(zip(cols, r)) for r in cur.fetchall()]
            return rows
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/tenants")
def tenants(admin=Depends(require_admin)):
    return {"status": "stub", "message": "Provision tenant via Terraform in real flow"}
