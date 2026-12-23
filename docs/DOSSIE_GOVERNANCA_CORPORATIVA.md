# Dossiê técnico — governança corporativa de inteligência artificial
**Trilha MG | Rafael Marques | 23/12/2026**

Estudo independente de mercado e resposta técnica ao retorno da Prodemge na Batalha de IA. Não constitui homologação, representação comercial, parceria, parecer jurídico ou proposta de fornecimento. O portfólio original permanece disponível [na demonstração pública](https://rafaelvsmarques.github.io/labs/trilha-mg/).

## 1. Síntese executiva

A manifestação de interesse não foi formalmente rejeitada pelo retorno recebido. A equipe esclareceu, porém, que o objeto é conhecer soluções **corporativas disponíveis**, prontas ou configuráveis, com controle central de múltiplos clientes, segurança, consumo, auditoria e integração multimodelo, e não financiar a construção de uma plataforma. Desenvolvedores e integradores podem participar, mas somente capacidades efetivamente evidenciadas serão consideradas conforme o regulamento. O enquadramento MEI, isoladamente, não impede manifestação de interesse.

**Decisão:** preservar o Trilha MG como projeto de portfólio e camada de integração em laboratório, investigar plataformas existentes e não declarar o projeto como produto institucional pronto. Caso não haja solução disponível e direitos suficientes, apresentar este trabalho como contribuição técnica/portfólio, sem pedir que roadmap seja pontuado como entregue.

## 2. Leitura do retorno e providências

| Observação da equipe | Consequência | Providência |
|---|---|---|
| Solução já disponível | Código próprio e demo não bastam | Comparar plataformas comerciais e componentes existentes; indicar fornecedor e edição apenas quando verificado. |
| Pronta ou configurável | Não substituir um sistema institucional por desenvolvimento futuro | Adaptador opcional a gateway externo; manter núcleo e ambiente público estáveis. |
| Gestão de múltiplos clientes | Isolamento lógico não equivale a segregação institucional | Preservar limites, identidade e trilha por tenant; planejar IdP real e teste negativo entre clientes, em infraestrutura autorizada. |
| Segurança, consumo e auditoria | Projeção, fatura fictícia e classificação local não provam contrato/SLA | Manter distinção entre custo estimado, recibo observado e fatura; testar contrato HTTP e bloqueio sem redirecionamento. |
| Múltiplos modelos | A integração precisa de execução e dados de uso verificáveis | Testar três modelos em gateway existente quando disponível; catálogo local e simulações continuam classificados como laboratório. |
| Demonstrações e evidências | Documento sem execução não prova requisito | Testes reproduzíveis, matriz e evidência com limitação. |
| M1–M7 e seção 6 | Zero em obrigatório é lacuna crítica; roadmap não equivale a entrega | Priorizar M1/M2/M3/M6 e exigir provas M4/M5/M7. Pontuação oficial não estimada sem avaliação comprovada. |
| Participação por MEI | Não é autorização de revenda nem dispensa dos demais requisitos | Confirmar direitos comerciais, condições de suporte e elegibilidade antes de proposta. |

## 3. Mercado: soluções de plataforma, não assistentes de conversa

| Plataforma existente | Capacidades de governança documentadas | Lacunas a verificar na edição/contrato | Papel recomendado |
|---|---|---|---|
| Microsoft Foundry + Azure API Management/AI Gateway + Purview/Defender | Inventário, identidade/acesso de agentes, proteção, monitoramento, custos, controle e roteamento de APIs multiprovedor | Licenciamento, segregação forte, residência, regras de venda, conectores e SLA específicos; APIs podem estar em prévia | Referência de arquitetura integrada para empresa com ecossistema Microsoft |
| IBM watsonx.governance | Gestão de risco, ciclo de vida, inventário e monitoramento de IA | Gateway, cotas por tenant, conectores e direito comercial precisam ser confirmados na composição e edição | Governança de modelos, risco e compliance |
| AWS Bedrock + serviços de identidade, observabilidade e controles | Infraestrutura gerenciada para modelos e desenho centralizado de políticas/consumo; caso Certta abaixo | Não assumir um único produto que cubra tudo; validar multi-tenant, cálculo financeiro e termos comerciais da composição | Alternativa de arquitetura corporativa |
| LiteLLM Proxy (community/enterprise) | Gateway multi-provedor, chaves virtuais e cotas por equipes/usuários; organização e projeto são escopos Enterprise | SSO de administração e funções avançadas têm condições específicas de edição; documentação indica gratuidade de SSO até cinco usuários, não licença corporativa irrestrita; validar segurança, logs, suporte e revenda | Primeiro candidato para laboratório de interoperabilidade, sem assinatura ou API paga |
| Keycloak | Gerenciamento de identidade, federação e brokering OIDC/SAML, políticas/autenticação | Não gerencia modelos ou FinOps; configurar MFA, claims e chaves com prova de fluxo real | Componente de identidade complementar, não plataforma completa |

Nenhum desses fornecedores foi contratado ou representado por Rafael Marques. Não se afirma compatibilidade integral com o edital. Não se atribuem pontos à documentação de vendedor como se fosse prova de instalação. A seleção de uma oferta requer avaliação da versão efetiva, termos e ambiente de teste.

## 4. Casos reais documentados, úteis à arquitetura

1. **Banco do Brasil — IBM.** Relato público da IBM (24/10/2025, atualizado em português em 20/11/2025) descreve a governança de IA aplicada ao ciclo de vida e aos riscos em ambiente financeiro. Lição: inventariar modelos, registrar responsabilidades e evidências de avaliação continuamente. A referência é publicada pelo fornecedor, não auditoria independente nem prova de atendimento à Batalha de IA.
2. **Certta — AWS.** Artigo técnico publicado na AWS Brasil em 07/10/2026, com coautores técnicos da Certta, documenta consolidação do uso e dos custos de IA entre equipes e provedores. Lição: separar contabilização por equipe, governar os destinos e proteger dados sensíveis; aplicar conciliação independente. Não extrapolar os resultados do caso para o Trilha MG.

## 5. Arquitetura de referência proposta

```mermaid
flowchart LR
  ID[IdP institucional / Keycloak] --> T[Trilha MG - camada de integração]
  T --> G[Gateway corporativo existente]
  G --> M[Catálogo multimodelo aprovado]
  T --> F[FinOps e auditoria por tenant]
  G --> O[Observabilidade do gateway]
  F --> R[Conciliação e evidência]
  O --> R
  D[Base documental e dados com ACL] -. validação futura .-> T
```

As caixas não significam serviços instalados. Trilha MG possui controles locais; gateway externo é opcional e o contrato HTTP foi ensaiado localmente. IdP real, catálogo externo, conectores, egresso de rede, dupla escrituração e reconciliação institucional ainda dependem de configuração e evidência. A chave do novo adaptador é de serviço, **não** comprova propagação individual de identidade ao gateway. Até mapear escopos de chaves por tenant e impor impossibilidade de contornar o gateway, não conectar dados reais.

## 6. Matriz de aderência — resultado de laboratório, não nota oficial

| Item | Peso | Evidência existente | Novo resultado e pendência |
|---|---:|---|---|
| M1 Identidade/segregação | 12 | JWT RS256 e vínculo local, autorização e segregação lógica | Parcial: configurar IdP real (Keycloak/institucional), dois tenants, login/MFA, rotação, revogação e prova negativa de isolamento. |
| M2 Gateway | 15 | Catálogo, roteamento, API, aprovação local | Parcial melhorado: adaptador HTTPS/loopback, credencial própria, sondagem, teste HTTP de retorno de uso e erro 429 sem fallback; executar produto existente real, três modelos, controle de egresso e integração desktop. |
| M3 Consumo/FinOps | 25 | Cotas, reservas, recibos, rateio, teto por escopo | Parcial melhorado: recibo externo no contrato HTTP com tokens de entrada/saída; 27 tokens são **fixture**, não consumo faturado. Conciliar medição do gateway, fatura, limites e valores do regulamento; testar concorrência real. |
| M4 Segurança/auditoria | 12 | Guardrails, trilhas HMAC, revisão humana | Parcial: configuração recusa destinos HTTP remotos e chaves indevidas; comprovar segurança institucional, política de retenção, ancoragem externa e avaliação cega. |
| M5 Conhecimento | 10 | ACL, revogação e catálogo sintético | Parcial: integrar fontes documentais reais e base estruturada segregadas; provar ACL herdada, sincronização, exclusão e região. |
| M6 Licença/comercialização | 4 | Inventário de dependências | Crítico: sem licença própria declarada/direito comprovado de revenda. Dependente da decisão do titular e termos da solução externa. Sem alteração de licença nesta revisão. |
| M7 Saída/portabilidade | 3 | Exportação e backup locais | Parcial: exportação e exclusão verificáveis no ambiente corporativo e fornecedores. |
| C1 | 6 | Portal/API/CI | Parcial: integração e identidade institucional autorizada. |
| C2 | 4 | Ciclo de agentes local | Parcial: governança dos agentes, ambientes, publicação e supervisão reais. |
| C3 | 5 | Ensaios de laboratório | Parcial: resiliência, região, recuperação, RTO/RPO e SLA medidos/contratados. |
| C4 | 4 | Premissas técnicas | Não demonstrada oferta vinculante, TCO, suporte e implantação comercial. |

Pesos transcritos do regulamento v6.2; seção 6 distingue atendido (1), parcial (0,5), não demonstrado (0), dependências de desenvolvimento/parceiros com fator 0,7 e roadmap sem pontuação. Não aplicar mecanicamente a pontuação ao presente relatório: as capacidades externas não foram homologadas nem evidenciadas na edição contratável.

## 7. Mudança executada e ensaio reproduzível

- Adaptador em [trilha/gateway.py](../trilha/gateway.py), ligado a inferência e sondagem em [trilha/ai.py](../trilha/ai.py).
- Variáveis administrativas `TRILHA_GATEWAY_URL` e `TRILHA_GATEWAY_KEY`. Sem configuração, preserva o comportamento anterior; configuração inválida ou falha do gateway não redireciona ao provedor direto.
- Somente HTTPS ou HTTP em loopback; caminho /v1, sem credencial na URL, query/fragmento. Chave própria do gateway. Não se envia o relato original, apenas o verbete autorizado, preservando a lógica existente.
- Teste com servidor HTTP loopback e resposta sintética: consulta de catálogo, chamada de inferência, chave correta, resposta/recibo, erro 429, configurações inválidas, ausência de chave e compatibilidade legada.
- Nenhuma API comercial acionada. Nenhuma licença ou serviço contratado. **LiteLLM, Keycloak e fornecedores não foram executados neste ensaio.** O contrato compatível foi comprovado apenas contra servidor local controlado.

```bash
python -m pytest -q tests/test_enterprise_gateway.py
python -m pytest -q
```

Resultado observado nesta revisão: **11/11 novos casos passaram; suíte local da cópia de trabalho: 164 testes aprovados, 3 ignorados, 1 aviso de depreciação do Starlette TestClient**. Ruff aprovou os três arquivos Python alterados/adicionados. O resultado local não substitui a CI da nova branch.

Consulte [guia da integração](ENTERPRISE_GATEWAY.md) e [matriz anterior](AVALIACAO.md). Não promover a branch ao ambiente público antes da revisão técnica.

## 8. Plano de fechamento orientado a evidências

1. Confirmar com a Prodemge se um laboratório de integração com plataforma disponível é admissível e qual evidência comercial exigida; não confundir manifestação recebida e aprovação.
2. Em máquina isolada e sem custos de API, instalar versão específica do gateway existente e IdP. Configurar chaves por tenant, dois perfis e MFA verificável; provar bloqueio cruzado e revogação.
3. Cadastrar três modelos aprovados e executá-los, preferencialmente locais; comparar recibos internos e relatórios do gateway. Testar cotas zero, concorrência, repetição, negação e indisponibilidade. Isolar conexões externas e registrar o comportamento de falhas.
4. Conectar um repositório documental e uma base estruturada sintéticos usando software real; provar ACL, exclusão, exportação e falta de acesso após revogação.
5. Somente com titular e fornecedores autorizados: revisar licença, distribuição/revenda, tratamento e residência de dados, suporte, TCO, SLA, saída e contrato. Não presumir custo zero em produção.
6. Se uma lacuna crítica persistir, não apresentar como oferta pronta. Usar como portfólio de integração de IA e estudo de governança, com abertura a oportunidades profissionais pelos canais adequados.

## 9. Fontes públicas consultadas (23/12/2026)

- [Microsoft Foundry: governança](https://learn.microsoft.com/en-us/azure/ai-foundry/control-plane/overview?view=foundry)
- [Microsoft: AI gateway em API Management](https://learn.microsoft.com/azure/api-management/genai-gateway-capabilities)
- [Microsoft: multitenancy e Foundry Models](https://learn.microsoft.com/en-us/azure/architecture/guide/multitenant/service/foundry-models)
- [IBM: watsonx.governance](https://www.ibm.com/products/watsonx-governance)
- [IBM: Banco do Brasil](https://www.ibm.com/br-pt/new/product-blog/trust-by-design-embedding-governance-into-ai-at-banco-do-brasil)
- [AWS: caso Certta](https://aws.amazon.com/pt/blogs/aws-brasil/como-a-certta-unificou-a-governanca-de-custos-de-ia-generativa-na-aws/)
- [LiteLLM: edição Enterprise](https://docs.litellm.ai/docs/enterprise)
- [LiteLLM: limites e escopos de orçamento](https://docs.litellm.ai/docs/proxy/ai_tool_budgets)
- [Keycloak: administração e federação](https://www.keycloak.org/docs/latest/server_admin/)

**Conclusão:** há relevância técnica e uma melhoria de interoperabilidade verificável. Maturidade e oferta comercial completas não estão comprovadas. A estratégia responsável é integrar uma solução existente, documentar o que funciona, não prometer atendimento integral, manter a demonstração independente e buscar orientação técnica/institucional.

---

## 10. Radar tecnológico de Minas Gerais e interoperabilidade federativa (revisão de 23/12/2026)

### 10.1 Escopo e método

Levantamento documental amostral: Caderno de Serviços PRODEMGE v4.3 (01/08/2026), editais da PBH/Prodabel, portais oficiais de sistemas estaduais, municipais e federais, contratos públicos e acordos de preços identificados. Não existe aqui inventário interno dos 853 municípios, nem medida de participação de mercado por banco, versão ou produto. Catálogo, edital, contratação, instalação e uso efetivo são evidências distintas. As recorrências abaixo se referem aos documentos consultados, não a toda a administração mineira.

### 10.2 Tecnologias que se repetem e implicações

| Família | Estado/PRODEMGE — evidência | Município/PBH — evidência | Decisão |
|---|---|---|---|
| Java / ecossistema Java | Caderno lista Java para manutenção, com outras linguagens | PE Saúde 144/2022: Java 8+, JEE7, Spring Data, Hibernate, RESTEasy, WildFly, Maven; concurso Prodabel 2024: Java | Forte referência de integração; não reescrever núcleo Python; cliente/fachada Java se o órgão requerer |
| Angular/TypeScript/JavaScript | Não se presume adoção universal pela Prodemge | PE 144/2022 cita AngularJS e Angular 12; edital Prodabel 2024 inclui Angular, VueJS e TypeScript | Consumir REST/JSON pelo front existente; adotar versão Angular suportada somente se necessário; não escolher AngularJS legado para novo desenvolvimento |
| PostgreSQL | Caderno inclui no suporte a SGBDs | PE 144/2022 prefere PostgreSQL e PL/pgSQL em perfis técnicos | Candidato para armazenamento novo de governança quando houver necessidade de concorrência e HA; SQLite atual permanece laboratório |
| Oracle Database | Caderno e DM-258/23: banco Oracle em nuvem privada | PE 144/2022 cita Oracle em competências de banco relacional | Preservar aplicações; via APIs autorizadas, sem migrar ou acessar diretamente tabelas operacionais |
| Microsoft SQL Server | Caderno e contratação de licenças 2022 registrada em transparência | PE 144/2022 lista SQL Server | Integração por API; avaliar contratos e ferramentas existentes |
| MySQL, MongoDB | Ambos no Caderno; MySQL também na manutenção de aplicações | Sem comprovação suficiente da frequência municipal nesta amostra | Compatibilidade por API; não adicionar SGBD apenas por catálogo |
| IBM DB2 e ADABAS; Natural, COBOL e mainframe | Caderno registra stack legado e Entire Broker; DM-290/2026 comprova contratação IBM para Entire X | Sem inferência municipal | Isolar legado em interface existente, mensageria/lote homologado; evitar acoplamento e acesso direto |
| PHP, ASP/.NET | Caderno os inclui em manutenção | PE 144/2022 e edital Prodabel citam PHP; diversidade de aplicações | API comum independente de linguagem |
| Identidade, CI/CD e infraestrutura | Caderno lista AD, Samba, Winbind e Linux; contratos de suporte e infraestrutura | PE 144/2022 menciona SAAA, JOSSO, Git, Docker, Nginx e integração contínua | Reutilizar IdP e infraestrutura autorizados; OIDC via federação compatível, segredos centralizados e homologação |

**Recorrência comprovada:** Java e bancos relacionais PostgreSQL, Oracle e SQL Server aparecem nos dois contextos documentais (Estado/PRODEMGE e PBH/Prodabel). Angular/TypeScript é bem documentado na PBH, não se estende esta observação às 853 prefeituras nem a todo o Estado. MySQL, DB2 e ADABAS têm evidência estadual; não é possível ordenar sua penetração relativa. Os mesmos sistemas fiscais, de compras, documentos e serviços reaparecem por função; fabricantes e versões variam.

### 10.3 Sistemas públicos prioritários e interface adequada

| Abrangência / sistema real | Papel | Integração recomendada e limite |
|---|---|---|
| Estado — SIAFI-MG, SIAD, Sigcon e outros sistemas listados pela SEPLAG | Gestão financeira, compras/materiais, convênios | API ou exportação autorizada; não conectar IA transacional diretamente ao SIAFI |
| Estado — GRP-Minas | Evolução integrada; resolução conjunta de 21/08/2026 define substituição prioritária do SIAFI-MG e Sigcon-Entrada; notas do balanço de 2025 indicam implantação efetiva planejada a partir de 2027 | Contrato versionado que sobreviva à troca; confirmar cronograma real, não afirmar substituição concluída |
| Estado — SEI!MG | Processos e documentos | Acesso somente por interface homologada e perfis/unidades autorizados; manter ACL, classificação, sigilo e trilha |
| Estado/municípios/União — JUCEMG/Redesim | Registro e legalização de empresas | Sistema integrador existente, adesão municipal; JUCEMG informa integração gratuita, não implica custo total zero nem acesso automático a terceiros |
| Municípios — SIAFIC/ERP e TCE-MG SICOM | Finanças e prestação de contas; leiautes por exercício | Interfaces e remessas existentes; nenhum envio automático pela IA; verificar versão e validação do ente |
| União — PNCP | Contratações públicas | API pública de consulta REST/JSON, primeira candidata real de menor risco para dados públicos; publicação requer credenciais/permissões e está fora da prototipação |
| União — Siconfi/Tesouro | Dados contábeis e fiscais dos entes | API pública JSON; segunda candidata de baixo risco, com agregação e fonte |
| União — Conecta GOV.BR/ePING | Intercâmbio de dados governamentais | REST, HTTPS, OpenAPI, healthcheck, homologação; adesão por órgão, finalidade e credenciais autorizadas; elegibilidade municipal conforme programa, não acesso independente do MEI |
| União — Identidade Digital GOV.BR | Login para serviços públicos elegíveis | Solicitação oficial pelo órgão, análise, domínio governamental e HTTPS para produção; não usar login cidadão como prova de MFA ou papel interno de gestor |
| União — RNDS | Saúde, FHIR sobre HTTPS | Integração especializada, restrita e sensível; apenas laboratório sintético em fase futura, não prioridade inicial |

Exemplo real de reaproveitamento: convênio Uberlândia–Uberaba (24/04/2026), Prodaub e Codiub, para compartilhamento de código e estruturas de dados de gestão pública. Mostra a viabilidade institucional do reaproveitamento, não comprova que os códigos estejam disponíveis ao público ou a este projeto. A Redesim mineira é outro caso concreto de integração federativa. Não presumir que sistemas tenham APIs abertas.

### 10.4 Fornecedores e contratações identificadas

| Entidade | Empresa/parte | Instrumento e objeto resumido | Relevância e restrição |
|---|---|---|---|
| PRODEMGE | Oracle do Brasil | DM-258/23: serviços de banco de dados Oracle em nuvem privada; acordo de preços 005/2025, 36 meses, para futuras contratações por revendedores autorizados | Base instalada/contratação histórica e possibilidade de aquisição, não contratação específica de IA |
| PRODEMGE | Microsoft Informática | PS-1043/25, inexigibilidade 012/25: suporte unificado à plataforma Microsoft | Possível reaproveitamento de operação/identidade; contrato não prova inclusão de Azure AI Gateway ou Foundry |
| PRODEMGE | IBM Brasil | DM-290/2026, inexigibilidade 009/2026: assinatura, manutenção e suporte do Entire X; acordo de preços 002/2025 para contratações futuras | Evidência de integração com legado e relação comercial; não prova licença watsonx.governance |
| PRODEMGE | IT-ONE Tecnologia da Informação | Pregão 006/2025: registro de preços de Dynatrace APM e serviços especializados, empresa listada na página | Evidência de ecossistema de observabilidade; não presumir vigência contratual ou cobertura de IA |
| Contagem / TransCon | Governança Brasil S/A | Contrato 001/2025: gestão de dívida ativa de multas e receitas não tributárias; aditivo publicado em fevereiro/2026 | Integração com ERP municipal por contrato específico; fabricante não necessariamente único da prefeitura |
| Divinópolis | Betha Sistemas Ltda. | Contrato Semad 006/2023 e nota oficial de prorrogação: sistema de gestão municipal, incluindo rotinas de folha e finanças | Evidência histórica, não confirmação de vigência atual ou do SGBD interno |
| Uberlândia/Uberaba | Prodaub/Codiub | Convênio anunciado 24/04/2026, não uma licitação de fornecimento | Caso de cooperação pública e reaproveitamento |

Não se declara vencedor de edital quando a fonte só identifica empresa listada, nem vigência atual quando não examinados aditivos. Acordos corporativos de preço não são atas de registro de preços nem licenças disponíveis para qualquer órgão. Para comparar propostas, confirmar inteiro teor, objeto, vigência, quantitativos, preços unitários, aditivos, limites de licenças e autorização de revenda nos portais PRODEMGE, Compras MG, portais municipais e PNCP. Sem dados de demanda e contratos comparáveis não há ranking comprovado de fornecedores por preço; nenhum foi contatado.

### 10.5 Escolha técnica e econômica

| Alternativa | Migração/acoplamento | Desembolso inicial | Manutenção e risco | Recomendação |
|---|---|---|---|---|
| Reutilizar API REST/OpenAPI do Trilha e IdP/gateway já disponíveis no órgão | Baixo se interface existir | Possivelmente baixo; confirmar escopo de licenças/contratos | Menor superfície de mudança; dependência de contrato de API | **Preferida**; manter fontes de verdade intactas |
| Gateway community + Keycloak + PostgreSQL para governança nova, com dados sintéticos | Baixo a médio | Sem assinatura de SaaS no laboratório; infraestrutura e trabalho têm custo | Time precisa manter patches, HA, credenciais e avaliar versões/licenças | Prova técnica local, não oferta pronta |
| Plataforma empresarial já contratada/licenciada (Microsoft/IBM/Oracle ou outra) | Baixo a médio conforme ambiente | Depende de licenças existentes e consumo | Pode aproveitar suporte e capacidades; validar preço incremental e lock-in | Avaliar primeiro no ambiente real, sem pressupor vencedor |
| Reescrita geral em Java/Angular ou migração dos ERPs e bancos | Alto | Alto esforço de implantação | Risco de paralisação, duplicidade, inconsistência e regressão | Não recomendar para este objetivo |

**Custo total de 36 meses:** implantação + integração/mapeamento + licenças + infraestrutura + consumo de IA + observabilidade/backup + sustentação + segurança + capacitação + migração/saída. Comparar mesma volumetria, quantidade de tenants e SLA. Exemplo puramente paramétrico: se uma interface existente economizar 160 horas de desenvolvimento e homologação, a economia bruta de esforço é 160 × custo-hora interno; não há tarifa real ou economia garantida. R$ 0 é desembolso de software/API no ensaio local, não TCO de produção.

### 10.6 Prototipação gratuita: ensaio reproduzido de interoperabilidade

A demonstração pública preservada permanece sem autenticação institucional e usa dados sintéticos. O novo ensaio [scripts/test_interoperabilidade.mjs](../scripts/test_interoperabilidade.mjs) utiliza Node.js (cliente JavaScript REST/JSON, equivalente **no contrato**, não em implementação Angular ou Java), FastAPI, OpenAPI, SQLite temporário, tokens do modo demo e dois tenants. Realiza HTTP real somente em loopback.

Resultado observado: healthcheck OK, OpenAPI disponível, acesso sem token HTTP 401, consulta HTTP 200, repetição idempotente sem novo débito, A com 20.000 microrreais fictícios (R$ 0,02) e B zerado; modelo não permitido em B retornou HTTP 403 sem débito. Zero chamadas a APIs de governo ou modelos comerciais. Nenhum acesso a banco estadual/municipal foi solicitado. Não houve compilação Java nem execução Angular/ERP, RNDS, PNCP ou Siconfi. O teste acrescenta evidência local de separação de interface, não de conformidade ePING ou homologação M1–M7.

Roteiro de execução do laboratório (Linux/macOS, ambiente com dependências Python do repositório e Node >=20):

```bash
# Terminal 1; ambiente exclusivamente sintético e isolado
export TRILHA_DIR="$(mktemp -d)" TRILHA_DEMO=1 TRILHA_LAB_PORT=18763
unset OIDC_ISSUER TRILHA_GATEWAY_URL TRILHA_GATEWAY_KEY OPENAI_API_KEY OLLAMA_URL
python -m trilha init
export TRILHA_TOKEN_A="$(python -m trilha demo --org A --role operador)"
export TRILHA_TOKEN_B="$(python -m trilha demo --org B --role operador)"
python -m uvicorn trilha.api:app --host 127.0.0.1 --port "$TRILHA_LAB_PORT" --no-access-log &
LAB_PID=$!
# Aguardar healthcheck; não imprimir os tokens
curl -fsS "http://127.0.0.1:$TRILHA_LAB_PORT/health"
node scripts/test_interoperabilidade.mjs
kill "$LAB_PID"
unset TRILHA_TOKEN_A TRILHA_TOKEN_B
# Remover apenas o diretório temporário criado acima, após encerramento.
```

Passos seguintes: (1) inventário do órgão e interfaces existentes; (2) piloto só leitura de PNCP e Siconfi públicos, com cache, fonte, limites e versionamento; (3) BFF Java/cliente Angular somente se necessário, consumir schema OpenAPI, validar tokens e contratos; (4) IdP, gateway e artefatos reais em homologação com dois entes e três modelos; (5) PostgreSQL exclusivo de governança se requisitos de escala justificarem, com migração auditável e testes de isolamento; (6) homologação de SEI/Redesim/GRP e demais integrações por órgão, sem escrita automática; (7) comparar custo incremental de contratos existentes e alternativas, sem presumir que licença corporativa inclua IA. Priorizar PNCP/Siconfi e dados públicos antes de qualquer dado pessoal.

### 10.7 Fontes primárias adicionais (consultadas em 23/12/2026)

- [Caderno de Serviços PRODEMGE 4.3, especialmente pp. 25–30, serviço de manutenção e p. 126–127](https://novosite.prodemge.gov.br/sites/default/files/2026-11/Caderno-Servicos_Prodemge_v4-3-final_compressed.pdf)
- [PBH Saúde, PE 144/2022, perfis técnicos e tecnologias](https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/saude/pe_144-2022_editalfinal_0.pdf)
- [Prodabel, edital 1/2024](https://prefeitura.pbh.gov.br/sites/default/files/estrutura-de-governo/prodabel/2024/edital_prodabel_publicado_28.02.2024.pdf)
- [SEPLAG, sistemas e e-mails](https://www.mg.gov.br/planejamento/pagina/sistemas-e-e-mails), [SIAFI-MG](https://www.siafi.mg.gov.br/fcag/SIAFI/site_siafi_mg/siafi), [GRP-Minas](https://grp.fazenda.mg.gov.br/sobre-o-sistema/), [balanço 2025, notas explicativas](https://www.fazenda.mg.gov.br/export/sites/fazenda/governo/contadoria_geral/relatorio_contabil/balanco_2025/2025notasexplicativaSS.pdf), [Resolução GRP 6063/2026](https://www.fazenda.mg.gov.br/governo/contadoria_geral/legislacao/tipolegisl/RESOLUCAO-CONJUNTA-SEF_SEPLAG_SG_N-6063-DE-21-DE-AGOSTO-DE-2026/)
- [SEI!MG — acesso interno](https://www.mg.gov.br/planejamento/pagina/sei/usuario-interno); [Redesim JUCEMG](https://jucemg.mg.gov.br/pagina/122); [adesão Redesim](https://redesim.mg.gov.br/2/redesim); [SICOM TCE-MG](https://portalsicom1.tce.mg.gov.br/)
- [PNCP consulta](https://pncp.gov.br/manual-consulta/pt-br/latest/index.html); [PNCP integração](https://www.pncp.gov.br/manual/pt-br/latest/index.html); [Siconfi API](https://www.tesourotransparente.gov.br/consultas/consultas-siconfi/siconfi-api-de-dados-abertos)
- [Conecta entes subnacionais](https://www.gov.br/governodigital/pt-br/infraestrutura-nacional-de-dados/interoperabilidade/conecta-gov.br/conecta-para-estados-e-municipios), [ePING](https://www.gov.br/governodigital/pt-br/infraestrutura-nacional-de-dados/interoperabilidade/padroes-de-interoperabilidade), [Login GOV.BR, solicitação](https://acesso.gov.br/roteiro-tecnico/solicitacaocredencialprocesso.html), [RNDS](https://rnds-guia.saude.gov.br/docs/introducao/)
- [PRODEMGE contratos 2023 — Oracle](https://www.prodemge.gov.br/transparencia/inteiro-teor-dos-contratos?ano=2023), [acordo Oracle 005/2025](https://novosite.prodemge.gov.br/licitacoes/acordo-de-precos/005-2025), [Microsoft PS 1043/25](https://www.prodemge.gov.br/sites/default/files/2026-10/3045-660-contrato-de-prestacao-de-servico-n-ps-1043-25-microsoft-informatica-ltda.pdf), [IBM DM-290/2026](https://www.prodemge.gov.br/transparencia/inteiro-teor-dos-contratos?download=3621%3A844-contrato-de-direito-de-uso-e-manutencao-n-dm-290-2026-ibm-brasil-industria-maquinas-e-servicos-ltda&start=40), [IBM acordo 002/2025](https://www.prodemge.gov.br/licitacoes/acordo-de-precos/002-2025), [pregão Dynatrace 006/2025](https://novosite.prodemge.gov.br/licitacoes/pregao-eletronico/006-2025)
- [Contagem, contrato TransCon 001/2025](https://portal.contagem.mg.gov.br/portal/contrato/875), [Divinópolis, nota Betha](https://www.divinopolis.mg.gov.br/portal/noticias/0/3/22905/nota-de-esclarecimento--contrato-com-sistema-de-gestao), [Uberlândia–Uberaba, convênio](https://www.uberlandia.mg.gov.br/2026/04/24/prefeitura-de-uberlandia-firma-parceria-com-a-prefeitura-de-uberaba-para-apoio-na-gestao-de-sistemas-e-dados-publicos/), [Três Pontas, contrato SIAFIC 115/2025](https://pncp.gov.br/app/contratos/18245167000188/2025/94).

**Conclusão revisada:** menor risco é uma camada de governança sobre interfaces oficiais e infraestrutura existente, não substituir os sistemas de origem. A integração REST/JSON demonstra independência tecnológica em laboratório; Java/Angular e PostgreSQL são escolhas coerentes quando a área técnica confirmar a demanda. O portfólio não se transforma automaticamente em fornecedor habilitado e não deve declarar parceria, uso real de sistemas públicos ou atendimento integral à Batalha.
