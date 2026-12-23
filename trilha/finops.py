"""Cotas mensais complementares, vinculadas pelo gestor e aplicadas na transação de reserva.

A dimensão organizacional continua sendo aplicada pelo núcleo. Não permite que o
operador escolha arbitrariamente um projeto ou grupo para contornar a política.
"""

import os

from .model_registry import GENERATIVE
from .store import one, rows

DIMENSIONS = ("contrato", "centro_custo", "projeto", "grupo", "aplicacao")
SCOPES = ("usuario", "modelo", *DIMENSIONS)


def ensure(c):
    # DDL idempotente dentro da transação do chamador; não altera tabelas existentes.
    c.execute("""create table if not exists finops_bindings (
        org text not null, actor text not null, dimension text not null, scope text not null,
        primary key(org,actor,dimension))""")
    c.execute("""create table if not exists finops_limits (
        org text not null, dimension text not null, scope text not null,
        cap integer not null check(cap>0), primary key(org,dimension,scope))""")
    c.execute("""create table if not exists finops_job_scopes (
        org text not null, job text not null, dimension text not null, scope text not null,
        primary key(org,job,dimension))""")
    c.execute("""create index if not exists finops_scope_idx
        on finops_job_scopes(org,dimension,scope,job)""")
    ensure_v2(c)


def scopes(c, org, actor, model):
    return {
        "usuario": actor,
        "modelo": model,
        **{
            r["dimension"]: r["scope"]
            for r in rows(
                c, "select dimension,scope from finops_bindings where org=? and actor=?", org, actor
            )
        },
    }


def usage(c, org, month, dimension, scope):
    # Usuário/modelo incluem os pedidos legados; dimensões novas usam a foto histórica.
    if dimension in ("usuario", "modelo"):
        column = "actor" if dimension == "usuario" else "route"
        return one(
            c,
            f"""select coalesce(sum(hold+cost),0) n from jobs
            where org=? and month=? and {column}=?""",
            org,
            month,
            scope,
        )["n"]
    if dimension == "grupo":
        return one(
            c,
            """select coalesce(sum(j.hold+j.cost),0) n from jobs j
            where j.org=? and j.month=? and (
                exists(select 1 from finops_job_scopes s where s.org=j.org and s.job=j.id
                    and s.dimension='grupo' and s.scope=?)
                or exists(select 1 from finops_job_groups g where g.org=j.org and g.job=j.id
                    and g.scope=?))""",
            org,
            month,
            scope,
            scope,
        )["n"]
    return one(
        c,
        """select coalesce(sum(j.hold+j.cost),0) n
        from finops_job_scopes s join jobs j on j.id=s.job and j.org=s.org
        where s.org=? and j.month=? and s.dimension=? and s.scope=?""",
        org,
        month,
        dimension,
        scope,
    )["n"]


def assess(c, org, month, dimensions, reservation):
    limits = {
        (r["dimension"], r["scope"]): r["cap"]
        for r in rows(c, "select dimension,scope,cap from finops_limits where org=?", org)
    }
    # Uma dimensão com escopo configurado passa a ter vínculo obrigatório.
    required = {d for d, _ in limits if d in DIMENSIONS}
    denied = [dict(dimension=d, scope=None) for d in sorted(required - dimensions.keys())]
    alerts = []
    for dimension, scope in dimensions.items():
        cap = limits.get((dimension, scope))
        if cap is None:
            # Se o gestor instituiu limites nessa dimensão, todos os escopos usados precisam de cota.
            if dimension in required:
                denied.append(dict(dimension=dimension, scope=scope))
            continue
        before = usage(c, org, month, dimension, scope)
        if before + reservation > cap:
            denied.append(dict(dimension=dimension, scope=scope))
        for threshold in (50, 80, 90, 100):
            if before * 100 < cap * threshold <= (before + reservation) * 100:
                alerts.append(dict(dimension=dimension, scope=scope, percentual=threshold))
    return denied, alerts


def snapshot(c, org, job, dimensions):
    c.executemany(
        "insert into finops_job_scopes values(?,?,?,?)",
        [(org, job, dimension, scope) for dimension, scope in dimensions.items()],
    )


def overview(c, org, month):
    limits = rows(
        c,
        """select dimension,scope,cap from finops_limits
        where org=? order by dimension,scope""",
        org,
    )
    for limit in limits:
        amount = usage(c, org, month, limit["dimension"], limit["scope"])
        limit.update(consumo=amount, saldo=max(0, limit["cap"] - amount))
    return limits


# Extensão multidimensional: tabelas aditivas; jobs permanece o razão monetário.
MAX_BUDGET = 10**12
UNITS = ("requisicao", "token")


