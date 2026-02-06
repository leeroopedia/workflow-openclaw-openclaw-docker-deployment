"""Tests for health check utilities."""

from src.health.health_check import HealthResult, check_health


def test_health_result_summary_ok() -> None:
    """Healthy result produces readable summary."""
    result = HealthResult(ok=True, status_code=200, latency_ms=42.5)
    assert "Healthy" in result.summary()
    assert "200" in result.summary()


def test_health_result_summary_error() -> None:
    """Error result includes the error message."""
    result = HealthResult(ok=False, status_code=0, error="Connection refused")
    assert "Connection refused" in result.summary()


def test_health_result_summary_bad_status() -> None:
    """Non-200 status produces unhealthy summary."""
    result = HealthResult(ok=False, status_code=503)
    assert "503" in result.summary()


def test_check_health_unreachable() -> None:
    """Checking an unreachable host returns a failure result."""
    result = check_health("http://127.0.0.1:19999", timeout_seconds=1)
    assert not result.ok
    assert result.status_code == 0
    assert result.error is not None
