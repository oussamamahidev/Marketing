"""Typed immutable releases and reviewed migration/rollback compatibility.

Only release tooling uses this module; it never accepts application/user requests.
"""

import ast
import hashlib
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

ImageDigest = Annotated[
    str, StringConstraints(pattern=r"^ghcr\.io/[a-z0-9._/-]+@sha256:[a-f0-9]{64}$")
]
Commit = Annotated[str, StringConstraints(pattern=r"^[a-f0-9]{40}$")]
Revision = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_]+$")]


class HostInputs(BaseModel):
    """Per-release host metadata, distinct from centrally configured runtime limits."""

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    GITHUB_REPOSITORY: Annotated[
        str, StringConstraints(pattern=r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
    ]
    DEPLOY_IMAGE: ImageDigest
    DEPLOY_ENVIRONMENT: Literal["staging", "production"]
    DEPLOY_PROJECT: Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9_-]*$")]
    # TCP port range is a protocol constraint, not a selectable business policy.
    DEPLOY_BIND_PORT: int = Field(gt=0, lt=65536)
    DEPLOY_RUNTIME_ENV_FILE: Path = Field(repr=False)
    DEPLOY_SMOKE_ENV_FILE: Path = Field(repr=False)
    DEPLOY_STATE_DIR: Path = Field(repr=False)
    DEPLOY_COMPATIBILITY_FILE: Path = Field(repr=False)
    DEPLOY_RELEASE_FILE: Path = Field(repr=False)
    DEPLOY_SANDBOX_EXECUTABLE: Path | None = Field(default=None, repr=False)

    @classmethod
    def from_environment(cls, environment: Mapping[str, str]) -> "HostInputs":
        values = {name: environment[name] for name in cls.model_fields if environment.get(name)}
        return cls.model_validate(values, strict=False)

    @model_validator(mode="after")
    def staging_has_sandbox(self) -> "HostInputs":
        if self.DEPLOY_ENVIRONMENT == "staging" and self.DEPLOY_SANDBOX_EXECUTABLE is None:
            raise ValueError("Staging requires a critical sandbox executable")
        return self


class ReleaseError(RuntimeError):
    """Safe release gate failure; do not attach child stderr or environment values."""


class Release(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    image: ImageDigest
    source_sha: Commit
    schema_head: Revision
    ci_run_id: int = Field(gt=0)


class SandboxChecks(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    cross_seller_denial: Literal["PASS"]
    exact_approval: Literal["PASS"]
    paused_publication: Literal["PASS"]
    idempotent_replay: Literal["PASS"]
    unknown_outcome_reconciliation: Literal["PASS"]
    stock_and_budget_revalidation: Literal["PASS"]
    revoked_connection_denial: Literal["PASS"]
    kill_switch_denial: Literal["PASS"]
    invalid_ai_output_denial: Literal["PASS"]


class SandboxReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    image: ImageDigest
    zero_spend: Literal[True]
    checks: SandboxChecks

    def verify_image(self, image: str) -> None:
        if self.image != image:
            raise ReleaseError("Critical sandbox receipt belongs to a different image")


class CompatibilityReview(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)
    source_sha: Commit
    target_head: Revision
    allowed_current_heads: list[Revision]
    rollback_image: ImageDigest | None
    rollback_supported_heads: list[Revision]
    migration_phase: Literal["expand"]
    reviewed_revision_hashes: dict[Revision, str]
    reviewer: str = Field(min_length=1)
    bootstrap: bool = False


def validate_release(
    release: Release,
    review: CompatibilityReview,
    repository: str,
    current_head: str | None,
    previous_image: str | None,
    revisions: Path,
) -> None:
    if release.image.split("@")[0] != "ghcr.io/" + repository.lower():
        raise ReleaseError("Candidate image belongs to a different repository")
    if release.source_sha != review.source_sha or release.schema_head != review.target_head:
        raise ReleaseError("Compatibility review does not match candidate source/schema")
    if current_head is None:
        if not review.bootstrap or previous_image is not None or review.rollback_image is not None:
            raise ReleaseError("Empty database requires a reviewed bootstrap release")
    elif current_head not in review.allowed_current_heads:
        raise ReleaseError("Current schema is outside the reviewed release window")
    if previous_image is not None:
        if previous_image != review.rollback_image:
            raise ReleaseError("Rollback digest does not match the running previous image")
        if release.schema_head not in review.rollback_supported_heads:
            raise ReleaseError("Previous image cannot use the post-migration schema")
    elif not review.bootstrap:
        raise ReleaseError("Missing previous image outside bootstrap")
    # Alembic files are Python, so parse assignments without executing revision modules.
    chain: dict[str, tuple[str | None, Path, ast.Module]] = {}
    for path in revisions.glob("*.py"):
        tree = ast.parse(path.read_text())
        values = {}
        for node in tree.body:
            if isinstance(node, ast.Assign):
                names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                names = [node.target.id]
            else:
                continue
            for name in names:
                if name in ("revision", "down_revision"):
                    values[name] = ast.literal_eval(node.value) if node.value else None
        revision = values.get("revision")
        parent = values.get("down_revision")
        if not isinstance(revision, str) or (parent is not None and not isinstance(parent, str)):
            raise ReleaseError("Only a linear reviewed migration chain is supported")
        if revision in chain:
            raise ReleaseError("Duplicate migration revision")
        chain[revision] = (parent, path, tree)
    if release.schema_head not in chain:
        raise ReleaseError("Candidate schema revision is unknown")
    head: str | None = release.schema_head
    visited: set[str] = set()
    while head != current_head:
        if head is None or head in visited or head not in chain:
            raise ReleaseError("Current schema is not an ancestor of candidate head")
        visited.add(head)
        parent, path, tree = chain[head]
        expected = review.reviewed_revision_hashes.get(head)
        if expected != hashlib.sha256(path.read_bytes()).hexdigest():
            raise ReleaseError("Every pending migration needs an exact reviewed file hash")
        if any(
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in {"drop_table", "drop_column", "rename_table", "alter_column"}
            for function in tree.body
            if isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef))
            and function.name == "upgrade"
            for node in ast.walk(function)
        ):
            raise ReleaseError(
                "Potentially destructive migration requires a separate maintenance plan"
            )
        head = parent
    if not re.fullmatch(r"[A-Za-z0-9_]+", release.schema_head):
        raise ReleaseError("Invalid target schema")
