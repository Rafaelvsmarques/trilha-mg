"""Contratos de governança: compatibilidade v1, FinOps v2, gateway, agentes e MCP."""

import concurrent.futures
import uuid

import pytest
from test_api import ask, client, headers, isolated, panel  # noqa: F401
from test_finops import binding

from trilha import ai, finops, mcp
from trilha import store as s
from trilha.inference import receipt


def limit(dimension, scope, value, unit="microrreal", org="A"):
    return client.put(
        "/v2/finops/cotas",
        headers=headers("gestor", org),
        json={"dimensao": dimension, "escopo": scope, "unidade": unit, "limite": value},
    )


def groups(actor, values, org="A"):
    return client.put(
        "/v2/finops/grupos/" + actor,
        headers=headers("gestor", org),
        json={"grupos": values},
    )


def ledger(org="A"):
    return client.get(
        "/v2/finops/tentativas", params={"mes": s.period()}, headers=headers("auditor", org)
    ).json()["tentativas"]


@pytest.mark.parametrize("attempts", [20, 50, 100])
def test_concurrent_central_cap(attempts):
    with s.db() as c:
        finops.ensure(c)
        finops.set_global_cap(c, s.period(), 60000)
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
        results = list(pool.map(lambda i: ask(org="A" if i % 2 else "B"), range(attempts)))
    assert sum(r.status_code == 200 for r in results) == 3
    assert sum(r.status_code == 429 for r in results) == attempts - 3
    assert all(r.json()["reason"] == "teto_central" for r in results if r.status_code == 429)
    with s.db() as c:
        assert finops.total_global(c, s.period()) == 60000
        assert s.verify(c, "A") and s.verify(c, "B")


def test_fixture_usd_budget_and_multi_group():
    # Câmbio de fixture 1 USD = 5 BRL; não representa cotação real.
    usd = 5 * 10**6
    with s.db() as c:
        finops.ensure(c)
        finops.set_global_cap(c, s.period(), 100 * usd)
        c.execute("update orgs set cap=?,ceiling=?", (100 * usd, 100 * usd))
        c.execute("update routes set price=? where name='svm'", (usd,))
    a = panel()["ator"]
    b = panel("B")["ator"]
    assert binding(a).status_code == 200
    assert groups(a, ["g01", "g02"]).status_code == 200
    assert binding(b, "B").status_code == 200
    assert groups(b, ["g01", "g02"], "B").status_code == 200
    for owner, tenant, amount in [(a, "A", 5), (b, "B", 15)]:
        assert limit("usuario", owner, amount * usd, org=tenant).status_code == 200
        assert limit("grupo", "g01", 60 * usd, org=tenant).status_code == 200
        assert limit("grupo", "g02", 60 * usd, org=tenant).status_code == 200
    assert all(ask().status_code == 200 for _ in range(5))
    assert ask().status_code == 429
    assert all(ask(org="B").status_code == 200 for _ in range(15))
    assert ask(org="B").status_code == 429
    with s.db() as c:
        assert finops.total_global(c, s.period()) == 20 * usd
        assert finops.usage(c, "A", s.period(), "grupo", "g01") == 5 * usd
        assert finops.usage(c, "A", s.period(), "grupo", "g02") == 5 * usd
    assert set(ledger()[0]["grupos"]) == {"g01", "g02"}
    assert len(ledger()) == 5 and len(ledger("B")) == 15
    assert groups(a, ["outro"]).status_code == 409


def test_second_group_is_enforced_and_v1_not_allowed_to_replace():
    a = panel()["ator"]
    assert binding(a).status_code == 200
    assert groups(a, ["g01", "g02"]).status_code == 200
    assert binding(a).status_code == 200
    r = client.put(
        "/v1/finops/vinculos/" + a,
        headers=headers("gestor"),
        json=dict(
            contrato="ct01", centro_custo="cc01", projeto="p01", grupo="outro", aplicacao="portal"
        ),
    )
    assert r.status_code == 409
    assert limit("grupo", "g01", 80000).status_code == 200
    assert limit("grupo", "g02", 20000).status_code == 200
    assert ask().status_code == 200 and ask().status_code == 429


