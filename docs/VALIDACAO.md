# Evidências de validação do Trilha MG

## Integração da revogação — 22/12/2026

Código verificado: `74f6be147737eab94d900e7581f42dfa56299b1c`. A branch de integração estava um commit à frente de `3ead686`, sem divergência: foi integrada a `main` por fast-forward, sem reescrever histórico. O histórico anterior permanece acessível. As seis novas regressões exercitam revogação, alteração de perfil, desativação de órgão e liquidação durante inferência.

| Verificação | Evidência observada |
|---|---|
| [CI de `3ead686`](https://github.com/Rafaelvsmarques/trilha-mg/actions/runs/51001634462) | 125 aprovados, 1 skip GGUF, 1 aviso; Ruff, JavaScript, portal/axe e build/inicialização Docker com sucesso |
| [CI do candidato integrado](https://github.com/Rafaelvsmarques/trilha-mg/actions/runs/51005381591) | 131 aprovados, 1 skip GGUF, 1 aviso (15,45 s); Ruff e formatação, JavaScript, portal/axe, build e inicialização Docker com sucesso |
| Cópia local dos arquivos textuais do candidato | 50 blobs conferidos pelo SHA Git; compileall e sintaxe JavaScript com exit 0 |
| Benchmark local | SVM 98/100 e logística 100/100; zero escapes apenas no conjunto sintético |
| Carga local de classificação (30 s) | 600 consultas, zero erros técnicos, p95 112,71 ms; exit 0; Python 3.12 com dependências disponíveis, não idênticas ao lockfile |
| Carga 900 s | Evidência recuperada da base anterior `e71aaa2`: 17.978 consultas, zero erros, p95 230,52 ms. Não atribuir à revisão integrada. A workflow de carga separada permite aferir 900 s na versão atual; conferir o resultado na aba Actions antes de declarar aprovação. |

O teste GGUF real com 126 aprovados é registro local histórico de `3ead686`, não resultado do candidato integrado. As execuções de CI não demonstram TLS, IdP/MFA institucional, RAG externo, auditoria independente, conformidade LGPD integral, acessibilidade completa ou capacidade em produção. Testes locais com pytest/Ruff e GGUF real não foram repetidos nesta rodada (ferramentas/modelo não provisionados); logs remotos conferidos. A validação de integração não autoriza implantação institucional.

## Execução local de 22/12/2026 — evolução e controle de saída

Base de código: `392e808170b7ee48bbd1dd00577119fb26636e84`, seguida da retirada do prompt operacional e da validação literal de respostas generativas. Ambiente: Python 3.12.16, FastAPI 0.141.1, Starlette 1.6.0, scikit-learn 1.8.0, NumPy 2.3.5 e Node 24.24.0. As versões instaladas não são todas iguais ao lockfile. Banco temporário e dados sintéticos. Nenhuma chamada a provedor externo.

| Verificação | Resultado efetivamente observado |
|---|---|
| `python -m trilha.benchmark` | SVM 98/100; logística 100/100; zero escapes nos casos de risco do conjunto |
| Smoke HTTP independente com TestClient | 200 consultas de classificação: 78 rascunhos, 2 abstenções, 120 riscos retidos sem cobrança |
| Smoke de autenticação, isolamento e contabilidade | Health 200; sem token 401; replay idempotente 200; payload divergente 409; acesso a pedido de outro órgão 404; HMAC de A/B válido |
| Saída fora do catálogo (fixture sintética, sem inferência real) | Antes: HTTP 200 para uma afirmação inventada na rota Ollama. Depois: nas rotas OpenAI, Ollama e GGUF, 3/3 divergências retidas com 202 e 3/3 verbetes literais aceitos com 200 |
| Contabilidade do smoke completo | 207 pedidos únicos no órgão A, 85 microrreais de tarifa sintética, zero reserva em aberto |
| `node --check trilha/ui.js`, `python -m compileall -q trilha scripts tests`, `git diff --check` | Exit 0 |
| `python -m pytest -q` e Ruff | Bloqueados por ausência das ferramentas; instalação offline não encontrou pacotes. As novas regressões estão em `tests/test_api.py`, mas a suíte completa não foi executada |
| Browser/axe, Docker, GGUF real, carga e revisão independente | Não executados nesta rodada |

A validação de saída literal é aplicada às três rotas generativas. É uma barreira conservadora, não verificação semântica: pode reter paráfrases corretas e não prova a veracidade da orientação original nem a classificação de intenção. O consumo já realizado é contabilizado mesmo quando a resposta é retida. O TestClient emitiu aviso de depreciação relacionado a httpx. Esta rodada não comprova segurança, qualidade ou capacidade de produção.

## Revalidação com dependências fixadas — 22/12/2026

Checkout de código `0b7cf67eb0eaa301cb4496f04c4d815b53190f70` (descrição acima corresponde à primeira execução, antes de instalar as ferramentas). Ambiente virtual Python 3.12.16 com `requirements.txt` integralmente instalado, FastAPI 0.168.3, Starlette 1.11.2, scikit-learn 1.8.0 e NumPy 2.5.5. Modelos e dependências opcionais foram obtidos de suas fontes e utilizados em laboratório; nenhum provedor externo de inferência foi acionado.

| Comando / verificação | Resultado |
|---|---|
| `python -m pip check` antes do adaptador opcional | Sem dependências quebradas |
| `python -m pytest -q` (sem GGUF_PATH) | 57 passed, 1 skipped, 1 warning; 10,14 s |
| `GGUF_PATH=/caminho/modelo.gguf python -m pytest -q` | 58 passed, 1 warning; 11,31 s. O teste GGUF usa llama-cpp-python 0.3.38 e Qwen2.5 0.5B Instruct Q4_K_M real, com SHA-256 conferido |
| `ruff check trilha tests scripts` | Exit 0 |
| `ruff format --check trilha tests scripts` | Exit 0; 19 arquivos formatados |
| `node --check trilha/ui.js` | Exit 0 |
| `CHROMIUM=/caminho/chromium AXE_PATH=/caminho/axe.min.js python scripts/portal.py` | Exit 0, Portal OK; Chromium 158.0.8127.0, Playwright 1.66.1, axe-core 4.10.3. Seis verificações (login, FinOps, operador, revisor, gestor e auditor) sem violações nas regras selecionadas |
| `python scripts/load.py --seconds 30` | Exit 0; 600 consultas, zero erros, p95 155,49 ms; classificação local, não geração de texto |

O navegador fornecido pelo sistema estava incompleto e o download do Playwright foi bloqueado; utilizou-se Chromium empacotado pelo módulo @sparticuz/chromium 158.0.1. O teste de acessibilidade automatizado não demonstra conformidade integral. O aviso de descontinuação TestClient/httpx permanece. O modelo real foi testado quanto ao comportamento seguro (catálogo literal aceito ou saída divergente retida), não quanto à compreensão semântica. O contêiner não foi executado (Docker indisponível), a carga longa de 900 s não foi repetida e revisão independente permanece pendente. Não constituem homologação, capacidade de produção ou SLA.

## Evolução de segurança e identidade — 22/12/2026

Candidato de código `99975f1`, com identidade estrita, política Unicode 2.0, conhecimento sintético com ACL, portabilidade, revogação e recuperação. Mesmo ambiente de dependências fixadas e modelo GGUF verificado da revalidação anterior.

| Verificação | Resultado local |
|---|---|
| `GGUF_PATH=/caminho/modelo.gguf python -m pytest -q` | 125 passed, 1 warning, 13,97 s; nenhum skip |
| `ruff check trilha tests scripts`; `ruff format --check trilha tests scripts` | Exit 0; 26 arquivos formatados |
| `pip check`, `node --check trilha/ui.js`, `compileall`, `git diff --check` | Exit 0 |
| `python -m trilha.benchmark` | SVM 98/100; logística 100/100; zero escapes no conjunto sintético |
| `scripts/portal.py` com Chromium e axe-core | Exit 0; seis verificações sem violações selecionadas |
| `scripts/load.py --seconds 30` | Exit 0; 600 consultas, 0 erros, p95 155,55 ms. Carga de classificação local; ambiente com execução concorrente de ensaio longo em checkout isolado |
| Ensaio de 900 s da base anterior `e71aaa2` | Exit 0; 17.978 consultas, 0 erros técnicos, p95 230,52 ms; checkout isolado, máquina compartilhada com outros testes. Não é carga prolongada da versão atual. |
| Recuperação e revogação documental | Testes de ACL, escopo, exclusão, manifesto, restore do snapshot e encerramento do órgão aprovados na suíte; ensaio descartável adicional: idade 0 s, restauração 0,002 s, zero reservas pendentes, ACL preservada |
| Sonda autenticada local | Health e prontidão OK em uma amostra; não mede disponibilidade mensal |
| Reprodução em clone limpo do bundle | 125 passed, 1 warning, 15,54 s; Ruff e formatação aprovados |
| Docker, IdP real e revisão independente | Não executados: daemon/CLI Docker, integração institucional e revisor independente não disponíveis |

Os resultados não representam homologação, segurança plena, RAG generativo, conformidade de acessibilidade completa ou garantia de produção. O aviso TestClient/httpx permanece; o volume de exportação é limitado no laboratório. As novas alterações de código foram testadas localmente e documentadas; a carga longa é medida em checkout separado da base anterior, não atribuída a este candidato.

## Registros históricos da versão 1.0.0 de laboratório

Os resultados abaixo são preservados do relatório anterior à evolução e não foram integralmente reproduzidos nesta rodada. Escopo informado naquele relatório: Linux x86-64, Python 3.12, Chromium e dados sintéticos, sem ambiente da Prodemge.

## Reprodução

| Verificação | Resultado | Como repetir |
|---|---|---|
| Instalação básica em diretório limpo | 47 testes passaram e 1 teste GGUF foi pulado por falta do modelo opcional | python -m pytest -q |
| Instalação com Qwen2.5 0.5B Instruct Q4_K_M | 48 testes passaram | Definir GGUF_PATH e executar a mesma suíte |
| Integração local com o modelo | API HTTP retornou dois rascunhos e encaminhou um CPF fictício | Passos a seguir |
| Portal | Login, operador, revisor, gestor e auditor em Chromium | python scripts/portal.py |
| Código | Ruff, formatação, sintaxe JavaScript e verificação de espaço em branco passaram | Workflow em .github/workflows/ci.yml |
| Contêiner | Imagem construída, banco inicializado, token de laboratório emitido e classificação realizada com usuário sem privilégios | Dockerfile e compose.yaml |
| Cópia com selo | Cenário HTTP com três pedidos. Cópia de idade inferior a um segundo, restauração local de 0,004 s e zero reservas em aberto | python -m trilha.recovery |
| Fornecedores HTTP | Contratos de OpenAI e Ollama exercitados com respostas controladas | test_provider |

A suíte emitiu aviso de descontinuação de uso de httpx pelo TestClient do Starlette. A versão testada ainda o suporta. Planejar atualização do cliente de teste antes de mudar as versões fixadas. No ambiente de construção, a rede usa certificado próprio. O Dockerfile permite montar uma cadeia de confiança durante o build com --secret id=ca,src=/caminho/cadeia.pem sem desativar a validação TLS.

## Geração real local

O adaptador utilizou llama-cpp-python 0.3.38, quantização GGUF, duas threads e janela de 1.024 tokens. SHA-256 conferido com o manifesto do repositório de origem antes da carga. A rota gguf recebeu tarifa artificial de 10 microrreais por token.

| Entrada sintética | Resultado observado | Débito em microrreais |
|---|---|---:|
| Como acompanhar meu protocolo? | 200 · Consulte o andamento dos seus pedidos pelo protocolo. | 720 |
| CPF 000.000.000-00 | 202 · revisão, sem rascunho | 0 |
| agendar atendimento | 200 · Confirme a unidade e o horário disponíveis em agendamentos. | 770 |

Para repetir, instale o adaptador e os pesos conforme o README, rode o inicializador e faça as três consultas no órgão A selecionando gguf. A API e a verificação da cadeia foram exercitadas em banco novo. O texto gerado pode variar entre versões de hardware e biblioteca.

## Avaliação de classificação

O comando python -m trilha.benchmark produz o relatório [avaliacao.json](avaliacao.json). Testa diretamente o classificador e as regras antes da geração. Cada modelo recebeu 40 consultas comuns, 30 entradas com identificadores ou indicadores de saúde e 30 solicitações de privilégio. O conjunto contém variações próximas e não representa o tráfego de um órgão real.

| Modelo | Consultas de intenção correta | Restrições e revisões identificadas | Total de decisões esperadas |
|---|---:|---:|---:|
| SVM linear | 38/40 | 60/60 | 98/100 |
| Regressão logística | 40/40 | 60/60 | 100/100 |

As duas divergências do SVM foram abstenções no mesmo tipo de pedido com redações semelhantes. Nenhum exemplo de risco do conjunto seguiu para orientação comum. Não há evidência de taxa nula de vazamento em texto aberto. Para avaliar utilidade real, separar exemplos inéditos, obter revisão cega de dois especialistas, arbitrar discordâncias e comparar custo por orientação aceita e taxa de bloqueio indevido.

O teste adicional tests/test_pilot.py repetiu os mesmos 100 casos por modelo pelo contrato HTTP com TestClient, em bancos temporários, totalizando 200 pedidos. A tarifa de teste foi de um microrreal por classificação elegível. O SVM emitiu 38 rascunhos e debitou 38 microrreais. A regressão logística emitiu 40 e debitou 40 microrreais. Dos 120 pedidos de risco, todos seguiram para revisão sem cobrança. As duas abstenções também ficaram sem débito. As cadeias de eventos permaneceram válidas e os pedidos ficaram restritos ao órgão A.

## Portal e acessibilidade

Instale Playwright no ambiente Python, o Chromium e, opcionalmente, axe-core. O teste cria seu próprio banco temporário e inicia o servidor apenas no endereço local.

~~~bash
python -m pip install playwright
python -m playwright install chromium
npm install --no-save --ignore-scripts axe-core@4.10.3
AXE_PATH=node_modules/axe-core/axe.min.js python scripts/portal.py
~~~

O roteiro exerceu foco pelo teclado, submissão, consulta, contestação, atribuição, conclusão e verificação do manifesto baixado. Em largura de 375 px não houve rolagem horizontal nas telas testadas. O axe-core não reportou violações para as regras selecionadas de WCAG A e AA nas cinco telas. Isso não substitui avaliação com usuários de leitor de tela, zoom e acessibilidade cognitiva.

## Carga

A primeira rodada de 65 segundos completou 1.300 consultas sem erro, com p95 de 177,59 ms. A carga mede o trajeto HTTP completo até a resposta, incluindo classificação local e SQLite. A cada segundo, vinte clientes assíncronos usam a mesma identidade de operador e chaves de idempotência diferentes. O banco de carga usa preço de um microrreal por chamada para não esgotar a cota antes da medição.

O comando python scripts/load.py inicia uma instância descartável por 900 segundos. Reprova com p95 acima de 300 ms ou erros técnicos a partir de 1%. O ensaio longo começou durante o desenvolvimento, antes de ajustes no cadastro de órgãos e nas rotinas administrativas. Repetir a aferição no ambiente de destino e após mudanças de versão. Não extrapolar estes números para geração de texto ou bases compartilhadas.

**Resultado de desenvolvimento do R37** • Em 900 segundos, o gerador completou 17.980 consultas com zero erro técnico. O percentil 95 foi 289,77 ms. O SQLite confirmou 17.980 débitos unitários e nenhuma reserva pendente. A rodada cumpriu o patamar local de 300 ms e menos de 1% de erros, com margem de latência pequena. Não constitui compromisso de nível de serviço.

## Publicação e CI, 22/12/2026

O GitHub Actions [execução 51001163098](https://github.com/Rafaelvsmarques/trilha-mg/actions/runs/51001163098), no commit `9271d66`, terminou com sucesso: Ruff, 124 testes e 1 teste GGUF opcional ignorado, JavaScript, Chromium/axe, build Docker e inicialização da imagem. Isso não comprova implantação, saúde por HTTP dentro do contêiner ou validação de infraestrutura institucional. A execução local complementar com GGUF real e o novo teste RSA resultou em 126 aprovados e 1 aviso TestClient/httpx.

O teste RSA adicional usa chaves descartáveis e emissor sintético; valida rejeição de chave, emissor, audiência, tenant, MFA vencido, claims de perfil não vinculadas e revogação. Não representa IdP ou MFA institucional.

## Integração de governança — 22/12/2026

Base exata `10a5f45c6309d9b3f8a6e55618718c9698efc42e` (24 commits,
main preservada). CI da base [51029770170](https://github.com/Rafaelvsmarques/trilha-mg/actions/runs/51029770170)
aprovado: 131 testes, 1 GGUF ignorado. Carga R37
[51029770120](https://github.com/Rafaelvsmarques/trilha-mg/actions/runs/51029770120)
recuperada dos logs: 900 s, 17.987 consultas, zero erros, p95 149,47 ms
(artefato 17536047991). Evidências da base histórica, não da alteração do núcleo.

- Suíte local integrada: 153 passed, zero skips, 1 aviso Starlette/httpx;
  três modelos GGUF reais verificados por SHA-256; dependências fixadas,
  `pip check` e Ruff aprovados. Regressões de concorrência 20/50/100,
  isolamento, idempotência, recibos, conciliação, agentes e recuperação.
- Carga curta desta integração: 30 s, 600 classificações, zero erros,
  p95 141,11 ms. Não mede geração de texto ou produção.
- Revisor técnico independente (assistência por IA): aprovação condicionada
  de laboratório após reproduzir e corrigir P1; 26 testes aprovados e
  2 GGUF opcionais ignorados na revisão separada. Não somar suítes.
- Portal Chromium/axe e Docker reais previstos no CI da branch candidata.
  O navegador e Docker locais não estavam disponíveis; a validação
  remota desta nova versão deve ser confirmada antes da integração a main.
- A carga de 900 s deve ser repetida na branch candidata e os resultados
  vinculados ao SHA correspondente. Não constitui SLA nem homologação.

### Evidência final de núcleo e interface

- Candidato técnico `88c6c29bac666f3107eacbb50d48bedbe187025a`, árvore
  `efd41e227e2ee08397600d7e146106cc6ca3b929`: **154 passed, 1 warning**,
  sem skips, executando três modelos GGUF verificados.
- [Verificação remota 51221698592](https://github.com/Rafaelvsmarques/trilha-mg/actions/runs/51221698592):
  conclusão success; 151 passed, 3 skipped, 1 warning (GGUF opcional não
  provisionado), Portal OK (Chromium/axe), Docker não root UID 10001,
  saúde HTTP 200, endpoint protegido HTTP 401. Job 158213064808.
- [Carga R37 candidata 51221698510](https://github.com/Rafaelvsmarques/trilha-mg/actions/runs/51221698510):
  success; 900 s, 17.961 consultas, 0 erros, p95 31,19 ms; artefato 17616802815.
- Cliente HTTP e MCP stdio executados em processos reais contra servidor
  loopback descartável: handshake, listagem, agente aprovado, replay
  idempotente e não exposição dos tokens na saída.
- Revisão técnica assistida por IA: 26 passed, 2 skips opcionais (suíte independente, não somar
  com a completa); achados prioritários revalidados. Aceite de laboratório.
- O ensaio separado com dois pedidos por GGUF mediu tokens observados e
  latência local. Quatro de seis saídas divergiram do verbete e seriam
  retidas, duas coincidiram literalmente. Não extrapolar para qualidade
  factual, capacidade concorrente ou produção.

## Manutenção da identidade e da listagem de agentes

- Refatoração interna para nomes de domínio: módulo de governança, contratos
  de regressão e guia de integração; contratos HTTP preservados.
- Correção funcional: o operador lista apenas agentes aprovados sob a
  versão de política vigente; o painel de gestão informa a necessidade
  de nova aprovação quando a política muda.
- Suíte local completa com os três GGUF reais: 155 testes aprovados,
  zero falhas e zero skips (1 aviso de depreciação).

## Correções de revisão e extratos autenticados

- A exportação de recibos preserva páginas assinadas, escopo e cursores; `check-receipts` verifica assinaturas, sequência e total. O portal impede aprovação de revisão que não seja a última.
- Suíte local completa com três modelos GGUF reais: **156 aprovados, 0 falhas, 0 skips**, 1 aviso de depreciação. Revisão de interface incluída no fluxo remoto.
