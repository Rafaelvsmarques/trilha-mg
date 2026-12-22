# Identidade local (A01)

O módulo valida tipos, formato de tenant, subject, intervalo de validade e MFA recente após verificação criptográfica do JWT. O núcleo continua consultando vínculo ativo e perfil no banco. Claims de perfil não concedem autorização por si. MFA exige lista de métodos, auth_time inteiro não posterior à emissão e idade inferior a 900 segundos; no modo demo é simulado.

As assinaturas HS256 (demo) e RS256 (chave pública fixa configurada) são separadas. A assinatura e o emissor/audience são checados pelo núcleo. Não há IdP OIDC implantado, JWKS/rotação automática, introspecção, grupos externos ou PostgreSQL/RLS. Revogação local opera na próxima autorização. Integração real exige testes com emissor autorizado, provisionamento e rotação; não se equipara a certificação.
