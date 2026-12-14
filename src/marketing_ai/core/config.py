"""Typed centralized settings; no dependency connections or business operations.

The environment supplies the approved BUSINESS_CONSTANTS values. Required
values have no fallback; main loads them before serving. Tested in test_config.
"""

import json
import os
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Literal, Self
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import (
    Field,
    SecretStr,
    ValidationError,
    ValidationInfo,
    field_validator,
    model_validator,
)
from pydantic_core import PydanticCustomError
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic_settings.exceptions import SettingsError
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

PositiveInt = Annotated[int, Field(gt=0)]
NonnegativeInt = Annotated[int, Field(ge=0)]
Money = Annotated[Decimal, Field(ge=0, decimal_places=2, allow_inf_nan=False)]
PositiveMoney = Annotated[Decimal, Field(gt=0, decimal_places=2, allow_inf_nan=False)]
Percentage = Annotated[Decimal, Field(ge=0, le=100, allow_inf_nan=False)]
NonEmptyText = Annotated[str, Field(min_length=1)]
SampleRate = Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        extra="ignore",
        hide_input_in_errors=True,
        frozen=True,
    )

    ENVIRONMENT: Literal["local", "test", "staging", "production"]
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    OTEL_EXPORTER_OTLP_TRACES_ENDPOINT: str | None = None
    OTEL_TRACES_SAMPLE_RATE: SampleRate | None = None
    TELEMETRY_MAX_QUEUE_SIZE: PositiveInt | None = None
    TELEMETRY_MAX_EXPORT_BATCH_SIZE: PositiveInt | None = None
    TELEMETRY_SCHEDULE_DELAY_SECONDS: PositiveInt | None = None
    TELEMETRY_EXPORT_TIMEOUT_SECONDS: PositiveInt | None = None
    SENTRY_DSN: SecretStr | None = Field(default=None, repr=False, exclude=True)
    SENTRY_SAMPLE_RATE: SampleRate | None = None
    METRICS_ENABLED: bool = False
    METRICS_BEARER_TOKEN: SecretStr | None = Field(default=None, repr=False, exclude=True)
    OBSERVABILITY_COLLECTION_INTERVAL_SECONDS: PositiveInt | None = None
    OBSERVABILITY_COLLECTION_TIMEOUT_SECONDS: PositiveInt | None = None
    ALERTS_ENABLED: bool = False
    ALERT_WINDOW_SECONDS: PositiveInt | None = None
    ALERT_FOR_SECONDS: PositiveInt | None = None
    ALERT_MIN_EVENTS: PositiveInt | None = None
    ALERT_PUBLISH_FAILURE_RATIO: SampleRate | None = None
    ALERT_RECONCILIATION_BACKLOG: NonnegativeInt | None = None
    ALERT_META_RATE_LIMIT_EVENTS: NonnegativeInt | None = None
    ALERT_DB_SATURATION_RATIO: SampleRate | None = None
    ALERT_WORKER_BACKLOG: NonnegativeInt | None = None
    ALERT_AI_FAILURE_RATIO: SampleRate | None = None
    ALERT_LLM_COST_SPIKE_MAD: PositiveMoney | None = None
    PROMETHEUS_SCRAPE_INTERVAL_SECONDS: PositiveInt | None = None
    PROMETHEUS_SCRAPE_TIMEOUT_SECONDS: PositiveInt | None = None
    PROMETHEUS_METRICS_TARGET: str | None = None
    PROMETHEUS_MULTIPROC_DIR: str | None = None
    MONITORING_RUNBOOK_BASE_URL: str | None = None
    # P22 operations require explicit settings only when their command runs.
    SMOKE_BASE_URL: str | None = None
    SMOKE_AUTH_TOKEN: SecretStr | None = Field(default=None, repr=False, exclude=True)
    SMOKE_TIMEOUT_SECONDS: PositiveInt | None = None
    CONTAINER_HEALTHCHECK_TIMEOUT_SECONDS: PositiveInt | None = None
    CONTAINER_HEALTHCHECK_INTERVAL_SECONDS: PositiveInt | None = None
    CONTAINER_HEALTHCHECK_START_PERIOD_SECONDS: PositiveInt | None = None
    CONTAINER_HEALTHCHECK_RETRIES: PositiveInt | None = None
    DEPLOY_VERIFICATION_TIMEOUT_SECONDS: PositiveInt | None = None
    DEPLOY_HEALTH_TIMEOUT_SECONDS: PositiveInt | None = None
    DEPLOY_MONITOR_WINDOW_SECONDS: PositiveInt | None = None
    DEPLOY_MONITOR_INTERVAL_SECONDS: PositiveInt | None = None
    RESTORE_COMMAND_TIMEOUT_SECONDS: PositiveInt | None = None
    MAX_REQUEST_BODY_BYTES: PositiveInt
    CORS_ALLOW_ORIGINS: tuple[NonEmptyText, ...] = ()
    DATABASE_URL: SecretStr = Field(repr=False, exclude=True)
    DATABASE_POOL_SIZE: PositiveInt
    DATABASE_MAX_OVERFLOW: NonnegativeInt
    DATABASE_POOL_TIMEOUT_SECONDS: PositiveInt
    DATABASE_CONNECT_TIMEOUT_SECONDS: PositiveInt
    DATABASE_READINESS_TIMEOUT_SECONDS: PositiveInt
    REDIS_URL: SecretStr | None = Field(default=None, repr=False, exclude=True)
    REDIS_SOCKET_TIMEOUT_SECONDS: PositiveInt | None = None
    REDIS_LOCK_TTL_SECONDS: PositiveInt | None = None
    CELERY_WORKER_CONCURRENCY: PositiveInt | None = None
    CELERY_TASK_SOFT_TIME_LIMIT_SECONDS: PositiveInt | None = None
    CELERY_TASK_TIME_LIMIT_SECONDS: PositiveInt | None = None
    CELERY_VISIBILITY_TIMEOUT_SECONDS: PositiveInt | None = None
    PERFORMANCE_SYNC_BATCH_SIZE: PositiveInt | None = None
    META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE: PositiveInt | None = None
    META_CREDENTIAL_RESOLVER_FACTORY: str | None = None
    META_TOKEN_VAULT_FACTORY: str | None = None
    META_GRAPH_VERSION: str | None = Field(default=None, pattern=r"^v[1-9][0-9]*\.0$")
    META_GRAPH_ACCOUNT_ID: str | None = Field(default=None, pattern=r"^act_[0-9]+$")
    META_GRAPH_SELLER_ID: UUID | None = None
    META_GRAPH_USER_ID: UUID | None = None
    META_LIVE_WRITES_ENABLED: bool = False
    OPENAI_ENABLED: bool = False
    OPENAI_API_KEY: SecretStr | None = Field(default=None, repr=False, exclude=True)
    OPENAI_MODEL: NonEmptyText | None = None
    OPENAI_REASONING_EFFORT: Literal["none", "minimal", "low", "medium", "high", "xhigh"] | None = (
        None
    )
    LLM_INPUT_COST_CENTIMES_PER_MILLION_TOKENS: PositiveInt | None = None
    LLM_OUTPUT_COST_CENTIMES_PER_MILLION_TOKENS: PositiveInt | None = None
    LLM_COST_TARIFF_VERSION: NonEmptyText | None = None
    POSTGRES_PASSWORD: SecretStr | None = Field(default=None, repr=False, exclude=True)
    IDENTITY_JWT_ISSUER: NonEmptyText
    IDENTITY_JWT_AUDIENCE: NonEmptyText
    IDENTITY_JWT_HS256_SECRET: SecretStr = Field(repr=False, exclude=True)
    META_OAUTH_STATE_SIGNING_SECRET: SecretStr | None = Field(
        default=None, repr=False, exclude=True
    )
    META_OAUTH_STATE_TTL_SECONDS: PositiveInt | None = None
    META_MCP_BASE_URL: str | None = None
    CATALOG_SERVICE_BASE_URL: str | None = None
    INVENTORY_SERVICE_BASE_URL: str | None = None
    ORDERS_SERVICE_BASE_URL: str | None = None
    CONTENT_HUB_SERVICE_BASE_URL: str | None = None
    INTERNAL_SERVICE_IDENTITY: SecretStr | None = Field(default=None, repr=False, exclude=True)
    INTERNAL_READ_TIMEOUT_SECONDS: PositiveInt | None = None
    INTERNAL_READ_MAX_RETRIES: NonnegativeInt | None = None
    CONTENT_HUB_APPROVED_STORAGE_HOSTS: tuple[NonEmptyText, ...] = ()

    PLATFORM_CURRENCY: Literal["MAD"] = "MAD"
    MONEY_STORAGE: Literal["integer centimes"] = "integer centimes"
    META_ACCOUNT_CURRENCY_POLICY: Literal["reject mismatch"] = "reject mismatch"
    FX_CONVERSION: Literal["not supported in MVP"] = "not supported in MVP"

    MIN_DAILY_BUDGET_MAD: PositiveMoney
    MAX_DAILY_BUDGET_MAD: PositiveMoney
    MAX_DAILY_BUDGET_PER_SELLER_MAD: PositiveMoney
    MAX_BUDGET_INCREASE_PCT_PER_ACTION: Percentage
    MIN_HOURS_BETWEEN_BUDGET_CHANGES: PositiveInt
    BUDGET_CHANGE_REQUIRES_APPROVAL: bool
    MIN_STOCK_UNITS_TO_ADVERTISE: PositiveInt
    STOCK_FLOOR_TO_AUTO_PAUSE: PositiveInt
    MIN_GROSS_MARGIN_PCT: Percentage
    MAX_ACCEPTABLE_CANCELLATION_RATE_PCT: Percentage
    MAX_ACCEPTABLE_RETURN_RATE_PCT: Percentage
    MIN_ORDERS_FOR_RATE_CONFIDENCE: PositiveInt
    DELIVERY_COST_PER_ORDER_MAD: Money
    PROFITABILITY_ATTRIBUTION_WINDOW_DAYS: PositiveInt
    MIN_DAYS_BEFORE_PERFORMANCE_JUDGEMENT: PositiveInt
    MAX_GRAPH_STEPS: PositiveInt
    MAX_STRUCTURED_OUTPUT_RETRIES: NonnegativeInt
    LLM_REQUEST_TIMEOUT_SECONDS: PositiveInt
    MAX_INPUT_TOKENS_PER_RUN: PositiveInt
    MAX_OUTPUT_TOKENS_PER_RUN: PositiveInt
    MAX_AI_PROPOSALS_PER_SELLER_PER_DAY: PositiveInt
    MAX_LLM_COST_PER_SELLER_PER_DAY_MAD: Money
    MAX_SELLER_INSTRUCTION_CHARS: PositiveInt
    IDEMPOTENCY_KEY_TTL_HOURS: PositiveInt
    META_WRITE_TIMEOUT_SECONDS: PositiveInt
    MAX_RETRIES_META_WRITE: NonnegativeInt
    EXECUTING_STATE_STALE_AFTER_MINUTES: PositiveInt
    RECONCILIATION_SCAN_INTERVAL_MINUTES: PositiveInt
    APPROVAL_PAYLOAD_TTL_MINUTES: PositiveInt
    PERFORMANCE_SYNC_INTERVAL_MINUTES: PositiveInt
    PERFORMANCE_SNAPSHOT_RETENTION_DAYS: PositiveInt
    META_API_RATE_LIMIT_BUFFER_PCT: Percentage
    SYNC_BACKFILL_MAX_DAYS: PositiveInt
    DEFAULT_PAGE_SIZE: PositiveInt
    MAX_PAGE_SIZE: PositiveInt
    RATE_LIMIT_AUTHENTICATED_PER_MINUTE: PositiveInt
    RATE_LIMIT_AI_ENDPOINTS_PER_MINUTE: PositiveInt
    SSE_MAX_STREAM_DURATION_SECONDS: PositiveInt
    RTO_MINUTES: PositiveInt
    RPO_MINUTES: PositiveInt
    BACKUP_RETENTION_DAYS: PositiveInt
    RESTORE_TEST_FREQUENCY_DAYS: PositiveInt

    @field_validator(
        "SMOKE_BASE_URL",
        "SMOKE_AUTH_TOKEN",
        "SMOKE_TIMEOUT_SECONDS",
        "CONTAINER_HEALTHCHECK_TIMEOUT_SECONDS",
        "CONTAINER_HEALTHCHECK_INTERVAL_SECONDS",
        "CONTAINER_HEALTHCHECK_START_PERIOD_SECONDS",
        "CONTAINER_HEALTHCHECK_RETRIES",
        "DEPLOY_VERIFICATION_TIMEOUT_SECONDS",
        "DEPLOY_HEALTH_TIMEOUT_SECONDS",
        "DEPLOY_MONITOR_WINDOW_SECONDS",
        "DEPLOY_MONITOR_INTERVAL_SECONDS",
        "RESTORE_COMMAND_TIMEOUT_SECONDS",
        "OTEL_EXPORTER_OTLP_TRACES_ENDPOINT",
        "OTEL_TRACES_SAMPLE_RATE",
        "TELEMETRY_MAX_QUEUE_SIZE",
        "TELEMETRY_MAX_EXPORT_BATCH_SIZE",
        "TELEMETRY_SCHEDULE_DELAY_SECONDS",
        "TELEMETRY_EXPORT_TIMEOUT_SECONDS",
        "SENTRY_DSN",
        "SENTRY_SAMPLE_RATE",
        "METRICS_BEARER_TOKEN",
        "OBSERVABILITY_COLLECTION_INTERVAL_SECONDS",
        "OBSERVABILITY_COLLECTION_TIMEOUT_SECONDS",
        "ALERT_WINDOW_SECONDS",
        "ALERT_FOR_SECONDS",
        "ALERT_MIN_EVENTS",
        "ALERT_PUBLISH_FAILURE_RATIO",
        "ALERT_RECONCILIATION_BACKLOG",
        "ALERT_META_RATE_LIMIT_EVENTS",
        "ALERT_DB_SATURATION_RATIO",
        "ALERT_WORKER_BACKLOG",
        "ALERT_AI_FAILURE_RATIO",
        "ALERT_LLM_COST_SPIKE_MAD",
        "PROMETHEUS_SCRAPE_INTERVAL_SECONDS",
        "PROMETHEUS_SCRAPE_TIMEOUT_SECONDS",
        "PROMETHEUS_METRICS_TARGET",
        "PROMETHEUS_MULTIPROC_DIR",
        "MONITORING_RUNBOOK_BASE_URL",
        mode="before",
    )
    @classmethod
    def normalize_optional_telemetry(cls, value: object) -> object:
        return None if value == "" else value

    @field_validator("PROMETHEUS_MULTIPROC_DIR")
    @classmethod
    def validate_multiprocess_directory(cls, value: str | None) -> str | None:
        if value is None:
            return None
        from prometheus_client.values import ValueClass

        if (
            not Path(value).is_absolute()
            or not Path(value).is_dir()
            or os.environ.get("PROMETHEUS_MULTIPROC_DIR") != value
            or not getattr(ValueClass, "_multiprocess", False)
        ):
            raise ValueError(
                "Export an existing private absolute multiprocess directory before Python imports"
            )
        return value

    @field_validator("METRICS_BEARER_TOKEN", "SENTRY_DSN")
    @classmethod
    def nonblank_telemetry_secret(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None and (
            not value.get_secret_value().strip()
            or value.get_secret_value() != value.get_secret_value().strip()
        ):
            raise ValueError("Telemetry secrets must be nonblank and unpadded")
        return value

    @model_validator(mode="after")
    def validate_observability(self) -> Self:
        required: list[str] = []
        if self.OTEL_EXPORTER_OTLP_TRACES_ENDPOINT:
            required += [
                "OTEL_TRACES_SAMPLE_RATE",
                "TELEMETRY_MAX_QUEUE_SIZE",
                "TELEMETRY_MAX_EXPORT_BATCH_SIZE",
                "TELEMETRY_SCHEDULE_DELAY_SECONDS",
                "TELEMETRY_EXPORT_TIMEOUT_SECONDS",
            ]
        if self.SENTRY_DSN:
            required += [
                "SENTRY_SAMPLE_RATE",
                "TELEMETRY_MAX_QUEUE_SIZE",
                "TELEMETRY_EXPORT_TIMEOUT_SECONDS",
            ]
        if self.METRICS_ENABLED:
            required += [
                "METRICS_BEARER_TOKEN",
                "REDIS_URL",
                "REDIS_SOCKET_TIMEOUT_SECONDS",
                "OBSERVABILITY_COLLECTION_INTERVAL_SECONDS",
                "OBSERVABILITY_COLLECTION_TIMEOUT_SECONDS",
            ]
        if self.ALERTS_ENABLED:
            required += [
                "ALERT_WINDOW_SECONDS",
                "ALERT_FOR_SECONDS",
                "ALERT_MIN_EVENTS",
                "ALERT_PUBLISH_FAILURE_RATIO",
                "ALERT_RECONCILIATION_BACKLOG",
                "ALERT_META_RATE_LIMIT_EVENTS",
                "ALERT_DB_SATURATION_RATIO",
                "ALERT_WORKER_BACKLOG",
                "ALERT_AI_FAILURE_RATIO",
                "ALERT_LLM_COST_SPIKE_MAD",
                "PROMETHEUS_SCRAPE_INTERVAL_SECONDS",
                "PROMETHEUS_SCRAPE_TIMEOUT_SECONDS",
                "PROMETHEUS_METRICS_TARGET",
                "MONITORING_RUNBOOK_BASE_URL",
            ]
        missing = sorted({name for name in required if getattr(self, name) is None})
        if missing:
            raise PydanticCustomError(
                "observability_missing",
                "Missing observability configuration: {fields}",
                {"fields": ", ".join(missing)},
            )
        if (
            self.TELEMETRY_MAX_EXPORT_BATCH_SIZE
            and self.TELEMETRY_MAX_QUEUE_SIZE
            and self.TELEMETRY_MAX_EXPORT_BATCH_SIZE > self.TELEMETRY_MAX_QUEUE_SIZE
        ):
            raise ValueError("Telemetry export batch must fit in its queue")
        if (
            self.PROMETHEUS_SCRAPE_TIMEOUT_SECONDS
            and self.PROMETHEUS_SCRAPE_INTERVAL_SECONDS
            and self.PROMETHEUS_SCRAPE_TIMEOUT_SECONDS > self.PROMETHEUS_SCRAPE_INTERVAL_SECONDS
        ):
            raise ValueError("Prometheus scrape timeout must fit in its interval")
        for name, value in (
            ("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT", self.OTEL_EXPORTER_OTLP_TRACES_ENDPOINT),
            ("MONITORING_RUNBOOK_BASE_URL", self.MONITORING_RUNBOOK_BASE_URL),
        ):
            if value:
                parsed = urlsplit(value)
                try:
                    port = parsed.port
                except ValueError:
                    raise ValueError(name + ": invalid telemetry URL") from None
                if (
                    parsed.scheme not in {"https", "http"}
                    or not parsed.hostname
                    or parsed.username
                    or parsed.password
                    or parsed.query
                    or parsed.fragment
                    or "\\" in value
                    or any(ord(char) <= 32 or ord(char) >= 127 for char in value)
                    or port is not None
                    and not 0 < port <= 65535
                    or self.ENVIRONMENT in {"production", "staging"}
                    and parsed.scheme != "https"
                ):
                    raise ValueError(name + ": protected credential-free telemetry URL required")
        if self.SENTRY_DSN:
            value = self.SENTRY_DSN.get_secret_value()
            parsed = urlsplit(value)
            try:
                from sentry_sdk.utils import Dsn

                Dsn(value)
                if parsed.scheme != "https" or parsed.password or parsed.query or parsed.fragment:
                    raise ValueError
            except Exception:
                raise ValueError("SENTRY_DSN: invalid protected Sentry DSN") from None
        if self.PROMETHEUS_METRICS_TARGET:
            value = self.PROMETHEUS_METRICS_TARGET
            parsed = urlsplit("//" + value)
            try:
                valid = (
                    parsed.hostname
                    and parsed.port
                    and not parsed.username
                    and not parsed.password
                    and not parsed.path
                    and not parsed.query
                    and not parsed.fragment
                )
            except ValueError:
                valid = False
            if not valid or any(ord(char) <= 32 or ord(char) >= 127 for char in value):
                raise ValueError("Prometheus target must be an explicit host:port")
        return self

    @field_validator(
        "REDIS_URL",
        "REDIS_SOCKET_TIMEOUT_SECONDS",
        "REDIS_LOCK_TTL_SECONDS",
        "CELERY_WORKER_CONCURRENCY",
        "CELERY_TASK_SOFT_TIME_LIMIT_SECONDS",
        "CELERY_TASK_TIME_LIMIT_SECONDS",
        "CELERY_VISIBILITY_TIMEOUT_SECONDS",
        "PERFORMANCE_SYNC_BATCH_SIZE",
        "META_READ_REQUESTS_PER_ACCOUNT_PER_MINUTE",
        "META_GRAPH_VERSION",
        "META_GRAPH_ACCOUNT_ID",
        "META_GRAPH_SELLER_ID",
        "META_GRAPH_USER_ID",
        "META_CREDENTIAL_RESOLVER_FACTORY",
        mode="before",
    )
    @classmethod
    def normalize_optional_worker_configuration(cls, value: object) -> object:
        return None if value == "" else value

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, value: SecretStr) -> SecretStr:
        try:
            url = make_url(value.get_secret_value())
            valid = (
                url.drivername == "postgresql+psycopg"
                and bool(url.host and url.database and url.username and url.password)
                and (url.port is None or 0 < url.port <= 65535)
            )
        except ArgumentError, ValueError:
            valid = False
        if not valid:
            raise ValueError("DATABASE_URL requires a PostgreSQL psycopg URL with credentials")
        return value

    @field_validator("IDENTITY_JWT_ISSUER", "IDENTITY_JWT_AUDIENCE")
    @classmethod
    def reject_blank_identity_text(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Identity issuer and audience cannot be blank")
        return value

    @field_validator(
        "META_MCP_BASE_URL",
        "META_TOKEN_VAULT_FACTORY",
        "CATALOG_SERVICE_BASE_URL",
        "INVENTORY_SERVICE_BASE_URL",
        "ORDERS_SERVICE_BASE_URL",
        "CONTENT_HUB_SERVICE_BASE_URL",
        "INTERNAL_SERVICE_IDENTITY",
        "INTERNAL_READ_TIMEOUT_SECONDS",
        "INTERNAL_READ_MAX_RETRIES",
        "OPENAI_API_KEY",
        "OPENAI_MODEL",
        "OPENAI_REASONING_EFFORT",
        "LLM_INPUT_COST_CENTIMES_PER_MILLION_TOKENS",
        "LLM_OUTPUT_COST_CENTIMES_PER_MILLION_TOKENS",
        "LLM_COST_TARIFF_VERSION",
        mode="before",
    )
    @classmethod
    def normalize_blank_meta_mcp_url(cls, value: object) -> object:
        return None if value == "" else value

    @field_validator(
        "CATALOG_SERVICE_BASE_URL",
        "INVENTORY_SERVICE_BASE_URL",
        "ORDERS_SERVICE_BASE_URL",
        "CONTENT_HUB_SERVICE_BASE_URL",
        "META_MCP_BASE_URL",
    )
    @classmethod
    def validate_internal_service_base_url(cls, value: str | None) -> str | None:
        if value is None:
            return None
        parsed = urlsplit(value)
        try:
            parsed.port
        except ValueError:
            raise ValueError(
                "Internal service URL must be an origin without credentials or query"
            ) from None
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.netloc
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
            or parsed.path not in {"", "/"}
        ):
            raise ValueError("Internal service URL must be an origin without credentials or query")
        return value.rstrip("/")

    @field_validator("CONTENT_HUB_APPROVED_STORAGE_HOSTS")
    @classmethod
    def validate_storage_hosts(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        from marketing_ai.security.ssrf import validate_media_host

        for host in value:
            validate_media_host(host)
        return value

    @field_validator("CORS_ALLOW_ORIGINS", mode="before")
    @classmethod
    def decode_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except ValueError:
                raise ValueError("CORS allowlist must be a JSON array") from None
        return value

    @field_validator("CORS_ALLOW_ORIGINS")
    @classmethod
    def validate_cors_origins(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        for origin in value:
            try:
                parsed = urlsplit(origin)
                if (
                    parsed.scheme not in {"http", "https"}
                    or not parsed.hostname
                    or parsed.username is not None
                    or parsed.password is not None
                    or parsed.path
                    or parsed.query
                    or parsed.fragment
                    or "*" in origin
                    or origin != origin.strip()
                    or any(ord(char) <= 32 or ord(char) >= 127 for char in origin)
                    or "\\" in origin
                    or (parsed.port is not None and not 0 < parsed.port <= 65535)
                ):
                    raise ValueError
            except ValueError:
                raise ValueError("CORS origins must be explicit HTTP(S) origins") from None
        return tuple(dict.fromkeys(value))

    @field_validator("IDENTITY_JWT_HS256_SECRET")
    @classmethod
    def reject_blank_identity_secret(cls, value: SecretStr) -> SecretStr:
        if not value.get_secret_value().strip():
            raise ValueError("Identity signing secret cannot be blank")
        return value

    @field_validator("META_OAUTH_STATE_SIGNING_SECRET")
    @classmethod
    def reject_blank_meta_state_secret(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None and not value.get_secret_value().strip():
            raise ValueError("Meta OAuth state signing secret cannot be blank")
        return value

    @field_validator(
        "MIN_DAILY_BUDGET_MAD",
        "MAX_DAILY_BUDGET_MAD",
        "MAX_DAILY_BUDGET_PER_SELLER_MAD",
        "DELIVERY_COST_PER_ORDER_MAD",
        "MAX_LLM_COST_PER_SELLER_PER_DAY_MAD",
        "ALERT_LLM_COST_SPIKE_MAD",
        mode="before",
    )
    @classmethod
    def reject_float_money(cls, value: object) -> object:
        if isinstance(value, float):
            raise ValueError("Money configuration must use exact decimal text or integers")
        return value

    @field_validator("SSE_MAX_STREAM_DURATION_SECONDS")
    @classmethod
    def validate_sse_lifetime(cls, value: int, info: ValidationInfo) -> int:
        retention = info.data.get("IDEMPOTENCY_KEY_TTL_HOURS")
        # Calendar unit conversion, not a new business ceiling.
        if type(retention) is int and value >= retention * 3600:
            raise ValueError("SSE deadline must fit within assistant thread retention")
        return value

    @model_validator(mode="after")
    def validate_policy_relationships(self) -> Self:
        if self.OPENAI_ENABLED:
            required = (
                "OPENAI_API_KEY",
                "OPENAI_MODEL",
                "LLM_INPUT_COST_CENTIMES_PER_MILLION_TOKENS",
                "LLM_OUTPUT_COST_CENTIMES_PER_MILLION_TOKENS",
                "LLM_COST_TARIFF_VERSION",
            )
            missing = [name for name in required if getattr(self, name) is None]
            if missing:
                raise PydanticCustomError(
                    "integration_missing", "OpenAI requires: " + ", ".join(missing)
                )
            if not self.OPENAI_API_KEY or not self.OPENAI_API_KEY.get_secret_value().strip():
                raise ValueError("OPENAI_API_KEY must be nonblank")
        graph = (
            self.META_GRAPH_VERSION,
            self.META_GRAPH_ACCOUNT_ID,
            self.META_GRAPH_SELLER_ID,
            self.META_GRAPH_USER_ID,
        )
        if any(graph):
            if not all(graph) or not self.META_CREDENTIAL_RESOLVER_FACTORY:
                raise PydanticCustomError(
                    "integration_missing",
                    "Direct Graph reads require META_GRAPH_VERSION, META_GRAPH_ACCOUNT_ID, META_GRAPH_SELLER_ID, META_GRAPH_USER_ID and META_CREDENTIAL_RESOLVER_FACTORY",
                )
            if self.META_LIVE_WRITES_ENABLED or self.META_MCP_BASE_URL:
                raise PydanticCustomError(
                    "integration_missing", "Direct Graph reads require MCP and live writes disabled"
                )
            if self.IDENTITY_JWT_ISSUER in {
                "https://identity.docker.local",
                "https://identity.demo.invalid",
            } or self.IDENTITY_JWT_AUDIENCE in {"atlas-simulation", "marketing-ai-docker-local"}:
                raise PydanticCustomError(
                    "integration_missing", "Direct Graph reads require a trusted host identity"
                )
        if self.META_LIVE_WRITES_ENABLED and not (
            self.META_MCP_BASE_URL and self.META_CREDENTIAL_RESOLVER_FACTORY
        ):
            raise PydanticCustomError(
                "integration_missing",
                "Meta writes require META_MCP_BASE_URL and META_CREDENTIAL_RESOLVER_FACTORY",
            )
        if self.ENVIRONMENT in {"staging", "production"} and any(
            not origin.startswith("https://") for origin in self.CORS_ALLOW_ORIGINS
        ):
            raise ValueError("Shared environments require HTTPS browser origins")
        if (self.META_OAUTH_STATE_SIGNING_SECRET is None) != (
            self.META_OAUTH_STATE_TTL_SECONDS is None
        ):
            raise ValueError("Meta OAuth state signing secret and TTL must be configured together")
        configured_service_urls = (
            self.CATALOG_SERVICE_BASE_URL,
            self.INVENTORY_SERVICE_BASE_URL,
            self.ORDERS_SERVICE_BASE_URL,
            self.CONTENT_HUB_SERVICE_BASE_URL,
        )
        shared_read_configuration = (
            self.INTERNAL_SERVICE_IDENTITY,
            self.INTERNAL_READ_TIMEOUT_SECONDS,
            self.INTERNAL_READ_MAX_RETRIES,
        )
        if any(configured_service_urls) and any(
            value is None for value in shared_read_configuration
        ):
            raise ValueError(
                "Internal service clients require identity, timeout, and retry configuration"
            )
        if self.CONTENT_HUB_SERVICE_BASE_URL and not self.CONTENT_HUB_APPROVED_STORAGE_HOSTS:
            raise ValueError("Content Hub requires approved storage hosts")

        if not self.BUDGET_CHANGE_REQUIRES_APPROVAL:
            raise ValueError("BUDGET_CHANGE_REQUIRES_APPROVAL must remain enabled")
        if not (
            self.MIN_DAILY_BUDGET_MAD
            <= self.MAX_DAILY_BUDGET_MAD
            <= self.MAX_DAILY_BUDGET_PER_SELLER_MAD
        ):
            raise ValueError("Daily budget minimum, maximum and seller ceiling are inconsistent")
        if self.STOCK_FLOOR_TO_AUTO_PAUSE >= self.MIN_STOCK_UNITS_TO_ADVERTISE:
            raise ValueError("Stock pause floor must be below advertising stock minimum")
        if self.DEFAULT_PAGE_SIZE > self.MAX_PAGE_SIZE:
            raise ValueError("Default page size exceeds maximum page size")
        if self.SYNC_BACKFILL_MAX_DAYS > self.PERFORMANCE_SNAPSHOT_RETENTION_DAYS:
            raise ValueError("Backfill window exceeds snapshot retention")
        soft, hard, visibility = (
            self.CELERY_TASK_SOFT_TIME_LIMIT_SECONDS,
            self.CELERY_TASK_TIME_LIMIT_SECONDS,
            self.CELERY_VISIBILITY_TIMEOUT_SECONDS,
        )
        if soft is not None and hard is not None and soft >= hard:
            raise ValueError("Celery soft time limit must be below hard time limit")
        if hard is not None and visibility is not None and hard >= visibility:
            raise ValueError("Celery visibility timeout must exceed hard time limit")
        if hard is not None and self.REDIS_LOCK_TTL_SECONDS is not None:
            if self.REDIS_LOCK_TTL_SECONDS <= hard:
                raise ValueError("Redis lock TTL must exceed hard task time limit")
        if self.ENVIRONMENT in {"staging", "production"} and self.LOG_LEVEL == "DEBUG":
            raise ValueError("DEBUG logging is not allowed in staging or production")
        return self

    def money_centimes(self, name: str) -> int:
        """Convert a named MAD setting exactly; no float or DB Decimal values."""
        if name not in type(self).model_fields or not name.endswith("_MAD"):
            raise ValueError("Expected a named MAD configuration field")
        amount = getattr(self, name)
        if not isinstance(amount, Decimal):
            raise ValueError("Expected validated decimal money")
        # Integer arithmetic avoids rounding under a caller's Decimal context.
        numerator, denominator = amount.as_integer_ratio()
        return numerator * 100 // denominator  # Currency units, not a business threshold.


class ConfigurationError(RuntimeError):
    """Non-secret startup failure; raw settings inputs must not escape."""


def load_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as exc:
        failures = []
        for error in exc.errors(include_input=False, include_context=False, include_url=False):
            if error["type"] in {"observability_missing", "integration_missing"}:
                failures.append(error["msg"])
                continue
            field = str(error["loc"][0]) if error["loc"] else "configuration_relationships"
            failures.append(f"{field}: {error['type']}")
        raise ConfigurationError("Invalid configuration: " + "; ".join(failures)) from None
    except SettingsError:
        raise ConfigurationError("Invalid configuration: environment could not be parsed") from None
