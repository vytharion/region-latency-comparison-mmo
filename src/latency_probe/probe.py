"""Single timed SOCKS5 CONNECT through a proxy to a target host:port.

The measurement covers the full ``client -> proxy -> target`` TCP-handshake
round-trip. We do not send any application-layer bytes to the target: the
socket is closed as soon as the SOCKS5 CONNECT reply arrives, so no game
traffic ever hits the wire.
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass

from python_socks import ProxyType
from python_socks.async_.asyncio import Proxy


@dataclass(frozen=True)
class ProbeResult:
    """One CONNECT attempt's outcome. ``elapsed_ms`` is None on failure."""

    region: str
    target: str
    elapsed_ms: float | None
    error: str | None


def _build_proxy(host: str, port: int, username: str, password: str) -> Proxy:
    return Proxy(
        proxy_type=ProxyType.SOCKS5,
        host=host,
        port=port,
        username=username,
        password=password,
    )


async def probe_once(
    *,
    region: str,
    target_host: str,
    target_port: int,
    proxy_host: str,
    proxy_port: int,
    proxy_username: str,
    proxy_password: str,
    timeout_s: float = 10.0,
) -> ProbeResult:
    """Perform one CONNECT and return elapsed milliseconds (or an error)."""
    target = f"{target_host}:{target_port}"
    proxy = _build_proxy(proxy_host, proxy_port, proxy_username, proxy_password)
    start = time.perf_counter()
    try:
        sock = await proxy.connect(
            dest_host=target_host,
            dest_port=target_port,
            timeout=timeout_s,
        )
    except (asyncio.TimeoutError, OSError, Exception) as exc:  # noqa: BLE001
        return ProbeResult(
            region=region,
            target=target,
            elapsed_ms=None,
            error=type(exc).__name__ + ": " + str(exc)[:120],
        )
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    try:
        sock.close()
    except OSError:
        pass
    return ProbeResult(region=region, target=target, elapsed_ms=elapsed_ms, error=None)