def ensure_v2(c):
    c.execute("""create table if not exists finops_groups(
        org text not null, actor text not null, scope text not null,
        primary key(org,actor,scope))""")
    c.execute("""create table if not exists finops_job_groups(
        org text not null, job text not null, scope text not null,
        primary key(org,job,scope))""")
    c.execute("""create index if not exists finops_job_group_idx
        on finops_job_groups(org,scope,job)""")
    c.execute("""create table if not exists finops_unit_limits(
        org text not null, dimension text not null, scope text not null,
        unit text not null check(unit in ('requisicao','token')),
        cap integer not null check(cap>0), primary key(org,dimension,scope,unit))""")
    c.execute("""create table if not exists finops_global_caps(
        month text primary key, cap integer not null check(cap>0))""")
    c.execute("""create table if not exists finops_closed_usage(
        org text not null, month text not null, amount integer not null,
        primary key(org,month))""")
    c.execute("""create table if not exists finops_attempts(
        org text not null, job text not null, route text not null,
        model text not null, region text not null, policy integer not null,
        month text not null, price integer not null, currency text not null,
        reserved_units integer not null, unit text not null,
        observed_units integer, accounted_units integer, outcome text not null,
        input_tokens integer, output_tokens integer,
        primary key(org,job))""")


def groups(c, org, actor, dimensions):
    extra = rows(c, "select scope from finops_groups where org=? and actor=?", org, actor)
    return sorted(
        {r["scope"] for r in extra} | ({dimensions["grupo"]} if "grupo" in dimensions else set())
    )


def matches(c, org, actor, dimensions):
    return [(d, s) for d, s in dimensions.items() if d != "grupo"] + [
        ("grupo", g) for g in groups(c, org, actor, dimensions)
    ]


def set_groups(c, org, actor, values):
    if not values or len(values) != len(set(values)) or len(values) > 20:
        raise ValueError("Grupos inválidos")
    c.execute("delete from finops_groups where org=? and actor=?", (org, actor))
    c.executemany("insert into finops_groups values(?,?,?)", [(org, actor, g) for g in values])


def total_global(c, month):
    return one(
        c,
        """select (select coalesce(sum(hold+cost),0) from jobs where month=?)
        +(select coalesce(sum(amount),0) from finops_closed_usage where month=?) as n""",
        month,
        month,
    )["n"]


def set_global_cap(c, month, cap):
    if type(cap) is not int or not 0 < cap <= MAX_BUDGET or total_global(c, month) > cap:
        raise ValueError("Teto central inválido ou inferior ao consumo")
    c.execute(
        """insert into finops_global_caps values(?,?)
        on conflict(month) do update set cap=excluded.cap""",
        (month, cap),
    )


def preserve_closed(c, org):
    # Não reabre saldo central quando um órgão encerra o vínculo.
    c.execute(
        """insert into finops_closed_usage(org,month,amount)
        select org,month,sum(cost) from jobs where org=? group by org,month""",
        (org,),
    )


def unit_usage(c, org, month, dimension, scope, unit):
    # Uso legado: unidades de classificação nunca são tokens; reservas em trânsito
    # são contabilizadas pelo máximo, inclusive quando o consumo real é desconhecido.
    if dimension in ("usuario", "modelo"):
        column = "actor" if dimension == "usuario" else "route"
        clause = f"j.{column}=?"
        args = (scope,)
    elif dimension == "grupo":
        clause = """(exists(select 1 from finops_job_scopes s where s.org=j.org
            and s.job=j.id and s.dimension='grupo' and s.scope=?)
            or exists(select 1 from finops_job_groups g where g.org=j.org and g.job=j.id and g.scope=?))"""
        args = (scope, scope)
    else:
        clause = """exists(select 1 from finops_job_scopes s where s.org=j.org
            and s.job=j.id and s.dimension=? and s.scope=?)"""
        args = (dimension, scope)
    if unit == "requisicao":
        expr = "case when (a.job is not null and a.outcome!='cancelado') or j.cost>0 or j.hold>0 then 1 else 0 end"
    elif unit == "token":
        expr = """case when j.route in ('openai','ollama','gguf','gguf-smol135','gguf-smol360') then
            case when j.hold>0 and j.price>0 then j.hold/j.price
            else j.units end else 0 end"""
    else:
        raise ValueError("Unidade inválida")
    return one(
        c,
        f"""select coalesce(sum({expr}),0) n from jobs j
        left join finops_attempts a on a.org=j.org and a.job=j.id
        where j.org=? and j.month=? and ({clause})""",
        org,
        month,
        *args,
    )["n"]


