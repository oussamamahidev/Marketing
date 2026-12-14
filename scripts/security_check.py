"""Fail-closed source-secret and all-lock-groups dependency gate; no baseline writes."""

import json
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def fingerprints(report: dict[str, Any]) -> set[tuple[str, str, str]]:
    return {
        (name, item["type"], item["hashed_secret"])
        for name, items in report["results"].items()
        for item in items
    }


def main() -> int:
    try:
        baseline = json.loads((ROOT / ".secrets.baseline").read_text())
        if any(
            item.get("is_secret") is not False
            for items in baseline["results"].values()
            for item in items
        ):
            print("FAIL: secret baseline contains unreviewed entries")
            return 1
        files = (
            subprocess.run(
                ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"],
                cwd=ROOT,
                check=True,
                capture_output=True,
                timeout=30,
            )
            .stdout.decode()
            .split("\0")
        )
        files = sorted(
            {
                name
                for name in files
                if name
                and name != ".secrets.baseline"
                and (ROOT / name).is_file()
                and not (ROOT / name).is_symlink()
            }
        )
        scanned = subprocess.run(
            [sys.executable, "-m", "detect_secrets", "scan", "--no-verify", *files],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
            timeout=180,
        )
        report = json.loads(scanned.stdout)
        new = fingerprints(report) - fingerprints(baseline)
        print(
            json.dumps(
                {
                    "secret_scan": "FAIL" if new else "PASS",
                    # Do not emit hashes that become new scanner candidates in audit logs.
                    # Every candidate still fails this gate; grouping is output formatting only.
                    "candidate_count": len(new),
                    "candidate_files": dict(sorted(Counter(name for name, _, _ in new).items())),
                }
            )
        )
        with tempfile.TemporaryDirectory(prefix="marketing-security-") as directory:
            requirements = Path(directory) / "requirements.txt"
            subprocess.run(
                [
                    "uv",
                    "export",
                    "--locked",
                    "--all-groups",
                    "--no-emit-project",
                    "--format",
                    "requirements-txt",
                    "--output-file",
                    str(requirements),
                ],
                cwd=ROOT,
                check=True,
                capture_output=True,
                timeout=60,
            )
            audit = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "pip_audit",
                    "--require-hashes",
                    "--no-deps",
                    "--disable-pip",
                    "-r",
                    str(requirements),
                    "--format",
                    "json",
                    "--progress-spinner",
                    "off",
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
                timeout=180,
            )
            try:
                result = json.loads(audit.stdout)
                findings = [
                    {
                        "package": d["name"],
                        "version": d["version"],
                        "advisories": [v["id"] for v in d.get("vulns", [])],
                    }
                    for d in result["dependencies"]
                    if d.get("vulns") or d.get("skip_reason")
                ]
            except ValueError, KeyError, TypeError:
                print("FAIL: dependency audit unavailable or invalid response")
                return 1
            print(
                json.dumps(
                    {
                        "dependency_audit": "PASS"
                        if audit.returncode == 0 and not findings
                        else "FAIL",
                        "findings": findings,
                    }
                )
            )
            return int(bool(new) or audit.returncode != 0 or bool(findings))
    except Exception:
        print("FAIL: security gate could not complete; no clean result claimed")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
