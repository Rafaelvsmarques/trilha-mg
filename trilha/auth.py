import os

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer

from .modulos.identidade import ROLES, validate_claims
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
        validated = validate_claims(claims, now())
        o = validated.tenant
        u = uid([issuer, validated.subject])
    except (jwt.PyJWTError, ValueError, KeyError, TypeError, OSError, OverflowError):
        raise HTTPException(401, "Sessão inválida") from None
    with db(False) as c:
        r = one(
            c,
            "select role from users join orgs using(org) where org=? and user=? and users.active and orgs.active",
            o,
            u,
        )
    require(r and r["role"] in ROLES)
    return o, u, r["role"], validated.mfa_recent


def allow(a, *roles):
    require(a[2] in roles)
    if a[2] == "gestor" and not a[3]:
        with db() as c:
            event(c, *a[:2], "mfa_ausente")
        require(False)


def current_actor(c, a):
    """Confere vínculo e perfil no mesmo snapshot dos dados protegidos."""
    if not c.in_transaction:
        c.execute("begin")
    r = one(
        c,
        "select role from users join orgs using(org) where org=? and user=? and users.active and orgs.active",
        a[0],
        a[1],
    )
    return bool(r and r["role"] == a[2] and a[2] in ROLES)


def require_current_actor(c, a):
    require(current_actor(c, a))
