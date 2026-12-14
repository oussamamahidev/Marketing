"""Interactive operator check. No persistent credentials or application account linking."""

import argparse
import asyncio
import getpass
import json
import sys
import warnings
from dataclasses import asdict
from datetime import date

import httpx2
from pydantic import ValidationError

from marketing_ai.core.config import load_settings
from marketing_ai.core.errors import ApplicationError
from marketing_ai.infrastructure.integrations.meta.graph_reads import GraphReads, GraphTarget


async def main() -> None:
    parser = argparse.ArgumentParser(
        description="Read one authorized Meta account and optional MAD campaign metrics. Both dates inclusive."
    )
    parser.add_argument(
        "--version", required=True, help="Graph API version supported by your app (vNN.0)"
    )
    parser.add_argument(
        "--account", required=True, help="act_ followed by your numeric ad account ID"
    )
    parser.add_argument("--campaign", help="Numeric external campaign ID")
    parser.add_argument("--since", type=date.fromisoformat)
    parser.add_argument("--until", type=date.fromisoformat)
    args = parser.parse_args()
    try:
        target = GraphTarget(version=args.version, account_id=args.account)
    except ValidationError:
        parser.error("Expected version vNN.0 and account act_DIGITS.")
    if any(x is not None for x in (args.campaign, args.since, args.until)) and not (
        args.campaign
        and args.campaign.isascii()
        and args.campaign.isdigit()
        and args.since
        and args.until
        and args.since <= args.until
    ):
        parser.error(
            "Supply --campaign DIGITS --since YYYY-MM-DD --until YYYY-MM-DD together in date order."
        )
    settings = load_settings()
    if settings.ENVIRONMENT != "local" or settings.IDENTITY_JWT_AUDIENCE == "atlas-simulation":
        parser.error("Use the normal local stack.")
    if not sys.stdin.isatty():
        parser.error("Use an interactive terminal.")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            token = getpass.getpass("Meta ads_read access token (hidden): ")
        except getpass.GetPassWarning, EOFError, KeyboardInterrupt:
            raise SystemExit("Secure token entry cancelled or unavailable.") from None
    async with httpx2.AsyncClient(trust_env=False) as http:
        reader = GraphReads(target, http, settings.META_WRITE_TIMEOUT_SECONDS)
        try:
            account = await reader.account(token)
            print(json.dumps(asdict(account)))
            if args.campaign:
                if account.currency != settings.PLATFORM_CURRENCY:
                    raise SystemExit("Campaign insights require a MAD account.")
                metrics = await reader.insights(token, args.campaign, args.since, args.until)
                print(json.dumps(asdict(metrics), default=str))
        except ApplicationError as exc:
            raise SystemExit(f"Meta read failed ({exc.code.value}).") from None


if __name__ == "__main__":
    asyncio.run(main())
