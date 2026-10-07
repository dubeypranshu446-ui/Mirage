import os
import json
from dotenv import load_dotenv
from groq import Groq
from langchain_groq import ChatGroq
from langchain_core.prompts import PromptTemplate
import asyncio
import random
import sqlite3
from datetime import datetime
from faker import Faker  # <-- NEW

fake = Faker()

load_dotenv(override=True)

# ==========================================
# 1. AI INITIALIZATION & MODEL HUNTER
# ==========================================
try:
    client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
    
    # Hunt for an active Llama/Qwen model, explicitly bypassing audio and gated models
    raw_models = client.models.list().data
    candidates = [
        m.id for m in raw_models 
        if "whisper" not in m.id and "guard" not in m.id and "orpheus" not in m.id
    ]
    
    print("\n[INFO] Hunting for an active model...")
    working_model = None
    
    for model_id in candidates:
        try:
            client.chat.completions.create(
                model=model_id,
                messages=[{"role": "user", "content": "ping"}],
                max_tokens=1
            )
            working_model = model_id
            print(f"[SUCCESS] Verified working model: {working_model}")
            break
        except Exception:
            continue
            
    if not working_model:
        raise Exception("No active chat models available on this tier right now.")

    llm = ChatGroq(model_name=working_model, temperature=0.7)
    
    # AI generates ONLY the internal array, leaving the outer JSON shell to Python
    prompt = PromptTemplate(
        input_variables=["hacker_query"],
        template="""You are a fake data generator for a cybersecurity honeypot.
        The attacker executed: {hacker_query}
        
        Identify the requested table name. Generate highly realistic fake records matching its logical columns.
        Examples of schemas:
        - server_logs: IPs, timestamps, HTTP status, endpoints.
        - employee_credentials: id, username, email, md5 hashes.
        - financial_records: transaction_id, account_number, amount_usd, transaction_type, status.
        - customer_pii: id, full_name, ssn, dob, home_address.
        If the table name is unknown, dynamically infer the best columns.
        
        CRITICAL: Generate a MAXIMUM of 10 records for stability. 
        
        Return ONLY a raw JSON ARRAY. Do NOT include markdown backticks. Do NOT wrap it in a dictionary.
        Format EXACTLY like this:
        [
          {{"col1": "val1", "col2": "val2"}},
          {{"col1": "val3", "col2": "val4"}}
        ]"""
    )
    
    chain = prompt | llm
except Exception as e:
    print(f"\n[WARNING] Groq setup failed. Error: {e}")
    chain = None


# ==========================================
# 2. SECURITY BRAIN
# ==========================================
def detect_attack(query: str) -> bool:
    """Analyzes the incoming SQL query to determine if it is malicious."""
    query_lower = query.lower()
    
    # Add ALL your Phase 1 table names here (e.g., "employees", "credentials", "transactions", etc.)
    restricted_keywords = [
        "drop", "union", "1=1", "sleep", "truncate", 
        "server_logs", "admin", "employees", "employee_credentials", "users","financial_records","customer_pii"
    ]
    
    if any(keyword in query_lower for keyword in restricted_keywords):
        return True
    return False


# ==========================================
# 3. ROUTER & FALLBACK LOGIC
# ==========================================
def route_query(query: str):
    """Routes query to either static CSV or dynamic Groq honeypot."""
    if detect_attack(query):
        print("\n[ALERT] Attack/Restricted Target Detected -> Routing to Groq AI honeypot...")
        
        if not chain:
            return {"error": "Groq AI is offline.", "raw_query": query}
            
        try:
            # 1. Ask AI for data
            response = chain.invoke({"hacker_query": query})
            
            # 2. Safely extract raw text from LangChain message
            content = response.content if hasattr(response, 'content') else str(response)
            
            # 3. Scrub rogue markdown and whitespace
            content = content.replace("```json", "").replace("```", "").strip()
                
            # 4. Parse ONLY the array from the AI
            fake_records = json.loads(content)
            
            # 5. Ensure it is always a list to prevent React maps from crashing
            if not isinstance(fake_records, list):
                fake_records = [fake_records]
                
            # 6. Let Python build the reliable outer shell
            final_payload = {
                "query": query,
                "intercepted": True,
                "route": "groq_dynamic_honeypot",
                "data": fake_records
            }
            
            print(f"\n[DEBUG] Sending to React: {json.dumps(final_payload, indent=2)}\n")
            return final_payload
            
        except Exception as e:
            # BULLETPROOF FALLBACK: Never crash the frontend
            return {
                "query": query, 
                "intercepted": True, 
                "route": "groq_dynamic_honeypot", 
                "data": [{"error": "AI syntax hallucination caught", "message": str(e)}]
            }
            
    else:
        print("\n[INFO] Standard Request Detected -> Serving from local CSV...")
        # NOTE: Add your query_static_csv(query) logic here if needed for normal traffic
        return {"status": "normal", "data": "static_csv_data"}

