"""Source-backed P24 document contracts; no live data, credentials or mutations.

Owns link/command/contract drift detection. Existing API/DB/security/eval suites
prove runtime behavior; these checks never substitute for financial acceptance.
"""

from __future__ import annotations

import ast
import importlib
import importlib.util
import re
import shlex
import subprocess
import tomllib
from pathlib import Path
from urllib.parse import unquote, urlsplit

import pytest
from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi import FastAPI
from sqlalchemy import ForeignKeyConstraint

from marketing_ai.ai.nodes import analyze_performance, strategy
from marketing_ai.api.error_handlers import ERRORS
from marketing_ai.application.assistant.router import AssistantIntent
from marketing_ai.core.config import Settings
from marketing_ai.domain.advertising.enums import ApprovalStatus, CampaignState, ExecutionStatus
from marketing_ai.infrastructure.database.base import Base

ROOT = Path(__file__).resolve().parents[1]
DOCS = (
    "README.md",
    "docs/architecture/overview.md",
    "docs/api/conventions.md",
    "docs/database/schema.md",
    "docs/ai/prompt-management.md",
    "docs/ai/evaluation.md",
    "docs/ai/tool-permissions.md",
    "docs/runbooks/incident-index.md",
    "docs/architecture/request-lifecycles.md",
    "docs/architecture/production-readiness.md",
)


def unfenced(document: str) -> str:
    return re.sub(r"^```[^\n]*\n.*?^```[^\n]*", "", document, flags=re.M | re.S)


def headings(document: str) -> set[str]:
    found = re.findall(r"^#{1,6}\s+(.+)$", unfenced(document), flags=re.M)
    return {re.sub(r"[^\w\- ]", "", value.lower()).replace(" ", "-") for value in found}


def validate_links(path: Path, document: str) -> None:
    for raw in re.findall(r"\[[^\]]+\]\(([^)]+)\)", unfenced(document)):
        parsed = urlsplit(raw)
        if parsed.scheme or parsed.netloc:
            continue
        target = path.parent / unquote(parsed.path) if parsed.path else path
        if not target.is_file():
            raise ValueError(f"Missing linked file: {raw}")
        if parsed.fragment and unquote(parsed.fragment) not in headings(target.read_text()):
            raise ValueError(f"Missing linked heading: {raw}")


def rows(document: str, header: str) -> list[list[str]]:
    lines = document.splitlines()
    for index, line in enumerate(lines):
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not line.startswith("|") or cells[0] != header:
            continue
        result = []
        for row in lines[index + 2 :]:
            if not row.startswith("|"):
                break
            values = [value.strip().strip("`") for value in row.strip().strip("|").split("|")]
            if len(values) != len(cells):
                raise ValueError("Malformed contract table")
            result.append(values)
        if not result:
            raise ValueError("Empty contract table")
        return result
    raise ValueError(f"Missing contract table: {header}")


def documented_operations(document: str) -> set[tuple[str, str]]:
    result = {(row[0], row[1]) for row in rows(document, "Method")}
    if len(result) != len(rows(document, "Method")):
        raise ValueError("Duplicate documented operation")
    return result


def compare_operations(document: str, actual: set[tuple[str, str]]) -> None:
    if documented_operations(document) != actual:
        raise ValueError("Documented operations differ from OpenAPI")


def validate_commands(document: str) -> None:
    for block in re.findall(r"^```bash\n(.*?)^```", document, re.M | re.S):
        result = subprocess.run(
            ["bash", "-n"], input=block, text=True, capture_output=True, timeout=10
        )
        if result.returncode:
            raise ValueError("Invalid documented shell syntax")
        for module in re.findall(r"\bpython(?:3)?\s+-m\s+([\w.]+)", block):
            try:
                spec = importlib.util.find_spec(module)
            except ModuleNotFoundError:
                spec = None
            if spec is None:
                raise ValueError(f"Missing command module: {module}")
            if module.startswith("marketing_ai."):
                assert spec.origin is not None
                source = Path(spec.origin).read_text()
                if '__name__ == "__main__"' not in source:
                    raise ValueError(f"Module has no CLI entrypoint: {module}")
        for source in re.findall(r"(?:\./)?((?:tests|scripts|src)/[\w./-]+)", block):
            if not (ROOT / source).exists():
                raise ValueError(f"Missing command target: {source}")
        for filename in re.findall(r"(?:^|\s)-f\s+([\w./-]+)", block):
            if not (ROOT / filename).is_file():
                raise ValueError(f"Missing Compose file: {filename}")
        for line in block.replace("\\\n", " ").splitlines():
            if "pytest" not in line:
                continue
            tokens = shlex.split(line)
            if "-m" in tokens:
                marker = tokens[tokens.index("-m") + 1]
                configured = tomllib.loads((ROOT / "pyproject.toml").read_text())
                markers = configured["tool"]["pytest"]["ini_options"]["markers"]
                if marker not in {item.split(":", 1)[0] for item in markers}:
                    raise ValueError(f"Unregistered pytest marker: {marker}")


