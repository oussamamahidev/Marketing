"""Synthetic records shared only by the two private demo containers."""

import json
from uuid import UUID

from marketing_ai.infrastructure.llm.provider import LlmResponse

SELLER = UUID("11111111-0000-4000-8000-000000000001")
USER = UUID("11111111-0000-4000-8000-000000000002")
SESSION = UUID("11111111-0000-4000-8000-000000000003")
SAMPLE = UUID("11111111-0000-4000-8000-000000000004")
ACCOUNT = "act_simulated"
PRODUCTS = [
    dict(
        productId="11111111-0000-4000-8000-000000000005",
        title="Atlas travel bag",
        availableUnits=85,
        grossMarginPct="54",
        thumbnailUrl=None,
    ),
    dict(
        productId="11111111-0000-4000-8000-000000000006",
        title="Safi ceramic bowl",
        availableUnits=62,
        grossMarginPct="48",
        thumbnailUrl=None,
    ),
]
CREATIVES = [
    dict(
        creativeId=f"11111111-0000-4000-8000-00000000000{i}",
        productId=p["productId"],
        title=p["title"] + " · studio photo",
        mediaUrl=None,
        status="APPROVED",
    )
    for i, p in enumerate(PRODUCTS, 7)
]


class SimulationReferences:
    """No real keys or vault. These identifiers never leave the simulation network."""

    def store(self, plaintext):
        if plaintext != "simulated":
            raise ValueError
        from uuid import uuid4

        return "simulation/" + str(uuid4())

    def revoke(self, reference):
        # Durable revocation is performed by the connection service.
        pass

    def resolve(self, reference):
        if not reference.startswith("simulation/"):
            raise ValueError
        return "simulation"


def resolver(settings):
    if settings.ENVIRONMENT != "local" or settings.META_MCP_BASE_URL != "http://providers:9000":
        raise ValueError
    return SimulationReferences()


class SimulatedModel:
    async def generate(self, request):
        if request.user_prompt.startswith("AUTHORITATIVE_CONSTRAINTS="):
            limits = json.loads(request.user_prompt.splitlines()[0].split("=", 1)[1])
            title = next(
                c["title"].split(" · ")[0]
                for c in CREATIVES
                if c["creativeId"] == limits["creative_id"]
            )
            locations = limits.pop("locations")
            action = {"SALES": "SHOP_NOW", "LEADS": "CONTACT_US", "TRAFFIC": "LEARN_MORE"}
            result = dict(
                **limits,
                targeting={"locations": locations},
                headline=title + " · Made for everyday life",
                primary_text=f"Discover the details of the {title}. Explore our collection.",
                call_to_action=action[limits["objective"]],
                explanation="Simulated copy from the selected catalog item and objective.",
                evidence=["Demo catalog", "Demo inventory"],
            )
        else:
            facts = json.loads(request.user_prompt)
            ids = facts["required_evidence_ids"]
            refs = [r for r in facts["evidence"] if r["id"] in ids]
            kind = next(
                k
                for k in ["MONITOR", "REVIEW_INVENTORY", "REVIEW_FULFILLMENT"]
                if k in facts["allowed_recommendation_types"]
            )
            shared = dict(confidence="MODERATE", caveats=facts["caveats"], evidence=refs)
            result = dict(
                status="READY",
                signal=facts["signal"],
                summary=facts["summary"],
                **shared,
                likely_causes=[
                    dict(
                        signal=facts["signal"], statement=facts["cause_statement"], evidence_ids=ids
                    )
                ],
                recommendations=[
                    dict(type=kind, suggested_change=None, requires_approval=False, **shared)
                ],
            )
        return LlmResponse(json.dumps(result), 0, 0, 0, "simulated-template-v1")
