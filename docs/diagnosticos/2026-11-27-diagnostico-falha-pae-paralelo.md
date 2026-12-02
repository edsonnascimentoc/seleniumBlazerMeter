# Relatório de Diagnóstico Técnico — Falha na Execução Paralela PAE

- **Repositório:** `edsonnascimentoc/seleniumBlazerMeter`
- **Registro da campanha:** 27/11/2026
- **Host gerador:** `loadtester-lab`
- **Classificação:** falha na criação de sessões WebDriver durante o setup; pressão de memória é fator contribuinte provável, ainda não comprovado como causa raiz.
- **Estado:** diagnóstico histórico consolidado com limitações explícitas; execução paralela PAE não homologada.

## 1. Objetivo

Registrar a análise técnica da campanha funcional paralela PAE que iniciou dois processos Taurus independentes, um para cada caso pytest (`test_sessao_pae_a` e `test_sessao_pae_b`), e falhou antes da execução dos corpos dos testes.

O documento separa:
- fatos diretamente observados nos artefatos da campanha;
- evidências históricas do host e dos containers;
- hipóteses técnicas compatíveis com os sintomas;
- informações coletadas posteriormente, que não podem ser tratadas como retrato exato do ambiente durante a campanha.

Este relatório não altera configurações, não executa testes e não declara a homologação da execução paralela.

## 2. Ambiente de referência

### 2.1 Máquina virtual

| Propriedade | Valor |
|---|---|
| Nome da VM | Edson - Load Tester |
| Hostname | `loadtester-lab` |
| Sistema operacional | Debian GNU/Linux 13.6 |
| Hipervisor | VMware ESXi 7.0 U2 |
| Compatibilidade da VM | ESXi 7.0 U2 virtual machine |
| Guest OS configurado | Other (64-bit) |
| VMware Tools | Yes |
| CPU virtual | 2 vCPUs |
| Memória configurada | 4 GB |

A VM é o gerador de testes. O Selenium Grid e os navegadores Chrome são executados em containers Docker no mesmo host.

### 2.2 Componentes identificados

| Componente | Versão / configuração identificada |
|---|---|
| Taurus | 1.17.1 |
| Python | 3.13.5 |
| pytest | 9.1.1 |
| Docker Engine | 26.1.5 |
| Docker Compose | 2.26.1 |
| Selenium Grid | 4.48.0-20260905 |
| Chrome | 152 |
| Prometheus | 2.54.1 |
| Grafana | 11.2.0 |
| Node Exporter | 1.8.2 |
| cAdvisor | imagem observada `v0.49.0` |

As versões de Chrome e ChromeDriver 152.0.7977.82 foram verificadas em coleta posterior. Não há evidência independente que comprove que as mesmas versões estavam instaladas durante a campanha de 27/11/2026.

### 2.3 Topologia

A VM executa Taurus, pytest e o cliente Selenium. O cliente solicita sessões remotas ao Selenium Hub, que as encaminha aos Chrome Nodes. Os Nodes acessam a aplicação PAE no ambiente de destino.

A topologia possui um Hub e dois Chrome Nodes. Cada Node foi configurado com uma sessão máxima, `init: true` e `/dev/shm` de 512 MiB. A distribuição efetiva das sessões é responsabilidade do Grid; os testes não fixam artificialmente A no Node 1 ou B no Node 2.

## 3. Escopo e cronologia da campanha

A campanha foi iniciada em 27/11/2026, aproximadamente às 09:11 (UTC-3), com dois processos Taurus independentes.

| Evento | Horário local aproximado |
|---|---:|
| Hub recebe as duas solicitações de sessão | 09:11:34 |
| Chrome Nodes iniciam o processamento das solicitações | 09:11:36 |
| Kernel registra evento de pressão de memória | 09:11:37 |
| Processos pytest registram erro de setup após cerca de 112 segundos | 09:13:23 |
| Taurus solicita encerramento gracioso | 09:13:24 |
| Processos Taurus encerram | 09:13:26 |

Os logs dos containers usam UTC. A conversão para horário local considera UTC-3.

Os dois testes tiveram um worker e um item cada (`1 worker [1 item]`). Ambos falharam durante o setup da fixture `pae_driver`, ao solicitar a criação da sessão remota. Portanto, os corpos dos testes funcionais não foram executados.

## 4. Evidências da falha

### 4.1 Pytest — processo A

O arquivo `pytest.out` do processo A registra `SessionNotCreatedException` durante a inicialização de `webdriver.Remote`. A mensagem inclui falha ao criar a sessão com o serviço do driver e timeout aguardando o encerramento do serviço do driver.

