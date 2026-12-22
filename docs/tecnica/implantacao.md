# Implantação e rollback — laboratório

1. Use Python 3.12 e ambiente virtual; instale requirements.txt. Não grave credenciais no repositório. Inicialize um diretório descartável com TRILHA_DIR e TRILHA_DEMO=1; use apenas dados sintéticos.
2. Rode pytest com GGUF_PATH apenas após validar o modelo. Rode Ruff, node --check e o roteiro Chromium/axe quando disponíveis; execute a carga de classificação em banco isolado.
3. Para banco existente, faça backup com selo e teste de restauração antes de disponibilizar a evolução. As tabelas knowledge_docs, knowledge_acl e knowledge_deleted são criadas idempotentemente sob transação. Não usar rota documental antes de revisar a configuração.
4. Rollback laboratorial: interrompa novas requisições, preserve o snapshot anterior e o banco atualizado separados, reproduza restauração no diretório de teste com a chave de auditoria do mesmo ambiente. Volte à revisão de código anterior somente após verificar compatibilidade e reconhecer que dados escritos após o snapshot não estarão nessa restauração. Não descarte banco original automaticamente.
5. Docker requer daemon e download autorizado da imagem. IdP externo, TLS/rede e regiões verificáveis, rotação de chaves, política de retenção e teste de continuidade são pré-condições de implantação, não capacidades demonstradas. Não disponibilizar laboratório publicamente.
