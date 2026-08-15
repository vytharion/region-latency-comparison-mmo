"""Load probe configuration from a ``.env`` file plus process environment.

The env schema is documented in ``.env.example``. Every secret is read
from ``os.environ`` — never hardcoded, never passed on the command line.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Iterable

from dotenv import load_dotenv


@dataclass(frozen=True)
class Region:
    """One egress region + the username suffix Webshare uses to pin it."""

    label: str
    username_suffix: str

    def username_for(self, base: str) -> str:
        return base + self.username_suffix


@dataclass(frozen=True)
class Target:
    """One host:port pair to probe."""

    label: str
    host: str
    port: int


@dataclass(frozen=True)
class ProbeConfig:
    """Everything the runner needs — no secrets duplicated in prose."""

    proxy_host: str
    proxy_port: int
    proxy_base_username: str
    proxy_password: str
    regions: tuple[Region, ...]
    targets: tuple[Target, ...]


def _split_csv(raw: str | None) -> list[str]:
    if not raw:
        return []
    return [chunk.strip() for chunk in raw.split(",") if chunk.strip()]


def _parse_regions(raw: str | None) -> tuple[Region, ...]:
    parts = _split_csv(raw)
    if not parts:
        return (Region(label="default", username_suffix=""),)
    regions: list[Region] = []
    for entry in parts:
        if ":" not in entry:
            raise ValueError(f"malformed region entry (missing ':'): {entry!r}")
        label, _, suffix = entry.partition(":")
        regions.append(Region(label=label.strip(), username_suffix=suffix.strip()))
    return tuple(regions)


def _parse_targets(raw: str | None) -> tuple[Target, ...]:
    parts = _split_csv(raw)
    if not parts:
        raise ValueError("PROBE_TARGETS is empty; set at least one 'label:host:port'")
    targets: list[Target] = []
    for entry in parts:
        chunks = entry.split(":")
        if len(chunks) != 3:
            raise ValueError(f"malformed target (expect 'label:host:port'): {entry!r}")
        label, host, port_str = chunks
        try:
            port = int(port_str)
        except ValueError as exc:
            raise ValueError(f"target {entry!r} has non-integer port") from exc
        targets.append(Target(label=label.strip(), host=host.strip(), port=port))
    return tuple(targets)


def load_config(env_file: str | None = None) -> ProbeConfig:
    """Read the env, validate the shape, return a typed ``ProbeConfig``."""
    load_dotenv(env_file)  # noop if env_file is None and .env is absent

    username = os.environ.get("PROXY_USERNAME", "").strip()
    password = os.environ.get("PROXY_PASSWORD", "").strip()
    if not username or not password:
        raise ValueError(
            "PROXY_USERNAME and PROXY_PASSWORD must be set (see .env.example)"
        )

    return ProbeConfig(
        proxy_host=os.environ.get("PROXY_HOST", "p.webshare.io").strip(),
        proxy_port=int(os.environ.get("PROXY_PORT", "1080").strip()),
        proxy_base_username=username,
        proxy_password=password,
        regions=_parse_regions(os.environ.get("PROXY_REGIONS")),
        targets=_parse_targets(os.environ.get("PROBE_TARGETS")),
    )


def summarise_config(cfg: ProbeConfig) -> Iterable[str]:
    """Yield safe-to-print lines describing config (no secrets)."""
    yield f"proxy: {cfg.proxy_host}:{cfg.proxy_port}"
    yield "regions: " + ", ".join(r.label for r in cfg.regions)
    yield "targets: " + ", ".join(f"{t.label}({t.host}:{t.port})" for t in cfg.targets)
