"""Cover env parsing edge cases + secret-free summary output."""
from __future__ import annotations

import pytest

from latency_probe.config import (
    ProbeConfig,
    Region,
    Target,
    load_config,
    summarise_config,
)


def _set_env(monkeypatch: pytest.MonkeyPatch, **env: str) -> None:
    for key in ("PROXY_USERNAME", "PROXY_PASSWORD", "PROXY_HOST", "PROXY_PORT",
                "PROXY_REGIONS", "PROBE_TARGETS"):
        monkeypatch.delenv(key, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)


def test_load_config_happy_path(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_env(
        monkeypatch,
        PROXY_USERNAME="user",
        PROXY_PASSWORD="pw",
        PROXY_HOST="p.example.com",
        PROXY_PORT="1080",
        PROXY_REGIONS="us:-us,eu:-eu",
        PROBE_TARGETS="login:mmo.example:8443,gw:mmo.example:9000",
    )
    cfg = load_config()
    assert cfg.proxy_host == "p.example.com"
    assert cfg.proxy_port == 1080
    assert cfg.regions == (
        Region(label="us", username_suffix="-us"),
        Region(label="eu", username_suffix="-eu"),
    )
    assert cfg.targets == (
        Target(label="login", host="mmo.example", port=8443),
        Target(label="gw", host="mmo.example", port=9000),
    )


def test_load_config_requires_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_env(
        monkeypatch,
        PROXY_USERNAME="",
        PROXY_PASSWORD="pw",
        PROBE_TARGETS="a:h:1",
    )
    with pytest.raises(ValueError, match="PROXY_USERNAME"):
        load_config()


def test_load_config_rejects_malformed_target(monkeypatch: pytest.MonkeyPatch) -> None:
    _set_env(
        monkeypatch,
        PROXY_USERNAME="u",
        PROXY_PASSWORD="p",
        PROBE_TARGETS="broken-entry-no-colons",
    )
    with pytest.raises(ValueError, match="malformed target"):
        load_config()


def test_summarise_config_omits_secrets() -> None:
    cfg = ProbeConfig(
        proxy_host="p.example.com",
        proxy_port=1080,
        proxy_base_username="user",
        proxy_password="super-secret",
        regions=(Region(label="us", username_suffix="-us"),),
        targets=(Target(label="a", host="h", port=1),),
    )
    joined = "\n".join(summarise_config(cfg))
    assert "user" not in joined
    assert "super-secret" not in joined
    assert "p.example.com" in joined


def test_region_username_for_appends_suffix() -> None:
    r = Region(label="asia", username_suffix="-sea")
    assert r.username_for("base") == "base-sea"
