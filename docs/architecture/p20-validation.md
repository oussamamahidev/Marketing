Implementation: PASS
Unit Tests: PASS
Integration Tests: PASS
Security: PASS
Architecture: PASS
Regression: PASS
Overall: PASS

# P20 testing and validation review

Review date: 2026-10-08. This checkpoint includes adversarial tests added after
the initial P20 implementation review.

Review scope: verified HTTP admission, headers, browser policy, media-reference
validation, scan tooling and their existing API/SQL/worker/container boundaries.

## Evidence

- Final default regression/documentation/security gate: 893 passed, 98 explicitly deselected integration tests.
- Ruff lint: all checks passed; formatter: 334 files already formatted.
- Strict mypy: no issues in 264 source/test files.
- Real disposable PostgreSQL: 85 passed, 906 other tests explicitly deselected.
- Docker/image/real Redis: 13 passed, 978 other tests explicitly deselected.
- Explicit security and AI evaluation selection: 197 passed, 8 container cases explicitly deselected and covered by the container run.
- Complete locked toolchain audit: 103 packages, zero known advisories; no skipped package checks.
- Secret scan: 17 individually reviewed synthetic/example candidates, zero new fingerprints; no whole-file exemption.

All 991 distinct tests across the three configured selections passed. The
explicit security/AI selection overlaps that total. No critical integration
category was silently skipped. Lint, formatting, strict types, the complete
locked dependency audit and candidate-specific secret scan were freshly rerun.

## Proven defects and focused fixes

**Malformed Redis counters:** a negative counter granted extra allowance;
`00`, `+1` and `1.5` passed Lua numeric conversion but failed Redis INCR after
earlier buckets had already incremented. Redis script execution is isolated from
other clients, but script errors do not roll back prior writes. The fix validates
stored counters as canonical nonnegative decimal integers before writes. Invalid
counters return the existing safe dependency error without changing any bucket.
No quota or central business value changed.

- Production file: `src/marketing_ai/security/rate_limit.py`.
- Proof: `test_invalid_late_counter_denies_without_changing_other_buckets` in
  `tests/security/test_rate_limits.py` uses real Redis, places the poisoned value
  in the last of four seeded buckets and compares every value before/after.
- Before the fix: four failed cases and one passing existing corruption case.
  After the fix: all five passed; the full 13-test container suite also passed.

**Logging fallback disclosure:** a mapping/list `outcome` raised TypeError during
set membership. Python's logging fallback then printed raw message arguments to
stderr, bypassing the safe formatter. Both event-family branches now require a
string before testing the controlled outcome vocabulary; malformed extras are
omitted without formatter failure.

- Production file: `src/marketing_ai/core/logging.py`.
- Proof: `test_unexpected_outcome_types_cannot_trigger_logging_secret_fallback`
  in `tests/security/test_secret_redaction.py` captures formatted output and
  fallback stderr for both formats and assistant/performance/commerce events.
- Before the fix: all 12 added cases exposed the synthetic argument canary.
  After the fix: all 14 logging cases passed, including the two prior cases.

Only those two production files changed during this testing checkpoint. Existing
tests were retained; 17 new cases were added. No migration, dependency update,
new product endpoint or automatic secret-baseline update was introduced.

## Applicability and review decisions

Identity/IDOR/authorization apply: common admission consumes verified claims only;
existing foreign campaign/thread/approval tests remain required. No tenant query
or financial permission rule is relaxed. Cookie-only identity remains denied.

Missing/invalid configuration applies: byte ceiling is required and positive;
malformed/wildcard origins and invalid storage hosts fail validation. No numeric
body policy is invented; its deployment value remains an owner decision. Empty
CORS is a safe closed browser policy, not a production wildcard.

Body/page/text boundaries apply: actual byte below/at/above, chunked UTF-8,
false/duplicate/huge lengths and compressed input are tested. Ambiguous
length/transfer framing and duplicate encoding/origin/auth headers are also
rejected, and SSE retains no-store/no-transform. Existing page,
instruction, token, cost and budget boundaries remain in the prior regression
suites. Quotas use the named approved settings, not copied policy literals.

Dependency/malformed/timeout/cancellation cases apply: Redis errors and unexpected
replies produce canonical 503; cancellation propagates with fixed outcome
metrics. Invalid late counters close admission without partial counter writes.
Cancellation may consume ephemeral
capacity, never authorizes external retry. Liveness stays independent.

Concurrency and replay apply: real Redis admits exactly the configured seller
capacity across concurrent users; another seller is independent; denied checks
change none, expiry restores capacity. Replayed HTTP calls are charged normally;
SQL idempotency/approval/execution remain authoritative and are regression tested.
P20 adds no durable state or migration, so no new migration test is necessary.

Expired credentials/stale financial state/partial external effects remain in the
existing P07/P11–P19 suites. P20 introduces no external mutation, OAuth lifecycle
or state transition. Its new failure states happen before protected handlers.
Missing resources and foreign references remain safe scoped 404s when admitted.

SSRF cases apply to metadata: private/loopback literals, local names, userinfo,
schemes, ports, encoded authority, backslash/control, suffix and malformed-parser
attacks are denied. No server media fetch exists, so DNS/redirect network tests
would test an invented feature. The threat model explicitly requires address
validation/pinning and every-hop validation before a future downloader is added.

Logging/metrics apply: arbitrary message/args/exceptions/sensitive extras are
dropped across allowlisted events. Mapping/list outcome fields are safely omitted
without invoking logging's raw-argument fallback. Admission counters/latency use fixed category
and outcome labels, no tenant/principal/path/credential labels. API IDs remain
correlation values, not rate identity. The existing registry has no new public
metrics route in P20.

Supply chain checks apply: a locked security group and hash-required all-group
audit complement candidate-specific secret review. Network/scanner/skip failures
are not clean passes. Git history, image OS provenance/vulnerabilities, zero-day
coverage and live provider acceptance are outside this source/Python audit.

## Remaining deployment responsibilities

Supply an approved body cap and protected Redis configuration before using
authenticated APIs. Configure actual frontend origins, ingress TLS/HSTS/header
and slow-client/concurrency controls, restricted runtime SQL privileges and
trusted provider/vault/identity composition. A Redis restart resets its ephemeral
traffic allowance; PostgreSQL daily spending remains authoritative. The fixed
minute algorithm permits boundary bursts.

The previously documented resume fresh-stock/policy gap and provider/scheduler
composition prerequisites are not closed by HTTP rate admission. Local gates do
not claim live Meta publication, frontend security certification or a production
launch approval. No user volume or live ad account was modified.
