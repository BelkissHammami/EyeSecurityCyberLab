from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse, Response, HTMLResponse
import time, json, logging, math
from collections import Counter as PyCounter
from prometheus_client import Counter, Gauge, Histogram, generate_latest, CONTENT_TYPE_LATEST
from waf_mw import waf_middleware
from bruteforce_mw import bruteforce_middleware

app = FastAPI()
app.middleware("http")(waf_middleware)
app.middleware("http")(bruteforce_middleware)

# --- Logging setup ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- Prometheus metrics ---
LOGIN_SUCCESS = Counter('login_success_total', 'Number of successful logins')
HTTP_REQS = Counter('http_requests_total', 'HTTP requests', ['method', 'endpoint'])
HTTP_STATUS = Counter('http_status_total', 'HTTP responses by status', ['status'])
HONEYPOT = Counter('honeypot_hits_total', 'Honeypot hits')
THREAT_INTEL = Counter('threatintel_hits_total', 'Threat intel hits')

HTTP_LATENCY = Histogram(
    'http_request_latency_ms',
    'Request latency in ms',
    ['endpoint'],
    buckets=[10, 50, 100, 200, 500, 1000, 2000, 5000]
)

PAYLOAD_ENTROPY_GAUGE = Gauge('payload_entropy', 'Shannon entropy of last request payload')
PAYLOAD_ENTROPY_HIST = Histogram(
    'payload_entropy_hist',
    'Payload entropy histogram',
    buckets=[0, 1, 2, 3, 4, 5, 6, 8, 12]
)

# Dummy user database
USERS = {'alice': "password"}

# --- Utility: Shannon Entropy ---
def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = PyCounter(s)
    probs = [float(v) / len(s) for v in counts.values()]
    return -sum(p * math.log2(p) for p in probs)

# --- Security Telemetry Middleware ---
@app.middleware("http")
async def security_telemetry(request: Request, call_next):
    now = time.time()
    ip = request.client.host

    try:
        body = await request.body()
        body_text = body.decode('utf-8', errors='ignore')
    except Exception:
        body_text = ""

    # --- Payload entropy tracking
    try:
        entropy = shannon_entropy(body_text)
        PAYLOAD_ENTROPY_GAUGE.set(entropy)
        PAYLOAD_ENTROPY_HIST.observe(entropy)
    except Exception as e:
        logger.exception("Entropy compute error: %s", e)
        entropy = 0.0

    # --- Measure latency
    start = time.time()
    response = await call_next(request)
    latency_ms = round((time.time() - start) * 1000, 2)
    HTTP_LATENCY.labels(endpoint=request.url.path).observe(latency_ms)

    # --- HTTP metrics
    HTTP_REQS.labels(method=request.method, endpoint=request.url.path).inc()
    HTTP_STATUS.labels(status=response.status_code).inc()

    # --- Structured logs
    logger.info(json.dumps({
        "ts": int(now),
        "ip": ip,
        "path": str(request.url.path),
        "method": request.method,
        "status": response.status_code,
        "latency_ms": latency_ms,
        "payload_entropy": entropy
    }))

    return response

# --- Routes ---
@app.post("/login")
async def login(request: Request):
    ip = request.client.host
    try:
        data = await request.json()
    except Exception:
        data = {}

    username = data.get('username')
    password = data.get('password')

    if username and USERS.get(username) == password:
        LOGIN_SUCCESS.inc()
        logger.info(json.dumps({
            "ts": int(time.time()),
            "event": "login_success",
            "ip": ip,
            "username": username
        }))
        return JSONResponse({"status": "ok"})
    else:
        logger.warning(json.dumps({
            "ts": int(time.time()),
            "event": "login_failed",
            "ip": ip,
            "username": username
        }))
        raise HTTPException(status_code=401, detail="Invalid credentials")

@app.get("/data")
async def data():
    return {'data': "public info"}

@app.get("/admin-panel")
async def admin_panel(request: Request):
    ip = request.client.host
    HONEYPOT.inc()
    logger.warning(json.dumps({
        "ts": int(time.time()),
        "event": "honeypot_access",
        "ip": ip,
        "path": "/admin-panel"
    }))
    return HTMLResponse("<h1>403 Forbidden</h1>", status_code=403)

@app.get("/metrics")
def metrics():
    res = generate_latest()
    return Response(res, media_type=CONTENT_TYPE_LATEST)