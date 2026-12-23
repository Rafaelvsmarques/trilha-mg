# Operação assistida

## Diário

O gestor confere o painel, o extrato por competência UTC e as reservas pendentes. O revisor acompanha a fila. O auditor exporta amostras. Registre a decisão de disponibilizar cada versão, os responsáveis, o conjunto de testes e o período de guarda autorizado.

**Moeda.** Valores inteiros em microrreais. Um real equivale a 1.000.000 de unidades. A cota é mensal. O serviço bloqueia emissão acima do saldo, inclui reservas no cálculo e registra alertas ao cruzar 80% e 100%. A notificação aparece no painel e no histórico. Sem serviço de correio configurado.

**Cobrança.** Classificadores locais têm tarifa fixa por decisão. Geradores reservam 1.024 unidades multiplicadas pela tarifa unitária. Liquidam a soma de tokens informados pelo provedor, liberando a diferença. O limite é de contabilidade local. Não é um limite contratual do provedor. Antes de liberar tráfego pago, definir também cotas no fornecedor e validar tokens máximos, preços de entrada e saída, câmbio e tributos. Um resultado retido pode ter custo.

**Divergências.** Obter GET /v1/faturas/AAAA-MM e comparar via POST /v1/faturas/conferir. O JSON contém mes e valores, um mapa de identificadores de pedidos para inteiros em microrreais. O cliente integrador deve correlacionar os identificadores da fatura com os do Trilha MG. O relatório identifica ausência, valor divergente, reserva pendente ou lançamento desconhecido. Não debita a carteira. Para uma resposta perdida, manter a reserva. Somente após confirmação documental do provedor, o gestor pode chamar POST /v1/conciliar/{id}?unidades=N. Use zero apenas com comprovação de ausência de gasto. Reservas em processamento nunca podem ser conciliadas pela API apenas por idade. Para reservas órfãs, siga o procedimento offline documentado em [Integração](INTEGRACAO.md). Se o gasto ultrapassar a reserva, suspender a rota e tratar a diferença como incidente fora do fluxo automático.

## Auditoria

A API persiste evento de intenção antes de chamar o gerador. Uma falha posterior não deve provocar reenvio automático. As alterações e exclusões ordinárias de eventos são recusadas por gatilhos SQLite. Cada órgão tem cadeia HMAC sobre o corpo e o código anterior. A exportação confere a cadeia, aplica escopo de até 31 dias e pagina em 200 eventos por vez. O marcador apos corresponde ao último ID retornado. Os eventos de exportação ficam no banco fora da própria listagem para evitar recursão. Na interface são exibidas as últimas 24 horas. O navegador pode pedir autorização para baixar vários arquivos.

~~~bash
python -m trilha verify --org A
python -m trilha check --file /local/protegido/auditoria.json
~~~

O manifesto autentica o lote e os parâmetros da consulta. Também valide o período esperado e o último identificador com uma referência guardada fora do serviço. A cadeia sozinha não detecta truncamento do fim ou substituição completa por administrador privilegiado. Mantenha a chave audit.key em cópia protegida independente. Não entregue a chave a terceiros para validar um relatório.

## Acessos e fim de vínculo

- A cada 90 dias, conferir pendências em GET /v1/vinculos. O gestor confirma ou revoga vínculos comuns. A conta administrativa é tratada pelo console local. A revogação passa a valer na próxima autorização. Para suspender um sujeito, use `python -m trilha unbind --org A --sub identificador` no contexto do emissor original.
- Antes de encerrar um órgão, exportar eventos autorizados e extratos, suspender integrações, resolver reservas e confirmar retenção legal. O comando `python -m trilha close --org CODIGO` remove vínculos, solicitações e rotas, desativa o órgão e devolve contagens. É irreversível no banco ativo. A auditoria permanece preservada. Não executar em organização em uso.
- Definir prazo de retenção aprovado para cada ativo, incluindo cópias de segurança. Não há exclusão física garantida de páginas SQLite ou de backups antigos. Sanear cópias antes de restaurá-las. Bloquear uso real até aprovação da política de descarte.

## Continuidade

Em instância descartável, com TRILHA_DIR definido, execute:

~~~bash
python -m trilha.recovery /pasta/privada/snapshots
python -m trilha.recovery /pasta/privada/snapshots/NUMERO.db --restore-to /pasta/privada/ensaio-novo
~~~

A primeira saída fornece o caminho numerado. Preserve o arquivo .seal adjacente. O destino deve ser novo. A ferramenta verifica o HMAC e a integridade do banco e mede tempo local. Para o ensaio em equipamento independente, disponibilize audit.key no TRILHA_DIR por canal seguro. Para reabrir o serviço, instale essa chave no diretório restaurado com permissões restritas. O modo real usa as variáveis do emissor. No laboratório, gere uma nova demo.key com 48 bytes aleatórios para invalidar tokens antigos.

Planejar cópias a cada dez minutos, replicação externa protegida e alerta se a última cópia superar 15 minutos. A restauração completa em quatro horas é uma meta. Cronometrar também a recuperação das chaves, infraestrutura, autorização, conferência de reservas e retorno do tráfego. Exercitar trimestralmente. Os comandos backup e restore do console são utilitários de cópia simples. Prefira trilha.recovery para snapshots com selo.

## Sondas e carga

Agende a cada minuto em máquina separada, com relógio sincronizado. Use um arquivo de token renovado por órgão, com permissão restrita. O caminho padrão é localhost. Altere --url apenas para um destino HTTPS confiável. A opção --tokens ativa as verificações dos modelos permitidos e das respectivas dependências.

~~~bash
python -m trilha.ops probe /pasta/privada/sonda.jsonl --tokens /pasta/privada/a.token /pasta/privada/b.token
python scripts/load.py
~~~

A sonda contabiliza minutos ausentes como falhas desde o início do mês UTC. Sem token verifica apenas API e banco. Catálogo de provedor acessível não garante que a geração funcionará. Complementar com uma consulta sintética autorizada de ponta a ponta. Validar a meta de 99,5% somente após um mês completo. O teste de carga cria banco temporário e gera vinte clientes concorrentes com uma tentativa por cliente por segundo durante 900 segundos.

## Mudanças e incidentes

1. Fixar versão de código, modelo, catálogo e instrução. Rodar testes e comparar classificação com o conjunto sintético. Aumentar a versão da base e do prompt nos registros quando o conteúdo mudar.
2. Conferir snapshot, chave e recuperação antes de trocar artefato. O esquema atual usa user_version 2. Não há migração automática de bancos de terceiros. Reverter código e banco compatíveis em conjunto.
3. Liberar inicialmente uma unidade com teto reduzido. Suspender o destino se houver acesso cruzado, saída indevida, gasto sem explicação ou regressão de qualidade. Manter alternativa manual.
4. Registrar a hora de ciência, preservar evidências mínimas e envolver segurança, encarregado e controlador. O controlador avalia comunicações e prazos legais aplicáveis. Restabelecer somente após teste de regressão e aceite documentado.