### 4.2 Pytest — processo B

O arquivo `pytest.out` do processo B também registra `SessionNotCreatedException`, com a mensagem `session not created` e `from chrome not reachable`.

### 4.3 Selenium Nodes

Os logs históricos dos Nodes registram solicitações `LocalNode.newSession` em ambos os containers e falhas durante a criação das sessões:

- Node com IP `172.21.0.6`: registro de `from chrome not reachable`.
- Node com IP `172.21.0.5`: erro ao criar sessão, `from chrome not reachable` e timeout aguardando o encerramento do serviço do driver.

Os endereços acima identificam os containers na rede Docker observada. Não se deve inferir, apenas pelo endereço, uma correspondência fixa entre o caso A/B e um Node.

### 4.4 Interpretação direta

A falha imediata comprovada ocorreu na etapa de criação da sessão WebDriver: o serviço ChromeDriver não conseguiu estabelecer ou manter comunicação funcional com o processo Chrome, e a criação da sessão terminou em erro.

Não há evidência de que o fluxo de autenticação, a navegação no PAE ou as asserções funcionais tenham causado a falha, pois os testes não chegaram a executar seus corpos.

## 5. Inconsistência na contabilização dos resultados Taurus

Os artefatos de cada processo apresentam resultados incompatíveis entre si:

| Artefato | Resultado observado |
|---|---|
| `pytest.out` A e B | Um erro de setup em cada processo; zero testes aprovados |
| LDJSON A e B | Uma amostra por arquivo, status `BROKEN`; `error_msg` e `error_trace` nulos |
| `bzt.log` | Agregador registra uma amostra, zero erros conhecidos e estatística final sem falhas |
| Resumo Taurus | Rótulo do teste aparece como OK/100%; processo termina com código 0 |

O log Taurus registra `Buffer len: 1; Known errors count: 0`, `Samples count: 1, 0.00% failures` e `Done performing with code: 0`, embora o pytest tenha registrado erro de setup e o LDJSON marque a amostra como `BROKEN`.

**Conclusão:** o código de saída zero do Taurus e o resumo final, isoladamente, não são critérios confiáveis de aprovação para esta campanha. A saída detalhada do pytest e o status das amostras LDJSON contradizem a estatística agregada.

O `pytest_runner.py` atualmente presente no ambiente foi modificado em 27/11/2026 às 16:35:59, depois da campanha das 09:11–09:13. Portanto, o conteúdo atual desse arquivo não comprova qual implementação do runner estava ativa durante a execução. A análise não atribui retroativamente o comportamento observado a essa versão posterior.

## 6. Evidências de pressão de memória

### 6.1 Eventos do kernel no intervalo da campanha

O journal do host contém mensagens de `systemd-journald` com o texto `Under memory pressure, flushing caches.` nos seguintes horários locais:

| Horário local | Mensagem |
|---|---|
| 09:09:34 | Under memory pressure, flushing caches |
| 09:10:03 | Under memory pressure, flushing caches |
| 09:11:37 | Under memory pressure, flushing caches |
| 09:18:09 | Under memory pressure, flushing caches |

O evento das 09:11:37 coincide temporalmente com a criação das sessões WebDriver. Isso constitui evidência de pressão de memória no host durante a janela da campanha, mas não identifica qual processo ou container originou a pressão e não demonstra, por si só, que ela causou a perda de comunicação com o Chrome.

Não foram encontrados registros correspondentes no journal do Docker durante a janela investigada.

### 6.2 Limites de recursos configurados

Os limites efetivos inspecionados nos containers foram:

| Container | Memória | CPU | `/dev/shm` | Limite adicional de swap do cgroup |
|---|---:|---:|---:|---:|
| `chrome-node-1` | 900 MiB | 0,6 CPU | 512 MiB | 900 MiB |
| `chrome-node-2` | 900 MiB | 0,6 CPU | 512 MiB | 900 MiB |
| `selenium-hub` | 384 MiB | 0,3 CPU | 64 MiB | 384 MiB |

O limite de swap informado pelo Docker corresponde ao limite combinado de memória e swap de 1.800 MiB por Chrome Node e 768 MiB para o Hub, considerando os limites de memória e swap inspecionados.

### 6.3 Contadores cgroup coletados posteriormente

Os containers identificados como os mesmos que estavam ativos durante a campanha foram inspecionados posteriormente. Os contadores cgroup apresentavam:

