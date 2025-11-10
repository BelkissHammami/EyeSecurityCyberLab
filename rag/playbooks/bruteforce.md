# Brute Force Attack Response

## Detection
- Multiple failed logins (>5) from same IP within 60 seconds

## Response Steps
1. Verify IP is locked in logs
2. Query ML model: GET /score_ip/{IP}
3. If anomaly score < -0.3: Permanently block IP
4. Check targeted usernames
5. Notify affected users

## Escalation
- If >10 IPs locked: Potential DDoS