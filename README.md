# Trilha MG

**Governança de IA para atendimento público** · Python 3.12 · FastAPI · SQLite · scikit-learn

[Código da demonstração](scripts/demo.py) · [Começar](#instalação-local) · [Ver demonstração](#roteiro-de-demonstração) · [Conferir testes](docs/VALIDACAO.md) · [Explorar os 40 requisitos](docs/REQUISITOS.md) · [Segurança](SECURITY.md)

O Trilha MG ajuda equipes de atendimento a decidir quando usar IA, quanto gastar e quando pedir revisão humana. Cada órgão pode definir quais modelos ficam disponíveis e quanto pode gastar por mês. O histórico registra o motivo de cada decisão sem guardar o texto original do chamado.

### Três decisões de atendimento

| O que o atendente recebe | O que o Trilha MG faz |
|---|---|
| “Como acompanhar meu protocolo?” | Identifica a intenção, reserva o custo e prepara um rascunho com referência ao catálogo. |
| “Corrigir cadastro com CPF 000.000.000-00” | Encaminha o caso a um revisor, sem chamar o gerador nem debitar o saldo. |
| Uma consulta acima do limite do órgão | Bloqueia a tentativa e registra o motivo para auditoria. |

![Painel do operador com saldo do órgão, seleção de modelo e rascunho de orientação](docs/portal.png)

> **Projeto independente em fase de laboratório.** Use dados sintéticos. O catálogo é didático e as tarifas são ilustrativas. O projeto não tem vínculo ou homologação da Prodemge.

## Evidências do laboratório

- **48 testes passaram** com o Qwen local instalado. A instalação básica executa 47 e pula o teste opcional do modelo.
- **200 pedidos pela API** avaliaram dois classificadores sobre os mesmos 100 casos sintéticos. Todos os 120 pedidos de risco foram encaminhados para revisão sem cobrança.
- **17.980 consultas em 15 minutos** com 20 clientes e classificação local. O percentil 95 foi de 289,77 ms, sem erros técnicos nessa execução.

A medição de carga cobre a classificação local. Para entender as condições do ensaio e as limitações dos resultados, consulte o [relatório de validação](docs/VALIDACAO.md).

## FinOps e console experimental

A branch de evolução adiciona cotas complementares por usuário, modelo,
contrato, centro de custo, projeto, grupo e aplicação. O console apresenta
limite, gasto, reservas, saldo e modelos autorizados com valores de laboratório.
Consulte o [guia FinOps](docs/FINOPS.md) para configurar vínculos no ambiente
sintético e exportar extratos. O sistema permanece uma plataforma de avaliação,
não homologada pela Prodemge.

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

1. **Operador** · Selecione SVM, envie “Como acompanhar meu protocolo?” e observe a orientação, o identificador e o débito de R$ 0,02.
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
| gguf | Qwen2.5 0.5B Instruct quantizado, via llama.cpp | Download opcional de cerca de 491 MB |
| ollama | API de chat de um Ollama autorizado | Servidor e modelo provisionados |
| openai | API Chat Completions | Chave, modelo e orçamento autorizados |

Os classificadores são treinados em memória sobre 24 exemplos sintéticos, em quatro intenções. Selecionam orientações existentes. A geração de texto é opcional. Quando habilitada, recebe apenas o verbete selecionado, jamais o texto livre. Toda sugestão depende de conferência humana. Veja [modelos e identidade](docs/CONFIGURACAO.md).

### Ativar geração local sem chave

Com o servidor parado, instale o adaptador opcional. O exemplo usa o índice de binários de CPU do projeto llama-cpp-python. A disponibilidade depende de arquitetura e sistema operacional.

~~~bash
python -m pip install --only-binary=:all: --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu llama-cpp-python==0.3.38
python scripts/model.py
python scripts/demo.py
~~~

Escolha **gguf** no portal. O instalador confere o SHA-256 do artefato e registra o destino por 30 dias no órgão A do laboratório. Para renovar o registro, execute o instalador novamente. O arquivo de pesos não faz parte do repositório. Consulte a [ficha e licença do modelo](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF).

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

O teste GGUF é opcional e exige `GGUF_PATH`. A documentação interativa fica em `http://127.0.0.1:8000/docs` e o contrato em `http://127.0.0.1:8000/openapi.json`. A interface Swagger usa recursos externos. Use o portal ou o JSON quando estiver offline.

- [Matriz R01–R40](docs/REQUISITOS.md) e [evidências de execução](docs/VALIDACAO.md)
- [Configuração e API](docs/CONFIGURACAO.md) · [Operação e continuidade](docs/OPERACAO.md)
- [Instrução reformulada](docs/PROMPT.md) · [Segurança](SECURITY.md)

## Arquitetura

~~~mermaid
flowchart TD
  A[Portal ou cliente HTTP] --> B[FastAPI + validação JWT]
  B --> C[Órgão e perfil no banco]
  C --> D[Classificação local e regras]
  D -->|Dúvida ou restrição| E[Revisão humana]
  D -->|Elegível| F[Reserva transacional e evento]
  F --> G[Catálogo local ou modelo generativo]
  G --> H[Inspeção da saída e liquidação]
  H --> I[Rascunho]
  H -->|Retida| E
  E --> J[Histórico autenticado]
  F --> J
  H --> J
~~~

A API aplica o isolamento na aplicação e usa SQLite em modo WAL em disco local. O modelo de implantação inicial é uma instância. Uma instalação multi-inquilino com dados reais requer revisão de isolamento e migração para infraestrutura com controles independentes, além das validações em aberto na matriz.

## Autoria e contribuições

Desenvolvido por [Rafael Marques](https://github.com/Rafaelvsmarques) · [Portfólio](https://rafaelvsmarques.github.io/)

Ao relatar um erro, informe a versão do Python, o sistema operacional, os passos de reprodução com dados fictícios e o comportamento esperado. Para questões de segurança, siga o [procedimento de comunicação privada](SECURITY.md).
