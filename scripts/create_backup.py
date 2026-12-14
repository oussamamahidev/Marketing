"""Protected recovery entrypoint; see operations.recovery_cli."""

from pathlib import Path

from marketing_ai.operations.recovery_cli import main

if __name__ == "__main__":
    raise SystemExit(main("capture", Path(__file__).resolve().parents[1] / "migrations"))
