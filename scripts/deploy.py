"""Atomic release-receipt writer; deployment remains gated on trusted verification.

The checkout lacks the GitHub provenance verifier referenced by protected workflows.
This entrypoint deliberately cannot deploy until that independent gate is restored.
"""

import json
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path

from marketing_ai.core.config import Settings
from marketing_ai.operations.releases import Release


class DockerHost:
    """Host receipt persistence; no deployment authority follows from constructing it."""

    def __init__(self, settings: Settings, runtime: Path, state: Path, request_id: str) -> None:
        self.settings, self.runtime, self.state, self.request_id = (
            settings,
            runtime,
            state,
            request_id,
        )

    def record_success(self, release: Release) -> None:
        if self.state.is_symlink() or not self.state.is_dir():
            raise ValueError("Private release state directory is required")
        target = self.state / "release-success.json"
        output = Path.cwd() / (self.settings.ENVIRONMENT + "-result.json")
        if target.is_symlink() or output.is_symlink():
            raise ValueError("Release receipts must not be symlinks")
        payload = release.model_dump(mode="json") | {
            "environment": self.settings.ENVIRONMENT,
            "request_id": self.request_id,
            "accepted_at": datetime.now(UTC).isoformat(),
        }
        encoded = json.dumps(payload, sort_keys=True) + "\n"
        pending: list[Path] = []
        try:
            # Prepare and fsync both files before publishing either. The accepted
            # local record changes only after the workflow receipt was published.
            for destination in (output, target):
                fd, name = tempfile.mkstemp(dir=destination.parent, prefix=".release-")
                pending.append(Path(name))
                with os.fdopen(fd, "w") as handle:
                    handle.write(encoded)
                    handle.flush()
                    os.fsync(handle.fileno())
            os.replace(pending[0], output)
            os.replace(pending[1], target)
        finally:
            for path in pending:
                path.unlink(missing_ok=True)


def main() -> int:
    print(
        json.dumps(
            {
                "status": "BLOCKED",
                "code": "TRUSTED_RELEASE_VERIFIER_REQUIRED",
                "message": "Restore and independently verify the protected GitHub provenance and host rollout tools before deployment. No migration or rollout was attempted.",
            }
        )
    )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
