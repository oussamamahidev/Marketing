"""P11 exact-payload approval tampering checks."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import uuid4

from marketing_ai.domain.advertising.entities import ApprovalRequest
from marketing_ai.domain.advertising.enums import ApprovalStatus
from marketing_ai.domain.advertising.policies import (
    execution_payload_hash,
    validate_exact_payload_approval,
)
from marketing_ai.domain.advertising.services import decide_approval_request


def test_one_material_byte_change_invalidates_an_approved_payload() -> None:
    seller_id, draft_id, actor_id, now = uuid4(), uuid4(), uuid4(), datetime.now(UTC)
    payload = {"budget_centimes": 5000, "headline": "Original"}
    approval = ApprovalRequest(
        approval_id=uuid4(),
        seller_id=seller_id,
        campaign_id=draft_id,
        payload_hash=execution_payload_hash(payload),
        requested_at=now,
        expires_at=now + timedelta(minutes=1),
        requested_by=actor_id,
        proposal_version=1,
    )
    approved = decide_approval_request(
        approval, approver_id=actor_id, approved=True, decided_at=now
    )
    assert approved.status is ApprovalStatus.APPROVED
    assert validate_exact_payload_approval(
        approved, seller_id, draft_id, execution_payload_hash(payload), now
    ).allowed
    assert not validate_exact_payload_approval(
        approved,
        seller_id,
        draft_id,
        execution_payload_hash(payload | {"headline": "Modified"}),
        now,
    ).allowed
