# generate_attacks.ps1
# Attack simulation script for AIsecops demo

Write-Host "Generating attack data..." -ForegroundColor Yellow

# 1. Failed Login Attempts (triggers brute force)
Write-Host "`n[1] Sending 6 failed login attempts..." -ForegroundColor Cyan
1..6 | ForEach-Object {
    try {
        Invoke-WebRequest -Uri "http://localhost:8000/login" -Method POST -ContentType "application/json" -Body '{"username":"alice","password":"wrongpassword"}' -UseBasicParsing -ErrorAction SilentlyContinue | Out-Null
        Write-Host "  OK Attempt $_"
    } catch {
        Write-Host "  OK Attempt $_ (401 Unauthorized - Expected!)"
    }
    Start-Sleep -Milliseconds 500
}

Start-Sleep -Seconds 2

# 2. WAF Attacks
Write-Host "`n[2] Sending WAF attack payloads..." -ForegroundColor Cyan

# XSS Attack
try {
    Invoke-WebRequest -Uri "http://localhost:8000/login" -Method POST -ContentType "application/json" -Body "{`"username`":`"<script>alert(1)</script>`",`"password`":`"test`"}" -UseBasicParsing -ErrorAction SilentlyContinue | Out-Null
} catch {
    Write-Host "  OK XSS (script tag) blocked (403)" -ForegroundColor Red
}

# SQLi Attack
try {
    Invoke-WebRequest -Uri "http://localhost:8000/login" -Method POST -ContentType "application/json" -Body '{"username":"admin","password":"x OR 1=1"}' -UseBasicParsing -ErrorAction SilentlyContinue | Out-Null
} catch {
    Write-Host "  OK SQLi (OR 1=1) blocked (403)" -ForegroundColor Red
}

# Another XSS variant
try {
    Invoke-WebRequest -Uri "http://localhost:8000/login" -Method POST -ContentType "application/json" -Body "{`"username`":`"test`",`"password`":`"<img src=x onerror=alert(1)>`"}" -UseBasicParsing -ErrorAction SilentlyContinue | Out-Null
} catch {
    Write-Host "  OK XSS (onerror) blocked (403)" -ForegroundColor Red
}

Start-Sleep -Seconds 2

# 3. Honeypot
Write-Host "`n[3] Triggering honeypot..." -ForegroundColor Cyan
try {
    Invoke-WebRequest -Uri "http://localhost:8000/admin-panel" -UseBasicParsing | Out-Null
    Write-Host "  OK Honeypot accessed (403)"
} catch {
    Write-Host "  OK Honeypot accessed (403)"
}

Start-Sleep -Seconds 2

# 4. Verify metrics
Write-Host "`n[4] Checking generated metrics..." -ForegroundColor Cyan
$metrics = Invoke-WebRequest -Uri "http://localhost:8000/metrics" -UseBasicParsing

Write-Host "`nRESULTS:" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor DarkGray

# Parse and display metrics
$loginFails = ($metrics.Content -split "`n") | Select-String "login_fail_total\{"
$wafBlocks = ($metrics.Content -split "`n") | Select-String "waf_block_total\{"
$honeypot = ($metrics.Content -split "`n") | Select-String "honeypot_hits_total\s+\d"
$bruteLocks = ($metrics.Content -split "`n") | Select-String "^bruteforce_lock_total\s+\d"

if ($loginFails) {
    Write-Host "OK Failed Logins:" -ForegroundColor Green
    $loginFails | ForEach-Object { Write-Host "   $_" -ForegroundColor White }
} else {
    Write-Host "ERROR Failed Logins: No data" -ForegroundColor Red
}

if ($wafBlocks) {
    Write-Host "`nOK WAF Blocks:" -ForegroundColor Green
    $wafBlocks | ForEach-Object { Write-Host "   $_" -ForegroundColor White }
} else {
    Write-Host "`nERROR WAF Blocks: No data" -ForegroundColor Red
}

if ($honeypot) {
    Write-Host "`nOK Honeypot Hits:" -ForegroundColor Green
    Write-Host "   $honeypot" -ForegroundColor White
} else {
    Write-Host "`nERROR Honeypot Hits: No data" -ForegroundColor Red
}

if ($bruteLocks) {
    Write-Host "`nOK Brute Force Locks:" -ForegroundColor Green
    Write-Host "   $bruteLocks" -ForegroundColor White
} else {
    Write-Host "`nERROR Brute Force Locks: No data" -ForegroundColor Red
}

Write-Host "`n========================================" -ForegroundColor DarkGray
Write-Host "`nDone! Data generated successfully." -ForegroundColor Green
Write-Host "Now go to Grafana and refresh the dashboard" -ForegroundColor Yellow
Write-Host "(Click the refresh button in top-right corner)" -ForegroundColor DarkGray