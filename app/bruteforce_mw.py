import time
from fastapi import Request
from fastapi.responses import JSONResponse
from prometheus_client import Counter, Gauge
from utils import safe_log_json

# --- Prometheus metrics ---
BRUTE_FAIL = Counter(
    'login_fail_total',
    'Failed logins (brute force detector)',
    ['ip']
)
BRUTE_LOCKS = Counter(
    'bruteforce_lock_total',
    'Number of times an IP was locked due to brute force'
)
BRUTE_LOCKED_GAUGE = Gauge(
    'bruteforce_currently_locked',
    'IPs currently locked (0/1)',
    ['ip']
)

# --- Internal state ---
Failed = {}
LOCKED = {}
MAX_FAIL = 5
WINDOW = 60
LOCK_TIME = 300

def record_failed(ip: str, ts: float):
    """Record a failed login attempt for an IP."""
    arr = Failed.get(ip, [])
    arr = [t for t in arr if t > ts - WINDOW]
    arr.append(ts)
    Failed[ip] = arr
    BRUTE_FAIL.labels(ip=ip).inc()
    return len(arr)

def lock_ip(ip: str, ts: float):
    """Lock IP after too many failed attempts."""
    LOCKED[ip] = ts + LOCK_TIME
    BRUTE_LOCKS.inc()
    BRUTE_LOCKED_GAUGE.labels(ip=ip).set(1)
    safe_log_json({
        "ts": int(ts),
        "event": "ip_locked",
        "ip": ip,
        "unlock_at": LOCKED[ip]
    })

def unlock_expired(now: float):
    """Unlock expired locks."""
    expired = [ip for ip, until in LOCKED.items() if now >= until]
    for ip in expired:
        del LOCKED[ip]
        BRUTE_LOCKED_GAUGE.labels(ip=ip).set(0)

async def bruteforce_middleware(request: Request, call_next):
    now = time.time()
    ip = request.client.host
    unlock_expired(now)

    # Check lock
    if ip in LOCKED and now < LOCKED[ip]:
        return JSONResponse(
            {"detail": "Temporarily locked due to suspicious activity"},
            status_code=429
        )

    # Continue request
    response = await call_next(request)

    # Monitor login endpoint only
    try:
        if request.url.path == "/login":
            if response.status_code == 401:
                fails = record_failed(ip, now)
                if fails >= MAX_FAIL:
                    lock_ip(ip, now)
            elif response.status_code == 200:
                if ip in Failed:
                    del Failed[ip]
    except Exception:
        pass

    return response
