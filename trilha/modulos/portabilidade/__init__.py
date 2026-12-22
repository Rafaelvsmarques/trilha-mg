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


MAX_RECORDS = 1000


def _rows(c, sql, org):
    cursor = c.execute(sql, (org, MAX_RECORDS + 1))
    columns = [x[0] for x in cursor.description]
    items = [dict(zip(columns, row, strict=True)) for row in cursor]
    if len(items) > MAX_RECORDS:
        from trilha.modulos.conhecimento import KnowledgeError

        raise KnowledgeError(429)
    return items


def export_tenant(c, org, actor):
    """Retrato limitado, sem credenciais, relatos, respostas, fingerprints ou conteúdo de eventos."""
    records = export_documents(c, org, actor)["data"]["documents"]
    config = _rows(c, "select org,cap,version,active,ceiling from orgs where org=? limit ?", org)
    routes = _rows(
        c,
        """select name,model,region,expires,price,enabled from routes
        where org=? order by name limit ?""",
        org,
    )
    jobs = _rows(
        c,
        """select id,route,model,policy,month,status,reason,created,hold,cost,price,units,revision
        from jobs where org=? order by created,id limit ?""",
        org,
    )
    events = _rows(
        c,
        """select id,json_extract(body,'$.action') as action,json_extract(body,'$.utc') as utc
        from events where org=? order by id limit ?""",
        org,
    )
    data = {
        "schema": "trilha-tenant-v1",
        "org": org,
        "configuration": config,
        "routes": routes,
        "jobs": jobs,
        "events": events,
        "documents": records,
    }
    return {
        "data": data,
        "manifest": {
            "counts": {
                name: len(data[name])
                for name in ("configuration", "routes", "jobs", "events", "documents")
            },
            "sha256": _sha(data),
        },
    }


def verify_tenant(bundle):
    try:
        data, manifest = bundle["data"], bundle["manifest"]
        names = ("configuration", "routes", "jobs", "events", "documents")
        return (
            data["schema"] == "trilha-tenant-v1"
            and all(isinstance(data[name], list) for name in names)
            and manifest["counts"] == {name: len(data[name]) for name in names}
            and hmac.compare_digest(manifest["sha256"], _sha(data))
        )
    except (KeyError, TypeError, ValueError):
        return False
