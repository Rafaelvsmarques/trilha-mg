# Roteiro de avaliação técnica — Trilha MG

Projeto independente de portfólio, coordenado por Rafael Marques. Referência: regulamento Batalha de IA v6.2, seções 4–7 e Anexo B. Esta matriz indica evidências e lacunas; não equivale à avaliação da Prodemge, homologação ou proposta comercial.

## Acesso e preparação

- [Demonstração pública](https://rafaelvsmarques.github.io/labs/trilha-mg/) — quatro perfis fictícios, dois órgãos e sessão local sem conta ou chave de API.
- [Ambiente completo](../README.md#instalação-local) — API FastAPI/SQLite, contratos de identidade, gateway, FinOps, agentes, ACL e trilha de auditoria.
- [Apresentação institucional](APRESENTACAO.md) · [Validação técnica](VALIDACAO.md) · [Integração](INTEGRACAO.md).
- Use somente dados sintéticos. A demonstração pública não transmite solicitações a provedores de IA. O backend local e os modelos opcionais têm requisitos próprios.

## Seis roteiros de avaliação

| Roteiro | Testar e observar | Limitação / ambiente completo |
|---|---|---|
| 1 · Identidade e tenants | Alterne A/B e os perfis. Faça uma consulta em A, confirme saldo e histórico vazios em B. Testes do backend exercitam escopo, revogação e identidade. | A troca de perfil no navegador é simulação; SSO/MFA corporativo, sincronização e isolamento de infraestrutura exigem ambiente autorizado. |
| 2 · Consumo | Selecione SVM ou logística, compare custo, repita a mesma chave, reduza o teto ao consumo efetivo como gestor e teste nova consulta. Use o simulador mensal para variar orçamento, volume e mix. | O teto de US$ 100 ou equivalente e cotas de US$ 5/15/60 do Anexo B não são aplicados à sessão pública reduzida; FinOps dimensional está no backend. Markup, impostos e fatura real não demonstrados. |
| 3 · Gateway/desktop | No órgão B, tente rota logística; deve ser bloqueada. Consulte os contratos da API e testes de gateway. | Dois classificadores na demo, três GGUF opcionais no repositório; integração desktop e controle de egress corporativo exigem demonstração específica. |
| 4 · Auditoria/guardrails | Processar exemplos comum, dado restrito e injeção; verificar custo, status, eventos e HMAC. Exportar e importar extrato da mesma sessão. | A chave é efêmera; não equivale a ancoragem externa, retenção institucional ou garantia universal de segurança. O teste local usa a massa sintética existente. |
| 5 · Conhecimento | Consultar testes de ACL/revogação/exclusão e catálogo local no backend. | A página pública usa catálogo literal; OneDrive/SharePoint, Google Drive e DB de origem reais não são demonstrados. |
| 6 · Agentes e continuidade | Criar rascunho como gestor, aprovar como revisor, executar como operador; alterar política e verificar revogação. Reproduzir ensaios locais e carga. | Ambientes reais, fallback entre regiões, SLA e recuperação institucional ainda exigem validação. |

## Variáveis e resultados esperados

- Projeção: orçamento zero; volume zero; participação SVM 0%, 80% e 100%; patamares 50/80/90/100%; saldo deficitário; limites de entrada. É uma estimativa isolada, não alteração no ledger.
- Sessão pública: órgãos, perfis, roteamento automático/manual, solicitação comum, restrita ou suspeita, cota monetária e de requisições, política, idempotência, agente autorizado, exportação e verificação HMAC.
- Requisições concorrentes: 10, 50 e 100 chamadas JavaScript em sessão nova; orçamento de R$ 1,00, tarifa fictícia SVM R$ 0,02. Resultado esperado de 100 chamadas: 50 debitadas, 50 bloqueadas, sem gasto excedente; outro órgão permanece sem consumo. O script mede p50/p95/p99 localmente; não são latências de produção ou HTTP.
- Guardrails: paridade de 110 casos sintéticos existentes com referências exportadas do Python e 220 classificações dos dois modelos; o script calcula percentis locais do detector. Não é conjunto cego independente dos 60 prompts do Anexo B.

```bash
node scripts/test_web_demo.mjs
python scripts/web_portal_test.py
python -m pytest -q
```

## Lacunas de avaliação

| Requisito | Evidência parcial e condição não demonstrada |
|---|---|
| M1 (12) | Identidade/isolamento lógico; SSO corporativo e gestão de chaves no ambiente real. |
| M2 (15) | Gateway e catálogo local; restrição de egress e desktop corporativo. |
| M3 (25) | Cotas, rateio e auditoria local; faturamento, impostos, parâmetros e carga institucionais. |
| M4 (12) | HMAC e guardrails locais; retenção e controles de rede reais, validação independente de falsos positivos. |
| M5 (10) | ACL e revogação sintética; conectores reais, regiões e termos de tratamento. |
| M6 (4) | Licença própria de uso interno e revenda institucional ainda não declarada; decisão do titular e revisão dos termos. |
| M7 (3) | Exportações e recuperação local; plano de saída e exclusão institucional verificável. |
| C1 (6) | Portal/API e CI; identidade visual institucional autorizada e integração corporativa. |
| C2 (4) | Agentes aprovados e MCP local; promoção e separação de ambientes reais. |
| C3 (5) | Carga e continuidade de laboratório; gateway/regiões/SLA, RTO/RPO no ambiente-alvo. |
| C4 (4) | Premissas técnicas; proposta comercial vinculante, TCO, implantação e suporte não contratados. |

Uma lacuna mandatória com resultado zero deve ser tratada como crítica, conforme o regulamento. Não declarar nota oficial, aderência integral, homologação ou preço de mercado. Os valores exibidos são exemplos fictícios de demonstração.
