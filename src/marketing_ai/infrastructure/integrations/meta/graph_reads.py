"""Single-account Marketing API reader. No tool dispatch or mutation methods."""

import json
import re
from datetime import date
from decimal import Decimal
from typing import Annotated

import httpx2
from pydantic import BaseModel, ConfigDict, Field, StrictInt, ValidationError

from marketing_ai.core.errors import ApplicationError, ErrorCode
from marketing_ai.domain.advertising.meta_gateway import MetaAdAccount, MetaCampaignInsights

AccountId = Annotated[str, Field(pattern=r"^act_[0-9]+$")]
GraphVersion = Annotated[str, Field(pattern=r"^v[1-9][0-9]*\.0$")]
Count = Annotated[str, Field(pattern=r"^[0-9]{1,18}$")]


class GraphTarget(BaseModel):
    model_config = ConfigDict(frozen=True, hide_input_in_errors=True)
    version: GraphVersion
    account_id: AccountId


class _Account(BaseModel):
    id: AccountId
    account_id: str
    name: str = Field(min_length=1, max_length=255)
    currency: str = Field(pattern="^[A-Z]{3}$")
    account_status: StrictInt


class _Row(BaseModel):
    account_id: str
    account_currency: str
    campaign_id: str
    date_start: str
    date_stop: str
    spend: str = Field(pattern=r"^[0-9]{1,16}(\.[0-9]{1,2})?$")
    impressions: Count
    clicks: Count


class _Report(BaseModel):
    data: list[_Row]
    paging: dict[str, object] = Field(default_factory=dict)


class GraphReads:
    def __init__(self, target: GraphTarget, http: httpx2.AsyncClient, timeout: int) -> None:
        self.target = target
        self._http = http
        self._timeout = timeout
        self._url = f"https://graph.facebook.com/{target.version}/{target.account_id}"

    async def _get(self, token: str, *, params: dict[str, str], insights: bool = False) -> object:
        if not isinstance(token, str) or not re.fullmatch(r"[!-~]+", token):
            raise ApplicationError(ErrorCode.FORBIDDEN)
        try:
            response = await self._http.get(
                self._url + ("/insights" if insights else ""),
                params=params,
                headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
                timeout=self._timeout,
                follow_redirects=False,
            )
        except httpx2.TimeoutException:
            raise ApplicationError(ErrorCode.UPSTREAM_TIMEOUT) from None
        except httpx2.RequestError:
            raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE) from None
        if response.status_code >= 500:
            raise ApplicationError(ErrorCode.DEPENDENCY_UNAVAILABLE)
        if response.status_code in (401, 403):
            raise ApplicationError(ErrorCode.FORBIDDEN)
        if response.status_code == 429:
            raise ApplicationError(ErrorCode.RATE_LIMITED)
        if response.status_code == 404:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        try:
            payload = response.json()
        except ValueError:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE) from None
        if not isinstance(payload, dict):
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        if response.status_code != 200 or "error" in payload:
            error = payload.get("error")
            code = error.get("code") if isinstance(error, dict) else None
            if code in (190, 10, 200):
                raise ApplicationError(ErrorCode.FORBIDDEN)
            if code in (4, 17, 32, 613):
                raise ApplicationError(ErrorCode.RATE_LIMITED)
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        return payload

    async def account(self, token: str) -> MetaAdAccount:
        data = await self._get(
            token, params={"fields": "id,account_id,name,currency,account_status"}
        )
        try:
            account = _Account.model_validate(data)
        except ValidationError:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE) from None
        if account.id != self.target.account_id or account.id != "act_" + account.account_id:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        return MetaAdAccount(
            account.id, account.name, account.currency, account.account_status == 1
        )

    async def insights(
        self, token: str, campaign_id: str, start: date, end: date
    ) -> MetaCampaignInsights:
        if end < start or not re.fullmatch("[0-9]+", campaign_id):
            raise ApplicationError(ErrorCode.VALIDATION_FAILED)
        data = await self._get(
            token,
            insights=True,
            params={
                "fields": "account_id,account_currency,campaign_id,date_start,date_stop,spend,impressions,clicks",
                "level": "campaign",
                "filtering": json.dumps(
                    [{"field": "campaign.id", "operator": "IN", "value": [campaign_id]}]
                ),
                "time_range": json.dumps({"since": start.isoformat(), "until": end.isoformat()}),
            },
        )
        try:
            report = _Report.model_validate(data)
        except ValidationError:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE) from None
        if report.paging.get("next") or len(report.data) > 1:
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        if not report.data:
            raise ApplicationError(ErrorCode.RESOURCE_NOT_FOUND)
        row = report.data[0]
        if (
            "act_" + row.account_id != self.target.account_id
            or row.campaign_id != campaign_id
            or row.date_start != start.isoformat()
            or row.date_stop != end.isoformat()
            or row.account_currency != "MAD"
        ):
            raise ApplicationError(ErrorCode.UPSTREAM_INVALID_RESPONSE)
        # The schema permits at most two decimal places. Avoid caller Decimal context rounding.
        numerator, denominator = Decimal(row.spend).as_integer_ratio()
        return MetaCampaignInsights(
            campaign_id,
            self.target.account_id,
            start,
            end,
            numerator * 100 // denominator,
            int(row.impressions),
            int(row.clicks),
        )
