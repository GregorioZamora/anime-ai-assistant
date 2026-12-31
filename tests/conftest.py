import pytest

from app import limits


@pytest.fixture(autouse=True)
def fresh_rate_limit():
    """Cada test empieza sin peticiones contadas."""
    limits.reset()
