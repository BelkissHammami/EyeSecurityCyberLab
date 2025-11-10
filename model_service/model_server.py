# model_service/model_server.py
from fastapi import FastAPI
import joblib, duckdb, numpy as np

app = FastAPI()

obj = joblib.load('anomaly_model.joblib')
clf = obj['model']
FEATURES = obj['features']

con = duckdb.connect('websec.duckdb')

@app.get("/score_ip/{ip}")
def score_ip(ip: str):
    # fetch aggregated features for this IP
    q = f"""
    SELECT failed_logins_1h, avg_latency, total_requests, avg_entropy, distinct_paths FROM (
      SELECT ip,
             SUM(CASE WHEN status=401 THEN 1 ELSE 0 END) AS failed_logins_1h,
             AVG(latency_ms) AS avg_latency,
             COUNT(*) AS total_requests,
             AVG(payload_entropy) AS avg_entropy,
             COUNT(DISTINCT path) AS distinct_paths
      FROM logs GROUP BY ip
    ) WHERE ip = '{ip}'
    """
    df = con.execute(q).fetchdf()
    if df.empty:
        return {"ip": ip, "anomaly": False, "score": None, "detail": "no-data"}
    X = df[FEATURES].fillna(0).to_numpy()
    score = float(clf.decision_function(X)[0])  # higher -> more normal; lower -> anomaly
    pred = int(clf.predict(X)[0] == -1)
    return {"ip": ip, "anomaly": bool(pred), "score": score}
