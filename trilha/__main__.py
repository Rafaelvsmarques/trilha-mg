"""Console local do administrador de infraestrutura."""

import argparse
import json
import os
import re
import sqlite3
from pathlib import Path

import jwt

from . import agents, finops
from .auth import demo
from .finops import ensure as ensure_finops
from .model_registry import MODELS
from .modulos.conhecimento import ensure as ensure_knowledge
from .store import ROOT, create_org, db, digest, event, init, now, one, uid, verify

p = argparse.ArgumentParser()
p.add_argument(
    "cmd",
    choices=[
        "init",
        "create",
        "unbind",
        "demo",
        "bind",
        "register",
        "close",
        "verify",
        "backup",
        "restore",
        "check",
        "check-receipts",
        "global-cap",
        "org-budget",
        "orphan-hold",
    ],
)
p.add_argument("--org", default="A")
p.add_argument("--role", choices=["gestor", "operador", "auditor", "revisor"], default="operador")
p.add_argument("--sub")
p.add_argument("--route", choices=["ollama", "openai", *MODELS])
p.add_argument("--model")
p.add_argument("--region")
p.add_argument("--price", type=int)
p.add_argument("--file", type=Path)
p.add_argument("--cap", type=int, default=1000000)
p.add_argument("--mes")
p.add_argument("--job")
p.add_argument("--evidence-ref")
p.add_argument("--confirm-offline", action="store_true")
a = p.parse_args()
o = a.org


def check(ok):
    if not ok:
        raise SystemExit("Configuração ou integridade inválida")


check(re.fullmatch(r"[A-Z][A-Z0-9_-]{0,23}", o))
if a.cmd == "init":
    init()
elif a.cmd in ["backup", "restore"]:
    check(a.file)
    src, dst = (ROOT / "app.db", a.file) if a.cmd == "backup" else (a.file, ROOT / "app.db")
    check(src.is_file() and not dst.exists())
    with sqlite3.connect(src) as c:
        c.row_factory = sqlite3.Row
        check(c.execute("pragma integrity_check").fetchone()[0] == "ok")
        check(all(verify(c, row[0]) for row in c.execute("select org from orgs")))
        with sqlite3.connect(dst) as out:
            c.backup(out)
    print("ok")
elif a.cmd == "check-receipts":
    check(a.file and a.file.is_file())
    check(finops.verify_receipt_export(json.loads(a.file.read_text()), digest))
    print("ok")
elif a.cmd == "check":
    doc = json.loads(a.file.read_text())
    assinatura = doc["manifesto"].pop("assinatura")
    check(digest([doc["manifesto"], doc["eventos"]]) == assinatura)
    print("ok")
