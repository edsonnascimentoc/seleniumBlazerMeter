import os
import logging

logger = logging.getLogger(__name__)

LOGIN_URL = os.getenv("PAE_LOGIN_URL", "https://d-paeambulante2025.praiagrande.sp.gov.br/")

def registrar_teardown(driver):
    try:        logger.info("Registrando encerramento da sessao PAE WebDriver...")
    except Exception as e:
        logger.warning(f"Falha ao registrar teardown: {e}")

import os
import logging
import pytest

from selenium import webdriver
from selenium.webdriver.chrome.options import Options

logger = logging.getLogger(__name__)

GRID_URL = os.getenv(
    "SELENIUM_GRID_URL",
    "http://127.0.0.1:4444"
)


@pytest.fixture
def pae_driver(webdriver_factory):
    """
    Fixture específica do PAE, utilizando a fábrica compartilhada.
    Preserva page_load_strategy=none e a URL de login do PAE.
    """
    driver = webdriver_factory(page_load_strategy="none")

    try:
        driver.get(LOGIN_URL)
        driver.set_window_size(1440, 1000)
        yield driver
    finally:
        try:
            registrar_teardown(driver)
        finally:
            try:
                driver.quit()
            except Exception as exc:
                logger.error(
                    "Erro ao encerrar WebDriver do PAE: %s",
                    exc
                )
