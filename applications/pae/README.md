# PAE Ambulante — execução funcional modular

O PAE Ambulante é a AUT padrão da trilha funcional modular. O fluxo automatizado
aguarda o operador concluir manualmente a autenticação no Login Único; não lê
nem preenche credenciais e não envia solicitações ou cadastros.

## Configuração obrigatória

Configure as variáveis no ambiente que inicia o runner:

- `PAE_LOGIN_URL`: URL HTTPS da tela de entrada do Login Único do ambiente.
- `PAE_BASE_URL`: URL HTTPS base da AUT PAE. O hostname é usado para validar
  o destino do cartão e a página `/Solicitacao/Local`.
- `PAE_AUTH_TIMEOUT_SECONDS`: tempo máximo de autenticação manual em segundos
  (opcional; padrão: `300`).
- `SE_VNC_PASSWORD`: senha forte para proteger as sessões noVNC dos Chrome Nodes.

Exemplo com valores ilustrativos — substitua pelos endereços aprovados do
ambiente, sem gravar credenciais ou tokens no repositório:

```bash
export PAE_LOGIN_URL="https://<host-login-unico>/"
export PAE_BASE_URL="https://<host-pae>"
export PAE_AUTH_TIMEOUT_SECONDS="300"
export SE_VNC_PASSWORD="<senha-forte-fornecida-fora-do-repositorio>"
```

As duas URLs precisam usar HTTPS, não podem conter credenciais embutidas,
query string ou fragmento. O hostname real do ambiente não deve ser versionado
neste arquivo.

## Autenticação visual via noVNC

A fixture `pae_driver` solicita navegador visível (`headless=False`). Os dois
Chrome Nodes expõem o noVNC somente no loopback do host Docker:

- Node 1: `http://127.0.0.1:7900/`
- Node 2: `http://127.0.0.1:7901/`

Acesse a interface no próprio host ou por um túnel SSH autorizado. As portas
não ficam publicadas em todas as interfaces de rede. A senha é injetada pela
variável `SE_VNC_PASSWORD`; não use a senha padrão da imagem nem grave o valor
no repositório.

## Escopo do teste

O teste verifica a tela do Login Único, aguarda a autenticação manual, identifica
o cartão PAE e valida a abertura da página de seleção de local. Não realiza
cadastro, não submete formulários e não cria solicitações.

## Limite de homologação

A coleta de testes e os testes unitários de configuração podem ser executados
no CI. A autenticação visual depende do ambiente, do Selenium Grid e da
interação do operador; deve ser homologada em ambiente controlado antes de
qualquer declaração de aprovação funcional.
