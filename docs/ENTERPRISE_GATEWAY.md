# Gateway corporativo opcional — guia de laboratório

Branch independente para estudo de integração. Não altera a demonstração pública ou os controles existentes. A denominação histórica da rota `openai` indica formato de API; não exige ChatGPT nem significa parceria OpenAI.

## Teste sem gasto ou credenciais reais

```bash
python -m pytest -q tests/test_enterprise_gateway.py
```

O teste cria um endpoint HTTP loopback temporário. Não instala nem valida um produto de terceiros. A resposta e os 27 tokens são sintéticos. Não há chamada externa.

## Próximo ensaio com gateway disponível

Em ambiente autorizado, provisionar um gateway compatível com API /v1, por exemplo LiteLLM Proxy, usando a documentação da edição instalada. Não habilitar modelos tarifados. Configurar três aliases conforme o catálogo de modelos locais autorizados. Verificar se a versão aceita `max_completion_tokens`, `store=false`, `GET /v1/models/{alias}`, `POST /v1/chat/completions` e devolve usage de entrada, saída e total. Se não, registrar incompatibilidade — não omitir controles nem inventar recibos.

Configuração no processo do servidor (exemplo fictício, não executar contra serviços públicos):

```bash
export TRILHA_GATEWAY_URL=http://127.0.0.1:4000/v1
# Injetar TRILHA_GATEWAY_KEY pelo gerenciador de segredos ou variável segura;
# não inserir chaves no repositório, screenshot ou histórico do terminal.
# Com TRILHA_DIR configurado para um banco isolado:
python -m trilha register --org A --route openai --model alias-lab --region local --price 10
```

O cadastro é administrativo e depende de modelo/região aprovados; os valores são fictícios em microrreais. A mesma rota histórica é configurável para diferentes órgãos; o adaptador utiliza uma única credencial de serviço no processo. Para produção, implementar credenciais segregadas por tenant, política no gateway, controle de egresso e rotação com gestão de segredos. Não confiar apenas na região declarada. Não presumir que o campo store=false garanta retenção zero.

No modo configurado, falha do gateway, chave ausente, URL inválida ou HTTP 429 não provocam reenvio ao provedor direto. Registros incertos seguem o processo de conciliação do núcleo; não liberar reserva sem evidência.

## Identidade corporativa — passo separado, não executado

O Keycloak é um candidato IdP (OIDC/SAML), não um gateway. Seguir [configuração de identidade existente](CONFIGURACAO.md) e documentação do Keycloak. Criar realm de laboratório, cliente API com audience trilha, usuários de dois tenants e MFA obrigatório para gestores. Emitir JWT RS256 de teste com `sub`, `iss`, `aud`, `iat`, `exp` e `org`. Mapear `amr` como lista contendo mfa e `auth_time` recente **somente quando o fluxo MFA realmente ocorreu**. Não adicionar claim fixa que simule MFA. Usar chave pública verificada e vínculo local por subject e órgão; o núcleo não faz rotação automática. Testar login, expiração, usuário sem vínculo, revogação, acesso entre tenants e MFA ausente. Não conectar diretórios de produção.

## Critério de aceite

Demonstração do produto existente, versão registrada, requisições e recibos sem segredo, identidade real dos usuários de teste, resultados positivos e negativos por organização, três modelos, conciliação de consumo, evidência de segurança e licença aplicável. Se faltar algum elemento, indicar limitação; não publicar como solução homologada.