else:
    with db() as c:
        if a.cmd == "create":
            check(not one(c, "select org from orgs where org=?", o) and 0 < a.cap <= 1000000)
            create_org(c, o, a.cap)
        elif a.cmd == "global-cap":
            check(a.mes and re.fullmatch(r"20[0-9]{2}-(0[1-9]|1[012])", a.mes))
            finops.ensure(c)
            try:
                finops.set_global_cap(c, a.mes, a.cap)
            except ValueError:
                check(False)
            # Registro administrativo global sem expor totais de outros tenants na API.
            for org_row in c.execute("select org from orgs where active").fetchall():
                event(c, org_row["org"], "console", "teto_central_configurado", mes=a.mes)
            print("ok")
        elif a.cmd == "org-budget":
            check(0 < a.cap <= finops.MAX_BUDGET)
            check(one(c, "select active from orgs where org=?", o).get("active"))
            from .store import period

            check(
                one(
                    c,
                    "select coalesce(sum(hold+cost),0) as n from jobs where org=? and month=?",
                    o,
                    period(),
                )["n"]
                <= a.cap
            )
            c.execute(
                "update orgs set cap=?,ceiling=?,version=version+1 where org=?", (a.cap, a.cap, o)
            )
            event(c, o, "console", "teto_institucional", limite=a.cap)
            print("ok")
        elif a.cmd == "orphan-hold":
            # Só para manutenção offline, após confirmar a ausência de execução
            # em todos os workers e a interrupção da chamada ao fornecedor.
            check(a.confirm_offline and a.job and a.evidence_ref)
            check(re.fullmatch(r"[A-Za-z0-9._-]{1,64}", a.evidence_ref))
            job = one(c, "select * from jobs where org=? and id=?", o, a.job)
            check(job and job["status"] == "reservado" and now() - job["created"] > 300)
            finops.ensure(c)
            c.execute(
                "update jobs set status='incerto',reason='recuperacao_offline' where org=? and id=?",
                (o, a.job),
            )
            finops.finish_attempt(c, o, a.job, "incerto")
            event(c, o, "console", "reserva_orfa", pedido=a.job, referencia=a.evidence_ref)
            print("Reserva mantida para conciliação documental")
        elif a.cmd == "unbind":
            check(a.sub)
            issuer = "demo" if demo() else os.environ["OIDC_ISSUER"]
            user = uid([issuer, a.sub])
            check(c.execute("update users set active=0 where org=? and user=?", (o, user)).rowcount)
            ensure_knowledge(c)
            c.execute("delete from knowledge_acl where org=? and actor=?", (o, user))
            event(c, o, "console", "revogar", alvo=user)
        elif a.cmd in ("demo", "bind"):
            local = a.cmd == "demo"
            if local:
                check(demo())
            else:
                check(not demo() and a.sub)
            iss = "demo" if local else os.environ["OIDC_ISSUER"]
            sub = a.sub or o + "-" + a.role
            u = uid([iss, sub])
            check(one(c, "select active from orgs where org=?", o).get("active"))
            c.execute("insert or ignore into users values(?,?,?,1,?)", (o, u, a.role, now()))
            check(
                one(c, "select role from users where org=? and user=? and active", o, u).get("role")
                == a.role
            )
            event(c, o, "console", "vinculo", alvo=u, perfil=a.role)
            if local:
                print(
                    jwt.encode(
                        dict(
                            sub=sub,
                            iss=iss,
                            aud="trilha",
                            org=o,
                            iat=now(),
                            auth_time=now(),
                            exp=now() + 3600,
                            amr=["mfa"],
                        ),
                        (ROOT / "demo.key").read_bytes(),
                        algorithm="HS256",
                    )
                )
        elif a.cmd == "register":
            check(one(c, "select active from orgs where org=?", o).get("active"))
            check(a.model and a.region and a.route and a.price and 0 < a.price <= 976)
            check(
                re.fullmatch(r"[A-Za-z0-9:/._-]{1,96}", a.model)
                and re.fullmatch(r"[A-Za-z0-9_-]{1,40}", a.region)
            )
            if a.route in MODELS:
                check(a.model == MODELS[a.route]["model"] and a.region == "local")
                # Migração aditiva para órgãos criados antes do catálogo ampliado.
                c.execute(
                    "insert or ignore into routes values(?,?,?,?,?,?,0)",
                    (o, a.route, "", "", 0, a.price),
                )
            c.execute(
                "update routes set model=?,region=?,price=?,expires=?,enabled=1 where org=? and name=?",
                (a.model, a.region, a.price, now() + 2592000, o, a.route),
            )
            c.execute("update orgs set version=version+1 where org=?", (o,))
            event(
                c,
                o,
                "console",
                "registro",
                modelo=a.model,
                regiao=a.region,
                preco=a.price,
                rota=a.route,
            )
        elif a.cmd == "close":
            check(one(c, "select active from orgs where org=?", o).get("active") and verify(c, o))
            check(not one(c, "select id from jobs where org=? and hold>0", o))
            ensure_finops(c)
            ensure_knowledge(c)
            agents.ensure(c)
            finops.preserve_closed(c, o)
            totals = {
                table: one(c, f"select count(*) as n from {table} where org=?", o)["n"]
                for table in [
                    "users",
                    "jobs",
                    "routes",
                    "finops_bindings",
                    "finops_limits",
                    "finops_job_scopes",
                    "finops_groups",
                    "finops_job_groups",
                    "finops_unit_limits",
                    "finops_attempts",
                    "agents_versions",
                    "knowledge_acl",
                    "knowledge_docs",
                    "knowledge_deleted",
                ]
            }
            for table in (
                "finops_bindings",
                "finops_limits",
                "finops_job_scopes",
                "finops_groups",
                "finops_job_groups",
                "finops_unit_limits",
                "finops_attempts",
                "agents_versions",
                "knowledge_acl",
                "knowledge_docs",
                "knowledge_deleted",
            ):
                c.execute(f"delete from {table} where org=?", (o,))
            c.execute("delete from users where org=?", (o,))
            c.execute("delete from jobs where org=?", (o,))
            c.execute("delete from routes where org=?", (o,))
            c.execute("update orgs set active=0,version=version+1 where org=?", (o,))
            event(c, o, "console", "encerrado", removidos=totals)
            print(json.dumps({"org": o, "removidos": totals}))
            print(
                "Vínculos, pedidos, rotas e conhecimento removidos logicamente. Auditoria preservada."
            )
        else:
            check(verify(c, o))
            print("ok")
