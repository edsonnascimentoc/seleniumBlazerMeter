
"""
Fixtures compartilhadas pelas aplicações da plataforma.

Independente de regras de negócio específicas de qualquer AUT.
"""
import logging
import os

import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

logger = logging.getLogger(__name__)

GRID_URL = os.getenv(
    "SELENIUM_GRID_URL",
    "http://127.0.0.1:4444"
)


@pytest.fixture
def webdriver_factory():
    """
    Fábrica compartilhada de sessões Remote WebDriver.

    Permite que cada aplicação escolha sua estratégia de carregamento.
    """

    def create_driver(page_load_strategy="eager"):
        options = Options()
        options.page_load_strategy = page_load_strategy
        options.accept_insecure_certs = True

        options.add_argument("--headless=new")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--ignore-certificate-errors")
        options.add_argument("--blink-settings=imagesEnabled=false")

        driver = webdriver.Remote(
            command_executor=GRID_URL,
            options=options
        )

        driver.set_window_size(1440, 1000)
        driver.implicitly_wait(10)

        return driver

    return create_driver


@pytest.fixture
def web_driver(webdriver_factory):
    """
    Fixture genérica para testes funcionais das aplicações.
    """
    driver = webdriver_factory(page_load_strategy="eager")

    try:
        yield driver
    finally:
        try:
            driver.quit()
            logger.info("Sessão WebDriver encerrada.")
        except Exception:
            logger.exception(
                "Falha ao encerrar sessão WebDriver."
            )

