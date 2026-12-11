from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from applications.pae.config import is_expected_pae_local_url


class PortalPage:
    """Interage com o cartão de serviço PAE no portal autenticado."""

    PAE_CARD = (By.ID, "card_pae_ambulante")

    def __init__(self, driver, timeout=300):
        self.driver = driver
        self.wait = WebDriverWait(driver, timeout)

    def aguardar_cartao_pae(self):
        return self.wait.until(
            EC.visibility_of_element_located(self.PAE_CARD)
        )

    def abrir_pae_em_nova_aba(self):
        card = self.aguardar_cartao_pae()
        handles_anteriores = set(self.driver.window_handles)
        destino = card.get_attribute("href")

        if not is_expected_pae_local_url(destino):
            raise AssertionError(
                "Destino HTTPS inesperado no cartão PAE; "
                "verifique PAE_BASE_URL e o link apresentado pelo portal."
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
                bool(set(driver.window_handles) - handles_anteriores)
                or is_expected_pae_local_url(driver.current_url)
            )
        )

        novas_abas = set(self.driver.window_handles) - handles_anteriores
        if len(novas_abas) > 1:
            raise AssertionError(
                "O clique PAE abriu mais de uma nova aba."
            )

        if novas_abas:
            self.driver.switch_to.window(novas_abas.pop())

        if not is_expected_pae_local_url(self.driver.current_url):
            raise AssertionError(
                "A aba ativa não corresponde à página local configurada do PAE."
            )
        return self.driver.current_url
