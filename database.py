import sqlite3
import pandas as pd
from faker import Faker
import random
import hashlib
from collections import Counter

fake = Faker()
REAL_DB_PATH = "mirage_real_corp.db"
CSV_PATH = "employee_credentials.csv"

def generate_credentials(num_records=500):
    data = []
    departments = ['Engineering', 'HR', 'Finance', 'Executive', 'IT_Support']
    
    for _ in range(num_records):
        first = fake.first_name()
        last = fake.last_name()
        username = f"{first.lower()}.{last.lower()}"
        raw_password = fake.password(length=12)
        hashed_pw = hashlib.sha256(raw_password.encode()).hexdigest()
        
        data.append({
            "emp_id": fake.unique.random_number(digits=6),
            "username": username,
            "email": f"{username}@miragecorp.internal",
            "department": random.choice(departments),
            "password_hash": hashed_pw,
            "last_login_ip": fake.ipv4(),
            "last_login_time": fake.date_time_this_year().isoformat()
        })
        
    return pd.DataFrame(data)

def init_real_db():
    """Seeds the real SQLite 'employees' table from employee_credentials.csv."""
    conn = sqlite3.connect(REAL_DB_PATH)
    df = pd.read_csv(CSV_PATH)
    df.to_sql("employees", conn, if_exists="replace", index=False)
    conn.close()

def execute_real_query(query: str):
    """Executes benign SELECT queries against the real SQLite employees table."""
    if not query.strip().lower().startswith("select"):
        return {"error": "Only read-only SELECT queries are permitted on the real database."}
    try:
        conn = sqlite3.connect(REAL_DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(query)
        rows = [dict(row) for row in cursor.fetchmany(25)]
        conn.close()
        return rows
    except Exception as e:
        return {"error": f"SQL execution error: {str(e)}"}

def calculate_similarity(synthetic_records: list):
    """Compares synthetic decoy records against the real SQLite employees table."""
    if not isinstance(synthetic_records, list) or not synthetic_records or not isinstance(synthetic_records[0], dict):
        return {"status": "skipped", "reason": "Synthetic output is not a list of structured records."}

    conn = sqlite3.connect(REAL_DB_PATH)
    real_df = pd.read_sql_query("SELECT * FROM employees", conn)
    conn.close()

    real_cols = set(real_df.columns)
    synth_cols = set(synthetic_records[0].keys())

    # 1. Schema Fidelity (Jaccard similarity of column names)
    schema_score = round((len(real_cols & synth_cols) / len(real_cols | synth_cols)) * 100, 2)

    # 2. Department Distribution Similarity (1 - Total Variation Distance)
    dept_score = 0.0
    if "department" in synth_cols:
        real_dist = real_df["department"].value_counts(normalize=True).to_dict()
        synth_counts = Counter(r.get("department") for r in synthetic_records)
        total_s = sum(synth_counts.values()) or 1
        synth_dist = {k: v / total_s for k, v in synth_counts.items()}
        all_depts = set(real_dist.keys()) | set(synth_dist.keys())
        tvd = 0.5 * sum(abs(real_dist.get(d, 0) - synth_dist.get(d, 0)) for d in all_depts)
        dept_score = round((1 - tvd) * 100, 2)

    # 3. Format Fidelity (numeric emp_id + valid department values)
    valid_depts = set(real_df["department"].unique())
    format_hits = 0
    for r in synthetic_records:
        id_ok = str(r.get("emp_id", "")).isdigit()
        dept_ok = r.get("department") in valid_depts
        if id_ok and dept_ok:
            format_hits += 1
    format_score = round((format_hits / len(synthetic_records)) * 100, 2)

    overall = round((schema_score * 0.4) + (dept_score * 0.3) + (format_score * 0.3), 2)

    return {
        "real_table_rows": len(real_df),
        "synthetic_sample_rows": len(synthetic_records),
        "schema_fidelity_pct": schema_score,
        "department_distribution_similarity_pct": dept_score,
        "format_fidelity_pct": format_score,
        "overall_realism_score_pct": overall
    }

if __name__ == "__main__":
    df = generate_credentials(500)
    df.to_csv(CSV_PATH, index=False)
    init_real_db()
    print(f"Successfully generated {len(df)} records and seeded {REAL_DB_PATH}!")