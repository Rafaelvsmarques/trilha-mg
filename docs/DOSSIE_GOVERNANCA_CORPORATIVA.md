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
