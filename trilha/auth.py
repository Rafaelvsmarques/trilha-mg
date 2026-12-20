import os

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer

from .store import ROOT, db, event, now, one, uid


def require(ok, code=403):
    if not ok:
        raise HTTPException(code, "Operação indisponível ou não autorizada")


def demo():
    return os.getenv("TRILHA_DEMO") == "1" and not os.getenv("OIDC_ISSUER")


def identity(token=Depends(HTTPBearer(auto_error=False))):
    require(token, 401)
    try:
        local = demo()
        issuer = "demo" if local else os.environ["OIDC_ISSUER"]
        key = (
            (ROOT / "demo.key").read_bytes()
            if local
            else os.environ["OIDC_PUBLIC_KEY"].replace("\\n", "\n")
        )
        claims = jwt.decode(
            token.credentials,
            key,
            algorithms=["HS256" if local else "RS256"],
            audience="trilha" if local else os.environ["OIDC_AUDIENCE"],
            issuer=issuer,
            options={"require": ["sub", "exp", "iat", "org"]},
        )
        o = claims["org"]
        u = uid([issuer, claims["sub"]])
        if not isinstance(o, str):
            raise ValueError()
    except (jwt.PyJWTError, ValueError, KeyError, TypeError, OSError, OverflowError):
        raise HTTPException(401, "Sessão inválida") from None
    with db(False) as c:
        r = one(
            c,
            "select role from users join orgs using(org) where org=? and user=? and users.active and orgs.active",
            o,
            u,
        )
    require(r)
    return (
        o,
        u,
        r["role"],
        isinstance(claims.get("amr"), list)
        and "mfa" in claims["amr"]
        and type(claims.get("auth_time")) is int
        and now() - claims.get("auth_time", 0) < 900
        and 0 < claims.get("auth_time", 0) <= now(),
    )


def allow(a, *roles):
    require(a[2] in roles)
    if a[2] == "gestor" and not a[3]:
        with db() as c:
            event(c, *a[:2], "mfa_ausente")
        require(False)
