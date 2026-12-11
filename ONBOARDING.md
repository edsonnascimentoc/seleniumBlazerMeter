# 🚀 Guia Oficial de Onboarding — Plataforma SeleniumBlazeMeter (v7.0)

Este documento estabelece o padrão oficial de governança, arquitetura e onboarding para acoplamento de novas aplicações (**AUTs - Applications Under Test**) na plataforma interna de automação de testes funcionais e de desempenho **SeleniumBlazeMeter**.

---

## 🏛️ 1. Princípio Arquitetural Imutável (Plataforma Agnóstica)

A plataforma **SeleniumBlazeMeter** é 100% **agnóstica** e desacoplada das aplicações testadas:
* **Infraestrutura Compartilhada:** O Selenium Grid 4, os exportadores Prometheus e os dashboards Grafana residem no core e atendem a todos os projetos de forma transparente.
* **Proibição de Acoplamento:** Nenhuma regra de negócio, seletor DOM, URL ou credencial de aplicação pode ser inserida nos diretórios `infrastructure/` ou `framework/`.
* **Plugabilidade por Configuração:** Novas aplicações são incorporadas exclusivamente via adição de arquivos no diretório `applications/<nome_aut>/`.

---

## 📂 2. Estrutura Modular em 4 Camadas

```text
seleniumBlazeMeter/
├── infrastructure/               # Camada 1: Infraestrutura Compartilhada (Docker Compose, Selenium Grid, Exporters)
├── observability/                # Camada 2: Dashboards Grafana e Regras PromQL Centralizadas
├── framework/                    # Camada 3: Core de Orquestração, Runners e Scripts do Pipeline (Agnóstico)
└── applications/                 # Camada 4: Aplicações Plugáveis (AUTs)
    ├── pae/                     # AUT #1: Aplicação Piloto (Processo Administrativo Eletrônico)
    └── <sua_aplicacao>/          # AUT #N: Namespace da sua nova aplicação
        ├── pages/               # Page Objects da aplicação
        ├── tests/               # Suítes de testes funcionais (Pytest)
        └── scenarios/           # Manifestos de execução Taurus (.yml)


