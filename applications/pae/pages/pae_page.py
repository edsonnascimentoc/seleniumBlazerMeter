from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from applications.pae.config import is_expected_pae_local_url


class PAEPage:
    """Validações da página inicial de seleção de local do PAE."""

    TITULO = (
        By.XPATH,
        "//h3[normalize-space()='Informações']",
    )

    def __init__(self, driver, timeout=90):
        self.driver = driver
        self.wait = WebDriverWait(driver, timeout)

    def aguardar_pagina_local(self):
        self.wait.until(
            lambda driver: is_expected_pae_local_url(driver.current_url)
        )
        self.wait.until(
            EC.visibility_of_element_located(self.TITULO)
        )

        url = self.driver.current_url
        if not is_expected_pae_local_url(url):
            raise AssertionError(
                "URL inesperada para a página local do PAE."
            )

        if "PAE" not in self.driver.title:
            raise AssertionError("Título inesperado na página PAE.")
        return url
