"""Focused tests for C4 hardening: rate limiter concurrency and shared VariantService singleton."""

from __future__ import annotations

import asyncio
import time
from typing import Any
from unittest.mock import AsyncMock, patch

import httpx
import pytest
from fastapi.testclient import TestClient

from litvar_link.api.client import LitVar2Client
from litvar_link.api.rate_limiter import TokenBucketRateLimiter
from litvar_link.config import APIConfig
from litvar_link.server_manager import create_unified_app
from litvar_link.services.variant_service import VariantService


@pytest.mark.asyncio
async def test_token_bucket_throttles_ten_concurrent_callers() -> None:
    """10 concurrent callers must serialize behind the bucket rather than stampeding."""
    limiter = TokenBucketRateLimiter(rate=25.0, burst=1)

    start = time.monotonic()
    wait_times = await asyncio.gather(*(limiter.acquire() for _ in range(10)))
    elapsed = time.monotonic() - start

    assert sum(1 for w in wait_times if w == 0.0) == 1
    assert sum(1 for w in wait_times if w > 0.0) == 9
    assert elapsed >= 0.30, f"expected >=0.30s for 10 callers at 25 RPS, got {elapsed:.3f}s"
    assert limiter.tokens < 1.0


@pytest.mark.asyncio
async def test_token_bucket_fifo_slot_reservation_single_wakeup_per_waiter() -> None:
    """N concurrent callers reserve FIFO slots with exactly 1 sleep per waiter (O(1))."""
    slept: list[float] = []

    async def record_sleep(delay: float) -> None:
        slept.append(delay)

    with (
        patch("litvar_link.api.rate_limiter.time.monotonic", return_value=100.0),
        patch("litvar_link.api.rate_limiter.asyncio.sleep", side_effect=record_sleep),
    ):
        limiter = TokenBucketRateLimiter(rate=10.0, burst=1)
        wait_times = await asyncio.gather(*(limiter.acquire() for _ in range(10)))

    assert wait_times == pytest.approx([i * 0.1 for i in range(10)])
    assert slept == pytest.approx([i * 0.1 for i in range(1, 10)])
    assert len(slept) == 9


@pytest.mark.asyncio
async def test_client_acquires_rate_limit_token_inside_retry_loop_without_extra_sleep() -> None:
    """Each retry attempt acquires a token and _apply_rate_limit never sleeps after acquire()."""
    config = APIConfig(
        base_url="https://test-litvar.api.example.com/",
        max_retries=2,
        retry_delay=0.1,
        rate_limit_per_second=10.0,
        burst_size=10,
    )
    client = LitVar2Client(config=config)
    acquire_spy = AsyncMock(return_value=0.05)
    client.rate_limiter.acquire = acquire_spy  # type: ignore[method-assign]

    attempts = 0

    async def fake_send(*_args: Any, **_kwargs: Any) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise httpx.ConnectError("transient")
        return httpx.Response(
            200,
            json={"results": []},
            headers={"content-type": "application/json"},
            request=httpx.Request("GET", "https://test-litvar.api.example.com/autocomplete"),
        )

    client._send_request_once = fake_send  # type: ignore[method-assign]
    sleep_spy = AsyncMock()
    try:
        with patch("litvar_link.api.client.asyncio.sleep", sleep_spy):
            result = await client._make_request("GET", "autocomplete")
        assert result == {"results": []}
        assert attempts == 3
        assert acquire_spy.await_count == 3
        # Only the 2 retry backoffs sleep; _apply_rate_limit must NOT sleep after acquire().
        assert sleep_spy.await_count == 2
    finally:
        await client.close()


@pytest.mark.asyncio
async def test_lifespan_shares_single_variant_service_across_rest_and_mcp_and_closes_on_exit() -> (
    None
):
    """Unified app serves both REST and MCP from app.state.variant_service and closes it on exit."""
    captured_factory: list[Any] = []
    real_create_mcp = __import__(
        "litvar_link.mcp.facade", fromlist=["create_litvar_mcp"]
    ).create_litvar_mcp

    def spy_create_mcp(*, service_factory: Any) -> Any:
        captured_factory.append(service_factory)
        return real_create_mcp(service_factory=service_factory)

    with patch("litvar_link.server_manager.create_litvar_mcp", side_effect=spy_create_mcp):
        app, close_fallback = create_unified_app()

    try:
        with TestClient(app) as test_client:
            state_service = app.state.variant_service
            assert isinstance(state_service, VariantService)
            # MCP service_factory returns the exact same lifespan singleton.
            assert captured_factory[0]() is state_service

            # REST route uses the same singleton service and shares its cache across requests.
            state_service.client.search_variants = AsyncMock(return_value=[])  # type: ignore[method-assign]
            r1 = test_client.get("/api/variants/search", params={"query": "rs121913529"})
            r2 = test_client.get("/api/variants/search", params={"query": "rs121913529"})
            assert r1.status_code == 200
            assert r2.status_code == 200
            assert state_service.client.search_variants.await_count == 1
            http_client = state_service.client.client
            assert not http_client.is_closed

        # Lifespan shutdown closes the underlying httpx.AsyncClient and clears app.state.
        assert http_client.is_closed
        assert not hasattr(app.state, "variant_service")
    finally:
        await close_fallback()
