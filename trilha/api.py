from pathlib import Path
from time import monotonic
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from . import ai, finops
from .auth import allow, current_actor, demo, identity, require, require_current_actor
from .modulos import conhecimento as knowledge
from .modulos.portabilidade import export_documents, export_tenant
from .modulos.seguranca import POLICY_VERSION
from .store import db, digest, event, now, one, period, rows, verify

app = FastAPI(title="Trilha MG", version="1.0.0")
Actor = Annotated[tuple, Depends(identity)]
MAX = 1000000


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Query(Input):
    finalidade: Literal["atendimento"]
    texto: str = Field(min_length=3, max_length=700)
    rota: Literal["svm", "logistica", "ollama", "gguf", "openai", "gguf-smol135", "gguf-smol360"]


class Decision(Input):
    pedido: UUID
    revisao: int
    politica: int
    decisao: Literal["orientar", "encaminhar", "recusar"]
    motivo: Literal["validado", "privacidade", "sem_base", "corrigir"]


@app.exception_handler(RequestValidationError)
async def invalid(request, exc):
    return JSONResponse({"detail": "Confira os campos obrigatórios"}, 422)


@app.middleware("http")
async def safe(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    if request.url.path == "/":
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
        )
    return response


@app.get("/")
def portal():
    return FileResponse(Path(__file__).with_name("index.html"))


@app.get("/ui.{ext}")
def asset(ext: Literal["css", "js"]):
    return FileResponse(Path(__file__).with_name("ui." + ext))


@app.get("/health")
def health():
    with db(False) as c:
        require(one(c, "pragma user_version").get("user_version") == 2, 503)
    return {"ok": True}


@app.get("/v1/prontidao")
def readiness(a: Actor):
    """Sonda autenticada. Testa os destinos ativos sem transmitir o relato do cidadão."""
    allow(a, "auditor", "gestor")
    o = a[0]
    with db(False) as c:
        require_current_actor(c, a)
        x = org(c, o)
        targets = catalog(c, o)
        enabled = one(c, "select count(*) n from routes where org=? and enabled", o)["n"]
    require(x and x["version"] > 0 and targets and len(targets) == enabled, 503)
    for target in targets:
        try:
            ai.probe(target["name"], target["model"])
        except Exception:
            require(False, 503)
    return {"ok": True}


def org(c, o):
    return one(c, "select * from orgs where org=? and active", o)


def used(c, o, m):
    return one(
        c,
        "select coalesce(sum(hold+cost),0) as total from jobs where org=? and month=?",
        o,
        m,
    )["total"]


def catalog(c, o):
    return rows(
        c,
        "select * from routes where org=? and enabled and expires>? and model!='' and region!='' and price>0",
        o,
        now(),
    )


@app.get("/v1/painel")
def panel(a: Actor):
    o, u, r, _ = a
    with db(False) as c:
        require_current_actor(c, a)
        x = org(c, o)
        n = used(c, o, period())
        return dict(
            **x,
            perfil=r,
            ator=u,
            consumo=n,
            alerta=100 if n >= x["cap"] else 80 if n * 5 >= x["cap"] * 4 else 0,
            rotas=catalog(c, o),
            demo=demo(),
            mes=period(),
        )


def find(c, o, id):
    j = one(c, "select * from jobs where org=? and id=?", o, str(id))
    require(j, 404)
    return j


def record(c, j, action, actor=None):
    keys = [
        "id",
        "route",
        "model",
        "policy",
        "status",
        "reason",
        "hold",
        "cost",
        "units",
        "month",
        "revision",
    ]
    event(
        c,
        j["org"],
        actor or j["actor"],
        action,
        **{k: j[k] for k in keys},
        base="1.0",
        prompt="1.0",
        protecao=POLICY_VERSION,
    )


def show(j, code=None):
    data = {
        k: j[k]
        for k in [
            "id",
            "status",
            "reason",
            "route",
            "model",
            "ref",
            "answer",
            "hold",
            "cost",
            "revision",
            "policy",
            "reviewer",
        ]
    }
    return JSONResponse(
        data,
        code
        or {
            "revisao": 202,
            "contestada": 202,
            "reservado": 202,
            "incerto": 202,
            "bloqueado": 403,
            "limite": 429,
        }.get(j["status"], 200),
    )


