
from urllib.parse import urlsplit

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


class PAEPage:
    """Validacoes da pagina inicial de selecao de local do PAE."""

    TITULO = (
        By.XPATH,
        "//h3[normalize-space()='Informações']"
    )
    PAE_HOST = "d-paeambulante2025.praiagrande.sp.gov.br"

    def __init__(self, driver, timeout=90):
        self.driver = driver
        self.wait = WebDriverWait(driver, timeout)

    def _url_pae_valida(self, url):
        try:
            parsed = urlsplit(url or "")
            return (
                parsed.scheme == "https"
                and parsed.hostname == self.PAE_HOST
                and parsed.port in (None, 443)
                and parsed.username is None
                and parsed.password is None
                and parsed.path.rstrip("/") == "/Solicitacao/Local"
            )
        except ValueError:
            return False

    def aguardar_pagina_local(self):
        self.wait.until(
            lambda driver: self._url_pae_valida(driver.current_url)
        )

        self.wait.until(
            EC.visibility_of_element_located(self.TITULO)
        )

        url = self.driver.current_url

        url_valida = self._url_pae_valida(url)

        if not url_valida:
            raise AssertionError(
                f"URL inesperada para a página local do PAE: {url!r}"
            )

        titulo = self.driver.title

        if "PAE" not in titulo:
            raise AssertionError(
                f"Titulo inesperado na pagina PAE: {titulo!r}"
            )

        return url
