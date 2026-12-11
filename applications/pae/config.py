"""Configuração e validação de URLs do PAE Ambulante."""
import os
from urllib.parse import urlsplit


def _required_https_url(variable_name):
    value = os.getenv(variable_name, "").strip()
    if not value:
        raise RuntimeError(
            f"A variável de ambiente {variable_name} é obrigatória."
        )

    try:
        parsed = urlsplit(value)
        valid = (
            parsed.scheme == "https"
            and bool(parsed.hostname)
            and parsed.username is None
            and parsed.password is None
            and parsed.port in (None, 443)
            and not parsed.query
            and not parsed.fragment
        )
    except ValueError:
        valid = False

    if not valid:
        raise RuntimeError(
            f"{variable_name} deve conter uma URL HTTPS válida, "
            "sem credenciais, query string ou fragmento."
        )
    return value.rstrip("/") if variable_name == "PAE_BASE_URL" else value


def get_pae_login_url():
    """Retorna a URL de entrada do Login Único configurada no ambiente."""
    return _required_https_url("PAE_LOGIN_URL")


def get_pae_base_host():
    """Retorna o hostname configurado para a AUT PAE."""
    base_url = _required_https_url("PAE_BASE_URL")
    return urlsplit(base_url).hostname


def is_expected_pae_local_url(url):
    """Valida HTTPS, host e caminho da página local do PAE."""
    try:
        parsed = urlsplit(url or "")
        return (
            parsed.scheme == "https"
            and parsed.hostname == get_pae_base_host()
            and parsed.port in (None, 443)
            and parsed.username is None
            and parsed.password is None
            and parsed.path.rstrip("/") == "/Solicitacao/Local"
        )
    except (RuntimeError, ValueError):
        return False
