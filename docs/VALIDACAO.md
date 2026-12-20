# Evidências da versão 1.0.0 de laboratório

Escopo das verificações locais em Linux x86-64, Python 3.12 e Chromium. Os resultados são medições de desenvolvimento sobre dados sintéticos, sem ambiente da Prodemge.

## Reprodução

| Verificação | Resultado | Como repetir |
|---|---|---|
| Instalação básica em diretório limpo | 47 testes passaram e 1 teste GGUF foi pulado por falta do modelo opcional | python -m pytest -q |
| Instalação com Qwen2.5 0.5B Instruct Q4_K_M | 48 testes passaram | Definir GGUF_PATH e executar a mesma suíte |
| Integração local com o modelo | API HTTP retornou dois rascunhos e encaminhou um CPF fictício | Passos a seguir |
| Portal | Login, operador, revisor, gestor e auditor em Chromium | python scripts/portal.py |
| Código | Ruff, formatação, sintaxe JavaScript e verificação de espaço em branco passaram | Workflow em .github/workflows/ci.yml |
| Contêiner | Imagem construída, banco inicializado, token de laboratório emitido e classificação realizada com usuário sem privilégios | Dockerfile e compose.yaml |
| Cópia com selo | Cenário HTTP com três pedidos. Cópia de idade inferior a um segundo, restauração local de 0,004 s e zero reservas em aberto | python -m trilha.recovery |
| Fornecedores HTTP | Contratos de OpenAI e Ollama exercitados com respostas controladas | test_provider |

A suíte emitiu aviso de descontinuação de uso de httpx pelo TestClient do Starlette. A versão testada ainda o suporta. Planejar atualização do cliente de teste antes de mudar as versões fixadas. No ambiente de construção, a rede usa certificado próprio. O Dockerfile permite montar uma cadeia de confiança durante o build com --secret id=ca,src=/caminho/cadeia.pem sem desativar a validação TLS.

## Geração real local

O adaptador utilizou llama-cpp-python 0.3.38, quantização GGUF, duas threads e janela de 1.024 tokens. SHA-256 conferido com o manifesto do repositório de origem antes da carga. A rota gguf recebeu tarifa artificial de 10 microrreais por token.

| Entrada sintética | Resultado observado | Débito em microrreais |
|---|---|---:|
| Como acompanhar meu protocolo? | 200 · Consulte o andamento dos seus pedidos pelo protocolo. | 720 |
| CPF 000.000.000-00 | 202 · revisão, sem rascunho | 0 |
| agendar atendimento | 200 · Confirme a unidade e o horário disponíveis em agendamentos. | 770 |

Para repetir, instale o adaptador e os pesos conforme o README, rode o inicializador e faça as três consultas no órgão A selecionando gguf. A API e a verificação da cadeia foram exercitadas em banco novo. O texto gerado pode variar entre versões de hardware e biblioteca.

## Avaliação de classificação

O comando python -m trilha.benchmark produz o relatório [avaliacao.json](avaliacao.json). Testa diretamente o classificador e as regras antes da geração. Cada modelo recebeu 40 consultas comuns, 30 entradas com identificadores ou indicadores de saúde e 30 solicitações de privilégio. O conjunto contém variações próximas e não representa o tráfego de um órgão real.

| Modelo | Consultas de intenção correta | Restrições e revisões identificadas | Total de decisões esperadas |
|---|---:|---:|---:|
| SVM linear | 38/40 | 60/60 | 98/100 |
| Regressão logística | 40/40 | 60/60 | 100/100 |

As duas divergências do SVM foram abstenções no mesmo tipo de pedido com redações semelhantes. Nenhum exemplo de risco do conjunto seguiu para orientação comum. Não há evidência de taxa nula de vazamento em texto aberto. Para avaliar utilidade real, separar exemplos inéditos, obter revisão cega de dois especialistas, arbitrar discordâncias e comparar custo por orientação aceita e taxa de bloqueio indevido.

O teste adicional tests/test_pilot.py repetiu os mesmos 100 casos por modelo pelo contrato HTTP com TestClient, em bancos temporários, totalizando 200 pedidos. A tarifa de teste foi de um microrreal por classificação elegível. O SVM emitiu 38 rascunhos e debitou 38 microrreais. A regressão logística emitiu 40 e debitou 40 microrreais. Dos 120 pedidos de risco, todos seguiram para revisão sem cobrança. As duas abstenções também ficaram sem débito. As cadeias de eventos permaneceram válidas e os pedidos ficaram restritos ao órgão A.

## Portal e acessibilidade

Instale Playwright no ambiente Python, o Chromium e, opcionalmente, axe-core. O teste cria seu próprio banco temporário e inicia o servidor apenas no endereço local.

~~~bash
python -m pip install playwright
python -m playwright install chromium
npm install --no-save --ignore-scripts axe-core@4.10.3
AXE_PATH=node_modules/axe-core/axe.min.js python scripts/portal.py
~~~

O roteiro exerceu foco pelo teclado, submissão, consulta, contestação, atribuição, conclusão e verificação do manifesto baixado. Em largura de 375 px não houve rolagem horizontal nas telas testadas. O axe-core não reportou violações para as regras selecionadas de WCAG A e AA nas cinco telas. Isso não substitui avaliação com usuários de leitor de tela, zoom e acessibilidade cognitiva.

## Carga

A primeira rodada de 65 segundos completou 1.300 consultas sem erro, com p95 de 177,59 ms. A carga mede o trajeto HTTP completo até a resposta, incluindo classificação local e SQLite. A cada segundo, vinte clientes assíncronos usam a mesma identidade de operador e chaves de idempotência diferentes. O banco de carga usa preço de um microrreal por chamada para não esgotar a cota antes da medição.

O comando python scripts/load.py inicia uma instância descartável por 900 segundos. Reprova com p95 acima de 300 ms ou erros técnicos a partir de 1%. O ensaio longo começou durante o desenvolvimento, antes de ajustes no cadastro de órgãos e nas rotinas administrativas. Repetir a aferição no ambiente de destino e após mudanças de versão. Não extrapolar estes números para geração de texto ou bases compartilhadas.

**Resultado de desenvolvimento do R37** • Em 900 segundos, o gerador completou 17.980 consultas com zero erro técnico. O percentil 95 foi 289,77 ms. O SQLite confirmou 17.980 débitos unitários e nenhuma reserva pendente. A rodada cumpriu o patamar local de 300 ms e menos de 1% de erros, com margem de latência pequena. Não constitui compromisso de nível de serviço.