def assess_v2(c, org, month, actor, dimensions, reservation, route):
    central = one(c, "select cap from finops_global_caps where month=?", month)
    if not central and os.getenv("TRILHA_REQUIRE_GLOBAL_CAP") == "1":
        return "teto_central_ausente", []
    if central and total_global(c, month) + reservation > central["cap"]:
        # O operador não conhece consumo nem configuração de outros tenants.
        return "teto_central", []
    pairs = matches(c, org, actor, dimensions)
    old_group = dimensions.get("grupo")
    group_caps = {
        r["scope"]: r["cap"]
        for r in rows(
            c, "select scope,cap from finops_limits where org=? and dimension='grupo'", org
        )
    }
    denied = []
    for d, scope in pairs:
        if d == "grupo" and scope != old_group and group_caps:
            if (
                scope not in group_caps
                or usage(c, org, month, d, scope) + reservation > group_caps[scope]
            ):
                denied.append(dict(dimension=d, scope=scope))
    configured = rows(c, "select * from finops_unit_limits where org=?", org)
    lookup = {(r["dimension"], r["scope"], r["unit"]): r["cap"] for r in configured}
    required = {(r["dimension"], r["unit"]) for r in configured}
    for d, unit in sorted(required):
        applicable = [s for dim, s in pairs if dim == d]
        needed = 1 if unit == "requisicao" else 1024 if route in GENERATIVE else 0
        if not needed:
            continue
        if not applicable:
            denied.append(dict(dimension=d, scope=None, unidade=unit))
        for scope in applicable:
            cap = lookup.get((d, scope, unit))
            if cap is None or unit_usage(c, org, month, d, scope, unit) + needed > cap:
                denied.append(dict(dimension=d, scope=scope, unidade=unit))
    return ("cota_dimensional", denied) if denied else (None, [])


def snapshot_v2(c, org, job, actor, dimensions, dest, month, hold, policy):
    c.executemany(
        "insert into finops_job_groups values(?,?,?)",
        [(org, job, g) for g in groups(c, org, actor, dimensions)],
    )
    if hold:
        unit = "token" if dest["name"] in GENERATIVE else "classificacao"
        c.execute(
            """insert into finops_attempts values(?,?,?,?,?,?,?,?,?,?,?,null,null,'reservado',null,null)""",
            (
                org,
                job,
                dest["name"],
                dest["model"],
                dest["region"],
                policy,
                month,
                dest["price"],
                "BRL",
                hold // dest["price"],
                unit,
            ),
        )


def finish_attempt(
    c, org, job, outcome, observed=None, accounted=None, input_tokens=None, output_tokens=None
):
    c.execute(
        """update finops_attempts set outcome=?,observed_units=?,accounted_units=?,input_tokens=?,output_tokens=?
        where org=? and job=? and outcome in ('reservado','incerto')""",
        (outcome, observed, accounted, input_tokens, output_tokens, org, job),
    )


def report_v2(c, org, month):
    limits = rows(
        c, "select * from finops_unit_limits where org=? order by dimension,scope,unit", org
    )
    for limit in limits:
        n = unit_usage(c, org, month, limit["dimension"], limit["scope"], limit["unit"])
        limit.update(consumo=n, saldo=max(0, limit["cap"] - n))
    return {
        "mes": month,
        "moeda": "BRL",
        "cotas": limits,
        "grupos": rows(
            c, "select actor,scope from finops_groups where org=? order by actor,scope", org
        ),
    }


def attempt_ledger(c, org, month, after=""):
    data = rows(
        c,
        """select a.*,j.cost,j.hold,j.status,j.actor
        from finops_attempts a join jobs j on j.org=a.org and j.id=a.job
        where a.org=? and a.month=? and a.job>? order by a.job limit 201""",
        org,
        month,
        after,
    )
    more = len(data) > 200
    data = data[:200]
    for r in data:
        r["grupos"] = [
            g["scope"]
            for g in rows(
                c,
                "select scope from finops_job_groups where org=? and job=? order by scope",
                org,
                r["job"],
            )
        ]
        r["dimensoes"] = {
            "usuario": r["actor"],
            "modelo": r["route"],
            **{
                v["dimension"]: v["scope"]
                for v in rows(
                    c,
                    "select dimension,scope from finops_job_scopes where org=? and job=?",
                    org,
                    r["job"],
                )
                if v["dimension"] != "grupo"
            },
            "grupo": r["grupos"],
        }
        r["tarifa_versao"] = r["policy"]
    return {
        "mes": month,
        "moeda": "BRL",
        "tentativas": data,
        "proximo": data[-1]["job"] if more else None,
    }


def verify_receipt_export(doc, signing_digest):
    """Confere páginas assinadas, escopo, cursor e a cópia consolidada."""
    import hmac

    try:
        if not isinstance(doc, dict) or not isinstance(doc["paginas"], list) or not doc["paginas"]:
            return False
        cursor, records, seen = "", [], set()
        for index, original in enumerate(doc["paginas"]):
            page = dict(original)
            signature = page.pop("assinatura_hmac")
            if not isinstance(signature, str) or not hmac.compare_digest(
                signature, signing_digest(page)
            ):
                return False
            if (
                any(page[key] != doc[key] for key in ("org", "mes", "moeda"))
                or page["apos"] != cursor
            ):
                return False
            if not isinstance(page["tentativas"], list):
                return False
            records.extend(page["tentativas"])
            cursor = page["proximo"]
            if index + 1 < len(doc["paginas"]):
                if not isinstance(cursor, str) or not cursor or cursor in seen:
                    return False
                seen.add(cursor)
            elif cursor is not None:
                return False
        return doc["tentativas"] == records
    except (KeyError, TypeError, ValueError):
        return False
