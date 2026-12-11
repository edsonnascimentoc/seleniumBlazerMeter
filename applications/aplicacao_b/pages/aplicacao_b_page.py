
"""
Page Object para a Aplicação B (AUT #2).
Independente e isolado de qualquer regra de negócio do PAE (AUT #1).
"""

import logging

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

logger = logging.getLogger(__name__)


class AplicacaoBPage:

    def __init__(self, driver, timeout=15):
        self.driver = driver
        self.wait = WebDriverWait(driver, timeout)

        self.TITLE_LOCATOR = (By.TAG_NAME, "h1")

    def open_url(self, url):
        logger.info(
            "[AUT #2] Acessando URL da Aplicação B: %s",
            url
        )
        self.driver.get(url)

    def validate_landing_page(self):
        logger.info(
            "[AUT #2] Validando carregamento da Landing Page..."
        )

        element = self.wait.until(
            EC.presence_of_element_located(
                self.TITLE_LOCATOR
            )
        )

        return element.is_displayed()