def _show_after_inference(c, j, a):
    if not current_actor(c, a):
        return JSONResponse({"detail": "Operação indisponível ou não autorizada"}, 403)
    return show(j)


@app.post("/v1/consultas")
def query(q: Query, a: Actor, key: Annotated[UUID, Header(alias="Idempotency-Key")]):
    return submit_query(q, a, key)


def submit_query(q, a, key, fingerprint=None, expected_policy=None):
    allow(a, "operador")
    o, u = a[:2]
    fp = fingerprint or digest(q.model_dump())
    i = str(uuid4())
    m = period()
    risk = ai.risk(q.texto)
    try:
        topic = ai.classify(q.texto, q.rota) if risk == "comum" else None
    except Exception:
        topic = None
    with db() as c:
        require_current_actor(c, a)
        old = one(c, "select * from jobs where org=? and actor=? and idem=?", o, u, str(key))
        if old:
            require(old["fingerprint"] == fp, 409)
            return show(old)
        x = org(c, o)
        require(x and x["version"] > 0)
        require(expected_policy is None or x["version"] == expected_policy, 409)
        dest = next((d for d in catalog(c, o) if d["name"] == q.rota), None)
        finops.ensure(c)
        dimensions = finops.scopes(c, o, u, q.rota)
        status = "reservado"
        reason = "permitido"
        hold = 0
        price = 0
        if not dest:
            status, reason = "bloqueado", "destino"
        elif risk != "comum":
            status, reason = "revisao", risk
        elif not topic:
            status, reason = "revisao", "sem_base"
        else:
            price = dest["price"]
            hold = price * (1024 if q.rota in finops.GENERATIVE else 1)
            before = used(c, o, m)
            denied, alerts = finops.assess(c, o, m, dimensions, hold)
            extended_reason, extended_denied = finops.assess_v2(
                c, o, m, u, dimensions, hold, q.rota
            )
            if before + hold > x["cap"]:
                status, reason, hold = "limite", "saldo", 0
            elif denied or extended_reason:
                status, reason, hold = "limite", extended_reason or "cota_dimensional", 0
                event(c, o, u, "cota_negada", escopos=denied + extended_denied, mes=m, pedido=i)
            else:
                for alert in alerts:
                    event(c, o, u, "alerta_dimensional", mes=m, pedido=i, **alert)
                for threshold in [50, 80, 90, 100]:
                    if before * 100 < x["cap"] * threshold <= (before + hold) * 100:
                        event(c, o, u, "alerta", percentual=threshold, mes=m)
        c.execute(
            "insert into jobs(id,org,actor,idem,fingerprint,route,model,policy,month,status,reason,ref,created,hold,cost,price,units) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,0,?,0)",
            (
                i,
                o,
                u,
                str(key),
                fp,
                q.rota,
                dest["model"] if dest else "",
                x["version"],
                m,
                status,
                reason,
                topic,
                now(),
                hold,
                price,
            ),
        )
        finops.snapshot(c, o, i, dimensions)
        finops.snapshot_v2(c, o, i, u, dimensions, dest, m, hold, x["version"])
        j = find(c, o, i)
        record(c, j, "entrada")
        event(
            c,
            o,
            u,
            "finops_rateio",
            pedido=i,
            dimensoes=dimensions,
            mes=m,
            reserva=hold,
            regiao=dest["region"] if dest else None,
        )
        if not hold:
            return show(j)
    # Revogação ou mudança de política antes do envio: liberar reserva sem chamada.
    with db() as c:
        before_send = find(c, o, i)
        if before_send["status"] != "reservado":
            return _show_after_inference(c, before_send, a)
        if not current_actor(c, a) or org(c, o).get("version") != before_send["policy"]:
            c.execute(
                "update jobs set hold=0,status='bloqueado',reason='autorizacao_alterada' where id=?",
                (i,),
            )
            finops.finish_attempt(c, o, i, "cancelado", accounted=0)
            cancelled = find(c, o, i)
            record(c, cancelled, "cancelamento")
            return _show_after_inference(c, cancelled, a)
    inference_start = monotonic()
    try:
        receipt = ai.infer(q.rota, topic, j["model"])
        answer, units = receipt
        if type(units) is not int or not 0 < units * price <= hold or not isinstance(answer, str):
            raise ValueError()
    except Exception:
        with db() as c:
            c.execute(
                "update jobs set status='incerto',reason='conciliar' where id=? and status='reservado'",
                (i,),
            )
            j = find(c, o, i)
            if j["status"] == "incerto":
                finops.finish_attempt(c, o, i, "incerto")
            record(c, j, "falha")
            event(
                c,
                o,
                u,
                "inferencia",
                pedido=i,
                rota=q.rota,
                modelo=j["model"],
                regiao_configurada=dest["region"],
                politica=j["policy"],
                latencia_ms=round((monotonic() - inference_start) * 1000, 3),
                unidade="token" if q.rota not in ("svm", "logistica") else "classificacao",
                unidades=None,
                resultado="incerto",
            )
            return _show_after_inference(c, j, a)
    with db() as c:
        j = find(c, o, i)
        if j["status"] != "reservado":
            return _show_after_inference(c, j, a)
        if (
            not answer.strip()
            or len(answer) > 800
            or ai.risk(answer) != "comum"
            # O catálogo é a única fonte autorizada deste laboratório.
            # Não há verificador semântico de paráfrases: reter divergências.
            or (q.rota in finops.GENERATIVE and answer.strip() != ai.BASE[topic][1])
            or org(c, o).get("version") != j["policy"]
        ):
            status, reason, answer = "revisao", "saida_retida", None
        else:
            status, reason = "rascunho", "validar_antes_de_usar"
        c.execute(
            "update jobs set hold=0,cost=?,units=?,answer=?,status=?,reason=? where id=?",
            (units * price, units, answer, status, reason, i),
        )
        finops.finish_attempt(
            c,
            o,
            i,
            "liquidado",
            units,
            units,
            getattr(receipt, "input_tokens", None),
            getattr(receipt, "output_tokens", None),
        )
        j = find(c, o, i)
        record(c, j, "liquidacao")
        event(
            c,
            o,
            u,
            "inferencia",
            pedido=i,
            rota=q.rota,
            modelo=j["model"],
            regiao_configurada=dest["region"],
            politica=j["policy"],
            latencia_ms=round((monotonic() - inference_start) * 1000, 3),
            unidade="token" if q.rota not in ("svm", "logistica") else "classificacao",
            unidades=units,
            tokens_entrada=getattr(receipt, "input_tokens", None),
            tokens_saida=getattr(receipt, "output_tokens", None),
            resultado=status,
        )
        return _show_after_inference(c, j, a)


