# Matriz de rastreabilidade • Trilha MG

Os 40 itens seguem o estudo técnico v2.0 de Rafael Marques. P indica requisito do piloto. O indica requisito adicional de operação. **L** indica evidência local no escopo descrito. **C** indica controles implementados com validação complementar ou integração ainda necessária. Nenhuma marca equivale a homologação institucional.

As funções test_* ficam em tests/test_api.py, tests/test_lifecycle.py e tests/test_pilot.py. Veja [execuções](VALIDACAO.md) para o ambiente medido.

## Identidade e gestão por órgão

ID e etapa | Comportamento | Aceite do estudo | Evidência ou limite
---|---|---|---
R01 P | Autenticar pelo diretório institucional. | Sessão expirada ou de emissor desconhecido retorna 401 sem acionar modelo. | **C** · test_oidc, test_auth e test_strict_token_claims validam JWT e tipos estritos. Conectar diretório e testar rotação e revogação na instituição.
R02 P | Exigir segundo fator para administração. | Sem confirmação adicional, alteração de limite fica bloqueada e registrada. | **C** · test_absent_mfa_recorded e test_auth conferem amr e auth_time. MFA de demonstração é simulado.
R03 P | Vincular usuário a órgão e perfil no servidor. | Alterar a unidade no formulário não concede acesso a outro órgão. | **L** · test_isolation e test_org. Órgão assinado e perfil consultado no servidor.
R04 P | Separar operador, gestor, revisor e auditor. | Operador não publica regra. Auditor não altera carteira. Guardar matriz de testes. | **L** · test_auth, test_queue e scripts/portal.py exercitam os quatro perfis.
R05 P | Isolar registros, filas e arquivos por órgão. | Criar pedidos em A e B. Busca, exportação e consulta direta de A não retornam B. | **C** · test_isolation, test_knowledge_end_to_end_and_revocation e test_portability_auditor_scope_and_manifest validam o escopo lógico e ACL documental. Revisar isolamento sob múltiplas instâncias e armazenamento externo antes de produção.
R06 P | Negar acesso sem política válida. | Órgão recém-criado sem regras não realiza chamada. | **L** · test_no_policy_and_catalog e test_org. Sem destino habilitado, a API recusa o envio.
R07 P | Suspender usuário e invalidar acesso. | Após revogação, bloquear a próxima operação privilegiada e registrar o evento. | **L** · test_access. Token já emitido deixa de autorizar o acesso. Seis regressões adicionais no candidato integrado revalidam vínculo e perfil dentro da transação, inclusive a revogação durante inferência.
R08 O | Encerrar vínculo institucional. | Retirar credenciais, exportar dados autorizados e emitir relatório de descarte. | **C** · test_lifecycle e test_close_and_unbind_remove_knowledge_scope removem dados ativos/ACL logicamente e preservam a auditoria. O descarte de backups depende de política aprovada.
R09 P | Versionar permissões e limites locais. | Uma unidade pode reduzir o teto central. Tentativa de ampliá-lo é recusada. | **L** · test_organization_ceiling, test_queue e test_policy_rollback validam teto e versão.
R10 O | Revisar acessos periodicamente. | Simular ciclo trimestral. Gestor recebe pendências e confirma ou remove cada vínculo. | **C** · test_access exercita o prazo de 90 dias. Pendências aparecem no painel. O gestor precisa executar a revisão.

## Proteção de dados e revisão

ID e etapa | Comportamento | Aceite do estudo | Evidência ou limite
---|---|---|---
R11 P | Exigir finalidade cadastrada. | Pedido sem finalidade ou incompatível com o perfil não ultrapassa a API. | **L** · test_auth. Único caso de uso autorizado é atendimento por operador.
R12 P | Classificar texto antes de qualquer saída. | Testar CPF com e sem pontuação, e-mail, telefone e dados de saúde fictícios. Medir erros por classe. | **C** · test_privacy e test_regressao_sintetica. Detecção heurística; test_obfuscated_input_does_not_infer exercita obfuscação Unicode. Medir erros com amostra representativa validada.
R13 P | Encaminhar dúvida para revisão local. | Conteúdo ambíguo ou classificador indisponível não gera tráfego externo. | **L** · test_failure_classifier e test_privacy. A falha é encaminhada para revisão.
R14 P | Minimizar conteúdo permitido. | Comparar entrada sintética com a mensagem entregue ao conector. Identificadores não essenciais devem desaparecer. | **L** · test_provider. O conector só recebe texto do catálogo, com marcador de entrada excluído.
R15 P | Restringir por classe e destino. | Mesmo mascarado, chamado classificado como restrito não sai para o provedor externo. | **L** · test_privacy. Nenhum relato restrito segue para o gerador, mesmo interno.
R16 P | Inspecionar a resposta integral. | Se a saída contiver identificador proibido, reter antes de exibir e abrir revisão. | **C** · Regras heurísticas e comparação literal de saída generativa com o verbete. Smoke com respostas simuladas reteve afirmação fora do catálogo em três rotas; regressão test_generated_answer_must_match_catalog passou nas três rotas na suíte de 58 testes, com GGUF real exercitado no teste opcional. Avaliar outros identificadores e a correção do próprio catálogo.
R17 P | Tratar resposta como rascunho. | Nenhuma resposta é enviada automaticamente ao cidadão ou executada como comando. | **L** · test_ml e scripts/portal.py. Somente rascunho, sem mecanismo de execução ou envio.
R18 P | Separar pedido e aprovação. | Solicitante não pode aprovar o próprio pedido. Tentativa gera evento de recusa. | **L** · test_queue e test_review_assignment_expiry. A negação gera evento.
R19 P | Vincular decisão ao conteúdo e à versão. | Alterar pedido ou política invalida a aprovação anterior e exige nova análise. | **L** · test_queue, test_idempotency e test_review_assignment_expiry. Conteúdo imutável, versão e validade verificadas.
R20 O | Permitir contestação e correção. | Registrar contestação, atribuir revisor e devolver resposta pelo canal pactuado. | **C** · test_queue e scripts/portal.py. A resposta é consultada no portal. Integração com o canal institucional pendente.

