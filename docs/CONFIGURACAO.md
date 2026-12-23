# Configuração técnica

## Fronteiras de confiança

O navegador guarda o token somente na memória da página. A CLI é administrativa e pressupõe conta de sistema confiável. Mantenha o diretório de estado privado, separado de qualquer pasta pública. O servidor de desenvolvimento usa localhost. O console não é um serviço remoto de emissão de tokens.

No laboratório, o inicializador gera identidades e afirma MFA fictício. Fora desse modo, a API exige JWT RS256 de um emissor institucional confiável e cadastro local de vínculo. Não há fluxo de login OIDC no navegador. O usuário apresenta um token de acesso já emitido. Não use ID tokens no lugar de tokens destinados à API.

## Banco e identidade

Para usar os comandos de administração contra o mesmo diretório da demonstração, exporte `TRILHA_DIR=data/laboratorio` e `TRILHA_DEMO=1`. No PowerShell, use `$env:TRILHA_DIR="data/laboratorio"` e `$env:TRILHA_DEMO="1"`. O banco padrão da CLI isolada fica em data/app.db. O laboratório usa data/laboratorio/app.db. Não misture contas de demonstração e institucionais.

Exemplo de configuração institucional em shell POSIX, com um diretório novo e parâmetros a substituir.

~~~bash
unset TRILHA_DEMO
export TRILHA_DIR=/caminho/privado/trilha
export OIDC_ISSUER=https://id.example.invalid
export OIDC_AUDIENCE=trilha
export OIDC_PUBLIC_KEY="$(cat /caminho/chave-publica.pem)"
python -m trilha init
python -m trilha create --org TESTE --cap 500000
python -m trilha bind --org TESTE --sub usuario-no-diretorio --role operador
python -m trilha bind --org TESTE --sub gestor-no-diretorio --role gestor
python -m uvicorn trilha.api:app --host 127.0.0.1 --no-access-log
~~~

O JWT precisa de iss, aud, iat, exp, sub e org. O perfil é obtido do banco. Para operações de gestor, o provedor deve enviar amr como lista com mfa e auth_time inteiro de até 15 minutos atrás. O núcleo valida formato do órgão, subject não vazio, timestamps inteiros, ordem temporal e lista de métodos de MFA. Validar semântica das claims, processo de obtenção do token, relógio e rotação de chave com o emissor. A chave pública é fixa por configuração. Reiniciar o serviço durante a rotação. Revogação local ocorre na próxima autorização. Não há introspecção remota.

Um órgão novo começa com rotas desabilitadas. Um gestor habilita svm ou logistica. A e B são registros de exemplo. Remova-os em ambiente novo se não forem utilizados. O código do órgão aceita letras maiúsculas, números, hífen e sublinhado. O teto padrão v1 é de até um real por mês por órgão. O console de governança permite configurar tetos maiores e um teto central mensal (veja [Integração](INTEGRACAO.md)). O gestor local só pode ajustar o limite dentro do teto do próprio órgão.

## Geradores opcionais

Os exemplos abaixo pressupõem o mesmo TRILHA_DIR usado pelo servidor, órgão A, contrato de processamento aprovado e servidor reiniciado com as variáveis definidas. Não grave chaves em arquivos versionados, histórico de comandos ou captura de tela. Não habilite destinos sem avaliar região, contrato e tratamento de dados. A região cadastrada é declarativa. Imponha rota e região efetivas pela infraestrutura.

**Ollama** · Instale o servidor, baixe o modelo e verifique se o endpoint é acessível pela máquina da API. O nome deve ser exatamente o instalado. Use a URL base sem /api.

~~~bash
ollama pull qwen2.5:0.5b
export OLLAMA_URL=http://127.0.0.1:11434
python -m trilha register --org A --route ollama --model qwen2.5:0.5b --region local --price 10
~~~

**Validação do conteúdo generativo** · As rotas OpenAI, Ollama e GGUF só liberam rascunho quando a saída, depois de remover espaços das extremidades, coincide literalmente com o verbete selecionado. Divergências, incluindo paráfrases legítimas, são retidas para revisão; o custo medido permanece contabilizado. Isso não valida a correção factual do catálogo nem substitui revisão humana.

**OpenAI** · Provisione OPENAI_API_KEY pelo gerenciador de segredos. A integração usa Chat Completions, store=false, sem ferramentas e saída máxima de 100 tokens. Substitua modelo e região conforme contrato. Consumo pode gerar cobranças reais. A opção store=false não assegura retenção zero pelo fornecedor.

~~~bash
python -m trilha register --org A --route openai --model gpt-4o-mini --region REGIAO_APROVADA --price 20
~~~

**GGUF** · O comando scripts/model.py é direcionado ao laboratório. Para outro diretório, configure GGUF_PATH com o caminho do arquivo verificado e registre o destino.

~~~bash
python -m trilha register --org A --route gguf --model qwen2.5-0.5b-instruct-q4_k_m --region local --price 10
~~~

O registro habilita somente o órgão selecionado e vence em 30 dias. O cadastro local dos dois classificadores dura um ano. A aprovação do catálogo deve ser renovada sob supervisão. Antes do uso, confira GET /v1/prontidao com token de auditor. Ausência de chave, falha de rede ou consumo inválido pode deixar uma reserva incerta. Não há redirecionamento automático para provedor alternativo.

## Contrato de integração

Todos os endpoints /v1 usam Authorization Bearer. Exemplo POSIX com TOKEN de operador na memória do shell. Use uma chave nova por intenção e reaproveite a mesma chave em repetição da mesma requisição.

~~~bash
ID=$(python -c 'import uuid;print(uuid.uuid4())')
curl -sS http://127.0.0.1:8000/v1/consultas \
  -H "Authorization: Bearer $TOKEN" \
  -H "Idempotency-Key: $ID" \
  -H "Content-Type: application/json" \
  -d '{"finalidade":"atendimento","texto":"Como acompanhar meu protocolo?","rota":"svm"}'
~~~

| HTTP | Interpretação |
|---|---|
| 200 | Rascunho ou consulta de estado |
| 202 | Revisão, contestação ou reserva pendente |
| 401 / 403 | Sessão inválida, perfil sem acesso ou destino bloqueado |
| 404 | Pedido não visível para este vínculo |
| 409 | Versão desatualizada, conflito de idempotência ou revisão expirada |
| 422 | Dados fora do contrato |
| 429 | Orçamento insuficiente |
| 503 | Dependência indisponível na sonda |

Consulte GET /v1/consultas/{id} pelo identificador retornado. O texto original não é armazenado. O pedido é imutável. Uma alteração de conteúdo constitui novo pedido. O HMAC do conteúdo permite identificar repetições por órgão, ator e chave. Não copie a mesma chave entre aplicações que compartilhem uma identidade.

A revisão recebe pedido, revisao, politica, decisao e motivo. Consulte a versão atual no painel. Atribuição renova o prazo de sete dias e incrementa a revisão. Um revisor distinto pode assumir tarefa expirada ou de vínculo suspenso. A correção usa o verbete fixo autorizado. A revisão de conteúdo restrito segue por canal institucional separado. Nenhuma operação envia respostas ao cidadão ou altera permissões externas.


## Conhecimento e portabilidade
As rotas de laboratório são documentadas em [dados e portabilidade](tecnica/dados-portabilidade.md): gestão sintética com MFA, busca literal por ACL, exportação documental, exportação de metadados por auditor e exclusão lógica. Nunca use dados reais. Não há RAG generativo, conector federado ou eliminação física garantida de cópias.