@app.get("/v1/consultas/{id}")
def read(id: UUID, a: Actor):
    with db(False) as c:
        require_current_actor(c, a)
        j = find(c, a[0], id)
        require(j["actor"] == a[1] or a[2] == "revisor", 404)
        return show(j, 200)


@app.get("/v1/fila")
def queue(a: Actor):
    allow(a, "revisor")
    with db(False) as c:
        require_current_actor(c, a)
        return rows(
            c,
            "select id,reason,revision,ref,status,created,reviewer from jobs where org=? and status in ('revisao','contestada') order by created",
            a[0],
        )


@app.post("/v1/consultas/{id}/contestar")
def appeal(id: UUID, a: Actor):
    allow(a, "operador")
    with db() as c:
        require_current_actor(c, a)
        j = find(c, a[0], id)
        require(j["actor"] == a[1], 404)
        require(j["status"] in ("rascunho", "bloqueado", "concluido"), 409)
        c.execute(
            "update jobs set status='contestada',revision=revision+1,created=?,reviewer=null where id=?",
            (now(), str(id)),
        )
        j = find(c, a[0], id)
        record(c, j, "contestacao")
        return show(j)


@app.post("/v1/consultas/{id}/assumir")
def assign(id: UUID, a: Actor):
    allow(a, "revisor")
    o, u = a[:2]
    with db() as c:
        require_current_actor(c, a)
        j = find(c, o, id)
        require(j["actor"] != u and j["status"] in ("revisao", "contestada"), 409)
        if j["reviewer"] and j["reviewer"] != u:
            require(
                not one(
                    c,
                    "select active from users where org=? and user=? and active",
                    o,
                    j["reviewer"],
                )
                or now() - j["created"] >= 604800,
                409,
            )
        c.execute(
            "update jobs set reviewer=?, revision=revision+1,created=? where id=?",
            (u, now(), j["id"]),
        )
        j = find(c, o, id)
        record(c, j, "atribuicao", u)
        return show(j, 200)


