# FinOps: cotas complementares no laboratório

O núcleo mantém a reserva atômica e a idempotência. O gestor autenticado e com
MFA recente pode definir cotas mensais adicionais por operador, modelo,
contrato, centro de custo, projeto, grupo e aplicação. Todas pertencem ao órgão
da sessão, nunca ao informado pelo operador. O menor limite aplicável prevalece.
As reservas em trânsito são contabilizadas e a liquidação libera sobras.

## Fluxo
1. Em um banco de laboratório novo, entre como gestor e copie o identificador
   opaco do operador; no console de FinOps, vincule contrato, centro de custo,
   projeto, grupo e aplicação com códigos sintéticos.
2. Defina uma cota de projeto e outra de grupo. Os valores são microrreais
   (20.000 = R$ 0,02); o teto já existente permanece ativo.
3. Entre como operador e faça consultas comuns até que uma cota seja atingida.
   A próxima reserva acima do limite recebe HTTP 429 e motivo
   `cota_dimensional`. A regra não chama o gerador nem cobra a recusa.
4. Consulte o console gestor/auditor e exporte JSON. O extrato inclui custo,
   reserva, rota, identificador de operador e dimensões do momento do pedido.
   A API registra a exportação; não contém o relato original.

## Contrato
- PUT /v1/finops/vinculos/{user}: campos contrato, centro_custo, projeto, grupo,
  aplicacao; todas as cinco dimensões obrigatórias. Não altera vínculo após
  custo/reserva no mês corrente.
- PUT /v1/finops/cotas: dimension, scope, cap (inteiro em microrreais).
  Não diminui abaixo do total reservado e liquidado, nem supera o teto
  administrativo do órgão. Cotas dimensionais ativadas exigem vinculação e
  cota para cada escopo utilizado.
- GET /v1/finops: cotas, consumo e saldo e vínculos.
- GET /v1/finops/extrato?mes=AAAA-MM&apos=UUID: até 200 registros, cursor
  proximo. A exportação corrente é paginada e não constitui snapshot
  consistente em presença de novas consultas; para fechamento contábil,
  exportar mês encerrado e conciliar.
- Eventos HMAC: finops_vinculo, finops_cota, finops_rateio, cota_negada,
  alerta_dimensional, finops_exportacao. Alertas de cruzamento 50/80/90/100%
  não representam uma integração de notificação externa.

## Compatibilidade e restrições
A criação das três tabelas complementares é idempotente, na transação SQLite.
O usuário e o modelo contabilizam os pedidos antigos; as outras dimensões
somente possuem atribuição histórica para novos pedidos. Atribua vínculos
antes do primeiro consumo do mês. O encerramento de órgão remove também
as tabelas de escopo e preserva os eventos de auditoria, conforme política
original. Não apaga backups.

Este incremento é para avaliação local: tarifas demonstrativas, cota mensal
monetária por escopo, uma vinculação por dimensão e isolamento lógico.
O incremento de governança documentado em [Integração](INTEGRACAO.md) adiciona teto central,
grupos múltiplos e cotas de tokens/requisições com testes de laboratório.
Ainda faltam períodos configuráveis, impostos/markup, integração real de
fatura do provedor, alertas externos e medições em produção. Não constitui
comprovação integral do requisito M3. Não use dados reais sem avaliação de
segurança, privacidade e infraestrutura.

## Desenvolvimento
Assistência de IA utilizada para propor, implementar e revisar alterações
de código, testes e documentação. A revisão por responsável humano continua
necessária antes da implantação.

A trilha de inferência registra a duração do processamento observado entre
a chamada ao modelo e a gravação do evento, a região configurada (não verificada
por rede), o resultado e as unidades totais conhecidas. Para classificação
local, unidade significa classificação, não token. Falhas têm unidade
desconhecida; não foram inventadas métricas de tokens de entrada/saída.
As regras heurísticas de risco tiveram termos adicionais de injeção/abuso;
isso não é cobertura completa de guardrails nem prova de segurança.
