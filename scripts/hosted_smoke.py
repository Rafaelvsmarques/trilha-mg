"""Hosted mode smoke test, in a new throwaway database."""

import os
import secrets
import tempfile
from uuid import uuid4

from fastapi.testclient import TestClient


def main():
    with tempfile.TemporaryDirectory() as root:
        os.environ.update(TRILHA_DIR=root, TRILHA_HOSTED_ACCESS_KEY=secrets.token_urlsafe(40))
        from trilha.hosted import create_app

        with TestClient(create_app()) as client:
            assert client.get("/health").json() == {"ok": True}
            assert client.get("/v1/painel").status_code == 401
            assert (
                client.post(
                    "/lab/sessao",
                    json={"chave": "x" * 40, "org": "A", "perfil": "operador"},
                ).status_code
                == 401
            )
            for org in ("A", "B"):
                for role in ("operador", "revisor", "gestor", "auditor"):
                    response = client.post(
                        "/lab/sessao",
                        json={
                            "chave": os.environ["TRILHA_HOSTED_ACCESS_KEY"],
                            "org": org,
                            "perfil": role,
                        },
                    )
                    assert response.status_code == 200
                    auth = {"Authorization": "Bearer " + response.json()["token"]}
                    panel = client.get("/v1/painel", headers=auth).json()
                    assert panel["org"] == org and panel["perfil"] == role
                    assert {route["name"] for route in panel["rotas"]} <= {"svm", "logistica"}
                    if role == "operador":
                        answer = client.post(
                            "/v1/consultas",
                            headers={**auth, "Idempotency-Key": str(uuid4())},
                            json={
                                "finalidade": "atendimento",
                                "texto": "Como acompanhar meu protocolo?",
                                "rota": "svm",
                            },
                        )
                        assert answer.status_code in (200, 202), answer.status_code
            assert client.get("/acesso").status_code == 200
            assert client.get("/acesso.js").status_code == 200
    print("Laboratório hospedado: saúde, acesso protegido, classificação e oito vínculos OK")


if __name__ == "__main__":
    main()