@app.post("/v1/revisoes")
def review(d: Decision, a: Actor):
    o, u = a[:2]
    with db() as c:
        require_current_actor(c, a)
        j = find(c, o, d.pedido)
        if j["actor"] == u or a[2] != "revisor":
            record(c, j, "revisao_negada", u)
            return JSONResponse({"detail": "Revisão não autorizada"}, 403)
        require(
            j["status"] in ("revisao", "contestada")
            and j["revision"] == d.revisao
            and (not j["reviewer"] or j["reviewer"] == u)
            and org(c, o)["version"] == d.politica
            and now() - j["created"] < 604800,
            409,
        )
        require(d.decisao != "orientar" or j["ref"], 409)
        answer = ai.BASE[j["ref"]][1] if d.decisao == "orientar" else None
        c.execute(
            "update jobs set status='concluido',answer=?,reviewer=?,reason=?,policy=?,revision=revision+1 where id=?",
            (answer, u, d.decisao + "_" + d.motivo, d.politica, j["id"]),
        )
        j = find(c, o, d.pedido)
        record(c, j, "revisao", u)
        return show(j)


class Policy(Input):
    limite: int = Field(strict=True, gt=0, le=MAX)
    versao: int
    habilitar: list[
        Literal["svm", "logistica", "openai", "ollama", "gguf", "gguf-smol135", "gguf-smol360"]
    ]


@app.put("/v1/politica")
def policy(p: Policy, a: Actor):
    allow(a, "gestor")
    o, u = a[:2]
    with db() as c:
        require_current_actor(c, a)
        x = org(c, o)
        require(x["version"] == p.versao and x["ceiling"] >= p.limite >= used(c, o, period()), 409)
        c.execute("update routes set enabled=0 where org=?", (o,))
        for name in p.habilitar:
            r = c.execute(
                "update routes set enabled=1 where org=? and name=? and expires>? and model!='' and region!=''",
                (o, name, now()),
            )
            require(r.rowcount, 409)
        c.execute("update orgs set cap=?,version=version+1 where org=?", (p.limite, o))
        event(c, o, u, "politica", **p.model_dump())
    return {"versao": p.versao + 1}


@app.get("/v1/vinculos")
def members(a: Actor):
    allow(a, "gestor")
    with db(False) as c:
        require_current_actor(c, a)
        return rows(
            c,
            "select user,role,active,reviewed,reviewed+7776000<=? as pendente from users where org=?",
            now(),
            a[0],
        )


@app.put("/v1/vinculos/{user}/{decision}")
def member(user: str, decision: Literal["revogar", "confirmar"], a: Actor):
    allow(a, "gestor")
    o, u = a[:2]
    require(user != u)
    with db() as c:
        require_current_actor(c, a)
        r = c.execute(
            "update users set active=?,reviewed=? where org=? and user=? and active and role!='gestor'",
            (int(decision == "confirmar"), now(), o, user),
        )
        require(r.rowcount, 404)
        if decision == "revogar":
            knowledge.ensure(c)
            c.execute("delete from knowledge_acl where org=? and actor=?", (o, user))
        event(c, o, u, decision, alvo=user)
    return {"ok": True}


