"""Fan-out runner: probe every (region, target) pair N times, print results.

Usage (after ``uv sync``)::

    uv run region-latency                    # one pass, default N=5, markdown out
    uv run region-latency --samples 20       # 20 attempts per region-target pair
    uv run region-latency --json results.json # also write full JSON dump
"""
from __future__ import annotations

import argparse
import asyncio
import json
import sys
from dataclasses import asdict
from datetime import datetime, timezone

from .aggregate import as_markdown_table, summarise
from .config import ProbeConfig, load_config, summarise_config
from .probe import ProbeResult, probe_once


async def _run_pair(
    cfg: ProbeConfig,
    region_label: str,
    region_username: str,
    target_label: str,
    target_host: str,
    target_port: int,
    samples: int,
    timeout_s: float,
) -> list[ProbeResult]:
    results: list[ProbeResult] = []
    for _ in range(samples):
        result = await probe_once(
            region=region_label + "/" + target_label,
            target_host=target_host,
            target_port=target_port,
            proxy_host=cfg.proxy_host,
            proxy_port=cfg.proxy_port,
            proxy_username=region_username,
            proxy_password=cfg.proxy_password,
            timeout_s=timeout_s,
        )
        results.append(result)
    return results


async def run(cfg: ProbeConfig, samples: int, timeout_s: float) -> list[ProbeResult]:
    """Serial per-pair, concurrent across pairs — no proxy gets overloaded."""
    pair_tasks = []
    for region in cfg.regions:
        for target in cfg.targets:
            pair_tasks.append(
                _run_pair(
                    cfg=cfg,
                    region_label=region.label,
                    region_username=region.username_for(cfg.proxy_base_username),
                    target_label=target.label,
                    target_host=target.host,
                    target_port=target.port,
                    samples=samples,
                    timeout_s=timeout_s,
                )
            )
    grouped = await asyncio.gather(*pair_tasks)
    return [item for sublist in grouped for item in sublist]


def _write_json(path: str, results: list[ProbeResult]) -> None:
    payload = {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "results": [asdict(r) for r in results],
    }
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, indent=2)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Probe MMO endpoint latency across proxy egress regions."
    )
    parser.add_argument("--samples", type=int, default=5, help="attempts per pair")
    parser.add_argument("--timeout", type=float, default=10.0, help="seconds per attempt")
    parser.add_argument("--json", type=str, default=None, help="path for JSON dump")
    parser.add_argument("--env", type=str, default=None, help="path to a .env override")
    args = parser.parse_args(argv)

    cfg = load_config(args.env)
    for line in summarise_config(cfg):
        print("# " + line, file=sys.stderr)

    results = asyncio.run(run(cfg, samples=args.samples, timeout_s=args.timeout))
    summaries = summarise(results)
    print(as_markdown_table(summaries))

    if args.json:
        _write_json(args.json, results)
        print(f"# json written: {args.json}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
