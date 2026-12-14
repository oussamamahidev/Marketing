# Backend evidence summary

Verdict: REJECTED

{
  "run_id": "20261010T012515Z",
  "verdict": "REJECTED",
  "http_scenarios": 359,
  "http_status_counts": {
    "PASS": 346,
    "BLOCKED": 2,
    "NOT IMPLEMENTED": 1,
    "FAIL": 7,
    "N/A": 3
  },
  "additional_load_requests": 102,
  "artifact_checks": {
    "PASS": 28,
    "NOT IMPLEMENTED": 3,
    "BLOCKED": 2,
    "N/A": 1,
    "FAIL": 3
  },
  "extracted_requirement_entries": 3247,
  "requirement_status_counts": {
    "BLOCKED": 2386,
    "PASS": 450,
    "N/A": 411
  },
  "coverage_policy": "Conservative: preserve all original paragraphs/list entries and repetition. Untested multi-clause requirements remain BLOCKED; structural file checks certify existence only."
}

This is a new-run machine-derived summary. Historical detailed defect narrative is in docs/qa/P00_P21_BACKEND_VALIDATION_REPORT.md; do not assume historical defects reproduce without checking this run.

| P00 | BLOCKED | Counter() | Documentation inspected; wording reconciliation and all operational ownership decisions are not fully verified. Meta review is external. |
| P01 | BLOCKED | Counter({'PASS': 1}) | Image/startup/quality gates inspected. Complete repeat-install and independent image-layer scanner coverage are not demonstrated. |
| P02 | FAIL | Counter({'PASS': 4}) | PostgreSQL outage returns HTTP 500 instead of canonical dependency-unavailable 503 (D05); other middleware samples passed. |
| P03 | BLOCKED | Counter({'PASS': 3, 'FAIL': 1}) | Fresh migrations, disposable migration rollback and outage durability passed; sustained pool exhaustion/session-leak coverage is incomplete. |
| P04 | BLOCKED | Counter({'PASS': 14}) | Executed signed identity/RBAC/resource-denial samples passed. Every permission and every existing foreign resource combination was not demonstrated. |
| P05 | BLOCKED | Counter({'PASS': 18}) | Budget/stock/margin/rate samples passed. All state/objective/CTA/increase-cooldown boundaries lack public workflow evidence; dispatch violates stock minimum (D04). |
| P06 | BLOCKED | Counter({'PASS': 4}) | Real commerce adapters and recorded reads exercised. Optional-field combinations/all service fault permutations remain unverified. |
| P07 | BLOCKED | Counter({'PASS': 5, 'BLOCKED': 1, 'NOT IMPLEMENTED': 1}) | OAuth callback/account linking absent. Supported start/read/disconnect sampled; real encrypted vault/provider lifecycle not proven. |
| P08 | BLOCKED | Counter({'PASS': 7}) | Actual MCP adapter and read faults sampled. Composite simulator cannot prove real Meta compatibility or every raw tool/account combination. |
| P09 | BLOCKED | Counter({'PASS': 21}) | Create/get/list/concurrent replay/pagination sampled. No editing API for material-field/version-conflict approval journey. |
| P10 | FAIL | Counter({'PASS': 46, 'BLOCKED': 1, 'FAIL': 1}) | Actual graph ran; D02 cost race and D03 failed-attempt accounting. Full real-model 98% dataset evaluation unavailable. |
| P11 | BLOCKED | Counter({'PASS': 22}) | Persisted exact-payload SQL approval/repeated decision survives restart. Material-edit stale-version tests have no edit API. Native durable LangGraph checkpoint/interrupt absent; P11 allows an equivalent SQL boundary. |
| P12 | FAIL | Counter({'PASS': 10, 'FAIL': 4}) | D01 publication fails after provider creation; D04 stock minimum not revalidated. Remaining staged publication cases blocked by these defects. |
| P13 | FAIL | Counter() | Two real recovery processes fail D01; no periodic reconciliation task registered. No successful recovered publication. |
| P14 | BLOCKED | Counter({'PASS': 6}) | Ownership/detail/list/unpublished action denials sampled. Successful publication prerequisite failed; active campaign pause/resume and ambiguous action recovery blocked. |
| P15 | BLOCKED | Counter({'PASS': 3}) | Real workers consumed tasks, Beat configuration inspected, Redis/worker recovery sampled. No published campaign; populated sync/redelivery/dedup and rate-budget outcomes blocked. |
| P16 | BLOCKED | Counter({'PASS': 4, 'N/A': 3}) | Missing-data/date/ownership endpoints sampled. Zero authoritative performance/commerce snapshots; known-total profitability and realistic populated queries blocked by publication. |
| P17 | BLOCKED | Counter({'PASS': 2}) | Young-campaign insufficient-data and foreign campaign denial passed. Populated evidence-based diagnosis blocked by publication/synchronization. |
| P18 | BLOCKED | Counter({'PASS': 9}) | Real SSE framing/replay/disconnect/restart and thread denials sampled. All intents, retention/context/cost edge cases not demonstrated. |
| P19 | FAIL | Counter({'PASS': 10, 'FAIL': 1}) | SQL immutable audit and switch stops provider writes. Switch publication error is D01; existing foreign notifications and in-flight/queued switch race unverified. |
| P20 | BLOCKED | Counter({'PASS': 138}) | Actual fixed-minute Redis caps/CORS/body/SSRF metadata/IDOR samples passed. Full workspace secret gate flags generated artifacts; no independent container scanner evidence. |
| P21 | FAIL | Counter({'PASS': 19}) | Local OTLP/Sentry scrubbing and one alert evaluation passed. D06 publish-failure counter misses failure; production thresholds and hosted delivery unavailable. |