def test_request_quota_does_not_count_rejected_inputs():
    actor = panel()["ator"]
    assert limit("usuario", actor, 1, "requisicao").status_code == 200
    assert ask("corrigir cadastro CPF 000.000.000-00").status_code == 202
    key = uuid.uuid4()
    assert ask(key=key).status_code == 200
    assert ask(key=key).status_code == 200
    assert ask(key=key, text="agendar atendimento").status_code == 409
    assert ask().status_code == 429
    result = client.get("/v2/finops", headers=headers("auditor")).json()
    assert result["cotas"][0]["consumo"] == 1


def test_tokens_observed_and_reservation_failure(monkeypatch):
    actor = panel()["ator"]
    with s.db() as c:
        c.execute(
            "update routes set enabled=1,model='fixture',region='local',expires=? where name='gguf'",
            (s.now() + 500,),
        )
    assert limit("usuario", actor, 1100, "token").status_code == 200
    monkeypatch.setattr(ai, "infer", lambda *args: receipt(ai.BASE["protocolo"][1], 80, 60, 20))
    assert ask(route="gguf").status_code == 200
    a = ledger()[0]
    assert a["observed_units"] == 80 and a["input_tokens"] == 60 and a["output_tokens"] == 20
    assert a["reserved_units"] == 1024 and a["hold"] == 0
    assert ask(route="gguf").status_code == 429


def test_uncertain_attempt_no_automatic_retry(monkeypatch):
    with s.db() as c:
        c.execute(
            "update routes set enabled=1,model='fixture',region='local',expires=? where name='gguf'",
            (s.now() + 500,),
        )

    def fail(*args):
        raise RuntimeError("indisponível")

    monkeypatch.setattr(ai, "infer", fail)
    key = uuid.uuid4()
    j = ask(route="gguf", key=key).json()
    assert j["status"] == "incerto" and j["hold"] > 0
    assert ask(route="gguf", key=key).json()["id"] == j["id"]
    a = ledger()[0]
    assert a["outcome"] == "incerto" and a["observed_units"] is None
    assert (
        client.post(f"/v1/conciliar/{j['id']}?unidades=3", headers=headers("gestor")).status_code
        == 200
    )
    a = ledger()[0]
    assert (
        a["outcome"] == "conciliado" and a["accounted_units"] == 3 and a["observed_units"] is None
    )
    assert a["hold"] == 0 and a["cost"] == 30


def test_gateway_auto_idempotent_and_no_remote(monkeypatch):
    with s.db() as c:
        c.execute(
            "update routes set enabled=1,model='fixture',region='local',price=1,expires=? where name='gguf'",
            (s.now() + 500,),
        )
    calls = []

    def infer(route, topic, version):
        calls.append(route)
        return ai.BASE[topic][1], 1

    monkeypatch.setattr(ai, "infer", infer)
    h = {**headers(), "Idempotency-Key": str(uuid.uuid4())}
    body = {"texto": "acompanhar protocolo", "finalidade": "atendimento", "rota": "auto"}
    r = client.post("/v2/gateway/consultas", headers=h, json=body)
    assert r.status_code == 200 and r.json()["route"] == "svm"
    assert client.post("/v2/gateway/consultas", headers=h, json=body).json()["id"] == r.json()["id"]
    assert calls == ["svm"]
    assert (
        client.post("/v2/gateway/consultas", headers=h, json={**body, "rota": "svm"}).status_code
        == 409
    )
    assert (
        client.post(
            "/v2/gateway/consultas", headers=h, json={**body, "texto": "agendar atendimento"}
        ).status_code
        == 409
    )


