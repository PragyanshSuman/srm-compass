import pytest


@pytest.fixture(autouse=True)
def reset_login_rate_limit():
    """All TestClient logins share one fake IP; don't let them trip the limiter."""
    from app.store import login_limiter

    login_limiter._hits.clear()
    yield
