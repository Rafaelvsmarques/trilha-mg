"""Cotas mensais complementares, vinculadas pelo gestor e aplicadas na transação de reserva.

A dimensão organizacional continua sendo aplicada pelo núcleo. Não permite que o
operador escolha arbitrariamente um projeto ou grupo para contornar a política.
"""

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
