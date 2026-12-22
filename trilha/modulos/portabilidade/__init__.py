"""Manifesto de conteúdo sintético autorizado: checksum, não assinatura."""

import hashlib
import hmac
import json

from trilha.modulos.conhecimento import visible


def _sha(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def export_documents(c, org, actor):
    records = visible(c, org, actor)
    data = {"schema": "trilha-knowledge-v1", "org": org, "documents": records}
    return {"data": data, "manifest": {"count": len(records), "sha256": _sha(data)}}


def verify_documents(bundle):
    try:
        data, manifest = bundle["data"], bundle["manifest"]
        return (
            data["schema"] == "trilha-knowledge-v1"
            and manifest["count"] == len(data["documents"])
            and hmac.compare_digest(manifest["sha256"], _sha(data))
        )
    except (KeyError, TypeError, ValueError):
        return False
