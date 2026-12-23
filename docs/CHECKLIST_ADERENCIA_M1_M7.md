# Checklist de aderência e evidências — Batalha de IA
**Trilha MG | Rafael Marques | 23/12/2026 | referência: regulamento v6.2, seções 4–7 e Anexo B**

Esta é uma autoavaliação técnica documentada, não uma nota oficial, homologação, declaração de atendimento integral ou oferta comercial. Marcação [x] indica evidência obtida no **laboratório**; [ ] indica prova ainda necessária. Uma evidência parcial não equivale ao atendimento de um requisito obrigatório. As demonstrações usam dados sintéticos e não se conectam aos sistemas públicos.

## M1–M7 — requisitos mandatórios

| Requisito (peso) | Evidência disponível | Prova para atendimento integral | Situação |
|---|---|---|---|
| M1 — Identidade e segregação (12) | JWT RS256, autorização, escopos locais e dois órgãos separados nos testes | SSO/MFA institucional efetivo, dois tenants com identidades e limites reais, revogação, rotação e segregação de infraestrutura | Parcial |
| M2 — Gateway e modelos (15) | Catálogo, autorização de rota, adaptador HTTP/HTTPS opcional; teste de sonda, erro 429 e proibição de fallback | Gateways de mercado instalados, três modelos efetivamente acessíveis, controle de egresso, integração desktop e chaves por tenant | Parcial |
| M3 — Consumo e FinOps (25) | Cotas por escopo, reserva, rateio, idempotência, bloqueio de limite, recibos sintéticos | Conciliação com medição e fatura externa reais, impostos/markup e parâmetros do Anexo B; cargas em ambiente institucional | Parcial |
| M4 — Segurança e auditoria (12) | Guardrails, revisão humana, HMAC, rejeição de adulteração, validação de destino | Políticas institucionais, retenção, gestão de chaves e evidências independentes de segurança/guardrails | Parcial |
| M5 — Conhecimento (10) | ACL e revogação em catálogo local | Fonte documental e base estruturada reais de homologação, conectores, ACL herdada, exclusão e região | Parcial |
| M6 — Licenciamento e comercialização (4) | Inventário de dependências | Direito de uso, distribuição/revenda e oferta contratável comprovados; revisão do titular/fornecedores | Não demonstrado — lacuna crítica |
| M7 — Saída e portabilidade (3) | Exportação, verificação, backup/restauração locais | Saída institucional, exportação e exclusão comprovadas em todos os componentes | Parcial |

## Critérios complementares

| Item (peso) | Evidência e condição pendente | Situação |
|---|---|---|
| C1 (6) | Portal/API/CI; identidade visual institucional e integração ainda exigem autorização | Parcial |
| C2 (4) | Fluxo local de agentes, aprovação e revogação; validar governança em ambientes reais | Parcial |
| C3 (5) | Carga e continuidade de laboratório; validar regiões, resiliência, SLA e RTO/RPO | Parcial |
| C4 (4) | Premissas técnicas e análise comparativa no dossiê; TCO, proposta vinculante, implantação e suporte não contratados | Não demonstrado |

O regulamento distingue atendimento, atendimento parcial, ausência de demonstração e dependências de terceiros/desenvolvimento; roadmap não conta como entrega. Os pesos aqui são referências, não pontuação atribuída. Não se afirma que o projeto atende às pré-condições institucionais ou que está classificado.

## Evidências de execução (23/12/2026)
- [x] Suíte Python: **164 aprovados, 3 ignorados, 1 aviso**, GitHub Actions.
- [x] Testes do adaptador de gateway: 11 casos locais com resposta sintética.
- [x] Nova demonstração: 5 origens de referência × 6 controles = **30/30** verificações locais.
- [x] Chromium: seleção, execução, reset, download JSON, desktop e mobile, sem rede externa.
- [x] Docker: contêiner não root, HTTP health 200 e autenticação 401.
- [x] Ensaio HTTP Node.js → FastAPI em loopback: OpenAPI, proteção de token, idempotência, consumo separado e rota proibida.
- [ ] Confirmar SSO/MFA e três modelos em gateway de mercado real; executar bases documentais e estruturadas autorizadas.
- [ ] Comprovar contrato, SLA, licenças, custos e direitos comerciais.

## Acesso
- [Demonstração original preservada](https://rafaelvsmarques.github.io/labs/trilha-mg/)
- [Demonstração complementar](https://rafaelvsmarques.github.io/labs/trilha-mg/enterprise.html) — navegador e dados sintéticos, origens de referência sem conexão externa.
- [Dossiê técnico, mercado e interoperabilidade mineira](DOSSIE_GOVERNANCA_CORPORATIVA.md)
- [Roteiro técnico e matriz anterior](AVALIACAO.md)
- [Guia do gateway](ENTERPRISE_GATEWAY.md)
- [Execução de CI aprovada](https://github.com/Rafaelvsmarques/trilha-mg/actions/runs/51381833791)
- [Código do teste de interoperabilidade](../scripts/test_interoperabilidade.mjs)

## Recomendação
Posicionar o trabalho como portfólio de engenharia e protótipo de camada de integração de governança, priorizando APIs existentes, primeiro somente leitura de PNCP/Siconfi, posteriormente o IdP e gateway autorizados. Não substituir bancos e sistemas públicos nem propor contratação sem comprovação de atendimento e licenciamento.