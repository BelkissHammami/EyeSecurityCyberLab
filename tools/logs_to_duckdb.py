# tools/logs_to_duckdb.py
import duckdb
import json
import os
import sys
import re

DB = "websec.duckdb"
LOG_FILE = "logs.jsonl"

# Create connection
con = duckdb.connect(DB)

# Create table
con.execute("""
CREATE TABLE IF NOT EXISTS logs(
    ts BIGINT,
    ip VARCHAR,
    path VARCHAR,
    method VARCHAR,
    username VARCHAR,
    status INT,
    latency_ms DOUBLE,
    payload_entropy DOUBLE,
    event VARCHAR
)
""")

if not os.path.exists(LOG_FILE):
    print(f"ERROR: {LOG_FILE} not found!")
    print("Run: docker logs websec_app --tail 5000 2>&1 | Out-File -FilePath logs.jsonl -Encoding UTF8")
    sys.exit(1)

count = 0
skipped = 0

print("Reading logs...")

# Read file with error handling
try:
    with open(LOG_FILE, encoding='utf-8', errors='ignore') as fh:
        lines = fh.readlines()
except Exception as e:
    print(f"ERROR reading file: {e}")
    sys.exit(1)

print(f"Processing {len(lines)} lines...")

# Regex to extract JSON from log lines
json_pattern = re.compile(r'\{.*\}')

for line in lines:
    line = line.strip()
    if not line:
        continue
    
    # Extract JSON part using regex
    match = json_pattern.search(line)
    if not match:
        skipped += 1
        continue
    
    json_str = match.group(0)
    
    try:
        record = json.loads(json_str)
        
        # Extract fields (with defaults)
        ts = record.get('ts', 0)
        ip = record.get('ip', 'unknown')
        path = record.get('path', '/')
        method = record.get('method', 'GET')
        username = record.get('username', None)
        status = record.get('status', 0)
        latency_ms = record.get('latency_ms', 0.0)
        payload_entropy = record.get('payload_entropy', 0.0)
        event = record.get('event', None)
        
        # Insert into DuckDB
        con.execute("""
            INSERT INTO logs VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [ts, ip, path, method, username, status, latency_ms, payload_entropy, event])
        
        count += 1
        
        # Progress indicator
        if count % 100 == 0:
            print(f"  Processed {count} records...")
        
    except json.JSONDecodeError as e:
        skipped += 1
        continue
    except Exception as e:
        print(f"Warning: Error processing record: {e}")
        skipped += 1
        continue

con.commit()
con.close()

print(f"\n✅ Successfully imported {count} log records to {DB}")
if skipped > 0:
    print(f"⚠️  Skipped {skipped} non-JSON lines")

if count == 0:
    print("\n❌ No logs imported!")
    print("\nTroubleshooting:")
    print("1. Generate more activity with the attack script")
    print("2. Re-export logs: docker logs websec_app --tail 5000 2>&1 | Out-File -FilePath logs.jsonl -Encoding UTF8")
else:
    print(f"\n📊 Next step: Query the database")
    print(f"   duckdb {DB}")