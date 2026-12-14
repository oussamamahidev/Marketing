import { cpSync, mkdirSync, mkdtempSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
const frontend = resolve(dirname(fileURLToPath(import.meta.url)), '..');
// Validate before creating a public-only context. No source, env or credentials copied.
execFileSync(process.execPath, [join(frontend, 'scripts/artifact.mjs'), 'check'], {
  stdio: 'pipe',
});
const target = mkdtempSync(join(tmpdir(), 'maroc-frontend-static-'));
cpSync(join(frontend, 'dist'), join(target, 'dist'), { recursive: true });
cpSync(join(frontend, 'Dockerfile.production'), join(target, 'Dockerfile'));
mkdirSync(join(target, 'scripts'));
mkdirSync(join(target, 'deployment'));
cpSync(join(frontend, 'scripts/artifact.mjs'), join(target, 'scripts/artifact.mjs'));
for (const name of ['nginx.conf.template', 'security-headers.conf', 'proxy.conf', 'start.sh'])
  cpSync(join(frontend, 'deployment', name), join(target, 'deployment', name));
console.log(target);