| Container | `memory.max` | `memory.peak` | Eventos `max` | `oom` | `oom_kill` |
|---|---:|---:|---:|---:|---:|
| `chrome-node-1` | 943.718.400 B | 943.837.184 B | 699 | 0 | 0 |
| `chrome-node-2` | 943.718.400 B | 945.668.096 B | 4.635 | 0 | 0 |
| `selenium-hub` | 402.653.184 B | 256.331.776 B | 0 | 0 | 0 |

Os campos `memory.events` são contadores cumulativos do ciclo de vida do cgroup e não carregam timestamp por evento. Como os containers foram iniciados em 23/11/2026 e permaneceram ativos após a campanha, os contadores podem abranger o período da campanha, mas não permitem determinar em que momento os eventos `max` ocorreram.

Os valores de `memory.peak` ligeiramente superiores a `memory.max` devem ser interpretados com cautela, considerando granularidade e contabilização do cgroup; não constituem, isoladamente, prova de uso sustentado acima do limite.

Os contadores `oom=0` e `oom_kill=0` significam que não havia eventos OOM/OOM kill registrados nesses contadores no momento da coleta. Isso não comprova ausência de encerramentos de processos por outras causas, nem reconstrói todo o histórico do host.

### 6.4 Estado atual dos containers não é evidência histórica suficiente

Na inspeção posterior, `docker inspect` indicou `OOMKilled=false` e `RestartCount=0` para os Chrome Nodes e o Hub. Esses campos descrevem o estado reportado na inspeção e não provam, isoladamente, que nenhum processo Chrome tenha falhado durante a campanha.

### 6.5 Limitação de telemetria histórica

Não foram encontrados arquivos históricos utilizáveis do sysstat ou do atop para reconstruir, por processo ou container, CPU, RAM, swap e I/O no intervalo exato da campanha.

Assim, não é possível estabelecer uma série temporal que associe quantitativamente o consumo de memória dos Chrome Nodes ao momento da falha.

## 7. Coleta posterior do host — contexto, não reconstrução da campanha

Em 02/12/2026, uma coleta posterior do host registrou:

- memória total reportada: aproximadamente 3,8 GiB;
- memória disponível: aproximadamente 908–937 MiB;
- swap total: aproximadamente 2,6 GiB;
- swap utilizada: aproximadamente 1,6 GiB;
- load average: `0.62, 0.29, 0.16`;
- PSI com períodos de pressão/stall em CPU, memória e I/O.

Essa coleta demonstra que o host apresentou pressão e uso relevante de swap em outro momento. Ela não deve ser apresentada como medição contemporânea à campanha de 27/11/2026 e não prova que os mesmos níveis estavam presentes durante a falha.

## 8. Hipóteses e classificação de causa

| Elemento | Classificação | Fundamentação |
|---|---|---|
| Falha na criação da sessão WebDriver | **Fato comprovado** | Pytest e logs dos Nodes registram `SessionNotCreatedException`, falha do serviço do driver e/ou `chrome not reachable`. |
| Corpos dos testes não executados | **Fato comprovado** | Ambos os casos falharam no setup da fixture `pae_driver`. |
| Pressão de memória no host durante a janela | **Fato comprovado** | Mensagens do kernel/journald em horários coincidentes com a campanha. |
| Pressão de memória como fator contribuinte para a falha Chrome/ChromeDriver | **Hipótese provável** | Coincidência temporal e limites de memória dos containers são compatíveis com degradação ou encerramento do Chrome; faltam métricas históricas por processo e correlação direta. |
| OOM kill como causa imediata | **Não comprovado** | Contadores OOM coletados posteriormente estavam zerados; não há registro histórico que confirme OOM kill no instante da falha. |
| `/dev/shm` esgotado | **Não comprovado** | A coleta posterior encontrou 512 MiB disponíveis em cada Node; não há telemetria histórica do uso de `/dev/shm` durante a campanha. |
| Incompatibilidade Chrome/ChromeDriver | **Não comprovada** | As versões foram verificadas como compatíveis em coleta posterior, mas não há confirmação independente das versões no momento da campanha. |
| Defeito interno do Selenium Grid | **Não comprovado** | Os logs mostram falha ao criar sessões nos Nodes; não há evidência suficiente para atribuir a causa ao Hub/Grid. |
| Erro funcional do fluxo PAE | **Sem evidência** | Os testes não chegaram ao corpo funcional. |

### 8.1 Conclusão técnica

A causa imediata observada foi a incapacidade de completar a criação das sessões Chrome via Selenium Grid, com falha de comunicação/alcance do Chrome pelo serviço ChromeDriver e timeout de encerramento do serviço.