def draft(agent, tool="catalogo", version=0):
    return client.put(
        f"/v2/agentes/{agent}",
        headers=headers("gestor"),
        json={"versao_anterior": version, "nome": "Atendimento", "ferramenta": tool},
    )


def approve(agent, version=1, role="revisor"):
    return client.put(f"/v2/agentes/{agent}/{version}/aprovar", headers=headers(role))


def execute(agent, query="protocolo", version=1, org="A"):
    return client.post(
        f"/v2/agentes/{agent}/{version}/executar",
        headers=headers("operador", org),
        json={"consulta": query},
    )


def test_agent_approval_versions_and_isolation():
    agent = uuid.uuid4()
    assert draft(agent).status_code == 200
    assert execute(agent).status_code == 404
    assert approve(agent, role="gestor").status_code == 403
    assert approve(agent).status_code == 200
    assert execute(agent).json()["resultados"][0]["ref"] == "catalogo-v1/protocolo"
    assert execute(agent, org="B").status_code == 404
    assert execute(agent, "CPF 000.000.000-00").json()["status"] == "revisao"
    assert draft(agent, version=1).status_code == 200
    assert approve(agent, 2).status_code == 200
    assert execute(agent, version=1).status_code == 404
    assert (
        client.put(f"/v2/agentes/{agent}/2/revogar", headers=headers("gestor")).status_code == 200
    )
    assert execute(agent, version=2).status_code == 404


def test_agent_knowledge_acl_and_mcp_dispatch():
    agent = uuid.uuid4()
    assert draft(agent, "conhecimento").status_code == 200
    assert approve(agent).status_code == 200
    doc = uuid.uuid4()
    body = {
        "revisao": 0,
        "titulo": "Portal",
        "texto": "Portal de atendimento institucional sintético",
        "atores": [panel()["ator"]],
        "sintetico": True,
    }
    assert (
        client.put(
            f"/v1/conhecimento/documentos/{doc}", headers=headers("gestor"), json=body
        ).status_code
        == 200
    )

    class Local:
        def post(self, path, **kwargs):
            return client.post(path, headers=headers(), **kwargs)

    state = {}

    def msg(ident, method, params=None):
        return {"jsonrpc": "2.0", "id": ident, "method": method, "params": params or {}}

    assert "error" in mcp.dispatch(msg(1, "tools/list"), Local(), state)
    assert (
        mcp.dispatch(msg(2, "initialize"), Local(), state)["result"]["protocolVersion"]
        == mcp.VERSION
    )
    assert (
        mcp.dispatch({"jsonrpc": "2.0", "method": "notifications/initialized"}, Local(), state)
        is None
    )
    assert (
        mcp.dispatch(msg(3, "tools/list"), Local(), state)["result"]["tools"][0]["name"]
        == "trilha_agente_executar"
    )
    args = {"agente": str(agent), "versao": 1, "consulta": "portal"}
    result = mcp.dispatch(
        msg(4, "tools/call", {"name": "trilha_agente_executar", "arguments": args}), Local(), state
    )
    assert str(doc) in result["result"]["content"][0]["text"]
    assert "error" in mcp.dispatch(
        msg(5, "tools/call", {"name": "shell", "arguments": args}), Local(), state
    )
    with s.db() as c:
        c.execute("delete from knowledge_acl where org='A'")
    assert execute(agent, "portal").json()["resultados"] == []


def test_malformed_usage_receipt_rejected():
    with pytest.raises(ValueError):
        receipt("x", 10, 7, 7)
    with pytest.raises(ValueError):
        receipt("x", 10, True, 9)