@app.get("/v1/eventos")
def export(a: Actor, inicio: int, fim: int, apos: int = 0):
    allow(a, "auditor")
    o, u = a[:2]
    require(0 <= inicio <= fim <= now() + 60 and fim - inicio <= 31 * 86400, 422)
    with db() as c:
        require_current_actor(c, a)
        require(verify(c, o), 409)
        data = rows(
            c,
            "select id,body,mac from events where org=? and id>? and json_extract(body,'$.utc') between ? and ? and json_extract(body,'$.action')!='exportacao' order by id limit 200",
            o,
            apos,
            inicio,
            fim,
        )
        meta = dict(
            org=o,
            ator=u,
            inicio=inicio,
            fim=fim,
            apos=apos,
            n=len(data),
        )
        meta["assinatura"] = digest([meta, data])
        event(c, o, u, "exportacao", manifesto=meta)
        return dict(manifesto=meta, eventos=data)


@app.get("/v1/faturas/{mes}")
def bill(mes: str, a: Actor):
    allow(a, "gestor", "auditor")
    with db(False) as c:
        require_current_actor(c, a)
        return rows(
            c,
            "select id,model,route,price,units,cost,hold,status from jobs where org=? and month=? order by created",
            a[0],
            mes,
        )


@app.post("/v1/conciliar/{id}")
def reconcile(id: UUID, unidades: int, a: Actor):
    allow(a, "gestor")
    with db() as c:
        require_current_actor(c, a)
        j = find(c, a[0], id)
        # O tempo decorrido não prova que uma chamada terminou. Reservas órfãs
        # só passam a incertas no console offline após parar todos os workers.
        require(j["status"] == "incerto", 409)
        require(0 <= unidades * j["price"] <= j["hold"], 422)
        c.execute(
            "update jobs set units=?,cost=price*?,hold=0,status='conciliado',reason='manual' where id=?",
            (unidades, unidades, j["id"]),
        )
        finops.ensure(c)
        finops.finish_attempt(c, a[0], j["id"], "conciliado", accounted=unidades)
        record(c, find(c, a[0], id), "conciliacao", a[1])
    return {"ok": True}


class Statement(Input):
    mes: str = Field(pattern=r"^20[0-9]{2}-(0[1-9]|1[012])$")
    valores: dict[UUID, Annotated[int, Field(ge=0, le=10**12, strict=True)]] = Field(
        max_length=50000
    )


@app.post("/v1/faturas/conferir")
def statement(s: Statement, a: Actor):
    """Compara o extrato do provedor por correlação sem modificar o caixa."""
    allow(a, "gestor", "auditor")
    with db() as c:
        require_current_actor(c, a)
        ledger = rows(
            c,
            "select id,cost,hold from jobs where org=? and month=? and (cost>0 or hold>0)",
            a[0],
            s.mes,
        )
        billed = {str(k): v for k, v in s.valores.items()}
        changes = []
        for j in ledger:
            amount = billed.pop(j["id"], None)
            if j["hold"]:
                why = "reserva_pendente"
            elif amount is None:
                why = "ausente_na_fatura"
            elif amount != j["cost"]:
                why = "valor_divergente"
            else:
                continue
            changes.append(dict(id=j["id"], motivo=why, interno=j["cost"], externo=amount))
        changes.extend(dict(id=k, motivo="sem_lancamento", externo=v) for k, v in billed.items())
        report = dict(
            mes=s.mes,
            interno=sum(j["cost"] for j in ledger),
            externo=sum(s.valores.values()),
            divergencias=changes,
        )
        event(c, *a[:2], "conferencia", mes=s.mes, qtd=len(changes), resumo=digest(report))
        return report


# Controles de FinOps administrados apenas no próprio órgão e com MFA de gestor.
class ScopeLimit(Input):
    dimension: Literal[
        "usuario", "modelo", "contrato", "centro_custo", "projeto", "grupo", "aplicacao"
    ]
    scope: str = Field(pattern=r"^[a-zA-Z0-9._-]{1,64}$")
    cap: int = Field(strict=True, gt=0, le=MAX)


class Binding(Input):
    contrato: str = Field(pattern=r"^[a-zA-Z0-9._-]{1,64}$")
    centro_custo: str = Field(pattern=r"^[a-zA-Z0-9._-]{1,64}$")
    projeto: str = Field(pattern=r"^[a-zA-Z0-9._-]{1,64}$")
    grupo: str = Field(pattern=r"^[a-zA-Z0-9._-]{1,64}$")
    aplicacao: str = Field(pattern=r"^[a-zA-Z0-9._-]{1,64}$")


