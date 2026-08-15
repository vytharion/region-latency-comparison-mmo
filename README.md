# region-latency-comparison-mmo

Companion repository for the article at https://jx.nicedx.com/region-latency-comparison-mmo/.

A small Python tool that measures how long a TCP CONNECT to your MMO's login or gateway host takes when routed through proxies in different egress regions. Runs the probe repeatedly, reports p50 and p95 per region, and prints a markdown table you can drop straight into a PR or a wiki page. Read-only network measurement only: no packets are sent to the game after the TCP handshake completes, and no in-game automation is performed.

## What this project demonstrates

1. Timing a full SOCKS5 CONNECT through a third-party proxy using `python-socks` on `asyncio`, with clean per-attempt teardown so slow proxies don't skew the median.
2. Computing p50 / p95 latency with the standard-library `statistics` module — no numpy dependency, no percentile-library grab-bag.
3. Loading proxy credentials and per-region username suffixes from a `.env` file with `python-dotenv`, keeping every secret out of git.
4. Fanning probes across regions × targets concurrently with `asyncio.gather`, respecting a per-region concurrency cap so we don't overload one egress.
5. Emitting the results as both a markdown comparison table (for humans) and a JSON blob (for a follow-up trending script or a CI job).

## Tech stack

- Python 3.11+
- `python-socks[asyncio]` for SOCKS5 client
- `python-dotenv` for env loading
- `pytest` + `pytest-asyncio` for unit tests
- `uv` for env + dependency management

## Prerequisites

- Python 3.11 or newer (`python3 --version`)
- `uv` installed — one-line install: `curl -LsSf https://astral.sh/uv/install.sh | sh` ([docs](https://github.com/astral-sh/uv))
- A Webshare account with at least the free tier active — see the sign-up section of the article for the exact link (affiliate link disclosed there)

## Quick start

```bash
git clone https://github.com/vytharion/region-latency-comparison-mmo.git
cd region-latency-comparison-mmo
uv sync
cp .env.example .env
# edit .env — fill in PROXY_USERNAME + PROXY_PASSWORD from the Webshare dashboard
uv run pytest -q        # verify the environment: expect all tests to pass
uv run region-latency   # run one probe pass and print the markdown table
```

You should see a small table on stdout with one row per region and columns for `p50 ms`, `p95 ms`, and `samples`.

## Commit walkthrough

Step through the lessons chronologically. Each commit leaves the tree in a runnable state — `uv run pytest -q` works at every commit.

<!-- Filled in after Phase 2 lands — see the article for the current list. -->

## Repo layout

```
src/
  latency_probe/
    probe.py       - one timed CONNECT through one proxy
    aggregate.py   - percentile helpers over a list of samples
    config.py      - parse .env into typed Region + Target records
    cli.py         - fan out probes, print markdown table + JSON
tests/
  test_aggregate.py - covers percentile edge cases + empty input
  test_config.py    - parses valid + malformed .env fragments
```

## License

MIT.
