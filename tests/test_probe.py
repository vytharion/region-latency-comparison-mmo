"""Contract tests for ``probe_once`` using a monkey-patched ``Proxy``."""
from __future__ import annotations

import pytest

from latency_probe import probe as probe_mod


class _FakeSock:
    def close(self) -> None:  # noqa: D401 - stub
        return None


class _FakeProxy:
    def __init__(self, *, should_fail: bool = False, sleep_ms: int = 5) -> None:
        self.should_fail = should_fail
        self.sleep_ms = sleep_ms

    async def connect(self, *, dest_host: str, dest_port: int, timeout: float) -> _FakeSock:
        import asyncio

        await asyncio.sleep(self.sleep_ms / 1000.0)
        if self.should_fail:
            raise OSError("simulated network unreachable")
        return _FakeSock()


async def test_probe_once_records_positive_latency(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(probe_mod, "_build_proxy", lambda *a, **kw: _FakeProxy(sleep_ms=20))
    result = await probe_mod.probe_once(
        region="test",
        target_host="example.com",
        target_port=443,
        proxy_host="p",
        proxy_port=1080,
        proxy_username="u",
        proxy_password="pw",
    )
    assert result.error is None
    assert result.elapsed_ms is not None
    assert result.elapsed_ms >= 15.0


async def test_probe_once_captures_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(probe_mod, "_build_proxy", lambda *a, **kw: _FakeProxy(should_fail=True))
    result = await probe_mod.probe_once(
        region="test",
        target_host="example.com",
        target_port=443,
        proxy_host="p",
        proxy_port=1080,
        proxy_username="u",
        proxy_password="pw",
    )
    assert result.elapsed_ms is None
    assert result.error is not None
    assert "network unreachable" in result.error
