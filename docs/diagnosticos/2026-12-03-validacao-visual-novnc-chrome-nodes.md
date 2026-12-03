# Validação de acesso visual às sessões Chrome via noVNC

**Data:** 03/12/2026  
**Projeto:** seleniumBlazerMeter  
**Etapa da POC:** E4/E5 — Execução e preservação de evidências  
**Status:** Validado

## 1. Objetivo

Validar o acesso visual às sessões dos dois Chrome Nodes do Selenium Grid, permitindo acompanhar a etapa de autenticação manual do PAE durante as execuções da POC.

## 2. Ambiente

- Host: `loadtester-lab`
- Sistema operacional: Debian 13
- Selenium Grid: 4.48.0
- Containers:
  - `chrome-node-1`: `172.21.0.6`
  - `chrome-node-2`: `172.21.0.5`
- Serviço noVNC: porta TCP 7900 em cada container.
- Acesso remoto: túnel SSH com encaminhamento local de portas.

## 3. Configuração do túnel SSH

Comando utilizado:

```bash
ssh -vvv -N \
  -o ExitOnForwardFailure=yes \
  -L 127.0.0.1:17900:172.21.0.6:7900 \
  -L 127.0.0.1:17901:172.21.0.5:7900 \
  edsonc@10.1.100.27
```

Mapeamento:

| Chrome Node | Endereço no Docker | Endereço local |
|---|---|---|
| chrome-node-1 | 172.21.0.6:7900 | 127.0.0.1:17900 |
| chrome-node-2 | 172.21.0.5:7900 | 127.0.0.1:17901 |

## 4. Verificação HTTP

Foram executadas requisições GET pelas portas locais encaminhadas:

```bash
curl -v --max-time 10 http://127.0.0.1:17900/ -o /dev/null
curl -v --max-time 10 http://127.0.0.1:17901/ -o /dev/null
```

Resultado observado:

- Ambos os endpoints responderam `HTTP/1.1 200 OK`.
- Servidor identificado: `WebSockify Python/3.14.6`.
- Página HTML do noVNC entregue com sucesso.

## 5. Verificação visual

As interfaces noVNC foram acessadas pelo navegador e, após a conexão, as telas dos navegadores Chrome foram exibidas normalmente.

Resultado:

| Verificação | Resultado |
|---|---|
| Acesso noVNC do chrome-node-1 | APROVADO |
| Acesso noVNC do chrome-node-2 | APROVADO |
| Encaminhamento SSH | APROVADO |
| Entrega HTTP da interface | APROVADO |
| Exibição visual das sessões Chrome | APROVADO |

## 6. Aplicação na POC

A monitoração visual permite acompanhar as sessões dos navegadores durante a etapa de autenticação manual do PAE.

Esse recurso facilita:

- Acompanhar a inicialização dos navegadores.
- Observar a tela de autenticação manual.
- Verificar visualmente o estado das sessões.
- Auxiliar na investigação de falhas de navegação e interação.

## 7. Limitações e ressalvas

Esta validação comprova o acesso visual às sessões Chrome por meio do noVNC e do túnel SSH.

Ela não representa, isoladamente:

- Homologação funcional do fluxo completo do PAE.
- Comprovação de estabilidade em campanhas prolongadas.
- Validação de capacidade ou escalabilidade do ambiente.
- Aprovação dos critérios finais da POC.

O túnel SSH precisa permanecer ativo durante o acompanhamento visual. Como o encaminhamento utiliza `127.0.0.1`, o navegador deve acessar as portas locais na mesma máquina em que o cliente SSH está executando.

## 8. Conclusão

A validação foi concluída com sucesso. O acesso visual às sessões dos dois Chrome Nodes está operacional, atendendo à necessidade de acompanhamento da autenticação manual do PAE durante as campanhas da POC.

**Evidência:** respostas HTTP 200 pelos dois túneis SSH e exibição normal das telas dos navegadores Chrome.

**Classificação:** evidência técnica de observabilidade operacional — acesso visual às sessões.