@pytest.mark.parametrize("route", ["gguf-smol135", "gguf-smol360"])
def test_additional_real_gguf(route, monkeypatch):
    import os

    from trilha.model_registry import MODELS

    if not os.getenv("GGUF_TEST_ALL"):
        pytest.skip("Modelos adicionais opcionais; GGUF_TEST_ALL=1 exige pesos verificados")
    spec = MODELS[route]
    with s.db() as c:
        c.execute(
            "insert into routes values(?,?,?,?,?,?,1)",
            ("A", route, spec["model"], "local", s.now() + 500, 10),
        )
    read = ask(route=route)
    assert read.status_code in (200, 202)
    job = read.json()
    assert job["cost"] > 0 and job["hold"] == 0
    if job["status"] == "rascunho":
        assert job["answer"].strip() == ai.BASE["protocolo"][1]
    else:
        assert (
            job["status"] == "revisao" and job["reason"] == "saida_retida" and job["answer"] is None
        )
    record = ledger()[0]
    assert record["route"] == route and record["unit"] == "token"
    assert (
        record["observed_units"] > 0
        and record["input_tokens"] + record["output_tokens"] == record["observed_units"]
    )


def test_model_registry_mismatch_rejected():
    with pytest.raises(ValueError):
        ai.infer("gguf-smol135", "protocolo", "nao-autorizado")


def test_v2_policy_above_legacy_max_and_current_ceiling():
    with s.db() as c:
        c.execute("update orgs set cap=5000000,ceiling=5000000 where org='A'")
    body = {"limite": 4000000, "versao": 1, "habilitar": ["svm"]}
    assert client.put("/v1/politica", headers=headers("gestor"), json=body).status_code == 422
    assert client.put("/v2/politica", headers=headers("gestor"), json=body).status_code == 200
    assert panel()["cap"] == 4000000
    assert (
        client.put(
            "/v2/politica", headers=headers("gestor"), json={**body, "versao": 2, "limite": 6000000}
        ).status_code
        == 409
    )


def test_required_central_budget_fail_closed(monkeypatch):
    monkeypatch.setenv("TRILHA_REQUIRE_GLOBAL_CAP", "1")
    response = ask()
    assert response.status_code == 429 and response.json()["reason"] == "teto_central_ausente"
    with s.db() as c:
        finops.ensure(c)
        finops.set_global_cap(c, s.period(), 60000)
    assert ask().status_code == 200


