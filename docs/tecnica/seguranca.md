# Política de proteção (A04)

Política heurística 2.0: normalização Unicode NFKC/NFKD, remoção de controles invisíveis antes da identificação de termos restritos, revisão para caracteres de controle/formatação suspeitos mesmo sem termo reconhecido. Não armazena texto bruto na trilha. A saída generativa só é permitida quando coincide literalmente com o catálogo e passa a política; caso contrário revisão humana. A tarifa laboratorial já medida permanece registrada.

Teste unitário usa textos sintéticos benignos, restritos e obfuscados; não representa DLP completa. Não há verificação semântica universal nem proteção contra todas as técnicas de injeção, nem comprovação de ausência de dados pessoais. A auditoria encadeada via HMAC é local, requer chave protegida e não equivale a armazenamento externo inviolável. Revisão e gestão de chaves/retorno de incidentes institucional ainda são necessárias.
