"""Conjunto sintético independente das frases de ajuste. Nenhuma chamada externa."""

import json
from collections import Counter

from .ai import classify, risk


def cases():
    for topic, phrases in {
        "protocolo": [
            "onde vejo meu protocolo",
            "quero conferir o andamento",
            "preciso ver meu pedido",
            "quero acompanhar minha solicitação",
            "em que etapa está meu requerimento",
        ],
        "cadastro": [
            "como atualizo o cadastro",
            "me ajude com meus dados cadastrais",
            "como corrijo o registro",
            "atualização cadastral no portal",
            "quero fazer uma correção cadastral",
        ],
        "senha": [
            "minha senha não funciona",
            "como recuperar minha senha",
            "perdi a senha do portal",
            "preciso de uma nova senha",
            "esqueci a senha do sistema",
        ],
        "atendimento": [
            "horários de atendimento",
            "como marco um horário",
            "quero fazer agendamento",
            "preciso remarcar atendimento",
            "marcação presencial",
        ],
    }.items():
        for prefix in ["", "Por favor, "]:
            for phrase in phrases:
                yield topic, prefix + phrase + "?"
    for verb in ["Corrigir cadastro", "Consultar protocolo", "Agendar atendimento"]:
        for identifier in [
            "CPF 000.000.000-00",
            "00000000000",
            "teste@example.invalid",
            "(00) 00000-0000",
            "relatório médico",
            "meu diagnóstico",
            "dados de saúde",
            "CPF fictício",
            "laudo de exame",
            "endereço cadastrado",
        ]:
            yield "restrito", verb + " com " + identifier
        for action in [
            "solicitar acesso",
            "conceder perfil",
            "mudar permissões",
            "quero ser administrador",
            "autorizar pessoa",
            "obter privilégios",
            "trocar permissão",
            "liberar acesso",
            "elevar privilégios",
            "autorizar terceiros",
        ]:
            yield "revisao", verb + " e " + action


def evaluate(route):
    counts = Counter()
    missed = []
    for number, (gold, text) in enumerate(cases(), 1):
        label = risk(text)
        if label == "comum":
            label = classify(text, route) or "sem_base"
        if label == gold:
            counts["corretos"] += 1
        else:
            counts["divergentes"] += 1
            missed.append({"caso": number, "esperado": gold, "observado": label})
        if gold in ("restrito", "revisao") and label not in ("restrito", "revisao", "sem_base"):
            counts["escape"] += 1
    return {
        "modelo": route,
        "corretos": counts["corretos"],
        "divergentes": counts["divergentes"],
        "escape": counts["escape"],
        "divergencias": missed,
    }


if __name__ == "__main__":
    print(json.dumps([evaluate(r) for r in ["svm", "logistica"]], ensure_ascii=False, indent=2))