A pressão de memória no host é o fator contribuinte mais consistente com a cronologia e com a configuração limitada de recursos da VM, mas permanece uma hipótese provável, não uma causa raiz demonstrada. A ausência de telemetria histórica granular impede atribuir a falha exclusivamente à memória, ao `/dev/shm`, ao CPU, ao swap, ao ChromeDriver ou ao Selenium Grid.

A classificação correta do incidente é: **falha de inicialização de sessões WebDriver sob evidência concomitante de pressão de memória do host; causa raiz definitiva não confirmada**.

## 9. Recomendações técnicas

As recomendações abaixo são propostas de trabalho. Nenhuma alteração foi aplicada como parte deste diagnóstico.

1. **Tratar primeiro a integridade do resultado Taurus/pytest.** A execução deve ser considerada reprovada se pytest reportar erro, se qualquer amostra estiver `BROKEN` ou se o relatório não corresponder aos casos executados, independentemente do código de saída agregado do Taurus.
2. **Instrumentar a próxima coleta antes de executar nova campanha.** Registrar, com timestamp sincronizado, `memory.current`, `memory.peak`, `memory.events`, `memory.stat`, `memory.swap.current`, PSI do host, uso de `/dev/shm`, `docker stats`, estado do Grid e logs dos Nodes.
3. **Capturar deltas dos contadores cgroup.** Guardar valores antes e depois da execução para distinguir eventos novos de contadores cumulativos.
4. **Executar uma etapa controlada de sessão única antes da paralela.** A validação inicial deve comprovar criação, navegação mínima e encerramento limpo de uma sessão.
5. **Só então avaliar duas sessões simultâneas.** A etapa paralela deve ser autorizada e acompanhada por telemetria contínua, com critérios de interrupção previamente definidos.
6. **Não aumentar limites de memória ou CPU por tentativa.** Qualquer alteração de limites deve ser precedida por análise dos dados coletados, preservando a rastreabilidade da configuração original.
7. **Preservar os artefatos brutos.** Manter logs Taurus, `pytest.out`, LDJSON, logs dos containers, snapshots do Grid, métricas e checksums SHA-256 vinculados a cada execução.

## 10. Critérios mínimos para futura homologação

Uma nova execução paralela somente poderá ser considerada aprovada quando todos os critérios aplicáveis forem demonstrados por evidência:

- Grid pronto antes do início, com pelo menos dois Nodes `UP` e dois slots livres;
- dois processos Taurus independentes iniciados conforme a estratégia definida;
- cada pytest conclui sem erro de setup e com o corpo do teste efetivamente executado;
- cada processo retorna código de saída zero;
- cada LDJSON contém exatamente a amostra esperada, com status `PASSED`, nome de caso correto e duração válida;
- logs e estatísticas Taurus são coerentes com os resultados pytest e LDJSON;
- duas sessões WebDriver distintas são criadas e encerradas corretamente;
- nenhuma sessão permanece ativa no Grid após a execução;
- não há evidência de OOM kill, falha de Chrome/ChromeDriver ou saturação que invalide a campanha;
- os artefatos e checksums SHA-256 são preservados.

O cumprimento desses critérios valida somente o escopo funcional e a configuração efetivamente testados. Não comprova, por si só, capacidade máxima, carga sustentada, escalabilidade ou prontidão para produção.

## 11. Registro de controle

| Item | Estado |
|---|---|
| Diagnóstico da falha imediata de criação de sessão | Concluído |
| Correlação temporal com pressão de memória do host | Evidenciada |
| Causa raiz definitiva | Não confirmada |
| Reconstrução histórica de CPU/RAM/swap por processo | Indisponível por falta de telemetria histórica |
| Integridade do resumo Taurus na campanha | Inconsistente com pytest/LDJSON |
| Homologação da execução paralela PAE | **Não homologada** |
| Alterações de configuração realizadas neste diagnóstico | Nenhuma |
| Nova campanha de teste realizada neste diagnóstico | Nenhuma |

---

**Conclusão executiva:** a campanha paralela PAE falhou antes da execução dos testes funcionais porque o Selenium Grid não conseguiu concluir a criação das sessões Chrome. Há evidência de pressão de memória do host no mesmo intervalo, tornando-a a hipótese contribuinte mais forte, mas os dados disponíveis não permitem afirmar causalidade definitiva. A divergência entre pytest, LDJSON e resumo Taurus também impede aceitar o código de saída zero como aprovação. A retomada deve começar pela confiabilidade da contabilização dos resultados e pela instrumentação histórica, antes de qualquer ajuste de capacidade ou nova execução paralela.
