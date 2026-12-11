from applications.pae.config import is_expected_pae_local_url
from applications.pae.pages.login_page import LoginPage
from applications.pae.pages.portal_page import PortalPage
from applications.pae.pages.pae_page import PAEPage


def validar_fluxo_pae(driver, timeout_autenticacao):
    """
    Valida sessão autenticada manualmente até a página inicial do PAE.

    Não lê/preenche credenciais e não envia solicitações ou cadastros.
    """
    login = LoginPage(driver, timeout=timeout_autenticacao)
    portal = PortalPage(driver, timeout=timeout_autenticacao)
    pae = PAEPage(driver, timeout=90)

    login.aguardar_tela_login()
    portal.aguardar_cartao_pae()
    portal.abrir_pae_em_nova_aba()

    url_final = pae.aguardar_pagina_local()
    assert is_expected_pae_local_url(url_final), (
        "URL final inesperada para o PAE."
    )
    return url_final
