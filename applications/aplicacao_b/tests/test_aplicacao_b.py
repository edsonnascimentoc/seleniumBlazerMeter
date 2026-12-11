
"""
Teste Funcional da Aplicação B (AUT #2).

Utiliza a infraestrutura comum do Selenium Grid,
sem acoplamento ao PAE.
"""

import os

from applications.aplicacao_b.pages.aplicacao_b_page import (
    AplicacaoBPage
)


def test_acesso_aplicacao_b(web_driver):
    """
    Valida o acesso à AUT #2 utilizando a fixture compartilhada.
    """

    target_url = os.getenv(
        "AUT_B_URL",
        "https://httpbin.org/html"
    )

    page = AplicacaoBPage(web_driver)

    page.open_url(target_url)

    assert web_driver.current_url.startswith("https://"), (
        "A URL da AUT #2 deve utilizar HTTPS seguro."
    )

    assert page.validate_landing_page(), (
        "A Landing Page da AUT #2 não apresentou um h1 visível."
    )

