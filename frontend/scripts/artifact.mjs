import { createHash } from 'node:crypto';
import { existsSync, readFileSync, readdirSync, writeFileSync, statSync, lstatSync } from 'node:fs';
import { dirname, resolve, relative } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';
const frontend = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const dist = resolve(frontend, 'dist');
const hash = (data) => createHash('sha256').update(data).digest('hex');
function files(dir) {
  return readdirSync(dir).flatMap((name) => {
    const path = resolve(dir, name);
    if (lstatSync(path).isSymbolicLink()) throw new Error('Artifact symlinks are not allowed');
    return statSync(path).isDirectory() ? files(path) : [path];
  });
}
const all = files(dist).filter((path) => relative(dist, path) !== 'artifact-manifest.json');
const text = all
  .filter((p) => /\.(js|html|css|json)$/.test(p))
  .map((p) => readFileSync(p, 'utf8'))
  .join('\n');
const forbidden = [
  'fixture-bearer',
  'browser-fixture-',
  'isolated-browser-fixture',
  'escaped fixture answer',
  'F04 isolated fixture seller',
  'act_fixture',
  'fixture-model-v1',
  'fixture-prompt-v1',
  'BEGIN PRIVATE KEY',
  'BEGIN RSA PRIVATE KEY',
  'docker-local-identity-key-not-a-secret',
  'state-test-secret',
];
for (const marker of forbidden)
  if (text.includes(marker))
    throw new Error('Production artifact contains a protected/test marker');
for (const p of all)
  if (/(^|\/)(tests|src|node_modules|dist-harness|\.env)(\/|$)|\.map$/.test(relative(dist, p)))
    throw new Error('Unexpected production artifact file');
const entries = all.sort().map((p) => ({
  path: relative(dist, p),
  sha256: hash(readFileSync(p)),
  bytes: statSync(p).size,
  ...(/\.(js|css)$/.test(p) ? { gzip_bytes: gzipSync(readFileSync(p)).length } : {}),
}));
const target = resolve(dist, 'artifact-manifest.json');
const mode = process.argv[2] ?? 'check';
if (mode === 'create') {
  const index = process.argv.indexOf('--source-sha');
  const source = process.argv[index + 1];
  if (index < 0 || !/^[0-9a-f]{40}$/.test(source ?? ''))
    throw new Error('Supply an exact source commit SHA');
  writeFileSync(
    target,
    JSON.stringify(
      {
        schema_version: 1,
        source_sha: source,
        api_origin: 'same-origin',
        backend_contract_sha256: hash(
          readFileSync(resolve(frontend, 'docs/backend-contract.snapshot.json')),
        ),
        openapi_sha256: hash(readFileSync(resolve(frontend, 'docs/openapi.snapshot.json'))),
        files: entries,
      },
      null,
      2,
    ) + '\n',
  );
} else {
  if (mode !== 'check' || !existsSync(target))
    throw new Error('Create and retain the build manifest before verification');
  const manifest = JSON.parse(readFileSync(target, 'utf8'));
  const sourceIndex = process.argv.indexOf('--source-sha');
  if (sourceIndex >= 0 && manifest.source_sha !== process.argv[sourceIndex + 1])
    throw new Error('Artifact source commit differs from the image revision');
  // Gzip size is measurement metadata: bundled compressors differ across platforms.
  // Release integrity is the exact path set, raw byte length and SHA-256 of each file.
  const integrity = (items) => items.map(({ path, sha256, bytes }) => ({ path, sha256, bytes }));
  if (JSON.stringify(integrity(manifest.files)) !== JSON.stringify(integrity(entries)))
    throw new Error('Built asset bytes differ from the artifact manifest');
}
const js = entries.filter((e) => e.path.endsWith('.js'));
console.log(
  JSON.stringify(
    {
      artifact_files: entries.length,
      javascript_bytes: js.reduce((s, e) => s + e.bytes, 0),
      javascript_gzip_bytes: js.reduce((s, e) => s + e.gzip_bytes, 0),
      manifest_sha256: hash(readFileSync(target)),
      fixture_markers: 'absent',
    },
    null,
    2,
  ),
);
