# Trilha MG

**Governança de IA para atendimento público** · Portfólio de Rafael Marques

Python 3.12 · FastAPI · SQLite · scikit-learn · llama.cpp · MCP

[Experimentar online](https://rafaelvsmarques.github.io/labs/trilha-mg/) · [Começar](#instalação-local) · [Apresentação institucional](docs/APRESENTACAO.md) · [Roteiro de demonstração](#roteiro-de-demonstração) · [Evidências](docs/VALIDACAO.md) · [API e integração](docs/INTEGRACAO.md) · [Segurança](SECURITY.md)

**Escolha o ambiente:** demonstração online para conhecer o fluxo ilustrativo; execução local para reproduzir as funcionalidades do backend, API e testes documentados. A página pública não equivale a uma implantação institucional do backend.

**Rafael Marques — idealizador e coordenador técnico.** Definição de escopo, priorização, integração, critérios de aceite e acompanhamento da entrega; desenvolvimento e revisão com assistência de IA.

O Trilha MG ajuda equipes de atendimento a decidir quando usar IA, quanto gastar e quando pedir revisão humana. Cada órgão pode definir quais modelos ficam disponíveis e quanto pode gastar por mês. O histórico registra o motivo de cada decisão sem guardar o texto original do chamado.

### Três decisões de atendimento

| O que o atendente recebe | O que o Trilha MG faz |
|---|---|
| “Como acompanhar meu protocolo?” | Identifica a intenção, reserva o custo e prepara um rascunho com referência ao catálogo. |
| “Corrigir cadastro com CPF 000.000.000-00” | Encaminha o caso a um revisor, sem chamar o gerador nem debitar o saldo. |
| Uma consulta acima do limite do órgão | Bloqueia a tentativa e registra o motivo para auditoria. |

![Captura histórica do painel do operador (versão de laboratório anterior)](docs/portal.png)

*Captura histórica; o roteiro da interface da evolução foi revalidado em Chromium, sem substituir a imagem.*

> **Projeto independente em fase de laboratório.** Use dados sintéticos. O catálogo é didático e as tarifas são ilustrativas. O projeto não tem vínculo ou homologação da Prodemge.

## Evidências do laboratório

Resultados vinculados ao núcleo de governança de 22/12/2026
([SHA 88c6c29](https://github.com/Rafaelvsmarques/trilha-mg/commit/88c6c29bac666f3107eacbb50d48bedbe187025a)).

| Verificação | Evidência |
|---|---|
| Suíte local com os três GGUF reais | **154 aprovados no núcleo integrado**; manutenção posterior: 156 aprovados, 0 falhas e 0 ignorados; 1 aviso de depreciação |
| [CI no GitHub Actions](https://github.com/Rafaelvsmarques/trilha-mg/actions/runs/51221698592) | **151 aprovados, 3 GGUF opcionais ignorados**; Ruff, JavaScript, Chromium/axe e Docker real aprovados |
| Carga curta local | 600 classificações em 30 s, 0 erros, p95 141,11 ms |
| [Carga longa R37](https://github.com/Rafaelvsmarques/trilha-mg/actions/runs/51221698510) | 17.961 classificações em 900 s, 0 erros, p95 31,19 ms; artefato 17616802815 |
| Benchmark sintético | SVM 98/100, regressão logística 100/100; zero escapes no conjunto |
| Revisão independente técnica | A revisão técnica assistida por IA revalidou as correções prioritárias e aprovou o candidato de laboratório; não substitui revisão humana |

Os números são de testes sintéticos, não de produção. Classificação e geração
de texto são ensaios distintos. O [histórico de validação](docs/VALIDACAO.md)
identifica os commits, execuções e limites. Consulte também o
[roteiro de apresentação](docs/APRESENTACAO.md).


## FinOps e console experimental

A evolução local adiciona cotas complementares por usuário, modelo,
contrato, centro de custo, projeto, grupo e aplicação. O console apresenta
limite, gasto, reservas, saldo e modelos autorizados com valores de laboratório.
Consulte o [guia FinOps](docs/FINOPS.md) para configurar vínculos no ambiente
sintético e exportar extratos. O sistema permanece uma plataforma de avaliação,
não homologada pela Prodemge.

### FinOps v2, gateway e agentes
O [guia de integração](docs/INTEGRACAO.md) reúne teto multi-tenant, cotas de requisições e tokens,
grupos múltiplos, extrato de tentativas, gateway local, agentes versionados,
MCP stdio, cliente de integração e três modelos GGUF opcionais verificados.
Os dados de demonstração, valores e medições não constituem homologação.

## Identidade, proteção e conhecimento (laboratório)

- Claims JWT com tipos estritos, perfil e vínculo ativo no servidor; MFA de demonstração continua simulado.
- Política heurística versionada com normalização Unicode e retenção de controles suspeitos; resposta generativa fora do catálogo é retida.
- Documentos sintéticos com ACL positiva, busca literal, revogação e exportação com manifesto, sem integração a SharePoint/Drive ou RAG generativo.
- Exportação do órgão pelo auditor, com configuração, registros permitidos e documentos da ACL; exclusão lógica e recuperação local.

Veja [identidade](docs/tecnica/identidade.md), [proteção](docs/tecnica/seguranca.md), [dados e portabilidade](docs/tecnica/dados-portabilidade.md), [arquitetura](docs/tecnica/arquitetura.md) e [implantação](docs/tecnica/implantacao.md).

## Instalação local

A demonstração básica funciona sem chave de API. Clone o repositório ou extraia o ZIP e abra o terminal na pasta do projeto.

~~~bash
git clone https://github.com/Rafaelvsmarques/trilha-mg.git
cd trilha-mg
~~~

Requer Python 3.12 de 64 bits. Execute na pasta que contém este README.

**Windows • PowerShell**

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\demo.py
~~~

**Linux ou macOS**

~~~bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/demo.py
~~~

Abra `http://127.0.0.1:8000` e cole o token de **operador** impresso no terminal. Não compartilhe os tokens. O servidor usa apenas a interface local. Os tokens duram uma hora. Para operações de gestão, a simulação de autenticação adicional expira em 15 minutos. Reinicie o inicializador para novas credenciais. O estado permanece em `data/laboratorio`. No Windows, substitua `python` nos exemplos seguintes por `.\.venv\Scripts\python.exe`.

## Roteiro de demonstração

Para demonstrar grupos/cotas, configure os vínculos como gestor antes da primeira reserva do mês em um ambiente descartável.

1. **Operador** · Selecione a rota econômica automática, envie “Como acompanhar meu protocolo?” e observe a orientação, o identificador e o débito de R$ 0,02.
2. **Privacidade** · Envie “Corrigir cadastro com CPF 000.000.000-00”. O sistema encaminha para revisão sem débito. Anote o código do pedido. A política é mais restritiva que no simulador HTML inicial.
3. **Revisor** · Saia e entre com o token de revisor. Assuma o pedido e encaminhe-o ao canal humano. Nenhum perfil altera cadastros ou concede acesso.
4. **Operador** · Consulte o código. Você também pode contestar um rascunho e acompanhar a revisão pelo mesmo código.
5. **Gestor** · Confira extrato, vínculos e limite. Para testar uma recusa, reduza o limite para o total já consumido, se positivo. Uma nova consulta faturável será recusada. Restaure até 1.000.000 microrreais.
6. **Auditor** · Exporte os eventos do dia. O arquivo possui um manifesto com autenticação por HMAC. A verificação exige a chave local do ambiente emissor.

## IA real

| Rota | Como funciona | Pré-requisito |
|---|---|---|
| svm | TF-IDF de caracteres e SVM linear | Instalação básica |
| logistica | TF-IDF e regressão logística | Instalação básica |
| gguf | Qwen2.5 0.5B Instruct Q4_K_M, via llama.cpp | Download opcional verificado |
| gguf-smol135 | SmolLM2 135M Instruct Q4_K_M, via llama.cpp | Download opcional verificado |
| gguf-smol360 | SmolLM2 360M Instruct Q8_0, via llama.cpp | Download opcional verificado |
| ollama | API de chat de um Ollama autorizado | Servidor e modelo provisionados |
| openai | API Chat Completions | Chave, modelo e orçamento autorizados |

Os classificadores são treinados em memória sobre 24 exemplos sintéticos, em quatro intenções. Selecionam orientações existentes. A geração de texto é opcional. Quando habilitada, recebe apenas o verbete selecionado, jamais o texto livre. A saída generativa deve reproduzir literalmente o verbete permitido (desconsiderando espaços nas extremidades); divergências são retidas para revisão, inclusive paráfrases legítimas. A validação não garante que o catálogo ou a classificação estejam corretos. Toda sugestão depende de conferência humana. Veja [modelos e identidade](docs/CONFIGURACAO.md).

### Ativar geração local sem chave

Com o servidor parado, instale o adaptador opcional. O exemplo usa o índice de binários de CPU do projeto llama-cpp-python. A disponibilidade depende de arquitetura e sistema operacional.

~~~bash
python -m pip install --only-binary=:all: --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu llama-cpp-python==0.3.38
python scripts/model.py --all
python scripts/demo.py
~~~

Escolha uma das três rotas GGUF no portal. O instalador confere o SHA-256 de cada artefato e registra o destino por 30 dias no órgão A do laboratório. Para baixar apenas o Qwen, execute `python scripts/model.py` sem `--all`. Os pesos não fazem parte do repositório; veja o [catálogo fixado](trilha/model_registry.py) e o [inventário de licenças](docs/LICENCAS.md).

## Docker para laboratório

~~~bash
docker compose build
docker compose run --rm web python -m trilha init
docker compose up -d
docker compose exec web python -m trilha demo --role operador
~~~

Inicialize o volume apenas na primeira vez. Troque o perfil por revisor, gestor ou auditor. O Compose usa um volume próprio e autenticação demonstrativa, sem integração externa. Encerre com `docker compose down`. O serviço fica em localhost. Não exponha este Compose à internet.

## Testes e documentação

~~~bash
python -m pytest -q
python -m trilha.benchmark
python scripts/load.py --seconds 30
~~~

Os testes GGUF opcionais exigem os pesos verificados; veja [Integração](docs/INTEGRACAO.md). A documentação interativa fica em `http://127.0.0.1:8000/docs` e o contrato em `http://127.0.0.1:8000/openapi.json`. A interface Swagger usa recursos externos. Use o portal ou o JSON quando estiver offline.

- [Matriz R01–R40](docs/REQUISITOS.md) e [evidências de execução](docs/VALIDACAO.md)
- [Configuração e API](docs/CONFIGURACAO.md) · [Operação e continuidade](docs/OPERACAO.md)
- [Segurança](SECURITY.md) · [Licenças e proveniência](docs/LICENCAS.md) · [Apresentação institucional](docs/APRESENTACAO.md)

## Arquitetura

~~~mermaid
flowchart TD
  A[Portal ou cliente HTTP] --> B[FastAPI + validação JWT]
  B --> C[Órgão e perfil no banco]
  C --> D[Gateway de IA e regras de risco]
  D -->|Dúvida ou restrição| E[Revisão humana]
  D -->|Elegível| F[FinOps: reserva transacional]
  F --> G[Catálogo local ou modelo generativo]
  G --> H[Inspeção da saída e liquidação]
  H --> I[Rascunho]
  H -->|Retida| E
  E --> J[Histórico autenticado]
  F --> J
  H --> J
  C --> K[Agente versionado aprovado]
  K --> L[Catálogo ou conhecimento com ACL]
  L --> J
~~~

A API aplica o isolamento na aplicação e usa SQLite em modo WAL em disco local. O modelo de implantação inicial é uma instância. Uma instalação multi-inquilino com dados reais requer revisão de isolamento e migração para infraestrutura com controles independentes, além das validações em aberto na matriz.

## Autoria e contribuições

**Coordenação e responsabilidade pelo projeto:** [Rafael Marques](https://github.com/Rafaelvsmarques) · [Portfólio](https://rafaelvsmarques.github.io/).

**Método de desenvolvimento:** coordenação, decisões e responsabilidade de Rafael Marques; implementação e revisão técnica com assistência de IA. O histórico Git preserva as contribuições originais.

O repositório está publicado para avaliação do portfólio; não há licença própria de distribuição declarada. Consulte [licenças e proveniência](docs/LICENCAS.md).

Ao relatar um erro, informe a versão do Python, o sistema operacional, os passos de reprodução com dados fictícios e o comportamento esperado. Para questões de segurança, siga o [procedimento de comunicação privada](SECURITY.md).


## English overview

Trilha MG is an independent laboratory for public-service AI governance. It combines a versioned FastAPI API, SQLite, local classifiers, three optional verified local GGUF models, a versioned gateway, tenant and role controls, multi-dimensional FinOps, approved read-only agents, a local MCP bridge, authenticated audit events and human review. The document module provides synthetic, ACL-scoped literal retrieval and portable JSON manifests. It is not an institutional deployment, certified security system, or general-purpose RAG platform.

Use Python 3.12, create a virtual environment, install `requirements.txt`, and run `python scripts/demo.py` locally. Run `python -m pytest -q`, `ruff check trilha tests scripts`, and `node --check trilha/ui.js` for checks; the real GGUF test requires the verified optional model. See the Portuguese installation and validation sections for full commands, evidence and limitations. No real or confidential data should enter the laboratory.
