"""Standalone local probe using the test suite's in-memory fake gateway."""
from datetime import UTC, datetime
from uuid import uuid4
import asyncio
from tests import conftest as f
from tests.unit.campaigns.test_publish_preconditions import (
    ApplicationError, ErrorCode, approved_fixture, service,
)

async def main():
    values = f.settings_values.__wrapped__(
        f.database_test_values.__wrapped__(), f.identity_test_values.__wrapped__()
    )
    settings = f.settings.__wrapped__(values)
    draft, _ = approved_fixture(settings)
    _, unrelated_approval = approved_fixture(settings)
    publisher, ledger, gateway, _ = service(settings, draft, unrelated_approval)
    try:
        await publisher.prepare(seller_id=draft.seller_id, actor_id=uuid4(),
                                draft_id=draft.draft_id, idempotency_key="report-probe",
                                now=datetime.now(UTC))
    except ApplicationError as error:
        assert error.code == ErrorCode.RESOURCE_NOT_FOUND
        assert not ledger.items and not gateway.calls
        print("Missing matching approval: RESOURCE_NOT_FOUND, executions 0, gateway calls 0.")
    else:
        raise AssertionError("Unexpected admission")

asyncio.run(main())
