# Segurança

Use somente dados sintéticos. Para comunicar um problema, use o canal privado de segurança do repositório, se ativado, sem anexar tokens ou material pessoal. Não abra uma issue pública com informações sensíveis.

- Não exponha o servidor de demonstração, terminal ou Swagger na internet. Anteponha TLS, limitação de requisições e tamanho de corpo, proteção de rede e política de saída restrita em ambiente controlado.
- Isole a conta do serviço, o banco, as chaves e os backups. A versão local compartilha o segredo de auditoria com o processo da API. Quem controlar o processo e o arquivo de chaves poderá forjar registros. Exporte comprovantes para repositório externo protegido e use gestão de chaves independente antes de qualquer implantação real.
- A filtragem usa padrões e classificação estatística. Há falsos negativos e positivos. O texto livre não é repassado ao gerador. A orientação gerada pode conter erros. Exija revisão humana.
- A separação por órgão está implementada no código. Não equivale a isolamento físico ou controle de acesso nativo do banco. Não há criptografia em repouso fornecida pelo SQLite padrão. Use volume cifrado, registros centralizados e revisão independente.
- Verifique licenças, retenção, papéis de controlador e operador, avaliação de impacto, acessibilidade e plano de incidentes antes de qualquer uso institucional. Não há certificação LGPD ou WCAG.
- Sem credenciais de provedor no frontend. Mantenha desativado o log de acesso detalhado, inclusive no proxy. Não registre corpos, tokens ou parâmetros sensíveis em ferramentas de monitoramento.
