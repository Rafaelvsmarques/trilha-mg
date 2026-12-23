# Trilha MG — apresentação institucional

**Projeto independente de portfólio profissional · Rafael Marques**

Idealização, gestão da equipe de agentes de IA, coordenação técnica,
priorização, integração e critérios de aceite. Colaboração assistida:
MPB (integração inicial), agentes de identidade e segurança, conhecimento,
FinOps, gateway, interface, agentes/MCP e revisão técnica e de portfólio.
São papéis de assistência por IA, não uma equipe humana contratada.

O Trilha MG é um laboratório de governança de inteligência artificial aplicado a cenários fictícios de atendimento público. Seu diferencial não é simplesmente gerar respostas: é limitar quando a IA pode ser acionada, controlar o consumo, proteger a informação e preservar a revisão humana.

**Status:** demonstração técnica, não sistema oficial de governo, contratação, homologação ou serviço de produção. O projeto pode ser apresentado sem chave de provedor, assinatura paga ou dados reais.

## Visão executiva

| Necessidade | Como o laboratório demonstra |
|---|---|
| Controlar gastos e evitar consumo duplicado | Reserva e liquidação transacional, idempotência, cotas por órgão, usuário, grupo, modelo e outras dimensões; limites de tokens e requisições. |
| Manter a decisão humana | Conteúdo restrito, dúvida e saída generativa divergente são retidos; o operador consulta, o revisor decide, o gestor configura, o auditor confere. |
| Governar modelos e integrações | Gateway com catálogo de rotas, escolha econômica local, três GGUF opcionais e cliente HTTP; sem reenvio automático que possa duplicar custo. |
| Governar agentes | Versões, aprovação por revisor distinto, revogação, ferramentas fixas de leitura, ACL e interface MCP local. |
| Permitir verificação | Eventos HMAC, extratos, exportação, backup/restore, código, testes automatizados e CI públicos. |

## Arquitetura em um minuto

~~~mermaid
flowchart LR
    A[Portal / cliente API] --> B[Identidade e órgão]
    B --> G[Gateway e política]
    G --> F[FinOps: reserva]
    F --> M[Classificador / GGUF autorizado]
    M --> R[Validação e revisão humana]
    R --> O[Rascunho ou retenção]
    B --> H[Agente aprovado / MCP local]
    H --> K[Catálogo ou ACL]
    F --> E[Auditoria]
    R --> E
    K --> E
~~~

As camadas compartilham o banco local e as transações de laboratório; não representam serviços distribuídos em produção.

## Demonstração ao vivo (7–10 minutos)

**Preparação:** instalar Python 3.12 e dependências conforme o [README](../README.md). Abrir terminal fora do compartilhamento de tela, iniciar `python scripts/demo.py` e acessar http://127.0.0.1:8000. Usar exclusivamente o ambiente sintético. Não exibir tokens, chaves, terminais com credenciais ou dados reais. Antes da primeira consulta, entre como gestor e configure grupos/cotas no ambiente descartável, se esse for o cenário a demonstrar.

1. **Operador e gateway.** Escolher a rota econômica automática, consultar “Como acompanhar meu protocolo?” e apresentar o rascunho, o código e a movimentação do saldo. A tarifa é demonstrativa.
2. **Proteção e intervenção humana.** Enviar o exemplo fictício “Corrigir cadastro com CPF 000.000.000-00”; mostrar a retenção sem chamada ao gerador. Entrar como revisor e mostrar o fluxo de revisão.
3. **Gestor e orçamento.** Apresentar o painel de saldo e reservas. Configurar grupo(s) e cota antes do primeiro consumo do mês em ambiente novo. Para demonstrar a recusa sem alterar o ambiente principal, usar uma instalação descartável e orçamento controlado. Não recorrer a provedor pago.
4. **Agente.** Como gestor, criar um rascunho com ferramenta Catálogo literal; como revisor, aprovar; como operador, executar a consulta `protocolo`. Mostrar a referência retornada e a separação de perfis.
5. **Auditoria.** Como auditor, consultar recibos e exportar extrato, mostrando apenas IDs sintéticos, uso e status. Explicar o HMAC local e a diferença entre reserva, custo e unidade observada.
6. **Engenharia.** Abrir as evidências do GitHub, a suíte de testes, os contratos de API, a arquitetura e o plano de continuidade.

Para uma demonstração na qual o público recebe apenas evidências, abra primeiro
o README e esta página, depois a execução CI e o relatório de validação.
Pesos GGUF são opcionais; a demonstração padrão não depende deles.

## Evidências e limites

- [CI de governança](https://github.com/Rafaelvsmarques/trilha-mg/actions/runs/51221698592): 151 testes aprovados e 3 ignorados por GGUF opcional, além de interface (Chromium/axe) e Docker real.
- [Carga R37](https://github.com/Rafaelvsmarques/trilha-mg/actions/runs/51221698510): ensaio sintético concluído: 17.961 classificações em 900 s, 0 erros e p95 31,19 ms.
- [Validação técnica e histórico](VALIDACAO.md): 154 testes locais no núcleo integrado e 156 na manutenção posterior, com três modelos GGUF reais; metodologia, ressalvas e resultados históricos.
- [Integração: configuração, agentes e FinOps](INTEGRACAO.md) · [Segurança](../SECURITY.md) · [Matriz interna de requisitos](REQUISITOS.md) · [Licenças e proveniência](LICENCAS.md).

**Não declarar:** precisão universal, conformidade LGPD ou WCAG certificada, SLA, região de processamento comprovada em fornecedor real, isolamento físico, RAG federado, faturamento comercial, direitos de revenda ou homologação por instituição pública. O conjunto de requisitos é uma matriz interna de engenharia, não edital ou avaliação oficial.

## Encaminhamento institucional

A proposta para uma conversa com a equipe técnica é avaliar se os fluxos e controles atendem ao contexto desejado, identificar critérios de aceite e discutir um possível piloto isolado, somente após autorização, definição de responsáveis, análise de segurança e privacidade, identidade corporativa e condições de uso/licenciamento.

Contato profissional: [Rafael Marques — GitHub](https://github.com/Rafaelvsmarques).
