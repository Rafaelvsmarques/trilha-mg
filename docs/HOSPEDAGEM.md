# Laboratório Python hospedado (acesso reservado)

A demonstração pública, sem conta ou servidor, permanece em
https://rafaelvsmarques.github.io/labs/trilha-mg/.

Opcionalmente, o laboratório Python pode ser implantado no Render como Web Service
Docker gratuito. Utilize exclusivamente dados sintéticos. O modo hospedado não
é produção, não usa SSO institucional e não habilita os provedores pagos.
A chave de acesso é compartilhada somente entre avaliadores autorizados e permite
obter qualquer um dos oito vínculos fictícios, portanto não simula identidade real.
O estado de cada órgão é compartilhado entre esses avaliadores.

## Parâmetros
- Fonte: repositório público, branch main, Dockerfile padrão.
- Compute: Free, $0/mês. Não adicionar discos, bancos ou recursos pagos.
- Docker Command: `python -m trilha.hosted`
- Variáveis: `PORT=8000` e `TRILHA_HOSTED_ACCESS_KEY` aleatória, de pelo menos 32
  caracteres, gerada no painel de segredos (não versionar).
- Health check: `/health`.
- Acesso: `/acesso`, gerar token com a chave privada e selecionar órgão/perfil;
  cole o token no console em `/`. Tokens expiram em 15 minutos.
- O plano gratuito pode dormir, reiniciar e perder o banco local; não armazene
  informações relevantes. Os modelos GGUF não são implantados nesse plano.
- Revogue a chave alterando-a no painel e reiniciando; tokens já emitidos expiram
  após 15 minutos ou após perda da chave de assinatura da instância. Não exponha
  a chave nem o token em vídeo, GitHub, LinkedIn ou e-mail.

## Verificação
`OPENBLAS_NUM_THREADS=1 python -m scripts.hosted_smoke` usa banco temporário
e verifica saúde, recusa de acesso sem credencial, classificação real e os oito
vínculos de demonstração. O endpoint de saúde não é prova de que todos os recursos
da versão local estejam hospedados; o modo gratuito se limita aos classificadores
e governança do laboratório sintético.
