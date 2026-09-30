"""P08 mapping and application tenant-boundary unit tests."""

from datetime import date
from typing import Any, cast
from uuid import uuid4

import pytest

from marketing_ai.application.meta.get_campaign_insights import GetCampaignInsights
from marketing_ai.application.meta.list_ad_accounts import ListAdAccounts
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.meta_gateway import MetaAdAccount
from marketing_ai.infrastructure.integrations.meta.gateway import MetaMcpGateway


@pytest.mark.anyio
async def test_gateway_maps_validated_read_records() -> None:
    class Client:
        async def list_ad_accounts(self, **kwargs: object) -> dict[str, object]:
            return {
                "accounts": [{"id": "act_1", "name": "Main", "currency": "MAD", "status": "ACTIVE"}]
            }

    accounts = await MetaMcpGateway(cast(Any, Client())).list_ad_accounts(
        seller_id=uuid4(), credential_reference="opaque-ref"
    )
    assert accounts == (MetaAdAccount("act_1", "Main", "MAD", True),)


@pytest.mark.anyio
async def test_gateway_rejects_malformed_or_mismatched_provider_records() -> None:
    class Client:
        async def list_ad_accounts(self, **kwargs: object) -> dict[str, object]:
            return {
                "accounts": [
                    {
                        "id": "act_1",
                        "name": "Main",
                        "currency": "MAD",
                        "status": "ACTIVE",
                        "unexpected": True,
                    }
                ]
            }

        async def get_campaign_insights(self, **kwargs: object) -> dict[str, object]:
            return {
                "insights": {
                    "campaign_id": "other",
                    "account_id": "act_1",
                    "date_start": "2026-01-01",
                    "date_end": "2026-01-01",
                    "spend_centimes": 1,
                    "impressions": 1,
                    "clicks": 1,
                }
            }

    gateway = MetaMcpGateway(cast(Any, Client()))
    with pytest.raises(ApplicationError) as malformed:
        await gateway.list_ad_accounts(seller_id=uuid4(), credential_reference="opaque-ref")
    assert malformed.value.code == ErrorCode.UPSTREAM_INVALID_RESPONSE
    with pytest.raises(ApplicationError) as mismatch:
        await gateway.get_campaign_insights(
            seller_id=uuid4(),
            credential_reference="opaque-ref",
            external_account_id="act_1",
            external_campaign_id="campaign",
            date_start=date(2026, 1, 1),
            date_end=date(2026, 1, 1),
        )
    assert mismatch.value.code == ErrorCode.UPSTREAM_INVALID_RESPONSE


@pytest.mark.anyio
async def test_insights_requires_account_discovered_for_same_seller() -> None:
    seller_id = uuid4()

    class Connections:
        async def list(self, *, seller_id: object) -> tuple[object, ...]:
            return (
                type("Connection", (), {"status": "CONNECTED", "credential_reference": "opaque"})(),
            )

    class Gateway:
        async def list_ad_accounts(self, **kwargs: object) -> tuple[MetaAdAccount, ...]:
            return (MetaAdAccount("act_owned", "Owned", "MAD", True),)

        async def get_campaign_insights(self, **kwargs: object) -> object:
            pytest.fail("Gateway insights call must not occur for a foreign account")

    service = GetCampaignInsights(connections=Connections(), gateway=cast(Any, Gateway()))
    with pytest.raises(ApplicationError) as foreign:
        await service.execute(
            seller_id=seller_id,
            external_account_id="act_foreign",
            external_campaign_id="campaign",
            date_start=date(2026, 1, 1),
            date_end=date(2026, 1, 1),
        )
    assert foreign.value.code == ErrorCode.RESOURCE_NOT_FOUND


@pytest.mark.anyio
async def test_list_accounts_requires_connected_reference() -> None:
    class Connections:
        async def list(self, *, seller_id: object) -> tuple[object, ...]:
            return ()

    with pytest.raises(ApplicationError) as missing:
        await ListAdAccounts(connections=Connections(), gateway=cast(Any, object())).execute(
            seller_id=uuid4()
        )
    assert missing.value.code == ErrorCode.RESOURCE_NOT_FOUND


@pytest.mark.anyio
async def test_multiple_connected_references_are_aggregated_and_used_for_insights() -> None:
    class Connections:
        async def list(self, *, seller_id: object) -> tuple[object, ...]:
            return (
                type("Connection", (), {"status": "CONNECTED", "credential_reference": "first"})(),
                type("Connection", (), {"status": "CONNECTED", "credential_reference": "second"})(),
            )

    class Gateway:
        calls: list[str] = []

        async def list_ad_accounts(
            self, *, credential_reference: str, **kwargs: object
        ) -> tuple[MetaAdAccount, ...]:
            self.calls.append(credential_reference)
            return (
                ()
                if credential_reference == "first"
                else (MetaAdAccount("act_2", "Second", "MAD", True),)
            )

        async def get_campaign_insights(
            self, *, credential_reference: str, **kwargs: object
        ) -> object:
            assert credential_reference == "second"
            return object()

    gateway = Gateway()
    seller_id = uuid4()
    accounts = await ListAdAccounts(connections=Connections(), gateway=cast(Any, gateway)).execute(
        seller_id=seller_id
    )
    assert accounts == (MetaAdAccount("act_2", "Second", "MAD", True),)
    assert await GetCampaignInsights(connections=Connections(), gateway=cast(Any, gateway)).execute(
        seller_id=seller_id,
        external_account_id="act_2",
        external_campaign_id="campaign",
        date_start=date(2026, 1, 1),
        date_end=date(2026, 1, 1),
    )


@pytest.mark.anyio
async def test_insights_rejects_empty_identifiers_and_inverted_dates() -> None:
    class Connections:
        async def list(self, *, seller_id: object) -> tuple[object, ...]:
            pytest.fail("Connection lookup must not occur for invalid input")

    service = GetCampaignInsights(connections=Connections(), gateway=cast(Any, object()))
    with pytest.raises(ApplicationError) as invalid:
        await service.execute(
            seller_id=uuid4(),
            external_account_id="",
            external_campaign_id="campaign",
            date_start=date(2026, 1, 2),
            date_end=date(2026, 1, 1),
        )
    assert invalid.value.code == ErrorCode.VALIDATION_FAILED
