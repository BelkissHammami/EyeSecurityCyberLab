curl http://localhost:8000/metrics | Select-String "honeypot_hits_total|login_fail_total|waf_block_total|bruteforce_lock_total"
```

**What do you see?** Send me the output.

You should see something like:
```
honeypot_hits_total 1.0
login_fail_total{ip="172.18.0.1"} 6.0
waf_block_total{pattern="xss_script"} 1.0
bruteforce_lock_total 1.0