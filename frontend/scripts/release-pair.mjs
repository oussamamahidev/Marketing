// Offline preflight only. Authenticating CI/attestations/reviewer evidence belongs to protected deployment.
import { readFileSync } from 'node:fs';
const file = process.argv[2];
if (!file) throw new Error('Supply a release-pair record; no deployment is performed');
const value = JSON.parse(readFileSync(file, 'utf8'));
const digest = (v) =>
  typeof v === 'string' && /^[a-z0-9][a-z0-9./:_-]*@sha256:[0-9a-f]{64}$/.test(v);
const sha = (v) => typeof v === 'string' && /^[0-9a-f]{64}$/.test(v);
const evidence = (v) => typeof v === 'string' && v.trim().length > 0;
const issues = [];
if (value.schema_version !== 1 || !/^[0-9a-f]{40}$/.test(value.source_sha ?? ''))
  issues.push('Exact reviewed source commit required');
if (!digest(value.frontend_image) || !digest(value.backend_image))
  issues.push('Immutable frontend and backend registry digests required');
if (!sha(value.frontend_manifest_sha256) || !sha(value.backend_contract_sha256))
  issues.push('Artifact and backend contract hashes required');
for (const name of ['frontend_ci_run_id', 'backend_staging_run_id', 'paired_staging_run_id'])
  if (!Number.isSafeInteger(value[name]) || value[name] <= 0) issues.push(`${name} required`);
if (
  value.staging?.result !== 'PASS' ||
  value.staging.frontend_image !== value.frontend_image ||
  value.staging.backend_image !== value.backend_image
)
  issues.push('Passed staging evidence for this exact pair required');
if (
  value.security?.result !== 'PASS' ||
  value.security.frontend_image !== value.frontend_image ||
  !evidence(value.security.evidence)
)
  issues.push('Exact frontend security scan evidence required');
for (const gate of ['backend_acceptance', 'host_acceptance'])
  if (value[gate]?.result !== 'PASS' || !evidence(value[gate]?.evidence))
    issues.push(`${gate} passed evidence required`);
if (
  value.protected_review?.environment !== 'production' ||
  value.protected_review.approved !== true ||
  !evidence(value.protected_review.evidence)
)
  issues.push('Protected production reviewer approval required');
if (
  !digest(value.rollback_pair?.frontend_image) ||
  !digest(value.rollback_pair?.backend_image) ||
  !evidence(value.rollback_pair?.compatibility_evidence)
)
  issues.push('Previously tested compatible rollback pair required');
console.log(
  JSON.stringify(
    { result: issues.length ? 'BLOCKED' : 'PASS', preflight_only: true, issues },
    null,
    2,
  ),
);
if (issues.length) process.exitCode = 1;
