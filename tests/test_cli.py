"""End-to-end CLI test with a stub ``probe_once``."""
from __future__ import annotations

import json

import pytest

from latency_probe import cli as cli_mod
from latency_probe.probe import ProbeResult


async def _stub_probe_once(**kwargs: object) -> ProbeResult:
    region = str(kwargs["region"])
    latencies = {"us/demo": 40.0, "eu/demo": 120.0, "asia/demo": 250.0}
    return ProbeResult(
        region=region,
        target=f"{kwargs['target_host']}:{kwargs['target_port']}",
        elapsed_ms=latencies.get(region, 500.0),
        error=None,
    )


def test_cli_prints_ranked_markdown_and_writes_json(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: pytest.TempPathFactory,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("PROXY_USERNAME", "user")
    monkeypatch.setenv("PROXY_PASSWORD", "pw")
    monkeypatch.setenv("PROXY_HOST", "p.example.com")
    monkeypatch.setenv("PROXY_PORT", "1080")
    monkeypatch.setenv("PROXY_REGIONS", "us:-us,eu:-eu,asia:-sea")
    monkeypatch.setenv("PROBE_TARGETS", "demo:mmo.example:443")

    monkeypatch.setattr(cli_mod, "probe_once", _stub_probe_once)

    json_path = tmp_path / "results.json"  # type: ignore[operator]
    rc = cli_mod.main(["--samples", "2", "--json", str(json_path)])
    assert rc == 0

    captured = capsys.readouterr()
    out_lines = captured.out.splitlines()
    us_idx = next(i for i, ln in enumerate(out_lines) if "us/demo" in ln)
    asia_idx = next(i for i, ln in enumerate(out_lines) if "asia/demo" in ln)
    assert us_idx < asia_idx, "fastest region should print first"

    payload = json.loads(json_path.read_text())
    assert "captured_at" in payload
    assert len(payload["results"]) == 6  # 3 regions * 1 target * 2 samples
