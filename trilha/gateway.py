"""Configuração administrativa de um gateway corporativo compatível com /v1."""

import os
from urllib.parse import urlsplit


def endpoint():
    """Retorna URL e chave; uma configuração inválida nunca usa o provedor direto."""
    raw = os.getenv("TRILHA_GATEWAY_URL")
    if raw is None:
        return "https://api.openai.com/v1", os.environ["OPENAI_API_KEY"]
    url = urlsplit(raw)
    if (
        url.scheme not in {"https", "http"}
        or not url.hostname
        or url.username is not None
        or url.password is not None
        or url.query
        or url.fragment
        or url.path.rstrip("/") != "/v1"
        or any(ch.isspace() for ch in raw)
        or (url.scheme == "http" and url.hostname not in {"127.0.0.1", "::1", "localhost"})
    ):
        raise ValueError("Gateway inválido: use HTTPS ou HTTP local, com caminho /v1")
    key = os.getenv("TRILHA_GATEWAY_KEY", "")
    if not key or any(ch.isspace() for ch in key):
        raise ValueError("Credencial própria do gateway obrigatória")
    return raw.rstrip("/"), key
