"""Ponte MCP stdio restrita a um servidor Trilha local e a agentes já aprovados."""

import json
import os
import sys
from uuid import UUID

import httpx

VERSION = "2025-06-18"
MAX_LINE = 16384
SCHEMA = {
    "name": "trilha_agente_executar",
    "description": "Consulta agente aprovado do órgão da sessão, somente leitura sintética.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "agente": {"type": "string", "format": "uuid"},
            "versao": {"type": "integer", "minimum": 1},
            "consulta": {"type": "string", "minLength": 1, "maxLength": 300},
        },
        "required": ["agente", "versao", "consulta"],
        "additionalProperties": False,
    },
}


def error(code, message):
    return {"error": {"code": code, "message": message}}


def call(args, client):
    if not isinstance(args, dict) or set(args) != {"agente", "versao", "consulta"}:
        raise ValueError()
    agent = str(UUID(args["agente"]))
    version, query = args["versao"], args["consulta"]
    if (
        type(version) is not int
        or version <= 0
        or type(query) is not str
        or not 1 <= len(query) <= 300
    ):
        raise ValueError()
    response = client.post(
        f"/v2/agentes/{agent}/{version}/executar",
        json={"consulta": query},
    )
    if not response.is_success:
        return {
            "content": [{"type": "text", "text": "Operação indisponível ou não autorizada"}],
            "isError": True,
        }
    return {
        "content": [{"type": "text", "text": json.dumps(response.json(), ensure_ascii=False)}],
        "isError": False,
    }


def dispatch(message, client, state):
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
        return {"jsonrpc": "2.0", "id": None, **error(-32600, "Requisição inválida")}
    ident = message.get("id")
    if ident is not None and type(ident) not in (int, str):
        return {"jsonrpc": "2.0", "id": None, **error(-32600, "Identificador inválido")}
    method = message.get("method")
    params = message.get("params", {})
    if "id" not in message:
        if method == "notifications/initialized" and state.get("handshake"):
            state["initialized"] = True
        return None
    try:
        if method == "initialize":
            state.update(handshake=True, initialized=False)
            result = {
                "protocolVersion": VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "trilha-mg", "version": "2.0.0"},
            }
        elif method == "ping":
            result = {}
        elif not state.get("initialized"):
            return {"jsonrpc": "2.0", "id": ident, **error(-32002, "Inicialização necessária")}
        elif method == "tools/list":
            result = {"tools": [SCHEMA]}
        elif method == "tools/call":
            if not isinstance(params, dict) or params.get("name") != SCHEMA["name"]:
                raise ValueError()
            result = call(params.get("arguments"), client)
        else:
            return {"jsonrpc": "2.0", "id": ident, **error(-32601, "Método não suportado")}
        return {"jsonrpc": "2.0", "id": ident, "result": result}
    except (ValueError, TypeError, AttributeError, KeyError):
        return {"jsonrpc": "2.0", "id": ident, **error(-32602, "Parâmetros inválidos")}
    except httpx.HTTPError:
        return {"jsonrpc": "2.0", "id": ident, **error(-32000, "Servidor local indisponível")}


def serve(stream, output, client):
    state = {}
    while line := stream.readline(MAX_LINE + 1):
        if len(line) > MAX_LINE:
            # Encerrar em mensagem sobredimensionada; nunca tentar fragmentos como novos pedidos.
            break
        try:
            result = dispatch(json.loads(line), client, state)
        except (UnicodeDecodeError, json.JSONDecodeError):
            result = {"jsonrpc": "2.0", "id": None, **error(-32700, "JSON inválido")}
        if result is not None:
            output.write(json.dumps(result, ensure_ascii=False) + "\n")
            output.flush()


def main():
    token = os.environ.get("TRILHA_MCP_TOKEN")
    if not token:
        raise SystemExit("Defina TRILHA_MCP_TOKEN para uma sessão autorizada.")
    port = int(os.environ.get("TRILHA_MCP_PORT", "8000"))
    if not 1 <= port <= 65535:
        raise SystemExit("Porta inválida")
    # URL fixa loopback, sem redirecionamento ou proxy: token não sai para servidor arbitrário.
    with httpx.Client(
        base_url=f"http://127.0.0.1:{port}",
        headers={"Authorization": "Bearer " + token},
        timeout=15,
        trust_env=False,
        follow_redirects=False,
    ) as client:
        serve(sys.stdin.buffer, sys.stdout, client)


if __name__ == "__main__":
    main()