@app.put("/v1/finops/vinculos/{user}")
def finops_binding(user: str, binding: Binding, a: Actor):
    allow(a, "gestor")
    o, u = a[:2]
    with db() as c:
        require_current_actor(c, a)
        finops.ensure(c)
        require(
            one(
                c,
                "select user from users where org=? and user=? and active and role='operador'",
                o,
                user,
            ),
            404,
        )
        # Uma chamada v1 pode atualizar as outras dimensões, mas nunca
        # remover grupos v2 implicitamente ou trocar o grupo primário.
        if one(c, "select scope from finops_groups where org=? and actor=?", o, user):
            primary = one(
                c,
                "select scope from finops_bindings where org=? and actor=? and dimension='grupo'",
                o,
                user,
            )
            require(primary and primary["scope"] == binding.grupo, 409)
        # Impede troca de classificação contábil após consumo/reserva no mesmo mês.
        require(not finops.usage(c, o, period(), "usuario", user), 409)
        for dimension, scope in binding.model_dump().items():
            c.execute(
                """insert into finops_bindings values(?,?,?,?)
                on conflict(org,actor,dimension) do update set scope=excluded.scope""",
                (o, user, dimension, scope),
            )
        event(c, o, u, "finops_vinculo", alvo=user, dimensoes=binding.model_dump())
    return {"ok": True}


@app.put("/v1/finops/cotas")
def finops_limit(limit: ScopeLimit, a: Actor):
    allow(a, "gestor")
    o, u = a[:2]
    with db() as c:
        require_current_actor(c, a)
        finops.ensure(c)
        if limit.dimension == "usuario":
            require(
                one(c, "select user from users where org=? and user=? and active", o, limit.scope),
                404,
            )
        elif limit.dimension == "modelo":
            require(one(c, "select name from routes where org=? and name=?", o, limit.scope), 404)
        else:
            require(
                one(
                    c,
                    "select scope from finops_bindings where org=? and dimension=? and scope=?",
                    o,
                    limit.dimension,
                    limit.scope,
                )
                or (
                    limit.dimension == "grupo"
                    and one(
                        c, "select scope from finops_groups where org=? and scope=?", o, limit.scope
                    )
                ),
                404,
            )
        require(limit.cap <= org(c, o)["ceiling"], 409)
        require(finops.usage(c, o, period(), limit.dimension, limit.scope) <= limit.cap, 409)
        c.execute(
            """insert into finops_limits values(?,?,?,?)
            on conflict(org,dimension,scope) do update set cap=excluded.cap""",
            (o, limit.dimension, limit.scope, limit.cap),
        )
        event(c, o, u, "finops_cota", **limit.model_dump())
    return {"ok": True}


@app.get("/v1/finops")
def finops_panel(a: Actor):
    allow(a, "gestor", "auditor")
    o, u = a[:2]
    with db() as c:
        require_current_actor(c, a)
        finops.ensure(c)
        return {
            "mes": period(),
            "cotas": finops.overview(c, o, period()),
            "vinculos": rows(
                c,
                "select actor,dimension,scope from finops_bindings where org=? order by actor,dimension",
                o,
            ),
        }


@app.get("/v1/finops/extrato")
def finops_ledger(a: Actor, mes: str, apos: str = ""):
    """Exportação filtrada por órgão. Cursor por UUID e valores em microrreais."""
    allow(a, "gestor", "auditor")
    require(
        len(mes) == 7
        and mes[:4].isdigit()
        and mes[4] == "-"
        and mes[5:].isdigit()
        and 1 <= int(mes[5:]) <= 12,
        422,
    )
    require(len(apos) <= 36, 422)
    o, u = a[:2]
    with db() as c:
        require_current_actor(c, a)
        finops.ensure(c)
        ledger = rows(
            c,
            """select id,actor,route,model,month,price,units,cost,hold,status
            from jobs where org=? and month=? and id>? order by id limit 201""",
            o,
            mes,
            apos,
        )
        more = len(ledger) > 200
        ledger = ledger[:200]
        for job in ledger:
            job["dimensoes"] = {
                "usuario": job["actor"],
                "modelo": job["route"],
                **{
                    r["dimension"]: r["scope"]
                    for r in rows(
                        c,
                        "select dimension,scope from finops_job_scopes where org=? and job=?",
                        o,
                        job["id"],
                    )
                },
            }
            job["tarifa"] = "ilustrativa" if demo() else "configurada"
        result = dict(
            org=o,
            mes=mes,
            moeda="BRL",
            unidade="microrreal",
            registros=ledger,
            proximo=ledger[-1]["id"] if more else None,
        )
        event(c, o, u, "finops_exportacao", mes=mes, registros=len(ledger), resumo=digest(result))
        return result


