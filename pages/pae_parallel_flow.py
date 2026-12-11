from urllib.parse import urlsplit

from pages.login_page import LoginPage
from pages.portal_page import PortalPage
from pages.pae_page import PAEPage


def validar_fluxo_pae(driver, timeout_autenticacao):
    """
    Valida uma sessão autenticada manualmente até a página inicial do PAE.

    Não lê nem preenche credenciais e não envia solicitações ou cadastros.
    """
    login = LoginPage(driver, timeout=timeout_autenticacao)
    portal = PortalPage(driver, timeout=timeout_autenticacao)
    pae = PAEPage(driver, timeout=90)

    login.aguardar_tela_login()
    portal.aguardar_cartao_pae()
    portal.abrir_pae_em_nova_aba()

    url_final = pae.aguardar_pagina_local()
    parsed = urlsplit(url_final)

    try:
        url_valida = (
            parsed.scheme == "https"
            and parsed.hostname == "d-paeambulante2025.praiagrande.sp.gov.br"
            and parsed.port in (None, 443)
            and parsed.username is None
            and parsed.password is None
            and parsed.path.rstrip("/") == "/Solicitacao/Local"
        )
    except ValueError:
        url_valida = False

    assert url_valida, (
        f"URL final inesperada para o PAE: {url_final!r}"
    )

    return url_final