## Modelos, qualidade e auditoria

ID e etapa | Comportamento | Aceite do estudo | Evidência ou limite
---|---|---|---
R21 P | Catalogar provedor, versão, região, validade e usos. | Destino vencido ou incompleto é inelegível antes da escolha por custo. | **C** · test_no_policy_and_catalog. Região e versão declaradas exigem validação técnica com o provedor.
R22 P | Aplicar lista de modelos por órgão. | A e B recebem listas distintas. A API também rejeita seleção proibida. | **L** · test_isolation e test_policy_rollback. API e listagem aplicam autorização.
R23 P | Manter contrato comum entre modelos. | Dois conectores retornam o mesmo formato de status, uso, versão e erro. | **C** · test_ml e test_gguf usam inferência real. test_provider usa transporte substituído. Validar servidores OpenAI e Ollama autorizados.
R24 P | Restringir rota alternativa. | Desligar o destino interno não autoriza migração externa. Registrar indisponibilidade. | **L** · test_failure. A chamada interrompida fica pendente, sem substituição de rota.
R25 P | Versionar instruções e material de apoio. | Reexecutar casos de referência após mudança e associar resultados à versão. | **C** · test_regressao_sintetica e docs/avaliacao.json. Versões da base e do prompt registradas manualmente.
R26 P | Abster-se sem base suficiente. | Pergunta fora do catálogo gera encaminhamento. Orientações factuais indicam referência autorizada. | **L** · test_privacy e test_ml. Baixa confiança implica revisão. Referência é o catálogo sintético.
R27 P | Registrar decisões e justificativas. | Para cada tentativa rastrear órgão, ator, versão, horário, motivo, custo e estado. | **L** · test_audit e test_export_mutation. O ID correlaciona intenção e liquidação.
R28 P | Excluir conteúdo dos registros técnicos. | Procurar marcadores sintéticos em logs, métricas e erros. Nenhum marcador pode aparecer. | **C** · test_no_raw_text_in_sql e test_privacy. Auditar proxy, APM e logs da implantação.
R29 O | Proteger registros contra alteração. | Conta de aplicação não apaga eventos. Exercício de verificação detecta cópia alterada. | **C** · test_audit e test_disaster. Gatilhos e HMAC locais. Exigir ancoragem externa e segregação de chaves.
R30 O | Exportar evidência com controle de acesso. | Exportação limitada por período e órgão inclui manifesto e registro do solicitante. | **L** · test_export_mutation e scripts/portal.py. Manifesto autenticado, lote limitado e horário UTC.

## Custos e qualidade de serviço

ID e etapa | Comportamento | Aceite do estudo | Evidência ou limite
---|---|---|---
R31 P | Definir cota por órgão e período. | Usar limites diferentes em A e B. Consumo em A preserva o saldo de B. | **L** · test_period_and_threshold e test_isolation. Contabilização mensal independente.
R32 P | Reservar custo máximo atomicamente. | Com R$ 1 e vinte pedidos de R$ 0,10 sem liquidação, admitir no máximo dez. | **L** · test_budget exercita 20 pedidos. test_reservation_in_flight mantém uma reserva aberta durante outros 19.
R33 P | Impedir duplicação de cobrança. | Repetir a mesma chave dez vezes. Verificar uma única reserva e um único envio. | **L** · test_idempotency executa dez tentativas concorrentes com uma única chave.
R34 P | Conciliar uso realizado e tarifa vigente. | Para uma reserva de R$ 0,08 com gasto de R$ 0,05, liberar R$ 0,03. | **L** · test_balance_partial e test_provider. Liquidação pelo uso e liberação da diferença.
R35 P | Tratar consumo desconhecido. | Simular perda da resposta após envio. Manter reserva pendente sem repetir cobrança. | **L** · test_failure. Reserva incerta liberada após ajuste autorizado.
R36 O | Alertar e conferir a fatura. | Simular 80% e 100% do teto. Notificar gestor e explicar qualquer diferença da fatura. | **C** · test_statement e test_period_and_threshold. Painel, eventos e conferência disponíveis. Requer extrato correlacionado do fornecedor.
R37 P | Limitar tempo e carga. | Com 20 sessões por 15 minutos, medir p95 interno até 300 ms, excluindo o modelo, e erros técnicos abaixo de 1%. | **C** · scripts/load.py aplica os limiares e usa uma instância local. Repetir com a infraestrutura de destino.
R38 O | Restaurar serviço e dados. | Em ambiente isolado, restaurar em até 4 h com perda máxima de 15 min. Reconciliar antes de reabrir. | **C** · test_disaster, test_lifecycle e test_knowledge_recovery_preserves_acl_and_deleted_ids. Ensaio local com selo. Verificar RPO e RTO no ambiente de destino.
R39 O | Garantir acessibilidade dos fluxos. | Verificar teclado, foco, contraste, leitor de tela e erros conforme WCAG 2.2 AA [5]. | **C** · scripts/portal.py percorre os perfis. Faltam leitor de tela, avaliação manual e testes com usuários.
R40 O | Monitorar disponibilidade. | Medir sucesso de sondas por minuto. Meta mensal inicial de 99,5% com falhas de dependências incluídas. | **C** · test_health_dependency e trilha.ops probe. A meta precisa de um mês de telemetria do ambiente.
