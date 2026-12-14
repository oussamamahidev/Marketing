# Validation log, 14 December 2026

The final suite counts include all parameters. The TSV removes parameter data, so repeated test names are expected. The frontend copy used the same installed modules in a temporary workspace to avoid modifying project output. Commands are relative to the project or the frontend as appropriate. JUnit output destinations have been made relative.

| Check | Command | Exit | Evidence |
|---|---|---|---|
| Lint | .venv/bin/ruff check --no-cache . | 0 | All checks passed |
| Format | .venv/bin/ruff format --check --no-cache --output-format concise . | 1 | Two Markdown files require formatting |
| Types | .venv/bin/mypy --cache-dir=/tmp/ma-mypy src tests | 0 | 299 files |
| Default | .venv/bin/python -B -m pytest -p no:cacheprovider -q --tb=short --junitxml=cases.xml | 0 | 1,078 passed in 34.80s, 134 deselected |
| Infrastructure | .venv/bin/python -B -m pytest -p no:cacheprovider -q -m 'database or container' --tb=short --junitxml=infra.xml | 0 | 134 passed in 91.73s, 1,078 deselected |
| Client types | npm run typecheck | 0 | TypeScript completed |
| Client unit | npm run test:run | 0 | 15 files, 189 passed in 7.03s |
| Static build | npm run build | 0 | local production build |
| Browser | npm run test:e2e | 0 | 43 passed in 25.3s with isolated data |
| Additional probe | PYTHONPATH=. .venv/bin/python -B report/scripts/check-missing-approval.py | 0 | RESOURCE_NOT_FOUND, executions 0, gateway calls 0 |

Final suites total 1,444 passed with zero failures and zero skips. Exclude the extra probe, screenshot actions and HTTP measurements. See python-results.tsv and frontend-results.txt. Formatting exceptions are README_DEEP_CODE_MASTERCLASS_DARIJA.md and README_MASTERCLASS_DARIJA.md.

## Initial unsuccessful attempt

The command ./scripts/dev-compose.sh --profile tools run --rm --no-deps tools python -m pytest -q -o cache_dir=/tmp/pytest -m database --tb=short returned failure with 89 passed, 1,091 deselected and 32 setup errors under tests/dr/test_restore_procedure.py in 41.23s. A restore dependency command failed (DEPENDENCY_COMMAND_FAILED). These cases subsequently ran from the host with Docker access in the infrastructure selection. The exact missing dependency in the tools container remains unresolved. No change was made to the tests.

## Chapter 4 safety evidence

| Case | Path | Function or observation |
|---|---|---|
| B01 | tests/unit/ai/test_structured_schema.py | test_ai_generation_rejects_invalid_command_boundaries_without_work |
| B02 | tests/api/test_admin_controls.py | test_admin_requires_both_explicit_capability_and_platform_flag |
| B03 | tests/security/test_tenant_isolation.py | test_cross_seller_and_missing_references_fail_as_same_scoped_not_found |
| B04 | tests/unit/domain/test_budget.py | test_daily_budget_rejects_above_maximum_and_negative_active_total |
| B05 | tests/unit/campaigns/test_publish_preconditions.py | test_stock_change_after_preparation_blocks_meta_write |
| B06 | report/scripts/check-missing-approval.py | In-memory gateway probe. Unrelated approval only, no dispatch. |
| B07 | tests/unit/campaigns/test_publish_preconditions.py | test_material_tampering_after_preparation_fails_closed_without_meta_write |
| B08 | tests/integration/campaigns/test_publish_idempotency.py | test_actual_publication_commits_consumed_decision_and_replays_after_session_restart |
| B09 | tests/contract/meta/test_meta_publish_contract.py | test_expired_credential_blocks_publish_before_an_http_call |
| B10 | tests/resilience/test_meta_timeout_after_create.py | test_timeout_after_external_create_reconciles_one_existing_campaign |
| B11 | tests/unit/campaigns/test_publish_preconditions.py | test_partial_external_success_requires_reconciliation |
| B12 | tests/integration/database/test_session.py | test_real_database_readiness_and_independent_liveness |
| B08 | tests/integration/campaigns/test_publish_idempotency.py | test_concurrent_idempotency_record_creation_returns_one_execution |
