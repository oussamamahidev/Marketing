"""Private-input CLI for capture and disposable restore; never restores an existing DB."""

import argparse
import json
from datetime import datetime
from pathlib import Path
from uuid import UUID, uuid4

from marketing_ai.core.config import Settings
from marketing_ai.operations.recovery import (
    RecoveryFailure,
    capture_backup,
    interruptible_recovery,
    private_path,
    verify_restore,
)


def main(mode: str, migrations: Path | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config-file", type=Path, required=True)
    parser.add_argument("--keyring", type=Path, required=True)
    if mode == "capture":
        parser.add_argument("--output", type=Path, required=True)
        parser.add_argument("--signing-key", required=True)
        parser.add_argument("--recipient", required=True)
        parser.add_argument("--seller-id", type=UUID, required=True)
        parser.add_argument("--draft-id", type=UUID, required=True)
    else:
        parser.add_argument("--backup", type=Path, required=True)
        parser.add_argument("--trusted-signer", required=True)
        parser.add_argument("--postgres-image", required=True)
        parser.add_argument("--incident-at", type=datetime.fromisoformat, required=True)
        parser.add_argument(
            "--migrations",
            type=Path,
            default=migrations or Path(__file__).resolve().parents[3] / "migrations",
        )
    args = parser.parse_args()
    request_id = uuid4()
    result: dict[str, object]
    try:
        private_path(args.config_file)
        settings = Settings(_env_file=args.config_file)
        with interruptible_recovery():
            if mode == "capture":
                capture_backup(
                    settings,
                    output=args.output,
                    keyring=args.keyring,
                    signing_key=args.signing_key,
                    recipient=args.recipient,
                    seller_id=args.seller_id,
                    draft_id=args.draft_id,
                    request_id=request_id,
                )
                result = {"status": "CAPTURED_UNVERIFIED", "request_id": str(request_id)}
            else:
                result = verify_restore(
                    settings,
                    backup=args.backup,
                    keyring=args.keyring,
                    trusted_signer=args.trusted_signer,
                    postgres_image=args.postgres_image,
                    incident_at=args.incident_at,
                    migrations=args.migrations,
                    request_id=request_id,
                )
        print(json.dumps(result))
        return 0
    except RecoveryFailure as error:
        print(json.dumps({"status": "FAIL", "code": str(error), "request_id": str(request_id)}))
    except Exception:
        print(
            json.dumps(
                {
                    "status": "FAIL",
                    "code": "CONFIGURATION_OR_OPERATION_INVALID",
                    "request_id": str(request_id),
                }
            )
        )
    return 1
