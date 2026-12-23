# Demonstração pública no navegador — Trilha MG

Demonstração interativa gratuita, sem APIs ou credenciais pagas: https://rafaelvsmarques.github.io/labs/trilha-mg/ (publicação separada no portfólio).

A interface em `docs/online/` executa os modelos de classificação SVM e regressão logística a partir de vocabulário, IDF, pesos e interceptos exportados do código Python. A governança selecionada foi portada para JavaScript: quatro perfis fictícios, dois órgãos, cotas, política de modelos, idempotência, revisão, agentes de catálogo e integridade HMAC por sessão. O visitante não precisa de conta.

Nenhum dado de chamados é transmitido a um provedor de IA; dados fictícios da sessão são voláteis. O usuário pode trocar perfis demo livremente. Não representa autenticação institucional ou segurança de produção, nem substitui FastAPI/SQLite, GGUF, MCP ou os conectores do laboratório original. O GitHub Pages serve arquivos estáticos e não hospeda Python.

## Reproduzir e verificar

```bash
python -m scripts.export_web_model
node scripts/test_web_demo.mjs
python -m http.server --directory docs/online 8080
# Abrir http://127.0.0.1:8080
```

Após instalar Playwright e Chromium, `python scripts/web_portal_test.py` verifica os quatro perfis, isolamento, exportação e layout móvel. O teste Node compara 220 classificações e 110 decisões de guardrail com as referências calculadas pelo Python.

O simulador financeiro na página permite variar orçamento em reais, volume mensal e divisão entre SVM e regressão logística, calculando consumo, saldo e patamares de 50%, 80%, 90% e 100%. A projeção não executa consultas, não cria eventos e não modifica as cotas da sessão. O painel de avaliação vincula os seis roteiros do regulamento às capacidades demonstráveis e às limitações. Consulte [Roteiro da banca](AVALIACAO.md).

O teste Node também verifica os limites do simulador e 10, 50 e 100 consultas concorrentes em sessões descartáveis, com chaves distintas, orçamento reduzido, isolamento e HMAC. Os percentis são medidas locais do ensaio JavaScript, não de infraestrutura institucional.

As tarifas em microrreais são ilustrativas. Não use dados reais. A chave HMAC é exclusiva da sessão; o extrato pode ser verificado apenas na mesma sessão, e não prova imutabilidade externa.

Coordenação: Rafael Marques. Desenvolvimento e revisão com assistência de IA.


### Entrada para avaliação técnica

O painel **Avalie a solução** oferece sete ensaios reproduzíveis do motor JavaScript, com condição esperada e resultado observado. São instâncias efêmeras independentes do ambiente manual; a contagem de ensaios conformes não representa pontuação do regulamento. Veja a [matriz de avaliação](AVALIACAO.md) para evidências e lacunas.
