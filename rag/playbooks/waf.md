# WAF Block Response

## XSS Attacks
Pattern: <script>, onerror=
Action: Already blocked at edge

## SQLi Attacks
Pattern: UNION SELECT, OR 1=1
Action: Verify no bypass attempts

## Post-Incident
- Review attack patterns in DuckDB
- Update WAF signatures if needed