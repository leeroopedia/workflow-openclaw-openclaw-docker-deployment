#!/usr/bin/env python3
"""
Health check utilities for OpenClaw Docker deployments.

Verifies that the gateway is running and responsive by probing the
/health HTTP endpoint. Supports local Docker, SSH-tunneled, and
cloud-hosted deployments.

Usage:
    python -m src.health.health_check --url http://localhost:18789
    python -m src.health.health_check --url http://localhost:18789 --wait 60
"""

import argparse
import json
import logging
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Optional

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@dataclass
class HealthResult:
    """Result of a gateway health check."""

    ok: bool
    status_code: int
    response_body: Optional[str] = None
    error: Optional[str] = None
    latency_ms: float = 0.0

    def summary(self) -> str:
        """Human-readable summary of the health check result."""
        if self.ok:
            return f"Healthy (HTTP {self.status_code}, {self.latency_ms:.0f}ms)"
        if self.error:
            return f"Unhealthy: {self.error}"
        return f"Unhealthy (HTTP {self.status_code})"


def check_health(
    url: str = "http://localhost:18789",
    timeout_seconds: int = 10,
) -> HealthResult:
    """Probe the gateway health endpoint.

    Args:
        url: Base URL of the gateway (without /health path).
        timeout_seconds: HTTP request timeout.

    Returns:
        HealthResult with status details.
    """
    health_url = url.rstrip("/") + "/health"

    start = time.monotonic()
    try:
        req = urllib.request.Request(health_url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
            body = resp.read().decode("utf-8")
            latency = (time.monotonic() - start) * 1000

            return HealthResult(
                ok=resp.status == 200,
                status_code=resp.status,
                response_body=body,
                latency_ms=latency,
            )
    except urllib.error.HTTPError as exc:
        latency = (time.monotonic() - start) * 1000
        return HealthResult(
            ok=False,
            status_code=exc.code,
            error=str(exc),
            latency_ms=latency,
        )
    except urllib.error.URLError as exc:
        latency = (time.monotonic() - start) * 1000
        return HealthResult(
            ok=False,
            status_code=0,
            error=f"Connection failed: {exc.reason}",
            latency_ms=latency,
        )
    except TimeoutError:
        latency = (time.monotonic() - start) * 1000
        return HealthResult(
            ok=False,
            status_code=0,
            error=f"Timeout after {timeout_seconds}s",
            latency_ms=latency,
        )


def wait_for_healthy(
    url: str = "http://localhost:18789",
    max_wait_seconds: int = 60,
    poll_interval: float = 2.0,
    timeout_seconds: int = 5,
) -> HealthResult:
    """Wait for the gateway to become healthy, polling periodically.

    Args:
        url: Base URL of the gateway.
        max_wait_seconds: Maximum total wait time before giving up.
        poll_interval: Seconds between health check attempts.
        timeout_seconds: Per-request timeout.

    Returns:
        HealthResult from the last check attempt.
    """
    deadline = time.monotonic() + max_wait_seconds
    attempt = 0

    while time.monotonic() < deadline:
        attempt += 1
        result = check_health(url, timeout_seconds)

        if result.ok:
            logger.info(
                "Gateway healthy after %d attempt(s): %s",
                attempt,
                result.summary(),
            )
            return result

        logger.info(
            "Attempt %d: %s (retrying in %.0fs)",
            attempt,
            result.summary(),
            poll_interval,
        )
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        time.sleep(min(poll_interval, remaining))

    logger.error("Gateway did not become healthy within %ds", max_wait_seconds)
    return result


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Check OpenClaw gateway health.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--url",
        default="http://localhost:18789",
        help="Gateway base URL (default: http://localhost:18789)",
    )
    parser.add_argument(
        "--wait",
        type=int,
        default=0,
        metavar="SECONDS",
        help="Wait up to N seconds for the gateway to become healthy",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output result as JSON",
    )
    args = parser.parse_args()

    if args.wait > 0:
        result = wait_for_healthy(args.url, max_wait_seconds=args.wait)
    else:
        result = check_health(args.url)

    if args.json:
        output = {
            "ok": result.ok,
            "status_code": result.status_code,
            "latency_ms": round(result.latency_ms, 1),
        }
        if result.error:
            output["error"] = result.error
        if result.response_body:
            try:
                output["health"] = json.loads(result.response_body)
            except json.JSONDecodeError:
                output["raw_response"] = result.response_body
        print(json.dumps(output, indent=2))
    else:
        print(result.summary())
        if result.response_body and result.ok:
            try:
                parsed = json.loads(result.response_body)
                print(json.dumps(parsed, indent=2))
            except json.JSONDecodeError:
                print(result.response_body)

    sys.exit(0 if result.ok else 1)


if __name__ == "__main__":
    main()
