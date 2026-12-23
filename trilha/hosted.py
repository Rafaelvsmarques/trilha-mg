"""Hosted synthetic lab: private access key, short-lived tokens, no paid AI routes."""

import hmac
import os
from pathlib import Path
from typing import Literal

import jwt
import uvicorn
from fastapi import HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

ROLES = ("operador", "revisor", "gestor", "auditor")


class Access(BaseModel):
    model_config = ConfigDict(extra="forbid")
    chave: str = Field(min_length=32, max_length=256)
    org: Literal["A", "B"]
    perfil: Literal["operador", "revisor", "gestor", "auditor"]


def create_app():
    # Do not enable this entry point in the institutional deployment.
    key = os.environ.get("TRILHA_HOSTED_ACCESS_KEY", "")
    if len(key) < 32 or os.getenv("OIDC_ISSUER"):
        raise RuntimeError("Configuração de laboratório hospedado inválida.")
    os.environ["TRILHA_DEMO"] = "1"
    for name in ("OPENAI_API_KEY", "OLLAMA_URL", "GGUF_PATH"):
        os.environ.pop(name, None)

    from .api import app
    from .store import ROOT, db, event, init, now, uid

    if not (ROOT / "app.db").exists():
        init()
    with db() as c:
        for org in ("A", "B"):
            for role in ROLES:
                sub = f"hosted-{org}-{role}"
                actor = uid(["demo", sub])
                changed = c.execute(
                    "insert or ignore into users values(?,?,?,1,?)",
                    (org, actor, role, now()),
                ).rowcount
                if changed:
                    event(c, org, "console", "vinculo_laboratorio", alvo=actor, perfil=role)
        # Disable paid and external routes, even if an older lab state exists.
        c.execute("update routes set enabled=0 where name not in ('svm','logistica')")

    @app.get("/acesso", include_in_schema=False)
    def access_page():
        return FileResponse(
            Path(__file__).with_name("hosted.html"),
            headers={
                "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; "
                "base-uri 'none'; form-action 'self'",
            },
        )

    @app.get("/acesso.js", include_in_schema=False)
    def access_js():
        return FileResponse(Path(__file__).with_name("hosted.js"))

    @app.post("/lab/sessao", include_in_schema=False)
    def access_session(data: Access):
        # The access key is posted in a JSON body, never in URLs or logs.
        if not hmac.compare_digest(data.chave.encode(), key.encode()):
            raise HTTPException(401, "Acesso não autorizado")
        stamp = now()
        token = jwt.encode(
            {
                "sub": f"hosted-{data.org}-{data.perfil}",
                "iss": "demo",
                "aud": "trilha",
                "org": data.org,
                "iat": stamp,
                "auth_time": stamp,
                "exp": stamp + 900,
                "amr": ["mfa"],
            },
            (ROOT / "demo.key").read_bytes(),
            algorithm="HS256",
        )
        return {"token": token, "expira_em_segundos": 900}

    return app


def main():
    uvicorn.run(create_app(), host="0.0.0.0", port=int(os.getenv("PORT", "8000")), access_log=False)


if __name__ == "__main__":
    main()
