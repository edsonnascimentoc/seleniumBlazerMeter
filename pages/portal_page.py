from urllib.parse import urlsplit

from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


class PortalPage:
    """Interage com o cartao de servico PAE no portal autenticado."""

    PAE_CARD = (By.ID, "card_pae_ambulante")
    PAE_HOST = "d-paeambulante2025.praiagrande.sp.gov.br"

    def __init__(self, driver, timeout=300):
        self.driver = driver
        self.wait = WebDriverWait(driver, timeout)

    def aguardar_cartao_pae(self):
        return self.wait.until(EC.visibility_of_element_located(self.PAE_CARD))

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

    def abrir_pae_em_nova_aba(self):
        card = self.aguardar_cartao_pae()
        handles_anteriores = set(self.driver.window_handles)
        destino = card.get_attribute("href")
        try:
            parsed = urlsplit(destino or "")
            destino_valido = (
                parsed.scheme == "https"
                and parsed.hostname == self.PAE_HOST
                and parsed.port in (None, 443)
                and parsed.username is None
                and parsed.password is None
                and parsed.path.rstrip("/") == "/Solicitacao/Local"
            )
        except ValueError:
            destino_valido = False

        if not destino_valido:
            raise AssertionError(
                f"Destino HTTPS inesperado no cartão PAE: {destino!r}"
            )

        self.driver.execute_script(
            "arguments[0].scrollIntoView({block:'center', inline:'center'});",
            card,
        )
        self.wait.until(
            EC.element_to_be_clickable(self.PAE_CARD)
        ).click()

        self.wait.until(
            lambda driver: (
                len(set(driver.window_handles) - handles_anteriores) > 0
                or self._url_pae_valida(driver.current_url)
            )
        )
        novas_abas = set(self.driver.window_handles) - handles_anteriores
        if len(novas_abas) > 1:
            raise AssertionError(
                f"O clique PAE abriu {len(novas_abas)} novas abas; esperado no máximo uma."
            )

        if novas_abas:
            self.driver.switch_to.window(novas_abas.pop())

        return destino
