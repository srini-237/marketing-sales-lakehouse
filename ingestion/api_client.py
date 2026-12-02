from datetime import datetime, timezone
import random
import time
from typing import Any

import httpx

from config.settings import settings

RETRYABLE_STATUS_CODES = {429, 500, 502, 503, 504}
DEFAULT_TIMEOUT = httpx.Timeout(connect=5.0, read=15.0, write=10.0, pool=5.0)


def _compute_backoff_delay(
    attempt: int,
    base_delay: float = 1.0,
    retry_after: str | None = None,
) -> float:
    """Calculate wait time using Retry-After header if present, else exponential backoff + jitter."""
    if retry_after is not None:
        try:
            return max(0.0, float(retry_after))
        except ValueError:
            pass
    jitter = random.uniform(0.0, 0.5)
    return base_delay * (2**attempt) + jitter


def _get_with_retry(
    client: httpx.Client,
    url: str,
    params: dict[str, Any],
    max_retries: int = 4,
    base_delay: float = 1.0,
) -> tuple[httpx.Response, int]:
    """Perform GET request with retries on 429/5xx status codes and network timeouts."""
    retries = 0
    for attempt in range(max_retries + 1):
        try:
            response = client.get(url, params=params)
        except (httpx.TimeoutException, httpx.TransportError):
            if attempt == max_retries:
                raise
            time.sleep(_compute_backoff_delay(attempt, base_delay=base_delay))
            retries += 1
            continue

        if response.status_code in RETRYABLE_STATUS_CODES:
            if attempt == max_retries:
                response.raise_for_status()
            delay = _compute_backoff_delay(
                attempt,
                base_delay=base_delay,
                retry_after=response.headers.get("Retry-After"),
            )
            time.sleep(delay)
            retries += 1
            continue

        response.raise_for_status()
        return response, retries

    raise RuntimeError("Exhausted retries unexpectedly")


def fetch_entity_payload(
    endpoint: str,
    run_date: str,
    page_limit: int = 100,
) -> dict[str, Any]:
    """Fetch paginated records and wrap them with Bronze operational metadata."""
    all_records: list[dict[str, Any]] = []
    total_retries = 0
    total_api_latency_ms = 0.0
    skip = 0
    url = f"{settings.api_base_url.rstrip('/')}/{endpoint}"

    with httpx.Client(timeout=DEFAULT_TIMEOUT) as client:
        while True:
            start = time.perf_counter()
            response, retries = _get_with_retry(
                client,
                url,
                params={"limit": page_limit, "skip": skip},
            )
            total_api_latency_ms += (time.perf_counter() - start) * 1000
            total_retries += retries

            payload = response.json()
            batch = payload.get(endpoint, [])
            total = payload.get("total", 0)

            if not batch:
                break

            all_records.extend(batch)
            skip += len(batch)

            if skip >= total:
                break

            time.sleep(settings.rate_limit_delay_sec)

    return {
        "metadata": {
            "entity": endpoint,
            "run_date": run_date,
            "ingested_at_utc": datetime.now(timezone.utc).isoformat(),
            "api_latency_ms": round(total_api_latency_ms, 2),
            "retry_count": total_retries,
            "record_count": len(all_records),
        },
        "data": all_records,
    }
