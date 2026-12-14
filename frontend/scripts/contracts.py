"""Read source contracts and construct public OpenAPI without startup/provider I/O."""

import ast
import hashlib
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
source = root / "src" / "marketing_ai"
paths = sorted(
    set((source / "api" / "v1").glob("*.py"))
    | set((source / "api" / "schemas").glob("*.py"))
    | {
        source / "main.py",
        source / "api" / "dependencies.py",
        source / "api" / "error_handlers.py",
        source / "security" / "headers.py",
        source / "domain" / "identity" / "permissions.py",
        source / "domain" / "identity" / "principal.py",
        source / "domain" / "advertising" / "enums.py",
        source / "domain" / "advertising" / "meta_gateway.py",
        source / "application" / "campaigns" / "list_campaigns.py",
    }
)
routes = []
for path in sorted((source / "api" / "v1").glob("*.py")):
    tree = ast.parse(path.read_text())
    prefix = ""
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "APIRouter"
        ):
            prefix = next(
                (
                    kw.value.value
                    for kw in node.keywords
                    if kw.arg == "prefix" and isinstance(kw.value, ast.Constant)
                ),
                "",
            )
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for dec in node.decorator_list:
                if (
                    isinstance(dec, ast.Call)
                    and isinstance(dec.func, ast.Attribute)
                    and isinstance(dec.func.value, ast.Name)
                    and dec.func.value.id == "router"
                    and dec.func.attr in {"get", "post", "put", "patch", "delete"}
                ):
                    routes.append(
                        {
                            "method": dec.func.attr.upper(),
                            "path": prefix + dec.args[0].value,
                            "source": str(path.relative_to(root)),
                        }
                    )
manifest = {
    "routes": sorted(routes, key=lambda r: (r["path"], r["method"])),
    "source_sha256": {
        str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths
    },
}
if len(routes) != 31:
    raise SystemExit("Registered API surface changed; review it before updating the snapshot.")
if sys.argv[1] == "manifest":
    print(json.dumps(manifest, indent=2))
else:
    sys.path.insert(0, str(root / "src"))
    from marketing_ai.core.config import Settings
    from marketing_ai.main import create_app

    values = {}
    for line in (root / ".env.example").read_text().splitlines():
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            if value.strip():
                values[key] = value.strip().strip('"').strip("'")
    values["CONTENT_HUB_APPROVED_STORAGE_HOSTS"] = json.loads(
        values.get("CONTENT_HUB_APPROVED_STORAGE_HOSTS") or "[]"
    )
    # Isolated schema-construction inputs, never deployment defaults/credentials.
    values.update(
        DATABASE_URL="postgresql+psycopg://schema:schema@127.0.0.1/schema",
        DATABASE_POOL_SIZE=1,
        DATABASE_MAX_OVERFLOW=0,
        DATABASE_POOL_TIMEOUT_SECONDS=1,
        DATABASE_CONNECT_TIMEOUT_SECONDS=1,
        DATABASE_READINESS_TIMEOUT_SECONDS=1,
        IDENTITY_JWT_ISSUER="https://schema.invalid",
        IDENTITY_JWT_AUDIENCE="schema-export",
        IDENTITY_JWT_HS256_SECRET="isolated-schema-construction-key",
        MAX_REQUEST_BODY_BYTES=1024,
        METRICS_ENABLED=False,
        ALERTS_ENABLED=False,
        REDIS_URL=None,
        META_OAUTH_STATE_SIGNING_SECRET=None,
        META_OAUTH_STATE_TTL_SECONDS=None,
        OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=None,
        SENTRY_DSN=None,
    )
    print(json.dumps(create_app(Settings(_env_file=None, **values)).openapi(), indent=2))
