"""Real PostgreSQL P17 schema, quota concurrency, advice persistence and rollback."""

import asyncio
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from decimal import localcontext
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, select, update
from sqlalchemy.engine import URL
from sqlalchemy.exc import IntegrityError

from marketing_ai.ai.nodes.analyze_performance import PROMPT_VERSION
from marketing_ai.api.v1.analytics import limits as analytics_limits
from marketing_ai.api.v1.recommendations import analysis_limits, analysis_policy
from marketing_ai.application.analytics.metrics import (
    AnalyticsCampaign,
    AnalyticsWindow,
    GetCampaignAnalytics,
)
from marketing_ai.application.recommendations.analyze_campaign import AnalyzeCampaign
from marketing_ai.application.recommendations.context import CampaignMetricsContext
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.meta_gateway import MetaCampaignInsights
from marketing_ai.infrastructure.database.models.campaigns import CampaignDraftModel
from marketing_ai.infrastructure.database.models.recommendations import (
    CampaignRecommendationModel as Recommendation,
)
from marketing_ai.infrastructure.database.repositories.analytics import CampaignAnalyticsRepository
from marketing_ai.infrastructure.database.repositories.performance import (
    CampaignPerformanceRepository,
)
from marketing_ai.infrastructure.database.repositories.recommendations import (
    CampaignRecommendationRepository,
)
from marketing_ai.infrastructure.database.session import Database
from marketing_ai.infrastructure.llm.provider import LlmFailure
from tests.ai_evals.test_campaign_analysis_eval import graph
from tests.integration.workers.test_campaign_sync import seed
from tests.support.analysis import Provider
from tests.support.analytics import batch

