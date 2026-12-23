"""Agentes de laboratório: versões imutáveis, aprovação humana e ferramentas somente leitura."""

from . import ai
from .modulos import conhecimento as knowledge
from .store import event, one, rows

TOOLS = ("catalogo", "conhecimento")


def ensure(c):
    c.execute("""create table if not exists agents_versions(
        org text not null, id text not null, version integer not null,
        name text not null, tool text not null, creator text not null,
        reviewer text, status text not null, policy integer not null,
        primary key(org,id,version),
        check(status in ('rascunho','aprovado','revogado')))""")


def list_versions(c, org, approved_only=False, policy=None):
    return rows(
        c,
        """select id,version,name,tool,status,policy from agents_versions
        where org=? and (?=0 or (status='aprovado' and policy=?))
        order by name,id,version desc limit 200""",
        org,
        int(approved_only),
        policy,
    )


def create(c, org, actor, agent, expected, name, tool, policy):
    if tool not in TOOLS:
        raise ValueError("Ferramenta não autorizada")
    if ai.risk(name) != "comum":
        raise ValueError("Nome inválido")
    latest = one(
        c, "select max(version) as version from agents_versions where org=? and id=?", org, agent
    )
    if (latest["version"] or 0) != expected:
        raise ValueError("Versão divergente")
    version = expected + 1
    count = one(c, "select count(*) as n from agents_versions where org=?", org)["n"]
    if count >= 200:
        raise ValueError("Limite de versões")
    c.execute(
        "insert into agents_versions values(?,?,?,?,?,?,null,'rascunho',?)",
        (org, agent, version, name, tool, actor, policy),
    )
    event(c, org, actor, "agente_rascunho", agente=agent, versao=version, ferramenta=tool)
    return version


def decide(c, org, actor, agent, version, action, policy, approval):
    row = one(
        c, "select * from agents_versions where org=? and id=? and version=?", org, agent, version
    )
    if not row:
        return False
    if action == "aprovar":
        if (
            not approval
            or row["creator"] == actor
            or row["status"] != "rascunho"
            or row["policy"] != policy
        ):
            return False
        # Apenas uma versão ativa por agente; não reativa versão histórica.
        latest = one(
            c, "select max(version) as n from agents_versions where org=? and id=?", org, agent
        )["n"]
        if latest != version:
            return False
        c.execute(
            "update agents_versions set status='revogado' where org=? and id=? and status='aprovado'",
            (org, agent),
        )
        c.execute(
            "update agents_versions set status='aprovado',reviewer=? where org=? and id=? and version=?",
            (actor, org, agent, version),
        )
    elif action == "revogar" and row["status"] != "revogado":
        c.execute(
            "update agents_versions set status='revogado' where org=? and id=? and version=?",
            (org, agent, version),
        )
    else:
        return False
    event(c, org, actor, "agente_" + action, agente=agent, versao=version)
    return True


def execute(c, org, actor, agent, version, query, policy):
    row = one(
        c, "select * from agents_versions where org=? and id=? and version=?", org, agent, version
    )
    if (
        not row
        or row["status"] != "aprovado"
        or row["policy"] != policy
        or row["tool"] not in TOOLS
    ):
        return None
    if ai.risk(query) != "comum":
        event(c, org, actor, "agente_retenido", agente=agent, versao=version)
        return {"status": "revisao", "resultados": []}
    if row["tool"] == "catalogo":
        # Sem LLM, sem executar código, sem ferramenta dinâmica e sem contabilizar
        # uma classificação que não ocorreu. Apenas consulta de verbete literal.
        source = ai.BASE.get(query.casefold())
        data = [{"ref": "catalogo-v1/" + query.casefold(), "texto": source[1]}] if source else []
    else:
        knowledge.ensure(c)
        data = knowledge.search(c, org, actor, query)
    event(
        c,
        org,
        actor,
        "agente_execucao",
        agente=agent,
        versao=version,
        ferramenta=row["tool"],
        quantidade=len(data),
    )
    return {
        "status": "rascunho" if data else "sem_base",
        "resultados": data,
        "ferramenta": row["tool"],
    }
