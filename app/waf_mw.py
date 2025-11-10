import re,json,time
from fastapi import Request
from fastapi.responses import JSONResponse
from prometheus_client import Counter
from utils import safe_log_json


WAF_BLOCK=Counter('waf_block_total','Number of requests blocked by the WAF',['pattern'])
PATTERNS={
    "xss_script": re.compile(r"<script\b", re.IGNORECASE),
    "xss_onerror": re.compile(r"onerror\s*=", re.IGNORECASE),
    "sqli_union": re.compile(r"\bunion\s+select\b", re.IGNORECASE),
    "sqli_or1": re.compile(r"\bor\s+1=1\b", re.IGNORECASE),
    "sqli_drop": re.compile(r"\bdrop\s+table\b", re.IGNORECASE),
    "sql_comment": re.compile(r";\s*--", re.IGNORECASE)
}
async def waf_middleware(request:Request,call_next):
    now=time.time()
    ip=request.client.host
    if request.method in ("POST", "PUT", "PATCH"):
        try:
            raw =await request.body()
            text=raw.decode('utf-8', errors='ignore')
        except Exception:
            text=""
        for name,pattern in PATTERNS.items():
            if pattern.search(text):
                try:
                    WAF_BLOCK.labels(pattern=name).inc()
                except Exception:
                    WAF_BLOCK.inc()
                safe_log_json({
                    "ts": int(now),
                    "event": "waf_block",
                    "ip": ip,
                    "path": str(request.url.path),
                    "pattern": name,
                    "sample": text[:250]
                })
                return JSONResponse({"detail": "Request blocked by WAF"}, status_code=403)
    return await call_next(request)
