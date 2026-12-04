import json
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse, Response
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

from agent import route_query, detect_attack, endless_tarpit_stream, log_attack, get_threat_logs
from database import init_real_db, execute_real_query, calculate_similarity

app = FastAPI(
    title="Project Mirage - AI Honeypot API",
    description="Dynamic AI-driven interception and synthetic data router",
    version="1.0.0"
)

# Seed the real SQLite employees table on startup
init_real_db()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    query: str

def get_client_ip(request: Request) -> str:
    """Extracts the real client IP forwarded by Nginx."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    real_ip = request.headers.get("x-real-ip")
    if real_ip:
        return real_ip.strip()
    return request.client.host if request.client else "unknown"

@app.get("/")
def read_root():
    return {"status": "active", "service": "Mirage AI Defense Router"}

@app.get("/logs")
def fetch_threat_logs():
    """Endpoint for the React SOC dashboard to fetch historical threat intel."""
    return get_threat_logs()

@app.post("/query")
async def process_query(payload: QueryRequest, request: Request):
    query = payload.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query cannot be empty.")

    attacker_ip = get_client_ip(request)
    is_attack = detect_attack(query)

    if is_attack:
        if "limit" not in query.lower() or "limit=999" in query.lower().replace(" ", ""):
            log_attack(query, "endless_tarpit", attacker_ip, None)
            return StreamingResponse(endless_tarpit_stream(query), media_type="application/json")

        result = route_query(query)
        records = result.get("data", []) if isinstance(result, dict) else result
        similarity = calculate_similarity(records if isinstance(records, list) else [])
        realism_pct = similarity.get("overall_realism_score_pct") if isinstance(similarity, dict) else None

        log_attack(query, "groq_dynamic_honeypot", attacker_ip, realism_pct)

        # Stealth response: return ONLY raw data so the attacker cannot detect the honeypot
        return Response(content=json.dumps({"data": records}, indent=2), media_type="application/json")

    # Benign query -> execute against the REAL SQLite employees table
    real_result = execute_real_query(query)
    return Response(content=json.dumps({"data": real_result}, indent=2), media_type="application/json")