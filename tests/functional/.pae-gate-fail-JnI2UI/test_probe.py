import pytest

@pytest.fixture
def recurso():
    yield
    raise RuntimeError("FALHA_SINTETICA_TEARDOWN")

def test_probe(recurso):
    assert True
