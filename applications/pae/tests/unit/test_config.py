import pytest

from applications.pae.config import (
    get_pae_base_host,
    get_pae_login_url,
    is_expected_pae_local_url,
)


def test_login_url_is_required(monkeypatch):
    monkeypatch.delenv("PAE_LOGIN_URL", raising=False)
    with pytest.raises(RuntimeError, match="PAE_LOGIN_URL"):
        get_pae_login_url()


def test_login_url_requires_https(monkeypatch):
    monkeypatch.setenv("PAE_LOGIN_URL", "http://login.invalid/")
    with pytest.raises(RuntimeError, match="HTTPS"):
        get_pae_login_url()


def test_login_url_rejects_embedded_credentials(monkeypatch):
    monkeypatch.setenv("PAE_LOGIN_URL", "https://user:pass@login.invalid/")
    with pytest.raises(RuntimeError, match="HTTPS"):
        get_pae_login_url()


def test_base_host_is_read_from_environment(monkeypatch):
    monkeypatch.setenv("PAE_BASE_URL", "https://pae.example.invalid")
    assert get_pae_base_host() == "pae.example.invalid"


def test_local_pae_url_requires_expected_host_and_path(monkeypatch):
    monkeypatch.setenv("PAE_BASE_URL", "https://pae.example.invalid")
    assert is_expected_pae_local_url(
        "https://pae.example.invalid/Solicitacao/Local"
    )
    assert not is_expected_pae_local_url(
        "https://other.example.invalid/Solicitacao/Local"
    )
    assert not is_expected_pae_local_url(
        "https://pae.example.invalid/OutraPagina"
    )


def test_local_pae_url_requires_base_configuration(monkeypatch):
    monkeypatch.delenv("PAE_BASE_URL", raising=False)
    assert not is_expected_pae_local_url(
        "https://pae.example.invalid/Solicitacao/Local"
    )
