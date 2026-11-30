"""Measures the time and the OpenAI cost of analyzing contracts, exactly as the application does.

Every request the analysis sends to the OpenAI API is counted from the `usage` field of its own response,
so the numbers do not depend on the Usage page of the dashboard or on other people using the same key.

Run from app/backend with the virtual environment active:
    python measure_cost.py "path\\to\\contract1.pdf" "path\\to\\contract2.pdf"

Prices (USD per 1M tokens) can be changed below. Nothing is sent anywhere except the normal analysis requests.
"""
from __future__ import annotations

import io
import sys
import threading
import time
from pathlib import Path

PRICE_INPUT = 2.00          # uncached input
PRICE_CACHED = 0.10         # cached input
PRICE_CACHE_WRITE = 2.50    # input written to the cache (when the API reports it)
PRICE_OUTPUT = 10.00

_lock = threading.Lock()
_calls: list[dict] = []


def _record(data: dict) -> None:
    usage = data.get("usage") or {}
    details = usage.get("prompt_tokens_details") or {}
    with _lock:
        _calls.append({
            "prompt": int(usage.get("prompt_tokens") or 0),
            "cached": int(details.get("cached_tokens") or 0),
            "cache_write": int(details.get("cache_write_tokens") or details.get("cache_creation_tokens") or 0),
            "output": int(usage.get("completion_tokens") or 0),
        })


def _install_counter() -> None:
    import requests
    original = requests.post

    def counting_post(url, *args, **kwargs):
        response = original(url, *args, **kwargs)
        if "/chat/completions" in str(url) and response.status_code < 400:
            try:
                _record(response.json())
            except Exception:
                pass
        return response

    requests.post = counting_post


def _cost(calls: list[dict]) -> dict:
    prompt = sum(c["prompt"] for c in calls)
    cached = sum(c["cached"] for c in calls)
    write = sum(c["cache_write"] for c in calls)
    output = sum(c["output"] for c in calls)
    uncached = max(prompt - cached - write, 0)
    actual = (uncached * PRICE_INPUT + cached * PRICE_CACHED + write * PRICE_CACHE_WRITE + output * PRICE_OUTPUT) / 1e6
    no_cache = (prompt * PRICE_INPUT + output * PRICE_OUTPUT) / 1e6
    return {"requests": len(calls), "prompt": prompt, "cached": cached, "cache_write": write,
            "output": output, "cost": actual, "cost_without_cache": no_cache}


def main(paths: list[str]) -> None:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).with_name(".env"))
    _install_counter()

    import main as app_main
    from fastapi import UploadFile

    rows = []
    for p in paths:
        path = Path(p)
        _calls.clear()
        upload = UploadFile(file=io.BytesIO(path.read_bytes()), filename=path.name)
        start = time.perf_counter()
        response = app_main.analyze(file=upload, text=None)
        seconds = time.perf_counter() - start
        status = getattr(response, "status_code", 200)
        c = _cost(list(_calls))
        rows.append((path.name, seconds, status, c))
        print(f"\n{path.name}")
        print(f"  time: {seconds:.1f} s   HTTP status: {status}")
        print(f"  OpenAI requests: {c['requests']}   input: {c['prompt']:,} (cached {c['cached']:,}, "
              f"cache write {c['cache_write']:,})   output: {c['output']:,}")
        print(f"  cost: ${c['cost']:.4f}   (without any caching: ${c['cost_without_cache']:.4f})")

    if len(rows) > 1:
        n = len(rows)
        print("\nAverage over", n, "contracts:")
        print(f"  time: {sum(r[1] for r in rows) / n:.1f} s")
        print(f"  cost: ${sum(r[3]['cost'] for r in rows) / n:.4f}   "
              f"(without any caching: ${sum(r[3]['cost_without_cache'] for r in rows) / n:.4f})")
    print("\nIf any 'request failed' line appeared above, run again: a failed request is not counted.")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    main(sys.argv[1:])
