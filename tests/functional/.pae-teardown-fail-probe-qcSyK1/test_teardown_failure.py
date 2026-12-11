import pytest

@pytest.fixture
def synthetic_teardown_failure():
    yield
    raise RuntimeError("synthetic teardown failure")

def test_synthetic_teardown_failure(synthetic_teardown_failure):
    assert True
