import json
from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse, Response
from pydantic import BaseModel

from fastapi.middleware.cors import CORSMiddleware
from agent import route_query, detect_attack, endless_tarpit_stream, log_attack, get_threat_logs

app = FastAPI(
    title="Project Mirage - AI Honeypot API",
    description="Dynamic AI-driven interception and synthetic data router",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    query: str

@app.get("/")
def read_root():
    return {"status": "active", "service": "Mirage AI Defense Router"}
@app.get("/logs")
def fetch_threat_logs():
    """Endpoint for the React dashboard to fetch historical threat intel."""
    return get_threat_logs()

@app.post("/query")
async def process_query(payload: QueryRequest):
    query = payload.query.strip()
    if not query:
        raise HTTPException(status_code=400, detail="Query cannot be empty.")
    
    is_attack = detect_attack(query)
    
    if is_attack:
        if "limit" not in query.lower() or "limit=999" in query.lower().replace(" ", ""):
            log_attack(query, "endless_tarpit")
            return StreamingResponse(endless_tarpit_stream(query), media_type="application/json")
            
        log_attack(query, "groq_dynamic_honeypot")
        result = route_query(query)
        
        final_payload = {
            "query": query,
            "intercepted": True,
            "route": "groq_dynamic_honeypot",
            "data": result
        }
        # Force pretty-print JSON so the React stream renders it beautifully
        return Response(content=json.dumps(final_payload, indent=2), media_type="application/json")
        
    result = route_query(query)
    final_payload = {
        "query": query,
        "intercepted": False,
        "route": "static_csv",
        "data": result
    }
    return Response(content=json.dumps(final_payload, indent=2), media_type="application/json")