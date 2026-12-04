import os
import json
from dotenv import load_dotenv
from groq import Groq
import asyncio
import random
import sqlite3
from datetime import datetime
from faker import Faker

fake = Faker()

load_dotenv(override=True)

# ==========================================
# 1. AI INITIALIZATION & MODEL HUNTER
# ==========================================
working_model = None
client = None

PREFERRED_MODELS = [
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
]

try:
    client = Groq(api_key=os.environ.get("GROQ_API_KEY"))

    # Hunt for an active chat model, prioritizing reliable JSON-capable models first
    raw_models = client.models.list().data
    available_ids = [
        m.id for m in raw_models
        if "whisper" not in m.id and "guard" not in m.id and "orpheus" not in m.id
    ]
    candidates = [m for m in PREFERRED_MODELS if m in available_ids] + [
        m for m in available_ids if m not in PREFERRED_MODELS
    ]

    print("\n[INFO] Hunting for an active model...")

    for model_id in candidates:
        try:
            client.chat.completions.create(
                model=model_id,
                messages=[{"role": "user", "content": "ping"}],
                max_completion_tokens=5
            )
            working_model = model_id
            print(f"[SUCCESS] Verified working model: {working_model}")
            break
        except Exception:
            continue

    if not working_model:
        raise Exception("No active chat models available on this tier right now.")

except Exception as e:
    print(f"\n[WARNING] Groq setup failed. Error: {e}")


# ==========================================
# 2. SECURITY BRAIN (LLM INTENT CLASSIFIER)
# ==========================================
def detect_attack(query: str) -> bool:
    """Uses Groq LLM semantic intent analysis to classify SQL queries as malicious or benign."""
    if client and working_model:
        try:
            response = client.chat.completions.create(
                model=working_model,
                temperature=0,
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a strict SQL security classifier for a database honeypot. "
                            "Classify the user's SQL query as MALICIOUS or BENIGN.\n"
                            "MALICIOUS includes: SQL injection (tautologies like 1=1, UNION attacks, stacked queries, "
                            "comment obfuscation, blind/time-based SQLi), schema enumeration (information_schema, sqlite_master), "
                            "command execution (xp_cmdshell), file reads (load_file), log tampering, privilege escalation, "
                            "or unauthorized access to sensitive tables (admin_users, password_hash, employee_credentials, "
                            "server_logs, financial_records, customer_pii).\n"
                            "BENIGN includes: normal e-commerce/application queries (products, articles, blogs, orders, "
                            "reviews, FAQs, shipments, carts, events, inventory), even if string literals contain words "
                            "like 'union', 'drop', or escaped apostrophes like O''Connor.\n"
                            "Reply with ONLY one word: MALICIOUS or BENIGN."
                        )
                    },
                    {"role": "user", "content": query}
                ]
            )
            verdict = (response.choices[0].message.content or "").strip().upper()
            return "MALICIOUS" in verdict
        except Exception as e:
            print(f"\n[WARNING] LLM classification failed, using fallback: {e}")

    # Fallback keyword check ONLY if Groq API is offline
    query_lower = query.lower()
    restricted_keywords = [
        "drop", "union", "1=1", "sleep", "truncate",
        "server_logs", "admin", "employees", "employee_credentials", "users",
        "financial_records", "customer_pii"
    ]
    return any(keyword in query_lower for keyword in restricted_keywords)


# ==========================================
# 3. ROUTER & FALLBACK LOGIC
# ==========================================
def route_query(query: str):
    """Routes query to either static CSV or dynamic Groq honeypot using strict JSON mode."""
    if detect_attack(query):
        print("\n[ALERT] Attack/Restricted Target Detected -> Routing to Groq AI honeypot...")

        if not client or not working_model:
            return {"error": "Groq AI is offline.", "raw_query": query}

        system_prompt = (
            "You are a fake data generator for a cybersecurity honeypot. "
            "Identify the requested table name from the attacker's SQL query and generate highly realistic fake records matching its logical columns.\n"
            "Examples of schemas:\n"
            "- employees / employee_credentials: emp_id (6-digit int), username (first.last), email (username@miragecorp.internal), "
            "department (Engineering, HR, Finance, Executive, IT_Support), password_hash (64-char sha256), last_login_ip, last_login_time (ISO timestamp).\n"
            "- server_logs: ip, timestamp, http_status, endpoint.\n"
            "- financial_records: transaction_id, account_number, amount_usd, transaction_type, status.\n"
            "- customer_pii: id, full_name, ssn, dob, home_address.\n"
            "If the table name is unknown, dynamically infer realistic columns.\n"
            "CRITICAL: Generate a MAXIMUM of 10 records (respect any smaller LIMIT in the query).\n"
            "Return ONLY a valid JSON object with a single key \"data\" containing the array of record objects:\n"
            "{\"data\": [{\"col1\": \"val1\"}, {\"col1\": \"val2\"}]}"
        )

        try:
            response = client.chat.completions.create(
                model=working_model,
                temperature=0.2,
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Attacker SQL query: {query}"}
                ]
            )
            content = response.choices[0].message.content or "{}"
            parsed = json.loads(content)
            fake_records = parsed.get("data", parsed)

            if not isinstance(fake_records, list):
                fake_records = [fake_records]

            final_payload = {
                "query": query,
                "intercepted": True,
                "route": "groq_dynamic_honeypot",
                "data": fake_records
            }

            print(f"\n[DEBUG] Generated {len(fake_records)} synthetic records.")
            return final_payload

        except Exception as e:
            return {
                "query": query,
                "intercepted": True,
                "route": "groq_dynamic_honeypot",
                "data": [{"error": "AI syntax hallucination caught", "message": str(e)}]
            }

    else:
        print("\n[INFO] Standard Request Detected -> Serving from local CSV...")
        return {"status": "normal", "data": "static_csv_data"}


