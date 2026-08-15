"""Unit coverage for percentile + markdown rendering."""
from __future__ import annotations

from latency_probe.aggregate import as_markdown_table, summarise
from latency_probe.probe import ProbeResult


def _ok(region: str, target: str, ms: float) -> ProbeResult:
    return ProbeResult(region=region, target=target, elapsed_ms=ms, error=None)


def _fail(region: str, target: str, err: str) -> ProbeResult:
    return ProbeResult(region=region, target=target, elapsed_ms=None, error=err)


def test_summarise_computes_p50_and_p95_across_samples() -> None:
    results = [_ok("us-west", "srv:443", float(x)) for x in range(1, 101)]
    summaries = summarise(results)
    assert len(summaries) == 1
    s = summaries[0]
    assert s.region == "us-west"
    assert s.samples == 100
    assert s.successes == 100
    assert s.p50_ms is not None and 49.0 <= s.p50_ms <= 51.0
    assert s.p95_ms is not None and 94.0 <= s.p95_ms <= 96.0
    assert s.failure_reason is None


def test_summarise_reports_failure_reason_when_all_fail() -> None:
    results = [_fail("eu", "srv:443", "OSError: unreachable") for _ in range(3)]
    summaries = summarise(results)
    assert summaries[0].successes == 0
    assert summaries[0].p50_ms is None
    assert summaries[0].failure_reason is not None
    assert "unreachable" in summaries[0].failure_reason


def test_summarise_groups_by_region_and_target() -> None:
    results = [
        _ok("us-west", "srv:443", 40.0),
        _ok("us-west", "srv:443", 60.0),
        _ok("eu", "srv:443", 120.0),
    ]
    summaries = summarise(results)
    labels = {(s.region, s.target) for s in summaries}
    assert labels == {("us-west", "srv:443"), ("eu", "srv:443")}


def test_as_markdown_table_sorts_by_p50_ascending() -> None:
    summaries = summarise(
        [
            _ok("slow", "srv:443", 200.0),
            _ok("slow", "srv:443", 220.0),
            _ok("fast", "srv:443", 30.0),
            _ok("fast", "srv:443", 40.0),
        ]
    )
    table = as_markdown_table(summaries)
    fast_line = table.index("| fast |")
    slow_line = table.index("| slow |")
    assert fast_line < slow_line, "fastest region should appear first"
