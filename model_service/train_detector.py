import duckdb, pandas as pd
from sklearn.ensemble import IsolationForest
import joblib, os

DB = '../websec.duckdb' if os.path.exists('../websec.duckdb') else 'websec.duckdb'
con = duckdb.connect(DB)

# Feature aggregation per IP
q = """
SELECT ip,
       SUM(CASE WHEN status=401 THEN 1 ELSE 0 END) AS failed_logins_1h,
       AVG(latency_ms) AS avg_latency,
       COUNT(*) AS total_requests,
       AVG(payload_entropy) AS avg_entropy,
       COUNT(DISTINCT path) AS distinct_paths
FROM logs
GROUP BY ip
"""
df = con.execute(q).fetchdf()

if df.empty:
    print("No data available in DuckDB. Run logs_to_duckdb.py after collecting logs.")
    exit(1)

# Replace NaNs
df = df.fillna(0)

feature_cols = ['failed_logins_1h','avg_latency','total_requests','avg_entropy','distinct_paths']
X = df[feature_cols]

# Train IsolationForest
clf = IsolationForest(n_estimators=100, contamination=0.02, random_state=42)
clf.fit(X)

joblib.dump({'model':clf, 'features': feature_cols, 'ips': df['ip'].tolist()}, 'anomaly_model.joblib')
print("Saved anomaly_model.joblib with", len(df), "rows")