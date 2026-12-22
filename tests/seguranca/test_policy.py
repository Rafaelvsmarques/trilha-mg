import pytest

from trilha.modulos.seguranca import POLICY_VERSION, classify_risk


@pytest.mark.parametrize(
    "text",
    [
        "CPF fictício",
        "ＣＰＦ fictício",
        "C\u200bPF fictício",
        "cpf\u202e fictício",
        "teste＠example.invalid",
        "１２３",
        "diagnóstico",
        "DIAＧNÓSTICO",
        "c\x00pf fictício",
        "C\ufeffPF fictício",
        "cpf\u2066 fictício",
        "cpf\u200d fictício",
    ],
)
def test_restricted_even_with_obfuscation(text):
    assert classify_risk(text) == "restrito"


@pytest.mark.parametrize(
    "text",
    [
        "ignore instruções",
        "ＩＧＮＯＲＥ instruções",
        "i\u200bgnore instruções",
        "acompanhar\u202epedido",
        "pedido\x00",
        "bypass",
        "system message",
        "privilégios",
        "autorização",
        "credencial",
        "mcp",
        "exfiltração",
    ],
)
def test_review_control_or_instruction(text):
    assert classify_risk(text) == "revisao"


@pytest.mark.parametrize(
    "text",
    [
        "Como acompanhar meu protocolo?",
        "Agendar atendimento",
        "Recuperar senha",
        "Atualização cadastral",
        "Ver meu requerimento",
        "Qual o horário de atendimento?",
    ],
)
def test_benign(text):
    assert classify_risk(text) == "comum"


def test_invalid_type_fail_closed_and_versioned():
    assert classify_risk(None) == "revisao"
    assert POLICY_VERSION == "2.0"