def test_legacy_jobs_count_without_inventing_receipt():
    with s.db() as c:
        c.execute(
            """insert into jobs(id,org,actor,idem,fingerprint,route,model,policy,month,status,reason,
            ref,created,hold,cost,price,units) values(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (
                str(uuid.uuid4()),
                "A",
                s.uid(["demo", "operador"]),
                str(uuid.uuid4()),
                "legacy",
                "svm",
                "1.0",
                1,
                s.period(),
                "rascunho",
                "validar_antes_de_usar",
                "protocolo",
                s.now(),
                0,
                20000,
                20000,
                1,
            ),
        )
    assert limit("usuario", panel()["ator"], 1, "requisicao").status_code == 200
    assert ask().status_code == 429
    # Dados legados são contabilizados, sem criar recibo de provedor retrospectivo.
    assert ledger() == []
    with s.db() as c:
        assert finops.total_global(c, s.period()) == 20000


def test_portability_v2_has_authorized_extensions():
    actor = panel()["ator"]
    assert binding(actor).status_code == 200
    assert groups(actor, ["g01", "g02"]).status_code == 200
    job = ask().json()
    assert ask(org="B").status_code == 200
    assert client.get("/v2/portabilidade/exportacao", headers=headers()).status_code == 403
    response = client.get("/v2/portabilidade/exportacao", headers=headers("auditor"))
    assert response.status_code == 200
    data = response.json()
    extensions = data["data"]["extensoes"]
    assert extensions["finops_attempts"][0]["job"] == job["id"]
    assert all(r["org"] == "A" for records in extensions.values() for r in records)
    assert data["manifest"]["assinatura_hmac"] == s.digest(data["data"])


def test_reconcile_cannot_release_inflight_hold(monkeypatch):
    def slow_receipt(*args):
        with s.db() as c:
            job = s.one(c, "select id from jobs where status='reservado'")
            c.execute("update jobs set created=? where id=?", (s.now() - 301, job["id"]))
        assert (
            client.post(
                f"/v1/conciliar/{job['id']}?unidades=0", headers=headers("gestor")
            ).status_code
            == 409
        )
        return receipt(ai.BASE["protocolo"][1], 1)

    monkeypatch.setattr(ai, "infer", slow_receipt)
    result = ask().json()
    assert result["cost"] == 20000 and result["hold"] == 0
    assert ledger()[0]["observed_units"] == 1


def test_governance_backup_restore_and_close(tmp_path):
    import shutil
    import sqlite3

    from test_lifecycle import run_cli

    source = s.ROOT
    actor = panel()["ator"]
    assert binding(actor).status_code == 200
    assert groups(actor, ["g01", "g02"]).status_code == 200
    assert ask().status_code == 200
    with s.db() as c:
        finops.set_global_cap(c, s.period(), 100000)
    file = tmp_path / "backup.db"
    restored = tmp_path / "restored"
    restored.mkdir(mode=0o700)
    shutil.copy(source / "audit.key", restored)
    run_cli(source, "backup", "--file", str(file))
    run_cli(restored, "restore", "--file", str(file))
    run_cli(restored, "verify", "--org", "A")
    with sqlite3.connect(restored / "app.db") as c:
        c.row_factory = sqlite3.Row
        assert c.execute("select count(*) from finops_groups where org='A'").fetchone()[0] == 2
        assert c.execute("select count(*) from finops_attempts where org='A'").fetchone()[0] == 1
        assert finops.total_global(c, s.period()) == 20000
    run_cli(restored, "close", "--org", "A")
    with sqlite3.connect(restored / "app.db") as c:
        c.row_factory = sqlite3.Row
        assert c.execute("select count(*) from finops_attempts where org='A'").fetchone()[0] == 0
        assert finops.total_global(c, s.period()) == 20000


def test_ledger_envelope_integrity_even_empty():
    a = client.get(
        "/v2/finops/tentativas", params={"mes": s.period()}, headers=headers("auditor")
    ).json()
    b = client.get(
        "/v2/finops/tentativas", params={"mes": s.period()}, headers=headers("auditor", "B")
    ).json()
    assert a["org"] == "A" and b["org"] == "B"
    signature = a.pop("assinatura_hmac")
    assert signature == s.digest(a) and signature != b["assinatura_hmac"]
    assert a["tentativas"] == b["tentativas"] == []


def test_operator_only_lists_agents_approved_for_current_policy():
    agent = uuid.uuid4()
    assert draft(agent).status_code == 200
    assert approve(agent).status_code == 200
    path = "/v2/agentes"
    assert [a["id"] for a in client.get(path, headers=headers()).json()] == [str(agent)]
    body = {"limite": 900000, "versao": 1, "habilitar": ["svm"]}
    assert client.put("/v2/politica", headers=headers("gestor"), json=body).status_code == 200
    assert client.get(path, headers=headers()).json() == []
    assert client.get(path, headers=headers("gestor")).json()[0]["status"] == "aprovado"
    assert execute(agent).status_code == 404


def test_portal_receipt_export_preserves_signed_pages():
    assert ask().status_code == 200
    page = client.get(
        "/v2/finops/tentativas", params={"mes": s.period()}, headers=headers("auditor")
    ).json()
    doc = {key: page[key] for key in ("org", "mes", "moeda", "tentativas")}
    doc["paginas"] = [page]
    assert finops.verify_receipt_export(doc, s.digest)
    assert not finops.verify_receipt_export({**doc, "tentativas": []}, s.digest)
    assert not finops.verify_receipt_export({**doc, "paginas": []}, s.digest)
    assert not finops.verify_receipt_export({**doc, "org": "B"}, s.digest)
    assert not finops.verify_receipt_export(
        {**doc, "paginas": [{**page, "apos": "alterado"}]}, s.digest
    )
