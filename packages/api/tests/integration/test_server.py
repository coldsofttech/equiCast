import equicast
import httpx2 as httpx


def test_health(base_url: str) -> None:
    assert httpx.get(f"{base_url}/health").json() == {"status": "ok"}


def test_ready_reports_version(base_url: str) -> None:
    assert httpx.get(f"{base_url}/ready").json()["version"] == equicast.__version__


def test_auth_status(base_url: str) -> None:
    assert "registered" in httpx.get(f"{base_url}/api/v1/auth/status").json()


def test_security_headers(base_url: str) -> None:
    assert httpx.get(f"{base_url}/health").headers["x-content-type-options"] == "nosniff"
