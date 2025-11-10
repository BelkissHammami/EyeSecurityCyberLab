import duckdb
con = duckdb.connect("websec.duckdb")

print("Checking security events...")
query = "SELECT * FROM logs WHERE event IS NOT NULL LIMIT 10"
df = con.execute(query).df()
print(df.to_string())

con.close()