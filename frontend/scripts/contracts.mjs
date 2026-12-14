import { spawnSync } from 'node:child_process';
import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const frontend = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const root = resolve(frontend, '..');
const python = resolve(root, '.venv/bin/python');
const script = resolve(frontend, 'scripts/contracts.py');
const update = process.argv[2] === 'update';
if (!existsSync(python))
  throw new Error('Run uv sync --locked in the backend root before checking source contracts.');
for (const [kind, name] of [
  ['manifest', 'backend-contract.snapshot.json'],
  ['openapi', 'openapi.snapshot.json'],
]) {
  const result = spawnSync(python, ['-B', script, kind], {
    cwd: root,
    encoding: 'utf8',
    maxBuffer: 2 * 1024 * 1024,
  });
  if (result.status !== 0)
    throw new Error(
      'Contract construction failed; inspect the backend schema configuration. No providers were started.',
    );
  const canonical = JSON.stringify(JSON.parse(result.stdout), null, 2) + '\n';
  const target = resolve(frontend, 'docs', name);
  if (update) writeFileSync(target, canonical);
  else if (!existsSync(target) || readFileSync(target, 'utf8') !== canonical)
    throw new Error(
      `${name} drifted. Review backend changes, update the map/snapshot and regenerate types; never repair Python to pass this check.`,
    );
  console.log(`${update ? 'Updated' : 'PASS'} ${name}`);
}
