import httpx
import redis.asyncio as redis
from fastapi import FastAPI, Request, Response, HTTPException, Depends, status
from fastapi.responses import StreamingResponse
from sqlmodel import Session, select

from config import settings
from database import get_session
from models import APIKey, Organization, OrgContext

# 1. Initialize App & Redis
app = FastAPI(title="OTel Ingest Gateway")
redis_client = redis.from_url(settings.REDIS_URL)


# --- DEPENDENCY 1: AUTHENTICATION ---
async def get_current_org(
        request: Request,
        session: Session = Depends(get_session)
) -> OrgContext:
    """
    Validates X-API-KEY, finds the Org, and returns context.
    Uses a fast in-memory LRU cache would be better for prod,
    but for now we hit SQLite (it's fast enough for dev).
    """
    api_key_header = request.headers.get("x-api-key")
    if not api_key_header:
        raise HTTPException(status_code=401, detail="Missing X-API-KEY header")

    # 1. Lookup Key in DB
    statement = select(APIKey).where(APIKey.key == api_key_header, APIKey.is_active == True)
    key_record = session.exec(statement).first()

    if not key_record:
        raise HTTPException(status_code=403, detail="Invalid API Key")

    # 2. Get Org Details
    org = session.get(Organization, key_record.org_id)
    if not org:
        raise HTTPException(status_code=403, detail="Orphaned API Key")

    # 3. Return Context (Pass this to the rate limiter)
    return OrgContext(
        org_id=org.id,
        tier=org.tier,
        rate_limit=1000  # Hardcoded for now, could be column in DB
    )


# --- DEPENDENCY 2: RATE LIMITING ---
async def check_rate_limit(
        org: OrgContext = Depends(get_current_org)
) -> str:
    """
    Increments a Redis counter for this Org.
    Returns the Org ID if allowed, raises 429 if blocked.
    """
    key = f"rate:{org.org_id}"

    # INCR the counter
    current_count = await redis_client.incr(key)

    # If first request, set expiry (1 minute window)
    if current_count == 1:
        await redis_client.expire(key, 60)

    if current_count > org.rate_limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded"
        )

    return org.org_id


# --- THE ENDPOINT: INGESTION ---
@app.post("/v1/traces")
async def proxy_traces(
        request: Request,
        org_id: str = Depends(check_rate_limit)
):
    """
    Streams binary Protobuf data directly to Tempo.
    Injects the 'X-Scope-OrgID' header for multi-tenancy.
    """
    # We use a persistent client for better performance
    async with httpx.AsyncClient() as client:
        try:
            # 1. Prepare Headers (Inject Tenant ID)
            # We copy original headers but overwrite host/length
            proxy_headers = {
                "Content-Type": request.headers.get("Content-Type", "application/x-protobuf"),
                "X-Scope-OrgID": org_id,  # <--- THE MAGIC SAUCE (Multi-tenancy)
            }

            # 2. Stream to Tempo
            # We don't read the body into RAM; we stream the iterator
            req = client.build_request(
                "POST",
                settings.TEMPO_INGEST_URL,
                headers=proxy_headers,
                content=request.stream()
            )

            r = await client.send(req, stream=True)

            # 3. Stream Response Back
            return StreamingResponse(
                r.aiter_raw(),
                status_code=r.status_code,
                background=r.aclose  # Close connection when done
            )

        except httpx.ConnectError:
            raise HTTPException(status_code=503, detail="Tempo Backend Unavailable")


# Health Check
@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)