import pytest

from applications.pae.pages.login_page import LoginPage
from applications.pae.pages.portal_page import PortalPage
from applications.pae.pages.pae_page import PAEPage


@pytest.mark.pae_manual_auth
def test_login_unico_ate_pagina_local_pae(pae_driver, timeout_autenticacao):
    """
    O operador autentica manualmente no noVNC.
    O teste não lê CPF/senha, não submete cadastro e não cria solicitações.
    """
    login = LoginPage(pae_driver, timeout=timeout_autenticacao)
    portal = PortalPage(pae_driver, timeout=timeout_autenticacao)
    pae = PAEPage(pae_driver, timeout=90)

    login.aguardar_tela_login()
    portal.aguardar_cartao_pae()
    portal.abrir_pae_em_nova_aba()
    pae.aguardar_pagina_local()