@pytest.mark.parametrize("name", DOCS)
def test_p24_links_commands_and_fences(name: str) -> None:
    path = ROOT / name
    document = path.read_text()
    assert len(re.findall(r"^```", document, re.M)) % 2 == 0
    validate_links(path, document)
    validate_commands(document)
    if name != "README.md":
        assert "## Document responsibility" in document


@pytest.mark.parametrize("target", ["absent.md", "present.md#absent"])
def test_link_verifier_rejects_broken_targets(tmp_path: Path, target: str) -> None:
    (tmp_path / "present.md").write_text("# Present\n")
    with pytest.raises(ValueError, match="Missing linked"):
        validate_links(tmp_path / "source.md", f"[bad]({target})")


def test_link_verifier_handles_escaped_path_anchor_and_fenced_examples(tmp_path: Path) -> None:
    (tmp_path / "present file.md").write_text("# Present heading\n")
    validate_links(
        tmp_path / "source.md",
        "[good](present%20file.md#present-heading)\n```text\n[example](absent.md)\n```\n",
    )


@pytest.mark.parametrize(
    "command",
    [
        "python -m marketing_ai.absent",
        "python -m marketing_ai.operations.smoke",  # Existing library has no main.
        "python scripts/absent.py",
        "docker compose -f absent.yml ps",
        "uv run --locked pytest -m invented",
        "if true; then",
    ],
)
def test_command_verifier_rejects_missing_unrunnable_or_invalid_commands(command: str) -> None:
    with pytest.raises(ValueError):
        validate_commands(f"```bash\n{command}\n```\n")


def test_api_inventory_matches_generated_openapi(app: FastAPI) -> None:
    schema = app.openapi()
    actual = {
        (method.upper(), path)
        for path, operations in schema["paths"].items()
        for method in operations
        if method in {"get", "post", "put", "patch", "delete", "head", "options"}
    }
    document = (ROOT / "docs/api/conventions.md").read_text()
    compare_operations(document, actual)
    with pytest.raises(ValueError, match="differ"):
        compare_operations(document.replace("/health/live", "/health/absent", 1), actual)


def test_error_table_is_the_complete_canonical_mapping() -> None:
    document = (ROOT / "docs/api/conventions.md").read_text()
    actual = {code.value: status for code, (status, _) in ERRORS.items()}
    declared = {row[0]: int(row[1]) for row in rows(document, "Code")}
    assert declared == actual


@pytest.mark.parametrize(
    "enum_type", [CampaignState, ApprovalStatus, ExecutionStatus], ids=lambda value: value.__name__
)
def test_state_tables_match_runtime_enums(
    enum_type: type[CampaignState] | type[ApprovalStatus] | type[ExecutionStatus],
) -> None:
    document = (ROOT / "docs/architecture/request-lifecycles.md").read_text()
    assert {row[0] for row in rows(document, enum_type.__name__)} == {
        value.value for value in enum_type
    }


def test_assistant_intents_and_prompt_versions_match_their_sources() -> None:
    permission_doc = (ROOT / "docs/ai/tool-permissions.md").read_text()
    assert {row[0] for row in rows(permission_doc, "Intent")} == {
        value.value for value in AssistantIntent
    }
    prompts = (ROOT / "docs/ai/prompt-management.md").read_text()
    assert re.findall(r"`(p\d+-[\w-]+-v\d+)`", prompts) == [
        strategy.PROMPT_VERSION,
        analyze_performance.PROMPT_VERSION,
    ]
    assert "approval_required" in prompts and "not a persisted approval" in prompts


def load_models() -> None:
    # Match the explicit model modules registered by migrations/env.py, without
    # executing Alembic's live settings/DDL composition.
    source = ast.parse((ROOT / "migrations/env.py").read_text())
    for node in source.body:
        if isinstance(node, ast.ImportFrom) and node.module == (
            "marketing_ai.infrastructure.database.models"
        ):
            for alias in node.names:
                importlib.import_module(f"{node.module}.{alias.name}")


