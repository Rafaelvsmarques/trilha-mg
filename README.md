# Trilha MG

**Governança de IA para atendimento público** · Projeto independente de Rafael Marques

Um atendente consulta o andamento de um protocolo. O Trilha MG classifica a intenção, aplica as permissões do órgão, reserva o custo e prepara um rascunho com referência ao catálogo. Se houver CPF ou solicitação de privilégio, a consulta vai para uma pessoa, sem envio ao modelo generativo. O auditor consegue conferir a decisão e o custo sem ler o relato inicial.

![Central de decisões do Trilha MG com classificação local](docs/portal.png)

> Laboratório funcional com dados sintéticos. Sem afiliação ou homologação da Prodemge. O catálogo é didático e as tarifas são ilustrativas. Não use dados pessoais ou credenciais reais no modo de demonstração.

## Começar em três passos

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

Abra [127.0.0.1:8000](http://127.0.0.1:8000) e cole o token de **operador** impresso no terminal. Não compartilhe os tokens. O servidor usa apenas a interface local. Os tokens duram uma hora. Para operações de gestão, a simulação de autenticação adicional expira em 15 minutos. Reinicie o inicializador para novas credenciais. O estado permanece em `data/laboratorio`. No Windows, substitua `python` nos exemplos seguintes por `.\.venv\Scripts\python.exe`.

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

O teste GGUF é opcional e exige `GGUF_PATH`. A documentação interativa fica em [localhost:8000/docs](http://127.0.0.1:8000/docs) e o contrato em [openapi.json](http://127.0.0.1:8000/openapi.json). A interface Swagger usa recursos externos. Use o portal ou o JSON quando estiver offline.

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

## Publicar no GitHub

Crie um repositório vazio. O pacote de fontes foi preparado sem credenciais, bancos, modelos e dados pessoais do currículo. Confira o conteúdo antes de publicar. Troque o endereço se usar outra conta.

~~~bash
git init -b main
git add .
git status --short
git commit -m "Trilha MG: governança de IA para atendimento público"
git remote add origin https://github.com/Rafaelvsmarques/trilha-mg.git
git push -u origin main
~~~

A publicação do código não hospeda o servidor. GitHub Pages não executa a API. Nenhuma licença de redistribuição do código foi escolhida em nome do autor.