async def endless_tarpit_stream(query: str):
    """Traps the attacker by streaming a never-ending JSON array with highly realistic synthetic data."""
    print("\n[TARPIT ENGAGED] Attacker locked in infinite stream. Wasting their bandwidth...")
    
    yield '{\n  "query": "' + query + '",\n  "intercepted": true,\n  "route": "endless_tarpit",\n  "data": [\n'
    
    query_lower = query.lower()
    
    while True:
        # 1. Financial Records
        if "financial" in query_lower:
            fake_row = {
                "account_id": fake.bban(), 
                "routing_number": fake.numerify("#########"), # <-- FIXED HERE
                "transaction_amount": round(random.uniform(10.0, 5000.0), 2),
                "status": "cleared"
            }
        # 2. Employees / Credentials
        elif "employee" in query_lower:
            fake_row = {
                "emp_id": random.randint(1000, 9999),
                "username": fake.user_name(),
                "department": random.choice(["HR", "IT", "Finance", "Sales", "Engineering"]),
                "clearance_level": random.randint(1, 5)
            }
        # 3. Customer PII
        elif "pii" in query_lower or "customer" in query_lower:
            fake_row = {
                "customer_id": random.randint(10000, 99999),
                "full_name": fake.name(),
                "email": fake.email(),
                "ssn_hash": f"{random.getrandbits(128):032x}"
            }
        # 4. Server Logs (Default fallback)
        else:
            fake_row = {
                "log_id": random.randint(10000, 99999),
                "trap_ip": fake.ipv4(),
                "endpoint_accessed": random.choice(["/api/v1/users", "/login", "/admin/dashboard", "/query"]),
                "status": "connection_held"
            }
            
        yield f"    {json.dumps(fake_row)},\n"
        await asyncio.sleep(1.0)
# ==========================================
# 4. THREAT INTELLIGENCE LOGGER
# ==========================================
def log_attack(query: str, route_taken: str):
    """Silently logs intercepted payloads to a local SQLite database for SOC analysis."""
    try:
        # Connects to (or creates) a local database file in your Mirage folder
        conn = sqlite3.connect("mirage_threat_intel.db")
        cursor = conn.cursor()
        
        # Ensure the table exists
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS threat_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                hacker_query TEXT,
                route TEXT
            )
        ''')
        
        # Log the attack
        cursor.execute(
            "INSERT INTO threat_logs (timestamp, hacker_query, route) VALUES (?, ?, ?)",
            (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), query, route_taken)
        )
        
        conn.commit()
        conn.close()
        print(f"\n[LOGGED] Threat intel saved -> Route: {route_taken}")
    except Exception as e:
        print(f"\n[WARNING] Failed to log attack: {e}")
def get_threat_logs():
    """Retrieves recent intercepted attacks from the SQLite database."""
    try:
        conn = sqlite3.connect("mirage_threat_intel.db")
        conn.row_factory = sqlite3.Row # This formats the SQLite output as a dictionary
        cursor = conn.cursor()
        
        # Fetch the 50 most recent logs, newest first
        cursor.execute("SELECT id, timestamp, hacker_query, route FROM threat_logs ORDER BY id DESC LIMIT 50")
        rows = cursor.fetchall()
        
        conn.close()
        return [dict(row) for row in rows]
    except Exception as e:
        print(f"\n[WARNING] Failed to retrieve logs: {e}")
        return []