pytestmark = [pytest.mark.anyio, pytest.mark.database]
ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def recommendation_database(
    settings_values: dict[str, Any],
    postgres_url: URL,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> Iterator[Database]:
    values = settings_values | {"DATABASE_URL": postgres_url.render_as_string(hide_password=False)}
    for key, value in values.items():
        monkeypatch.setenv(key, str(value))
    monkeypatch.chdir(tmp_path)
    ini = tmp_path / "alembic.ini"
    ini.write_text(f"[alembic]\nscript_location = {ROOT / 'migrations'}\npath_separator = os\n")
    command.upgrade(Config(str(ini)), "head")
    command.check(Config(str(ini)))
    database = Database(Settings(_env_file=None, **values))
    yield database
    asyncio.run(database.close())


async def populated(
    database: Database, settings: Settings
) -> tuple[AnalyticsCampaign, AnalyticsWindow, datetime]:
    now = datetime.now(UTC)
    target = await seed(
        database, now - timedelta(days=settings.MIN_DAYS_BEFORE_PERFORMANCE_JUDGEMENT + 2)
    )
    window = AnalyticsWindow(now.date() - timedelta(days=1), now.date())
    async with database.session() as session:
        analytics = CampaignAnalyticsRepository(session)
        campaign = await analytics.get_campaign(
            seller_id=target.seller_id, campaign_id=target.campaign_id
        )
        assert campaign is not None
        performance = CampaignPerformanceRepository(session)
        for day in (
            now.date() - timedelta(days=settings.MIN_DAYS_BEFORE_PERFORMANCE_JUDGEMENT + 1),
            window.date_start,
        ):
            bucket = datetime.combine(day, datetime.min.time(), UTC)
            observed = bucket + timedelta(days=1)
            assert await performance.store(
                target=target,
                bucket=bucket,
                observed_at=observed,
                insights=MetaCampaignInsights(
                    target.external_campaign_id,
                    target.external_account_id,
                    day,
                    day,
                    100_000,
                    1000,
                    20,
                    200_000,
                    999,
                    "UTC",
                ),
            )
        await analytics.store_commerce(
            campaign=campaign,
            batch=batch(settings, campaign, window, now),
            bucket=now,
            delivery_cost_per_order_centimes=settings.money_centimes("DELIVERY_COST_PER_ORDER_MAD"),
            configuration_version="synthetic-config-v1",
        )
        await session.commit()
    return campaign, window, now


async def test_actual_analytics_to_graph_to_persisted_advice_and_replay(
    recommendation_database: Database, settings: Settings
) -> None:
    database = recommendation_database
    target, window, now = await populated(database, settings)
    provider = Provider()
    async with database.session() as session:
        repository = CampaignRecommendationRepository(session)
        service = AnalyzeCampaign(
            repository=repository,
            transaction=session,
            context=CampaignMetricsContext(
                recommendations=repository,
                analytics=GetCampaignAnalytics(
                    CampaignAnalyticsRepository(session), analytics_limits(settings)
                ),
                policy=analysis_policy(settings),
            ),
            graph=graph(settings, provider),
            limits=analysis_limits(settings),
            window_limits=analytics_limits(settings),
        )
        first, created = await service.execute(
            seller_id=target.seller_id,
            actor_id=uuid4(),
            campaign_id=target.campaign_id,
            window=window,
            idempotency_key="actual-analysis",
            now=now,
        )
        assert created and first.status == "COMPLETED" and first.diagnosis is not None
        second, created = await service.execute(
            seller_id=target.seller_id,
            actor_id=uuid4(),
            campaign_id=target.campaign_id,
            window=window,
            idempotency_key="actual-analysis",
            now=now,
        )
        assert not created and first == second and len(provider.requests) == 1
        assert await session.scalar(select(func.count()).select_from(Recommendation)) == 1
        assert (
            await repository.list(
                seller_id=uuid4(), campaign_id=target.campaign_id, cursor=first.run_id, limit=1
            )
            == ()
        )
        assert (
            await repository.campaign_facts(seller_id=uuid4(), campaign_id=target.campaign_id)
            is None
        )
        row = await session.scalar(select(Recommendation))
        assert row is not None and row.model_versions == ["synthetic-analysis-model-v1"]
        assert row.evidence_snapshot["date_start"] == window.date_start.isoformat()
        assert row.input_tokens == row.output_tokens == 100 and row.cost_centimes == 1


async def test_concurrent_identical_reservations_are_one_run(
    recommendation_database: Database, settings: Settings
) -> None:
    database = recommendation_database
    target = await seed(database, datetime.now(UTC))
    now = datetime.now(UTC)

    async def reserve() -> bool:
        async with database.session() as session:
            _, created = await CampaignRecommendationRepository(session).reserve(
                seller_id=target.seller_id,
                campaign_id=target.campaign_id,
                actor_id=uuid4(),
                key="concurrent-same",
                digest="a" * 64,
                evidence_digest="b" * 64,
                evidence_snapshot={},
                now=now,
                limits=analysis_limits(settings),
                prompt_version=PROMPT_VERSION,
            )
            await session.commit()
            return created

    assert sorted(await asyncio.gather(reserve(), reserve())) == [False, True]
    async with database.session() as session:
        assert await session.scalar(select(func.count()).select_from(Recommendation)) == 1


async def test_concurrent_different_keys_cannot_spend_same_daily_reservation(
    recommendation_database: Database, settings: Settings
) -> None:
    database = recommendation_database
    target = await seed(database, datetime.now(UTC))

    async def reserve(key: str) -> str:
        async with database.session() as session:
            try:
                await CampaignRecommendationRepository(session).reserve(
                    seller_id=target.seller_id,
                    campaign_id=target.campaign_id,
                    actor_id=uuid4(),
                    key=key,
                    digest="a" * 64,
                    evidence_digest="b" * 64,
                    evidence_snapshot={},
                    now=datetime.now(UTC),
                    limits=analysis_limits(settings),
                    prompt_version=PROMPT_VERSION,
                )
                await session.commit()
                return "created"
            except ApplicationError as error:
                await session.rollback()
                return error.code.value

    assert sorted(await asyncio.gather(reserve("first"), reserve("second"))) == sorted(
        ["created", "AI_BUDGET_EXCEEDED"]
    )


async def test_failed_provider_conservatively_accounts_unknown_cost(
    recommendation_database: Database, settings: Settings
) -> None:
    database = recommendation_database
    target, window, now = await populated(database, settings)
    provider = Provider()
    provider.failure = LlmFailure.TIMEOUT
    async with database.session() as session:
        repository = CampaignRecommendationRepository(session)
        service = AnalyzeCampaign(
            repository=repository,
            transaction=session,
            context=CampaignMetricsContext(
                recommendations=repository,
                analytics=GetCampaignAnalytics(
                    CampaignAnalyticsRepository(session), analytics_limits(settings)
                ),
                policy=analysis_policy(settings),
            ),
            graph=graph(settings, provider),
            limits=analysis_limits(settings),
            window_limits=analytics_limits(settings),
        )
        with pytest.raises(ApplicationError) as error:
            await service.execute(
                seller_id=target.seller_id,
                actor_id=uuid4(),
                campaign_id=target.campaign_id,
                window=window,
                idempotency_key="timeout",
                now=now,
            )
        assert error.value.code is ErrorCode.UPSTREAM_TIMEOUT
    async with database.session() as session:
        row = await session.scalar(select(Recommendation))
        assert (
            row is not None
            and row.status == "FAILED"
            and row.diagnosis is None
            and row.cost_is_uncertain
        )
        assert row.cost_centimes == settings.money_centimes("MAX_LLM_COST_PER_SELLER_PER_DAY_MAD")


async def test_finalization_guard_rollback_and_foreign_seller_constraint(
    recommendation_database: Database, settings: Settings
) -> None:
    database = recommendation_database
    target = await seed(database, datetime.now(UTC))
    async with database.session() as session:
        repository = CampaignRecommendationRepository(session)
        run, _ = await repository.reserve(
            seller_id=target.seller_id,
            campaign_id=target.campaign_id,
            actor_id=uuid4(),
            key="finalize",
            digest="a" * 64,
            evidence_digest="b" * 64,
            evidence_snapshot={},
            now=datetime.now(UTC),
            limits=analysis_limits(settings),
            prompt_version=PROMPT_VERSION,
        )
        await session.commit()
        await repository.finish(
            run=run,
            diagnosis=None,
            input_tokens=0,
            output_tokens=0,
            cost_centimes=0,
            model_versions=(),
            failure_code=ErrorCode.UPSTREAM_TIMEOUT.value,
        )
        await session.rollback()

        persisted = await repository.by_key(seller_id=target.seller_id, key="finalize")
        assert persisted is not None
        assert persisted.status == "RUNNING"
        assert type(run.reserved_cost_centimes) is int
        await repository.finish(
            run=run,
            diagnosis=None,
            input_tokens=0,
            output_tokens=0,
            cost_centimes=0,
            model_versions=(),
            failure_code=ErrorCode.UPSTREAM_TIMEOUT.value,
        )
        await session.commit()
        with pytest.raises(ApplicationError) as error:
            await repository.finish(
                run=run,
                diagnosis=None,
                input_tokens=0,
                output_tokens=0,
                cost_centimes=0,
                model_versions=(),
                failure_code=ErrorCode.UPSTREAM_TIMEOUT.value,
            )
        assert error.value.code is ErrorCode.STATE_CONFLICT
        await session.rollback()
        session.add(
            Recommendation(
                run_id=uuid4(),
                seller_id=uuid4(),
                campaign_id=target.campaign_id,
                actor_id=uuid4(),
                idempotency_key="foreign",
                request_digest="a" * 64,
                evidence_digest="b" * 64,
                evidence_snapshot={},
                status="RUNNING",
                requested_at=datetime.now(UTC),
                expires_at=datetime.now(UTC) + timedelta(hours=settings.IDEMPOTENCY_KEY_TTL_HOURS),
                reserved_cost_centimes=1,
                prompt_version=PROMPT_VERSION,
            )
        )
        with pytest.raises(IntegrityError):
            await session.flush()
        await session.rollback()


async def test_persisted_proposal_usage_is_included_with_exact_integer_reservation(
    recommendation_database: Database, settings: Settings
) -> None:
    database = recommendation_database
    now = datetime.now(UTC)
    target = await seed(database, now)
    maximum = settings.money_centimes("MAX_LLM_COST_PER_SELLER_PER_DAY_MAD")
    async with database.session() as session:
        await session.execute(
            update(CampaignDraftModel)
            .where(
                CampaignDraftModel.seller_id == target.seller_id,
                CampaignDraftModel.draft_id == target.campaign_id,
            )
            .values(ai_generated_at=now, ai_estimated_cost_centimes=maximum - 1)
        )
        await session.commit()
        with localcontext() as precision:
            precision.prec = 1
            run, created = await CampaignRecommendationRepository(session).reserve(
                seller_id=target.seller_id,
                campaign_id=target.campaign_id,
                actor_id=uuid4(),
                key="p10-usage",
                digest="a" * 64,
                evidence_digest="b" * 64,
                evidence_snapshot={},
                now=now,
                limits=analysis_limits(settings),
                prompt_version=PROMPT_VERSION,
            )
        assert created and type(run.reserved_cost_centimes) is int
        assert run.reserved_cost_centimes == 1
        await session.rollback()
