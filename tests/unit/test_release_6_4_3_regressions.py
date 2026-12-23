"""Regression tests: upstream refusals, Retry-After, counters, paging and log privacy."""

from __future__ import annotations

import logging
from datetime import UTC, datetime, timedelta
from email.utils import format_datetime

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from litvar_link import logging_config
from litvar_link.api.client import LitVar2Client
from litvar_link.api.routes import health
from litvar_link.app import create_app
from litvar_link.config import get_api_config, get_cache_config
from litvar_link.exceptions import LitVarAPIError, RateLimitError
from litvar_link.mcp.errors import _classify
from litvar_link.services.variant_service import VariantService


@pytest.mark.parametrize("status", [401, 403, 408, 410])
def test_refusal_is_an_upstream_fault_not_bad_input(status: int) -> None:
    code, retryable, _ = _classify(LitVarAPIError("refused", status_code=status))
    assert (code, retryable) == ("upstream_unavailable", True)


@pytest.mark.parametrize("status", [400, 414, 422])
def test_bad_request_stays_invalid_input(status: int) -> None:
    assert _classify(LitVarAPIError("bad", status_code=status))[0] == "invalid_input"


@respx.mock
async def test_http_date_retry_after_is_a_rate_limit() -> None:
    when = format_datetime(datetime.now(UTC) + timedelta(seconds=90), usegmt=True)
    route = respx.get(url__regex=r".*").mock(
        return_value=httpx.Response(429, headers={"Retry-After": when})
    )
    async with LitVar2Client(get_api_config()) as client:
        with pytest.raises(RateLimitError) as info:
            await client.search_variants("BRCA1")
        assert client.get_stats()["success_rate"] == 0.0
        assert client.total_requests == 1
    assert route.call_count == 1
    assert info.value.retry_after is not None
    assert 80 <= info.value.retry_after <= 90


@respx.mock
async def test_unparsable_row_does_not_hide_more_matches() -> None:
    good = {"_id": "litvar@rs1##", "gene": ["A"], "name": "x", "pmids_count": 1}
    respx.get(url__regex=r".*").mock(
        return_value=httpx.Response(200, json=[good, {"_id": "broken"}, good])
    )
    async with LitVar2Client(get_api_config()) as client:
        service = VariantService(client, get_cache_config())
        response = await service.search_variants("A", limit=2)
    assert response.has_more is True


def test_http_mode_does_not_log_request_urls(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("httpx", "httpcore"):
        monkeypatch.setattr(logging.getLogger(name), "level", logging.NOTSET)
    logging_config._quiet_third_party_loggers(is_stdio_mode=False)
    assert not logging.getLogger("httpx").isEnabledFor(logging.INFO)


@respx.mock
def test_health_reports_service_uptime(monkeypatch: pytest.MonkeyPatch) -> None:
    respx.get(url__regex=r"https://.*").mock(return_value=httpx.Response(200, json=[]))
    monkeypatch.setattr(health, "_started_at", health._started_at - 3600)
    with TestClient(create_app(), base_url="http://localhost") as client:
        assert client.get("/api/health/").json()["uptime_seconds"] >= 3600