class KnowledgeDocument(Input):
    revisao: int = Field(ge=0, strict=True)
    titulo: str = Field(min_length=1, max_length=160)
    texto: str = Field(min_length=1, max_length=4000)
    atores: list[str] = Field(min_length=1, max_length=100)
    sintetico: Literal[True]


class KnowledgeQuery(Input):
    consulta: str = Field(min_length=1, max_length=300)


def _knowledge_error(exc):
    raise HTTPException(exc.status, "Operação documental indisponível") from None


def _knowledge_actor(c, a, *roles):
    require(a[2] in roles)
    require_current_actor(c, a)
    knowledge.ensure(c)


@app.put("/v1/conhecimento/documentos/{id}")
def knowledge_put(id: UUID, document: KnowledgeDocument, a: Actor):
    allow(a, "gestor")
    with db() as c:
        _knowledge_actor(c, a, "gestor")
        try:
            revision = knowledge.put(
                c, a[0], str(id), document.revisao, document.titulo, document.texto, document.atores
            )
        except knowledge.KnowledgeError as exc:
            _knowledge_error(exc)
        event(c, *a[:2], "conhecimento_gravado", documento=str(id), revisao=revision)
        return {"id": str(id), "revisao": revision}


@app.delete("/v1/conhecimento/documentos/{id}")
def knowledge_delete(id: UUID, revisao: int, a: Actor):
    allow(a, "gestor")
    with db() as c:
        _knowledge_actor(c, a, "gestor")
        try:
            knowledge.delete(c, a[0], str(id), revisao)
        except knowledge.KnowledgeError as exc:
            _knowledge_error(exc)
        event(c, *a[:2], "conhecimento_excluido", documento=str(id), revisao=revisao)
        return {"id": str(id), "excluido": True}


@app.post("/v1/conhecimento/busca")
def knowledge_search(query: KnowledgeQuery, a: Actor):
    roles = ("operador", "revisor", "gestor", "auditor")
    allow(a, *roles)
    with db() as c:
        _knowledge_actor(c, a, *roles)
        try:
            matches = knowledge.search(c, a[0], a[1], query.consulta)
        except knowledge.KnowledgeError as exc:
            _knowledge_error(exc)
        event(c, *a[:2], "conhecimento_busca", quantidade=len(matches))
        return {"resultados": matches, "modo": "trechos_literais_sem_geracao"}


@app.get("/v1/conhecimento/exportacao")
def knowledge_export(a: Actor):
    allow(a, "gestor", "auditor")
    with db() as c:
        _knowledge_actor(c, a, "gestor", "auditor")
        try:
            bundle = export_documents(c, a[0], a[1])
        except knowledge.KnowledgeError as exc:
            _knowledge_error(exc)
        event(c, *a[:2], "conhecimento_exportacao", quantidade=bundle["manifest"]["count"])
        return bundle


@app.get("/v1/portabilidade/exportacao")
def portability_export(a: Actor):
    allow(a, "auditor")
    with db() as c:
        _knowledge_actor(c, a, "auditor")
        require(verify(c, a[0]), 409)
        try:
            bundle = export_tenant(c, a[0], a[1])
        except knowledge.KnowledgeError as exc:
            _knowledge_error(exc)
        event(c, *a[:2], "portabilidade_exportacao", quantidades=bundle["manifest"]["counts"])
        return bundle


# Rotas aditivas registradas após a construção do núcleo v1.
from .governance_api import router as governance_router  # noqa: E402

app.include_router(governance_router)
