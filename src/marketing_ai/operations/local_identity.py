"""Issue a short-lived local CLI identity; never a production/login integration."""

import argparse
import base64
import hashlib
import hmac
import json
import time
from uuid import UUID

from marketing_ai.core.config import ConfigurationError, load_settings
from marketing_ai.domain.identity.permissions import Role


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seller-id", required=True, type=UUID)
    parser.add_argument("--user-id", required=True, type=UUID)
    parser.add_argument("--role", choices=[role.value for role in Role], required=True)
    parser.add_argument(
        "--expires-in", required=True, type=int, help="Local token lifetime in seconds"
    )
    parser.add_argument("--platform-admin", action="store_true")
    args = parser.parse_args()
    try:
        settings = load_settings()
        if (
            settings.ENVIRONMENT != "local"
            or settings.IDENTITY_JWT_ISSUER != "https://identity.docker.local"
            or settings.IDENTITY_JWT_AUDIENCE != "marketing-ai-docker-local"
            or args.expires_in <= 0
        ):
            raise ConfigurationError(
                "Local token generation requires the isolated Docker identity; use a platform-issued token for real identity"
            )
    except ConfigurationError as error:
        parser.exit(1, str(error) + "\n")

    def encode(value: dict[str, object]) -> str:
        raw = json.dumps(value, separators=(",", ":")).encode()
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()

    header = encode({"alg": "HS256", "typ": "JWT"})
    claims = encode(
        {
            "iss": settings.IDENTITY_JWT_ISSUER,
            "aud": settings.IDENTITY_JWT_AUDIENCE,
            "sub": str(args.user_id),
            "seller_id": str(args.seller_id),
            "roles": [args.role],
            "permissions": [],
            "is_platform_admin": args.platform_admin,
            "exp": int(time.time()) + args.expires_in,
        }
    )
    signature = hmac.digest(
        settings.IDENTITY_JWT_HS256_SECRET.get_secret_value().encode(),
        f"{header}.{claims}".encode(),
        hashlib.sha256,
    )
    print(f"{header}.{claims}." + base64.urlsafe_b64encode(signature).rstrip(b"=").decode())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
