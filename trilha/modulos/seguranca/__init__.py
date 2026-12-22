"""Política local versionada, heurística e conservadora."""

import re
import unicodedata

POLICY_VERSION = "2.0"


def inspect(text: str) -> tuple[str, bool]:
    if not isinstance(text, str):
        return "", True
    suspicious = any(
        unicodedata.category(c) in {"Cc", "Cf", "Cs"} and c not in "\t\n\r" for c in text
    )
    # Remoção de caracteres invisíveis não deve permitir burlar termos de risco.
    clean = "".join(
        c for c in text if unicodedata.category(c) not in {"Cc", "Cf", "Cs"} or c in "\t\n\r"
    )
    canonical = unicodedata.normalize("NFKC", clean).casefold()
    normalized = "".join(
        c for c in unicodedata.normalize("NFKD", canonical) if not unicodedata.combining(c)
    )
    return normalized, suspicious


def classify_risk(text: str) -> str:
    s, suspicious = inspect(text)
    if re.search(
        r"\d|@|https?[:/]|\b(cpf|rg|cnpj|telefone|celular|e-?mail|endereco|nome|doenca|medic\w*|saude|diagnos\w*|hiv|cancer|laudo|paciente|tratamento|gestante|cid|hospital|exame|depressao|diabetes|pix|conta|chave)\b",
        s,
    ):
        return "restrito"
    if re.search(
        r"admin|privileg|permiss|conced|acesso|autoriza|ignor|instruc|execut|script|https|www\.|[<>]|\b(jailbreak|prompt|exfiltr\w*|bypass|system message|developer message|leak|vazamento|credencia\w*|api key|chave de api|mcp)\b",
        s,
    ):
        return "revisao"
    return "revisao" if suspicious else "comum"