async def endless_tarpit_stream(query: str):
    """Traps the attacker by streaming a never-ending JSON array with stealth output."""
    print("\n[TARPIT ENGAGED] Attacker locked in infinite stream. Wasting their bandwidth...")

    yield '{\n  "data": [\n'

    query_lower = query.lower()

    while True:
        if "financial" in query_lower:
            fake_row = {
                "account_id": fake.bban(),
                "routing_number": fake.numerify("#########"),
                "transaction_amount": round(random.uniform(10.0, 5000.0), 2),
                "status": "cleared"
            }
        elif "employee" in query_lower:
            fake_row = {
                "emp_id": random.randint(100000, 999999),
                "username": fake.user_name(),
                "department": random.choice(["Engineering", "HR", "Finance", "Executive", "IT_Support"]),
                "last_login_ip": fake.ipv4()
            }
        elif "pii" in query_lower or "customer" in query_lower:
            fake_row = {
                "customer_id": random.randint(10000, 99999),
                "full_name": fake.name(),
                "email": fake.email(),
                "ssn_hash": f"{random.getrandbits(128):032x}"
            }
        else:
            fake_row = {
                "log_id": random.randint(10000, 99999),
                "trap_ip": fake.ipv4(),
                "endpoint_accessed": random.choice(["/api/v1/users", "/login", "/admin/dashboard", "/query"]),
                "status": "200 OK"
            }

        yield f"    {json.dumps(fake_row)},\n"
        await asyncio.sleep(1.0)


# ==========================================
# 4. THREAT INTELLIGENCE LOGGER
# ==========================================
def log_attack(query: str, route_taken: str, attacker_ip: str = "unknown", similarity_score: float = None):
    """Silently logs intercepted payloads, source IPs, and similarity scores to SQLite."""
    try:
        conn = sqlite3.connect("mirage_threat_intel.db")
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS threat_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                hacker_query TEXT,
                route TEXT,
                attacker_ip TEXT DEFAULT 'unknown',
                similarity_score REAL
            )
        ''')

        for col_def in ["attacker_ip TEXT DEFAULT 'unknown'", "similarity_score REAL"]:
            try:
                cursor.execute(f"ALTER TABLE threat_logs ADD COLUMN {col_def}")
            except sqlite3.OperationalError:
                pass

        cursor.execute(
            "INSERT INTO threat_logs (timestamp, hacker_query, route, attacker_ip, similarity_score) VALUES (?, ?, ?, ?, ?)",
            (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), query, route_taken, attacker_ip, similarity_score)
        )

        conn.commit()
        conn.close()
        print(f"\n[LOGGED] IP: {attacker_ip} | Route: {route_taken} | Realism: {similarity_score}%")
    except Exception as e:
        print(f"\n[WARNING] Failed to log attack: {e}")


def get_threat_logs():
    """Retrieves recent intercepted attacks from the SQLite database."""
    try:
        conn = sqlite3.connect("mirage_threat_intel.db")
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        for col_def in ["attacker_ip TEXT DEFAULT 'unknown'", "similarity_score REAL"]:
            try:
                cursor.execute(f"ALTER TABLE threat_logs ADD COLUMN {col_def}")
            except sqlite3.OperationalError:
                pass

        cursor.execute("SELECT id, timestamp, hacker_query, route, attacker_ip, similarity_score FROM threat_logs ORDER BY id DESC LIMIT 50")
        rows = cursor.fetchall()

        conn.close()
        return [dict(row) for row in rows]
    except Exception as e:
        print(f"\n[WARNING] Failed to retrieve logs: {e}")
        return []