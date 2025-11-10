# query_db.py
import duckdb

con = duckdb.connect('websec.duckdb')

print('=' * 60)
print('DUCKDB DATABASE ANALYSIS')
print('=' * 60)

# Total logs
print('\n[1] Total Logs:')
result = con.execute('SELECT COUNT(*) AS total FROM logs').fetchall()
print(f'   Total records: {result[0][0]}')

# Top IPs
print('\n[2] Top IPs by Activity:')
query = '''
SELECT ip, 
       COUNT(*) AS total_requests,
       SUM(CASE WHEN status=401 THEN 1 ELSE 0 END) AS failed_logins,
       SUM(CASE WHEN status=403 THEN 1 ELSE 0 END) AS waf_blocks,
       ROUND(AVG(latency_ms), 2) AS avg_latency
FROM logs 
GROUP BY ip 
ORDER BY total_requests DESC
LIMIT 10
'''
df = con.execute(query).df()
print(df.to_string())

# Endpoints
print('\n[3] Top Endpoints:')
query = '''
SELECT path, 
       COUNT(*) AS requests,
       ROUND(AVG(latency_ms), 2) AS avg_latency_ms
FROM logs 
GROUP BY path 
ORDER BY requests DESC
LIMIT 10
'''
df = con.execute(query).df()
print(df.to_string())

# Status codes
print('\n[4] HTTP Status Distribution:')
query = '''
SELECT status, COUNT(*) AS count
FROM logs
GROUP BY status
ORDER BY count DESC
'''
df = con.execute(query).df()
print(df.to_string())

# Security events
print('\n[5] Security Events:')
query = '''
SELECT event, COUNT(*) AS count 
FROM logs 
WHERE event IS NOT NULL 
GROUP BY event
ORDER BY count DESC
'''
df = con.execute(query).df()
if not df.empty:
    print(df.to_string())
else:
    print('   No security events logged')

# Failed logins
print('\n[6] Failed Login Attempts:')
query = '''
SELECT ip, username, COUNT(*) AS attempts
FROM logs
WHERE status = 401 AND username IS NOT NULL
GROUP BY ip, username
ORDER BY attempts DESC
LIMIT 10
'''
df = con.execute(query).df()
if not df.empty:
    print(df.to_string())
else:
    print('   No failed logins recorded')

# High entropy payloads
print('\n[7] Suspicious Payloads (High Entropy):')
query = '''
SELECT ip, path, method, payload_entropy, status
FROM logs
WHERE payload_entropy > 3.0
ORDER BY payload_entropy DESC
LIMIT 10
'''
df = con.execute(query).df()
if not df.empty:
    print(df.to_string())
else:
    print('   No high-entropy payloads detected')

con.close()
print('\n' + '=' * 60)