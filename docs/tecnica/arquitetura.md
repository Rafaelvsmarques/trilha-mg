# Arquitetura local e fronteiras

| Camada | Implementação local | Limite |
|---|---|---|
| Identidade | JWT verificado + claims estritas + vínculo ativo por órgão e perfil; módulo A01 | MFA demo, chave pública fixa; IdP externo não implantado |
| Política | Classificação/risk 2.0 normaliza Unicode; saída generativa literal ao catálogo; módulo A04 | Heurística, não detector semântico nem proteção completa |
| Conhecimento | API /v1, SQLite, ACL positiva por ator, busca literal com ID/revisão, módulo A05 | Sem conector corporativo, índice vetorial, geração RAG ou ACL federada |
| Portabilidade | Manifestos SHA-256, whitelist de configuração/metadados, documentos concedidos, auditor | Checksum não autentica remetente; export limitado por volume |
| Persistência | SQLite WAL e transações; novas tabelas documentais criadas idempotentemente na primeira operação | Não há migração PostgreSQL/RLS, cluster, HA ou descarte físico comprovado |
| FinOps e gateway | Núcleo com reserva/liquidação, catálogo e rotas opcionais | Integração externa depende de contrato, credenciais e provisão |
| Observabilidade | Eventos HMAC e métricas locais, backup com selo | Chave precisa de proteção institucional; não há armazenamento externo inviolável |

Fluxo para documentos: autenticação → perfil autorizado e vínculo revalidado na transação → seleção por órgão e ACL → busca literal ou export → registro de evento sem texto do pedido. Alterações e exclusões exigem revisão esperada. Ausência de ACL nega resultados. Revogação remove grants; encerramento remove tabelas do órgão logicamente.

Não confundir a matriz R01–R40 interna com exigência oficial. Revisão independente, teste de implantação, gestão de chaves, isolamento de infraestrutura e validação de dados reais permanecem bloqueios de produção.
