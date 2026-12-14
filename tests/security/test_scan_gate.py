"""A reviewed candidate never exempts another secret in the same source file."""

import runpy
from collections.abc import Callable
from pathlib import Path
from typing import Any, cast

namespace = runpy.run_path(str(Path(__file__).resolve().parents[2] / "scripts/security_check.py"))
fingerprints = cast(
    Callable[[dict[str, Any]], set[tuple[str, str, str]]], namespace["fingerprints"]
)


def report(digest: str, line: int) -> dict[str, Any]:
    return {
        "results": {
            "fixture.py": [
                {
                    "type": "Secret Keyword",
                    "hashed_secret": digest,
                    "line_number": line,
                    "is_secret": False,
                }
            ]
        }
    }


def test_baseline_is_hash_scoped_not_file_or_line_scoped() -> None:
    reviewed = fingerprints(report("reviewed-fingerprint", 1))
    moved = fingerprints(report("reviewed-fingerprint", 100))
    new = fingerprints(report("new-fingerprint", 1))
    assert moved - reviewed == set()
    assert new - reviewed == {("fixture.py", "Secret Keyword", "new-fingerprint")}
