"""API de governança: FinOps, gateway, agentes e portabilidade; preserva os contratos v1."""

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel, ConfigDict, Field

from . import agents, finops
from .auth import allow, identity, require, require_current_actor
from .modulos.conhecimento import KnowledgeError
from .store import db, digest, event, now, one, period, rows, verify

router = APIRouter(prefix="/v2")
Actor = Annotated[tuple, Depends(identity)]
Scope = Literal["usuario", "modelo", "contrato", "centro_custo", "projeto", "grupo", "aplicacao"]
Route = Literal[
    "auto", "svm", "logistica", "gguf", "ollama", "openai", "gguf-smol135", "gguf-smol360"
]
Code = Annotated[str, Field(pattern=r"^[a-zA-Z0-9._-]{1,64}$")]
Month = Annotated[str, Field(pattern=r"^20[0-9]{2}-(0[1-9]|1[012])$")]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Groups(Input):
    grupos: list[Code] = Field(min_length=1, max_length=20)


class Limit(Input):
    dimensao: Scope
    escopo: Code
    unidade: Literal["microrreal", "token", "requisicao"]
    limite: int = Field(strict=True, gt=0, le=finops.MAX_BUDGET)


def _valid_scope(c, org, dimension, scope):
    if dimension == "usuario":
        return one(c, "select user from users where org=? and user=? and active", org, scope)
    if dimension == "modelo":
        return one(c, "select name from routes where org=? and name=?", org, scope)
    return one(
        c,
        "select scope from finops_bindings where org=? and dimension=? and scope=?",
        org,
        dimension,
        scope,
    ) or (
        dimension == "grupo"
        and one(c, "select scope from finops_groups where org=? and scope=?", org, scope)
    )


@router.put("/finops/grupos/{user}")
def assign_groups(user: str, data: Groups, a: Actor):
    allow(a, "gestor")
    with db() as c:
        require_current_actor(c, a)
        finops.ensure(c)
        require(
            one(
                c,
                "select user from users where org=? and user=? and role='operador' and active",
                a[0],
                user,
            ),
            404,
        )
        require(not finops.unit_usage(c, a[0], period(), "usuario", user, "requisicao"), 409)
        require(len(data.grupos) == len(set(data.grupos)), 422)
        finops.set_groups(c, a[0], user, data.grupos)
        # Manter o grupo legado como primeiro grupo designado.
        c.execute(
            """insert into finops_bindings values(?,?,'grupo',?)
            on conflict(org,actor,dimension) do update set scope=excluded.scope""",
            (a[0], user, data.grupos[0]),
        )
        event(c, *a[:2], "finops_grupos", alvo=user, grupos=data.grupos)
        return {"ok": True}


@router.put("/finops/cotas")
def assign_limit(data: Limit, a: Actor):
    allow(a, "gestor")
    with db() as c:
        require_current_actor(c, a)
        finops.ensure(c)
        require(_valid_scope(c, a[0], data.dimensao, data.escopo), 404)
        if data.unidade == "microrreal":
            ceiling = one(c, "select ceiling from orgs where org=?", a[0])["ceiling"]
            require(data.limite <= ceiling, 409)
            n = finops.usage(c, a[0], period(), data.dimensao, data.escopo)
            require(n <= data.limite, 409)
            c.execute(
                """insert into finops_limits values(?,?,?,?)
                on conflict(org,dimension,scope) do update set cap=excluded.cap""",
                (a[0], data.dimensao, data.escopo, data.limite),
            )
        else:
            n = finops.unit_usage(c, a[0], period(), data.dimensao, data.escopo, data.unidade)
            require(n <= data.limite, 409)
            c.execute(
                """insert into finops_unit_limits values(?,?,?,?,?)
                on conflict(org,dimension,scope,unit) do update set cap=excluded.cap""",
                (a[0], data.dimensao, data.escopo, data.unidade, data.limite),
            )
        event(c, *a[:2], "finops_cota_v2", **data.model_dump())
        return {"ok": True}


@router.get("/finops")
def finops_report(a: Actor):
    allow(a, "gestor", "auditor")
    with db() as c:
        require_current_actor(c, a)
        finops.ensure(c)
        return finops.report_v2(c, a[0], period())


@router.get("/finops/tentativas")
def ledger(a: Actor, mes: Month, apos: str = ""):
    allow(a, "gestor", "auditor")
    require(len(apos) <= 36, 422)
    with db() as c:
        require_current_actor(c, a)
        finops.ensure(c)
        result = {"org": a[0], "apos": apos, **finops.attempt_ledger(c, a[0], mes, apos)}
        signature = digest(result)
        event(
            c,
            *a[:2],
            "finops_tentativas_exportadas",
            mes=mes,
            quantidade=len(result["tentativas"]),
            resumo=signature,
        )
        return {**result, "assinatura_hmac": signature}


class PolicyV2(Input):
    limite: int = Field(strict=True, gt=0, le=finops.MAX_BUDGET)
    versao: int
    habilitar: list[
        Literal["svm", "logistica", "openai", "ollama", "gguf", "gguf-smol135", "gguf-smol360"]
    ]


@router.put("/politica")
def policy_v2(p: PolicyV2, a: Actor):
    from .api import policy

    # O núcleo mantém MFA, versionamento e limite administrativo; só o envelope
    # de validação v2 permite tetos superiores ao máximo laboratorial histórico.
    return policy(p, a)


class GatewayQuery(Input):
    finalidade: Literal["atendimento"]
    texto: str = Field(min_length=3, max_length=700)
    rota: Route = "auto"


