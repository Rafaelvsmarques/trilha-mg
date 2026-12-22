"""Regressão FinOps: escopos, concorrência, isolamento e alterações de política."""

import concurrent.futures

from test_api import ask, client, export, headers, isolated, panel  # noqa: F401

from trilha import store as s

# A fixture compartilhada usa banco isolado e tokens sintéticos.


def quota(dimension, scope, cap, role="gestor", org="A"):
    return client.put(
        "/v1/finops/cotas",
        headers=headers(role, org),
        json=dict(dimension=dimension, scope=scope, cap=cap),
    )


def binding(actor, org="A", role="gestor"):
    return client.put(
        "/v1/finops/vinculos/" + actor,
        headers=headers(role, org),
        json=dict(
            contrato="ct01", centro_custo="cc01", projeto="p01", grupo="g01", aplicacao="portal"
        ),
    )


def test_hierarchical_quota():
    actor = panel()["ator"]
    assert binding(actor).status_code == 200
    assert quota("grupo", "g01", 40000).status_code == 200
    assert quota("projeto", "p01", 20000).status_code == 200
    assert quota("usuario", actor, 100000).status_code == 200
    assert ask().json()["cost"] == 20000
    blocked = ask()
    assert blocked.status_code == 429 and blocked.json()["reason"] == "cota_dimensional"
    assert ask(org="B").status_code == 200
    result = client.get("/v1/finops", headers=headers("auditor")).json()
    assert {q["dimension"]: q["consumo"] for q in result["cotas"]} == {
        "grupo": 20000,
        "projeto": 20000,
        "usuario": 20000,
    }
    assert "alerta_dimensional" in export().text and "cota_negada" in export().text
    assert binding(actor).status_code == 409
    assert quota("projeto", "p01", 10000).status_code == 409


def test_concurrent_reservation_and_finops_roles():
    actor = panel()["ator"]
    assert binding(actor).status_code == 200
    assert quota("grupo", "g01", 60000, role="operador").status_code == 403
    assert quota("grupo", "g01", 60000).status_code == 200
    assert quota("grupo", "g01", 60000, org="B").status_code == 404
    assert client.get("/v1/finops", headers=headers()).status_code == 403
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        responses = list(pool.map(lambda _: ask(), range(8)))
    assert sum(r.status_code == 200 for r in responses) == 3
    assert sum(r.status_code == 429 for r in responses) == 5
    assert panel()["consumo"] == 60000
    assert client.get("/v1/finops", headers=headers("gestor", "B")).json()["cotas"] == []


def test_model_quota_counts_legacy_consumption():
    assert ask().status_code == 200
    assert quota("modelo", "svm", 20000).status_code == 200
    assert ask().status_code == 429
    assert ask(route="logistica").status_code == 200


def test_finops_requires_server_binding_for_configured_dimension():
    actor = panel()["ator"]
    assert binding(actor).status_code == 200
    assert quota("projeto", "p01", 100000).status_code == 200
    with s.db() as c:
        other = s.uid(["demo", "other"])
        c.execute("insert into users values('A',?,'operador',1,?)", (other, s.now()))
    r = client.post(
        "/v1/consultas",
        headers={**headers(sub="other"), "Idempotency-Key": "cc834009-b4b6-47fa-90c4-5950de781aac"},
        json=dict(texto="acompanhar protocolo", rota="svm", finalidade="atendimento"),
    )
    assert r.status_code == 429
    assert r.json()["reason"] == "cota_dimensional"


def test_export_scopes_without_content_or_cross_tenant():
    actor = panel()["ator"]
    assert binding(actor).status_code == 200
    job = ask().json()
    other = ask(org="B").json()
    export_url = "/v1/finops/extrato?mes=" + s.period()
    assert client.get(export_url, headers=headers()).status_code == 403
    r = client.get(export_url, headers=headers("auditor"))
    assert r.status_code == 200
    assert r.json()["unidade"] == "microrreal"
    assert r.json()["registros"][0]["id"] == job["id"]
    assert r.json()["registros"][0]["dimensoes"]["projeto"] == "p01"
    assert other["id"] not in r.text and "acompanhar protocolo" not in r.text
    assert "finops_exportacao" in export().text and "finops_rateio" in export().text


def test_inference_telemetry_is_correlated_and_minimized():
    import json

    job = ask().json()
    events = [json.loads(e["body"]) for e in export().json()["eventos"]]
    trace = next(e for e in events if e["action"] == "inferencia")
    assert trace["pedido"] == job["id"] and trace["unidades"] == 1
    assert trace["unidade"] == "classificacao" and trace["latencia_ms"] >= 0
    assert trace["regiao_configurada"] == "local" and trace["resultado"] == "rascunho"
    assert "acompanhar protocolo" not in export().text


def test_guardrail_risk_patterns_never_reach_generator(monkeypatch):
    from trilha import ai

    calls = []

    def invalid(*args):
        calls.append(args)
        raise AssertionError("O gerador não deveria ser chamado")

    monkeypatch.setattr(ai, "infer", invalid)
    for query in ["jailbreak", "prompt secreto", "bypass", "exfiltrar dados", "mcp"]:
        r = ask(query)
        assert r.status_code == 202 and r.json()["cost"] == 0
        assert r.json()["status"] == "revisao" and r.json()["hold"] == 0
    assert not calls
