"""Percentile helpers over a list of ``ProbeResult`` samples.

Deliberately uses the standard library ``statistics.quantiles`` — no
numpy, no percentile-library grab-bag. This keeps the dep tree small and
runs identically on CI machines without wheels for scientific packages.
"""
from __future__ import annotations

from dataclasses import dataclass
from statistics import quantiles
from typing import Iterable

from .probe import ProbeResult


@dataclass(frozen=True)
class RegionSummary:
    """Aggregated stats for one region-target pair."""

    region: str
    target: str
    samples: int
    successes: int
    p50_ms: float | None
    p95_ms: float | None
    failure_reason: str | None


def _percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    if len(values) == 1:
        return values[0]
    # ``quantiles`` with n=100 returns cut points at 1%..99%; index p-1
    # gives the p-th percentile. p is expected in 1..99.
    cuts = quantiles(sorted(values), n=100)
    return cuts[int(p) - 1]


def summarise(results: Iterable[ProbeResult]) -> list[RegionSummary]:
    """Group ``ProbeResult``s by (region, target) and compute p50/p95."""
    buckets: dict[tuple[str, str], list[ProbeResult]] = {}
    for res in results:
        buckets.setdefault((res.region, res.target), []).append(res)

    summaries: list[RegionSummary] = []
    for (region, target), rows in sorted(buckets.items()):
        successes = [r.elapsed_ms for r in rows if r.elapsed_ms is not None]
        failure_reason = None
        if not successes:
            first_err = next((r.error for r in rows if r.error), "no samples")
            failure_reason = first_err
        summaries.append(
            RegionSummary(
                region=region,
                target=target,
                samples=len(rows),
                successes=len(successes),
                p50_ms=_percentile(successes, 50.0),
                p95_ms=_percentile(successes, 95.0),
                failure_reason=failure_reason,
            )
        )
    return summaries


def as_markdown_table(summaries: list[RegionSummary]) -> str:
    """Render a comparison table sorted by p50 (fastest region first)."""
    lines = [
        "| Region | Target | Samples | Success | p50 ms | p95 ms | Note |",
        "|---|---|---|---|---|---|---|",
    ]
    ranked = sorted(
        summaries,
        key=lambda s: (s.p50_ms is None, s.p50_ms if s.p50_ms is not None else 0.0),
    )
    for s in ranked:
        p50 = f"{s.p50_ms:.1f}" if s.p50_ms is not None else "-"
        p95 = f"{s.p95_ms:.1f}" if s.p95_ms is not None else "-"
        note = s.failure_reason or ""
        lines.append(
            f"| {s.region} | {s.target} | {s.samples} | {s.successes} | {p50} | {p95} | {note} |"
        )
    return "\n".join(lines)