def test_table_primary_keys_indexes_and_migration_lineage_match_metadata() -> None:
    load_models()
    document = (ROOT / "docs/database/schema.md").read_text()
    inventory = {row[0]: row[1] for row in rows(document, "Table")}
    assert set(inventory) == set(Base.metadata.tables)
    for name, primary_key in inventory.items():
        assert primary_key == ",".join(
            column.name for column in Base.metadata.tables[name].primary_key
        )
    indexes = {index.name for table in Base.metadata.tables.values() for index in table.indexes}
    assert {row[0] for row in rows(document, "Index")} <= indexes
    scripts = ScriptDirectory.from_config(Config(str(ROOT / "alembic.ini")))
    declared = [row[0] for row in rows(document, "Revision")]
    assert list(reversed(declared)) == [revision.revision for revision in scripts.walk_revisions()]
    assert scripts.get_heads() == [declared[-1]]


def test_documented_composite_tenant_keys_exist_without_claiming_universal_rls() -> None:
    load_models()
    for name in (
        "campaign_performance_snapshots",
        "campaign_commerce_snapshots",
        "campaign_recommendations",
        "assistant_operations",
        "assistant_messages",
    ):
        table = Base.metadata.tables[name]
        assert any(
            isinstance(constraint, ForeignKeyConstraint) and "seller_id" in constraint.column_keys
            for constraint in table.constraints
        ), name
    document = (ROOT / "docs/database/schema.md").read_text()
    assert "There is no configured PostgreSQL RLS" in document
    assert "single UUID" in document


def test_empty_configuration_template_has_unchanged_optional_semantics(settings: Settings) -> None:
    # Proves the approved formatting correction works through existing fixtures,
    # while Settings retains the real empty allowlist/default capability behavior.
    assert settings.CONTENT_HUB_APPROVED_STORAGE_HOSTS == ()
    assert settings.OPENAI_ENABLED is False and settings.META_LIVE_WRITES_ENABLED is False
    assert settings.OPENAI_REASONING_EFFORT is None
    assert settings.LLM_INPUT_COST_CENTIMES_PER_MILLION_TOKENS is None
    assert settings.CATALOG_SERVICE_BASE_URL is None


def test_runbook_index_covers_required_incidents_and_secret_safe_guidance() -> None:
    document = (ROOT / "docs/runbooks/incident-index.md").read_text()
    incidents = " ".join(row[0] for row in rows(document, "Incident"))
    for dependency in (
        "PostgreSQL",
        "Redis",
        "Meta",
        "AI",
        "Deployment",
        "Token",
        "reconciliation",
    ):
        assert dependency in incidents
    assert "never paste Authorization headers" in document
    assert "flush Redis or purge queues" in document
    assert "least-privilege" in document
    assert "unknown" in document


def test_required_diagrams_and_handoff_keep_implemented_and_target_scope_distinct() -> None:
    overview = (ROOT / "docs/architecture/overview.md").read_text()
    lifecycle = (ROOT / "docs/architecture/request-lifecycles.md").read_text()
    readiness = (ROOT / "docs/architecture/production-readiness.md").read_text()
    assert (
        overview.count("```mermaid") >= 4
    )  # Existing layers plus context/containers/dependencies.
    assert lifecycle.count("```mermaid") >= 3  # Proposal, publication and analytics.
    assert "```mermaid" in readiness  # Protected deployment and recovery gate.
    assert "historical P00 required design state machine" in overview
    assert "not runtime enum names" in overview
    assert (
        "no actual registered" not in lifecycle
    )  # Avoid contradicting the two real registered jobs.
    assert (
        "Intern handoff checklist" in readiness
        and "Mentor and owner sign-off checklist" in readiness
    )
    for finding in ("D01", "D02", "D03", "D04", "D05", "D06"):
        assert finding in readiness
    assert "no new logs/metrics/queries" in readiness
    assert "current production acceptance is BLOCKED" in overview


@pytest.mark.parametrize("aligned", [False, True])
def test_existing_constant_mutator_really_changes_formatted_table(aligned: bool) -> None:
    from tests.test_p00_documentation import constants, replace_constant

    document = (ROOT / "BUSINESS_CONSTANTS.md").read_text()
    if not aligned:
        document = "\n".join(
            "| " + " | ".join(cell.strip() for cell in line.strip("|").split("|")) + " |"
            if line.startswith("| `")
            else line
            for line in document.splitlines()
        )
    changed = replace_constant(document, "MAX_DAILY_BUDGET_MAD", "<<SET>>")
    assert changed != document
    with pytest.raises(ValueError, match="numeric constant"):
        constants(changed)