@router.get("/gateway/catalogo")
def gateway_catalog(a: Actor):
    with db(False) as c:
        require_current_actor(c, a)
        data = rows(
            c,
            """select name,model,region,price from routes where org=? and enabled
            and expires>? and model!='' and region!='' and price>0 order by name""",
            a[0],
            now(),
        )
        return {
            "rotas": data,
            "auto": "somente classificadores locais autorizados",
            "fallback": "sem reenvio automatico",
        }


@router.post("/gateway/consultas")
def gateway_query(q: GatewayQuery, a: Actor, key: Annotated[UUID, Header(alias="Idempotency-Key")]):
    from .api import Query, submit_query

    allow(a, "operador")
    route = q.rota
    expected_policy = None
    fingerprint = digest({"contrato": "gateway-v2", **q.model_dump()})
    if route == "auto":
        with db(False) as c:
            require_current_actor(c, a)
            old = one(
                c,
                "select route,fingerprint from jobs where org=? and actor=? and idem=?",
                a[0],
                a[1],
                str(key),
            )
            if old:
                require(
                    old["fingerprint"] == fingerprint and old["route"] in ("svm", "logistica"), 409
                )
                route = old["route"]
            else:
                expected_policy = one(c, "select version from orgs where org=?", a[0])["version"]
                choice = one(
                    c,
                    """select name from routes where org=? and enabled and expires>?
                    and model!='' and region='local' and price>0 and name in ('svm','logistica')
                    order by price,name limit 1""",
                    a[0],
                    now(),
                )
                require(choice, 409)
                route = choice["name"]
    return submit_query(
        Query(finalidade=q.finalidade, texto=q.texto, rota=route),
        a,
        key,
        fingerprint,
        expected_policy,
    )


class AgentDraft(Input):
    versao_anterior: int = Field(strict=True, ge=0)
    nome: str = Field(pattern=r"^[a-zA-Z0-9 ._-]{3,64}$")
    ferramenta: Literal["catalogo", "conhecimento"]


class AgentRun(Input):
    consulta: str = Field(min_length=1, max_length=300)


@router.get("/agentes")
def list_agents(a: Actor):
    with db() as c:
        require_current_actor(c, a)
        agents.ensure(c)
        policy = one(c, "select version from orgs where org=?", a[0])["version"]
        return agents.list_versions(c, a[0], approved_only=a[2] == "operador", policy=policy)


@router.put("/agentes/{agent}")
def draft(agent: UUID, data: AgentDraft, a: Actor):
    allow(a, "gestor")
    with db() as c:
        require_current_actor(c, a)
        agents.ensure(c)
        policy = one(c, "select version from orgs where org=?", a[0])["version"]
        try:
            v = agents.create(
                c, a[0], a[1], str(agent), data.versao_anterior, data.nome, data.ferramenta, policy
            )
        except ValueError:
            require(False, 409)
        return {"id": str(agent), "versao": v, "status": "rascunho"}


@router.put("/agentes/{agent}/{version}/{action}")
def decide(agent: UUID, version: int, action: Literal["aprovar", "revogar"], a: Actor):
    allow(a, "revisor" if action == "aprovar" else "gestor")
    with db() as c:
        require_current_actor(c, a)
        agents.ensure(c)
        policy = one(c, "select version from orgs where org=?", a[0])["version"]
        require(
            agents.decide(c, a[0], a[1], str(agent), version, action, policy, a[2] == "revisor"),
            409,
        )
        return {"ok": True}


@router.post("/agentes/{agent}/{version}/executar")
def execute(agent: UUID, version: int, data: AgentRun, a: Actor):
    allow(a, "operador")
    with db() as c:
        require_current_actor(c, a)
        agents.ensure(c)
        policy = one(c, "select version from orgs where org=?", a[0])["version"]
        try:
            result = agents.execute(c, a[0], a[1], str(agent), version, data.consulta, policy)
        except KnowledgeError as exc:
            require(False, exc.status)
        require(result is not None, 404)
        return result


@router.get("/portabilidade/exportacao")
def export_v2(a: Actor):
    from .modulos import conhecimento
    from .modulos.portabilidade import MAX_RECORDS, _sha, export_tenant

    allow(a, "auditor")
    with db() as c:
        require_current_actor(c, a)
        require(verify(c, a[0]), 409)
        finops.ensure(c)
        agents.ensure(c)
        conhecimento.ensure(c)
        try:
            base = export_tenant(c, a[0], a[1])["data"]
        except KnowledgeError as exc:
            require(False, exc.status)
        # Consulta fixa por tabela, sempre filtrada pelo tenant.
        config = {}
        for table in (
            "finops_bindings",
            "finops_limits",
            "finops_groups",
            "finops_job_scopes",
            "finops_job_groups",
            "finops_unit_limits",
            "finops_attempts",
            "agents_versions",
        ):
            records = rows(
                c,
                f"select * from {table} where org=? order by rowid limit ?",
                a[0],
                MAX_RECORDS + 1,
            )
            require(len(records) <= MAX_RECORDS, 429)
            config[table] = records
        data = {**base, "schema": "trilha-tenant-v2", "extensoes": config}
        manifest = {
            "sha256": _sha(data),
            "assinatura_hmac": digest(data),
            "counts": {name: len(records) for name, records in config.items()},
        }
        event(c, *a[:2], "portabilidade_v2_exportacao", resumo=manifest["sha256"])
        return {"data": data, "manifest": manifest}
