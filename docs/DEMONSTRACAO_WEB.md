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

As tarifas em microrreais são ilustrativas. Não use dados reais. A chave HMAC é exclusiva da sessão; o extrato pode ser verificado apenas na mesma sessão, e não prova imutabilidade externa.

Coordenação: Rafael Marques. Colaboração técnica assistida por agentes de IA, conforme README.
