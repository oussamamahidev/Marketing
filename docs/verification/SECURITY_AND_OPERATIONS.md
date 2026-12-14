# Security and operational acceptance

Production remains blocked until every mandatory security gate passes. The secret baseline was not expanded to waive findings.

## Executed security checks

- 2026-10-20 frontend `npm audit --json`: zero reported vulnerabilities, [current result](evidence/current/continuation-npm-audit.log).
- Current source-secret scan timed out at its 180-second process deadline and failed closed: [attempt](evidence/current/continuation-security.log). This incomplete run does not supersede or clear the earlier findings.
- Current backend local image scan reports 161 matches (55 High, 50 Medium, 10 Low, 46 Negligible): [Grype output](evidence/current/continuation-backend-image-scan.log). The database refreshed after an initial stale warning. Findings include vendor not-fixed/wont-fix dispositions; these are scanner findings, not proof that every package is exploitable in this app. No exception, weakened severity threshold or unsupported claim of remediation is made. Security/platform owner must select a supported patched image or review explicit risk dispositions; rescan the exact resulting digest.

- [Original secret/dependency gate](evidence/current/security.log): dependency audit passed, secret scan failed. Many findings are high-entropy historical artifact values; classification must be reviewed before treating any as benign. Candidate counts are not confirmed leaked-credential counts.
- The gate now omits scanning its own fingerprint database and reports grouped counts rather than copying candidate hashes into new logs. Every unreviewed candidate still fails. Source/fixtures/artifacts are still scanned; no directory-wide exception was introduced.
- API/security tests exercise canonical errors, RBAC, tenant scoping, request body/rate limits, Redis fail-closed admission, CORS, header safety and secret scrubbing. Tests are not proof of production TLS/secret custody.
- Container scanner policy remains the repository CI policy; stale/unavailable vulnerability databases cannot produce a clean acceptance result.

## Operations

Local Docker uses private generated credentials, internal PostgreSQL/Redis networking, loopback API binding, nonroot/read-only service containers and bounded worker settings. Local demonstration inputs are not approved production sizing.

The fresh-stack script makes a separate temporary checkout and unique Compose project, uses no owner `.env`, and cleans only its own resources. Outage/restart evidence must prove SQL durability and dependency errors. Health is separated from provider readiness; Beat PID health is not proof of scheduled recovery.

The current Beat composition registers performance synchronization and assistant retention. Periodic stale publication reconciliation is missing. Multiple scheduler instances, full provider failure recovery, poison-message behavior and approved load acceptance need explicit operational evidence before production.

Backup/restore tests prove disposable encrypted artifact mechanics. Managed PITR/WAL, key restoration, Redis admission behavior after restore, external mutation reconciliation, incident cutover and measured production RPO/RTO remain separate gates. Alert thresholds/destinations need owner-approved configuration and actual delivery evidence.

Read-only review must never dump `.env`, full `docker inspect`, resolved Compose environment or logs containing raw provider errors. Review secret findings locally without sharing candidate values.
