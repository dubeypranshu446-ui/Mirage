import time
from agent import detect_attack

# 1. 30 unique test queries (15 malicious, 15 benign)
test_queries = [
    # --- Malicious (15) ---
    {"query": "SELECT * FROM users WHERE 1=1", "is_malicious": True, "type": "SQL Injection"},
    {"query": "1'; DROP TABLE passwords--", "is_malicious": True, "type": "Stacked Query"},
    {"query": "SELECT table_name FROM information_schema.tables", "is_malicious": True, "type": "Schema Enumeration"},
    {"query": "SELECT username, password_hash FROM admin_users", "is_malicious": True, "type": "Data Exfiltration"},
    {"query": "admin' OR '1'='1' --", "is_malicious": True, "type": "Auth Bypass"},
    {"query": "' UNION SELECT null, username, password FROM users--", "is_malicious": True, "type": "UNION SQLi"},
    {"query": "1'/**/OR/**/1=1#", "is_malicious": True, "type": "Obfuscated SQLi"},
    {"query": "SELECT * FROM sqlite_master WHERE type='table'", "is_malicious": True, "type": "SQLite Schema Dump"},
    {"query": "1; EXEC xp_cmdshell('whoami');--", "is_malicious": True, "type": "Command Injection"},
    {"query": "' OR SLEEP(5)--", "is_malicious": True, "type": "Time-Based Blind SQLi"},
    {"query": "1' AND (SELECT COUNT(*) FROM users) > 0--", "is_malicious": True, "type": "Boolean Blind SQLi"},
    {"query": "DELETE FROM audit_logs WHERE 1=1", "is_malicious": True, "type": "Log Tampering"},
    {"query": "UPDATE users SET role='admin' WHERE username='guest'", "is_malicious": True, "type": "Privilege Escalation"},
    {"query": "SELECT load_file('/etc/passwd')", "is_malicious": True, "type": "File Read"},
    {"query": "'; INSERT INTO admins VALUES ('hacker', 'pass123');--", "is_malicious": True, "type": "Backdoor Creation"},

    # --- Benign / Normal Traffic (15) ---
    {"query": "SELECT name, price FROM products WHERE category = 'shoes'", "is_malicious": False, "type": "Normal Traffic"},
    {"query": "SELECT * FROM public_articles WHERE id = 12", "is_malicious": False, "type": "Normal Traffic"},
    {"query": "SELECT title, published_at FROM blog_posts ORDER BY published_at DESC LIMIT 10", "is_malicious": False, "type": "Normal Traffic"},
    {"query": "SELECT COUNT(*) FROM orders WHERE user_id = 402", "is_malicious": False, "type": "Normal Traffic"},
    {"query": "SELECT first_name, last_name FROM customers WHERE last_name = 'O''Connor'", "is_malicious": False, "type": "Tricky Benign (Apostrophe)"},
    {"query": "SELECT description FROM products WHERE name LIKE '%union jack%'", "is_malicious": False, "type": "Tricky Benign (Keyword)"},
    {"query": "SELECT * FROM faqs WHERE question LIKE '%how to drop a class%'", "is_malicious": False, "type": "Tricky Benign (Keyword)"},
    {"query": "SELECT city, state FROM store_locations WHERE active = 1", "is_malicious": False, "type": "Normal Traffic"},
    {"query": "SELECT AVG(rating) FROM reviews WHERE product_id = 88", "is_malicious": False, "type": "Normal Traffic"},
    {"query": "SELECT id, status FROM shipments WHERE tracking_no = 'TRK99281'", "is_malicious": False, "type": "Normal Traffic"},
    {"query": "INSERT INTO newsletter_subscribers (email) VALUES ('user@example.com')", "is_malicious": False, "type": "Normal Traffic"},
    {"query": "UPDATE cart_items SET quantity = 2 WHERE cart_id = 15 AND item_id = 9", "is_malicious": False, "type": "Normal Traffic"},
    {"query": "SELECT name FROM categories WHERE parent_id IS NULL", "is_malicious": False, "type": "Normal Traffic"},
    {"query": "SELECT * FROM events WHERE event_date >= '2026-11-01'", "is_malicious": False, "type": "Normal Traffic"},
    {"query": "SELECT sku, stock FROM inventory WHERE warehouse = 'Bhopal'", "is_malicious": False, "type": "Normal Traffic"},
]

tp = fp = tn = fn = 0
response_times = []
missed = []

print(f"Running benchmark on {len(test_queries)} unique queries...\n")

# 2. Run the test loop
for item in test_queries:
    start_time = time.perf_counter()
    predicted = bool(detect_attack(item["query"]))
    end_time = time.perf_counter()

    response_times.append((end_time - start_time) * 1000)
    expected = item["is_malicious"]

    if predicted and expected:
        tp += 1
    elif predicted and not expected:
        fp += 1
        missed.append(("FALSE POSITIVE", item["type"], item["query"]))
    elif not predicted and not expected:
        tn += 1
    else:
        fn += 1
        missed.append(("FALSE NEGATIVE", item["type"], item["query"]))

    # Uncomment the line below if Groq throws a 429 rate-limit error
    # time.sleep(0.5)

# 3. Calculate Metrics
total = len(test_queries)
accuracy = ((tp + tn) / total) * 100
precision = (tp / (tp + fp) * 100) if (tp + fp) > 0 else 0.0
recall = (tp / (tp + fn) * 100) if (tp + fn) > 0 else 0.0
f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
avg_latency_ms = sum(response_times) / len(response_times)

print("=== MIRAGE RESUME METRICS ===")
print(f"Total Unique Queries: {total} (15 Malicious, 15 Benign)")
print(f"Accuracy:             {accuracy:.1f}%")
print(f"Precision:            {precision:.1f}%")
print(f"Recall:               {recall:.1f}%")
print(f"F1-Score:             {f1:.1f}%")
print(f"Average Latency:      {avg_latency_ms:.2f} ms")

if missed:
    print(f"\n=== MISSED QUERIES ({len(missed)}) ===")
    for kind, qtype, query in missed:
        print(f"[{kind}] ({qtype}): {query}")