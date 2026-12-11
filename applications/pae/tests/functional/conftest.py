"""Fixtures funcionais específicas do PAE Ambulante."""
import logging
import os

import pytest

from applications.pae.config import get_pae_login_url

logger = logging.getLogger(__name__)


def registrar_teardown(driver):
    """Registra o encerramento sem impedir a limpeza da sessão."""
    logger.info("Encerrando sessão WebDriver do PAE.")


@pytest.fixture
def timeout_autenticacao():
    """Tempo máximo, em segundos, para autenticação manual no Login Único."""
    raw_value = os.getenv("PAE_AUTH_TIMEOUT_SECONDS", "300")
    try:
        timeout = int(raw_value)
    except ValueError as exc:
        raise pytest.UsageError(
            "PAE_AUTH_TIMEOUT_SECONDS deve ser um inteiro positivo."
        ) from exc

    if timeout <= 0:
        raise pytest.UsageError(
            "PAE_AUTH_TIMEOUT_SECONDS deve ser maior que zero."
        )
    return timeout


@pytest.fixture
def pae_driver(webdriver_factory):
    """
    Cria navegador visível para autenticação manual via noVNC.

    A autenticação permanece sob responsabilidade do operador.
    """
    driver = webdriver_factory(
        page_load_strategy="none",
        headless=False,
    )
    try:
        driver.get(get_pae_login_url())
        driver.set_window_size(1440, 1000)
        yield driver
    finally:
        try:
            registrar_teardown(driver)
        finally:
            try:
                driver.quit()
            except Exception:
                logger.exception("Erro ao encerrar WebDriver do PAE.")
