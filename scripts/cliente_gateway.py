"""Cliente demonstrativo independente: apenas loopback e dados sintéticos."""

import argparse
import json
import os
from uuid import UUID

import httpx


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--idempotency", type=UUID, required=True)
    parser.add_argument("--route", default="auto")
    parser.add_argument("--text", default="Como acompanhar meu protocolo?")
    args = parser.parse_args()
    token = os.environ.get("TRILHA_TOKEN")
    if not token or not 1 <= args.port <= 65535:
        parser.error("Defina TRILHA_TOKEN e uma porta válida.")
    with httpx.Client(
        base_url=f"http://127.0.0.1:{args.port}",
        trust_env=False,
        follow_redirects=False,
        timeout=30,
    ) as client:
        response = client.post(
            "/v2/gateway/consultas",
            headers={"Authorization": "Bearer " + token, "Idempotency-Key": str(args.idempotency)},
            json={"finalidade": "atendimento", "texto": args.text, "rota": args.route},
        )
        print(
            json.dumps(
                {"http": response.status_code, "resposta": response.json()}, ensure_ascii=False
            )
        )
        return 0 if response.is_success else 1


if __name__ == "__main__":
    raise SystemExit(main())
