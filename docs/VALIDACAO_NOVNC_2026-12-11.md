# Validação operacional do noVNC — 11/12/2026

## 1. Objetivo

Registrar a padronização das portas externas noVNC dos dois Chrome Nodes
e as verificações realizadas no host `loadtester-lab`.

Esta validação trata exclusivamente do acesso visual aos navegadores
remotos. Não representa uma nova campanha Taurus nem altera os resultados
históricos da trilha ESXi.

## 2. Configuração validada

| Componente | Porta externa no host | Porta interna no container |
|---|---:|---:|
| `chrome-node-1` | `127.0.0.1:17900` | `7900` |
| `chrome-node-2` | `127.0.0.1:17901` | `7900` |

Variáveis presentes nos dois Chrome Nodes:

- `SE_START_XVFB=true`
- `SE_START_VNC=true`
- `SE_START_NO_VNC=true`
- `SE_NO_VNC_PORT=7900`

Os mapeamentos são restritos ao loopback do host (`127.0.0.1`).

## 3. Evidências de configuração

Os dois arquivos Compose versionados foram atualizados:

- `docker-compose.yml`
- `infrastructure/docker-compose.yml`

Validações registradas pelo operador:

- `docker compose config -q` concluído nos dois arquivos.
- `git diff --check` sem erros.
- Os dois arquivos Compose permaneceram idênticos após a alteração.
- Os mapeamentos externos foram conferidos no diff.
- Backups foram criados em `/tmp` antes da substituição.

## 4. Evidências de runtime

Após a recriação exclusiva dos dois Chrome Nodes:

| Verificação | Chrome Node 1 | Chrome Node 2 |
|---|---|---|
| Estado Docker | Up | Up |
| Porta publicada | `127.0.0.1:17900->7900/tcp` | `127.0.0.1:17901->7900/tcp` |
| `docker port` | `127.0.0.1:17900` | `127.0.0.1:17901` |
| Teste HTTP | 200 | 200 |
| `se:noVncPort` no Grid | 7900 | 7900 |
| `se:vncEnabled` no Grid | true | true |
| Disponibilidade no Grid | UP | UP |

O endpoint `http://127.0.0.1:4444/status` retornou:

- `ready: true`
- mensagem `Selenium Grid ready.`
- dois Nodes registrados com disponibilidade `UP`
- um slot Chrome em cada Node

O operador confirmou também que os dois endereços noVNC abriram e estavam operacionais no navegador:

- `http://127.0.0.1:17900/`
- `http://127.0.0.1:17901/`

## 5. Resultado

**Resultado: validado para acesso local no host.**

Os dois endereços noVNC estão operacionais e os dois Nodes permanecem
registrados no Selenium Grid.

A porta interna `7900` não foi alterada. As portas externas `17900` e
`17901` são publicadas exclusivamente no loopback do host.

## 6. Limites da evidência

- O teste HTTP 200 comprova resposta HTTP dos endpoints; isoladamente,
  não comprovaria a interação visual. A confirmação adicional de que
  os links estavam operacionais foi fornecida pelo operador.
- A disponibilidade `UP` comprova o registro dos Nodes no Grid no
  momento da coleta; não representa uma campanha funcional PAE.
- O Grid escolhe o Node que atende cada sessão. Não há garantia de
  correspondência fixa entre processo Taurus A/B e Node 1/2.
- O acesso publicado em `127.0.0.1` é local ao host. Acesso remoto
  exigiria uma solução de rede/túnel/proxy deliberadamente configurada
  e avaliada quanto à segurança.
- Esta validação não comprova capacidade máxima, escalabilidade ou
  desempenho sob carga.

## 7. Rastreabilidade

- Data: 11/12/2026.
- Branch local: `feature/pae-parallel-taurus-processes`.
- Arquivos Compose alterados: `docker-compose.yml` e
  `infrastructure/docker-compose.yml`.
- Contêineres recriados: `chrome-node-1` e `chrome-node-2`.
- Hub e serviços de monitoramento: não foram recriados nesta etapa.
- Commit, push, merge e PR: não realizados nesta etapa.
