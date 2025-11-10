# app/utils.py
import math
from collections import Counter as PyCounter
import logging, json, time

logger = logging.getLogger("websec.utils")
logger.setLevel(logging.INFO)

def shannon_entropy(s: str) -> float:
    if not s:
        return 0.0
    counts = PyCounter(s)
    probs = [float(v) / len(s) for v in counts.values()]
    return -sum(p * math.log2(p) for p in probs)

def safe_log_json(payload: dict):
    try:
        logger.info(json.dumps(payload))
    except Exception:
        logger.info("log-error: could not json-serialize payload at %s", int(time.time()))

def geoip_lookup_stub(ip: str) -> dict:
    return {"country": "UNKNOWN", "asn": None}
