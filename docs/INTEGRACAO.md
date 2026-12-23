# Integração de governança em laboratório

A extensão v2 preserva os contratos v1, sem exigir recriação de banco. Antes de
atualizar, faça backup, preserve separadamente a chave de auditoria, verifique
integridade e mantenha as rotas externas desabilitadas. Use dados sintéticos.

## FinOps e gateway

- Gestão de teto central por mês civil (BRL em microrreais) no console:
  `python -m trilha global-cap --mes AAAA-MM --cap 500000000`.
  O exemplo equivale a R$ 500. O total inclui reservas pendentes e valores
  liquidados, inclusive agregados de órgãos encerrados. Para exigir configuração
  antes de consumir, defina `TRILHA_REQUIRE_GLOBAL_CAP=1` no servidor; em
  laboratórios legados o teto central ausente é opcional. Configure cada mês.
- Teto de órgão: `python -m trilha org-budget --org A --cap 25000000`.
  O comando é administrativo, incrementa a versão de política. A API v2
  ajusta a política dentro do teto, inclusive acima do limite v1 de R$ 1.
- `PUT /v2/politica`: mesmo contrato v1, limite estendido.
- `PUT /v2/finops/grupos/{user}`: grupos (lista não vazia, sem repetições);
  o primeiro é o vínculo primário v1. Não reatribuir após consumo no mês.
- `PUT /v2/finops/cotas`: dimensao, escopo, unidade (microrreal,
  requisicao ou token), limite inteiro. O menor limite aplicável prevalece.
  Um pedido é debitado uma vez no caixa global mesmo quando contado em
  diversos grupos; não somar linhas de rateio como se fossem faturas.
- `GET /v2/finops`: cotas de unidades e vínculos; o v1 mantém resumo monetário.
- `GET /v2/finops/tentativas?mes=AAAA-MM&apos=UUID`: página até 200,
  cursor assinado, HMAC, escopos e tarifa histórica. O portal conserva as páginas assinadas no JSON; verifique localmente com `python -m trilha check-receipts --file extrato.json` no mesmo ambiente emissor. Tokens observados podem ser
  desconhecidos; contabilizados incluem ajustes documentais. A reserva de
  até 1024 tokens cobre a tentativa generativa, não é medição real.
- `GET /v2/gateway/catalogo` e `POST /v2/gateway/consultas`: idempotência
  por identidade, chave UUID e corpo original v2 (incluindo rota declarada);
  auto escolhe o classificador local autorizado de menor preço. Não há
  reenvio automático para outro fornecedor quando o gasto é incerto.
- A versão v1 de conferência de faturas aceita valores externos por pedido,
  não integra contabilidade nem monitora fatura de um fornecedor real.
- Exportação `GET /v2/portabilidade/exportacao` por auditor: configurações
  e escopos filtrados por órgão, manifesto hash/HMAC. Exportação limitada,
  não é importador universal; use backup SQLite para restauração.

Conciliação online restrita a tentativas incertas. Nunca libere reserva só
porque passou tempo. Se um processo foi interrompido, pare todos os workers,
confirme a interrupção do fornecedor, faça backup e registre uma referência
documental não sensível. Somente então, pelo console offline:
`python -m trilha orphan-hold --org A --job UUID --evidence-ref INCIDENTE-001 --confirm-offline`.
O comando conserva integralmente a reserva; só após comprovação de unidades
o gestor pode conciliá-la. O operador do console responde pela quiescência.

## Agentes e MCP

Gestor registra rascunho, revisor distinto aprova a versão vigente, operador
executa e visualiza na seleção somente versões aprovadas sob a política vigente. Alterações da política exigem nova versão e aprovação. Revogação impede
execução posterior. Ferramentas fixas: catálogo literal ou conhecimento
local com ACL. Não executa código, ferramentas arbitrárias, comandos,
agentes autônomos ou ações externas; não é um RAG generativo.
O portal oferece fluxos de gestão, revisão e execução.
MCP stdio experimental: `python -m trilha.mcp`; configure
`TRILHA_MCP_TOKEN` por sessão autorizada e `TRILHA_MCP_PORT` (padrão 8000).
O servidor MCP encaminha apenas para 127.0.0.1 sem proxy nem redirecionamento.
Não transmite o token na saída. Compatibilidade Universal MCP não certificada.

Cliente independente (token no ambiente e porta local):
`python scripts/cliente_gateway.py --idempotency UUID --route auto`.
Reutilize UUID apenas na mesma intenção e corpo. A saída não inclui credenciais.

## Modelos e licenças

`python -m pip install llama-cpp-python==0.3.38` e
`python scripts/model.py --all` baixam os três pesos fixados por revisão
e verificam SHA-256. O catálogo exato e as licenças declaradas pelos
publicadores estão em `trilha/model_registry.py`: Qwen2.5-0.5B-Instruct
Q4_K_M, SmolLM2-135M-Instruct Q4_K_M (conversão lmstudio-community),
SmolLM2-360M-Instruct Q8_0. Cada card declara Apache-2.0; verificar avisos
e obrigações do distribuidor antes de redistribuir. Os pesos não são
versionados nem ativados automaticamente. Defina `GGUF_MODEL_DIR` e registre
a rota/modelo correspondente pelo console. `GGUF_PATH` continua válido
para a rota legada Qwen. OpenAI/Ollama permanecem opcionais e somente com
autorização e configuração do operador.

## Limites de aceitação

Escopo de laboratório independente, sem homologação institucional.
Sem validação de rede/região real, IdP corporativo, faturamento comercial,
contrato com fornecedor, garantia de exclusão física, RAG federado,
testes de produção ou parecer jurídico. Não se atribui licença própria
ao projeto sem decisão do titular. Custos, tarifas e câmbio em testes
são fixtures, nunca cotação ou cobrança real. Os modelos locais são
avaliados com catálogo sintético e guardrail literal, não para uso
generativo irrestrito. O mecanismo de auditoria usa HMAC com chave do
ambiente; não é assinatura digital de terceiro.
