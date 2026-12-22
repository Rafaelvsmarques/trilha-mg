"""Contrato local de claims após validação criptográfica do JWT."""

import re
from dataclasses import dataclass

TENANT = re.compile(r"[A-Z][A-Z0-9_-]{0,23}")
ROLES = frozenset({"operador", "revisor", "gestor", "auditor"})


@dataclass(frozen=True)
class Claims:
    tenant: str
    subject: str
    mfa_recent: bool


def validate_claims(raw: dict, now: int) -> Claims:
    """Rejeita claims ambíguas; amr não cria vínculo ou perfil."""
    tenant, subject = raw.get("org"), raw.get("sub")
    if not isinstance(tenant, str) or not TENANT.fullmatch(tenant):
        raise ValueError("Tenant inválido")
    if (
        not isinstance(subject, str)
        or not subject.strip()
        or len(subject) > 256
        or any(ord(c) < 32 or ord(c) == 127 for c in subject)
    ):
        raise ValueError("Identidade inválida")
    iat, exp = raw.get("iat"), raw.get("exp")
    if type(iat) is not int or type(exp) is not int or not 0 < iat <= now < exp:
        raise ValueError("Validade inválida")
    amr, auth_time = raw.get("amr"), raw.get("auth_time")
    mfa = (
        isinstance(amr, list)
        and all(isinstance(method, str) for method in amr)
        and "mfa" in amr
        and type(auth_time) is int
        and 0 < auth_time <= iat
        and 0 <= now - auth_time < 900
    )
    return Claims(tenant, subject, mfa)
