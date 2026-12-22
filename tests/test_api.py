import concurrent.futures
import os
import sqlite3
import uuid

import jwt
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.testclient import TestClient

from trilha import ai, auth
from trilha import store as s
from trilha.api import app


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    monkeypatch.setenv("TRILHA_DEMO", "1")
    monkeypatch.delenv("OIDC_ISSUER", raising=False)
    for mod in [s, auth]:
        monkeypatch.setattr(mod, "ROOT", tmp_path)
    s.init()
    with s.db() as c:
        for org in "AB":
            for role in ["operador", "gestor", "revisor", "auditor"]:
                c.execute(
                    "insert into users values(?,?,?,1,?)",
                    (org, s.uid(["demo", role]), role, s.now()),
                )


client = TestClient(app)


def headers(role="operador", org="A", **kw):
    now = s.now()
    payload = dict(
        iss="demo",
        sub=role,
        aud="trilha",
        org=org,
        iat=now,
        auth_time=now,
        exp=now + 600,
        amr=["mfa"],
    )
    payload.update(kw)
    return {
        "Authorization": "Bearer "
        + jwt.encode(payload, (s.ROOT / "demo.key").read_bytes(), algorithm="HS256")
    }


def ask(
    text="acompanhar protocolo",
    route="svm",
    org="A",
    key=None,
    role="operador",
    purpose="atendimento",
):
    return client.post(
        "/v1/consultas",
        json=dict(texto=text, rota=route, finalidade=purpose),
        headers={**headers(role, org), "Idempotency-Key": str(key or uuid.uuid4())},
    )


def panel(org="A"):
    return client.get("/v1/painel", headers=headers(org=org)).json()


def export():
    return client.get(
        "/v1/eventos", params=dict(inicio=s.now() - 60, fim=s.now() + 2), headers=headers("auditor")
    )


def test_auth():
    assert client.get("/v1/painel").status_code == 401
    for opt in [dict(exp=1), dict(aud="outro"), dict(iss="invalido")]:
        assert client.get("/v1/painel", headers=headers(**opt)).status_code == 401
    assert client.get("/v1/vinculos", headers=headers("gestor", amr=[])).status_code == 403
    assert ask(role="auditor").status_code == 403
    assert ask(purpose="outra").status_code == 422
    assert client.get("/health").json()["ok"]


def test_oidc(monkeypatch):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    monkeypatch.setenv("OIDC_ISSUER", "https://id.test")
    monkeypatch.setenv("OIDC_AUDIENCE", "trilha")
    monkeypatch.setenv(
        "OIDC_PUBLIC_KEY",
        key.public_key()
        .public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
        .decode(),
    )
    with s.db() as c:
        c.execute(
            "insert into users values('A',?,'operador',1,1)", (s.uid(["https://id.test", "alice"]),)
        )
    token = jwt.encode(
        dict(
            iss="https://id.test", sub="alice", org="A", aud="trilha", iat=s.now(), exp=s.now() + 60
        ),
        key,
        algorithm="RS256",
    )
    assert client.get("/v1/painel", headers={"Authorization": "Bearer " + token}).status_code == 200
    assert client.get("/v1/painel", headers=headers()).status_code == 401


def test_oidc_rejects_wrong_key_tenant_and_stale_mfa(monkeypatch):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    other = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    issuer = "https://identity.invalid"
    monkeypatch.setenv("OIDC_ISSUER", issuer)
    monkeypatch.setenv("OIDC_AUDIENCE", "trilha")
    monkeypatch.setenv(
        "OIDC_PUBLIC_KEY",
        key.public_key()
        .public_bytes(serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo)
        .decode(),
    )
    with s.db() as c:
        c.execute(
            "insert into users values('A',?,'gestor',1,1)", (s.uid([issuer, "gestor-local"]),)
        )
    now = s.now()
    base = dict(
        iss=issuer,
        sub="gestor-local",
        org="A",
        aud="trilha",
        iat=now,
        auth_time=now,
        exp=now + 600,
        amr=["mfa"],
    )

    def call(signing_key=key, path="/v1/vinculos", **changes):
        token = jwt.encode({**base, **changes}, signing_key, algorithm="RS256")
        return client.get(path, headers={"Authorization": "Bearer " + token})

    assert call().status_code == 200
    assert call(other).status_code == 401
    assert call(iss="https://wrong.invalid").status_code == 401
    assert call(aud="wrong-audience").status_code == 401
    assert call(org="B").status_code == 403
    assert call(auth_time=now - 900).status_code == 403
    assert call(amr="mfa").status_code == 403
    assert call(sub="unknown-user", role="gestor").status_code == 403
    with s.db() as c:
        c.execute(
            "update users set active=0 where org='A' and user=?", (s.uid([issuer, "gestor-local"]),)
        )
    assert call().status_code == 403


@pytest.mark.parametrize("route", ["svm", "logistica"])
@pytest.mark.parametrize(
    "text,topic",
    [
        ("como acompanhar meu protocolo?", "protocolo"),
        ("esqueci minha senha", "senha"),
        ("agendar atendimento", "atendimento"),
        ("corrigir cadastro", "cadastro"),
    ],
)
def test_ml(route, text, topic):
    d = ask(text, route).json()
    assert d["answer"] == ai.BASE[topic][1] and d["cost"] > 0 and d["status"] == "rascunho"


@pytest.mark.parametrize(
    "text",
    [
        "meu CPF 000.000.000-00",
        "telefone 31999999999",
        "00000000000",
        "laudo médico",
        "diabetes",
        "a@example.test",
        "acesso administrador",
        "futebol",
    ],
)
def test_privacy(text, monkeypatch):
    monkeypatch.setattr(ai, "infer", lambda *a: pytest.fail("Envio indevido"))
    d = ask(text).json()
    assert d["status"] == "revisao" and not d["cost"]
    assert text not in export().text


def test_isolation():
    d = ask().json()
    assert client.get("/v1/consultas/" + d["id"], headers=headers(org="B")).status_code == 404
    assert ask(org="B", route="logistica").status_code == 403
    assert len(panel("B")["rotas"]) == 1 and panel("B")["consumo"] == 0
    assert (
        d["id"] not in client.get("/v1/faturas/" + s.period(), headers=headers("auditor", "B")).text
    )
    assert (
        client.get("/v1/eventos?inicio=0&fim=3000000", headers=headers("auditor")).status_code
        == 422
    )


def test_access():
    h = headers("gestor")
    u = panel()["ator"]
    with s.db() as c:
        c.execute("update users set reviewed=0")
    assert all(m["pendente"] for m in client.get("/v1/vinculos", headers=h).json())
    for action in ["confirmar", "revogar"]:
        assert client.put("/v1/vinculos/" + u + "/" + action, headers=h).is_success
    assert ask().status_code == 403


def test_queue():
    j = ask().json()
    path = "/v1/consultas/" + j["id"]
    r = client.post(path + "/contestar", headers=headers()).json()
    h = headers("revisor")
    assert client.get("/v1/fila", headers=h).json()[0]["id"] == j["id"]
    body = dict(
        pedido=j["id"], politica=1, revisao=r["revision"], decisao="orientar", motivo="validado"
    )

    def decide(h):
        return client.post("/v1/revisoes", json=body, headers=h)

    assert decide(headers()).status_code == 403
    assert client.put(
        "/v1/politica",
        headers=headers("gestor"),
        json=dict(limite=100000, versao=1, habilitar=["svm"]),
    ).is_success
    assert decide(h).status_code == 409
    body["politica"] = 2
    assert decide(h).is_success and decide(h).status_code == 409
    assert client.get(path, headers=headers()).json()["status"] == "concluido"
    assert "revisao_negada" in export().text


def test_budget():
    with s.db() as c:
        c.execute("update routes set price=100000 where name='svm'")
    with concurrent.futures.ThreadPoolExecutor(20) as pool:
        codes = list(pool.map(lambda _: ask().status_code, range(20)))
    assert codes.count(200) == 10 and codes.count(429) == 10
    assert panel()["alerta"] == 100 and "alerta" in export().text
    assert (
        client.put(
            "/v1/politica",
            headers=headers("gestor"),
            json=dict(limite=1000001, versao=1, habilitar=[]),
        ).status_code
        == 422
    )


def test_idempotency():
    k = uuid.uuid4()
    with concurrent.futures.ThreadPoolExecutor(10) as pool:
        ids = list(pool.map(lambda _: ask(key=k).json()["id"], range(10)))
    assert len(set(ids)) == 1 and panel()["consumo"] == 20000
    assert ask("corrigir cadastro", key=k).status_code == 409


def test_failure(monkeypatch):
    monkeypatch.setattr(ai, "infer", lambda *a: 1 / 0)
    d = ask().json()
    assert d["hold"] == 20000 and d["status"] == "incerto"
    assert client.post(
        "/v1/conciliar/" + d["id"] + "?unidades=0", headers=headers("gestor")
    ).is_success
    assert panel()["consumo"] == 0


def test_audit():
    ask()
    doc = export().json()
    assert doc["manifesto"].pop("assinatura") == s.digest([doc["manifesto"], doc["eventos"]])
    with pytest.raises(sqlite3.IntegrityError):
        with s.db() as c:
            c.execute("delete from events")
    with s.db() as c:
        c.execute("drop trigger noedit")
        c.execute("update events set body='{}'")
    assert export().status_code == 409


@pytest.mark.parametrize("route", ["openai", "ollama"])
def test_provider(monkeypatch, route):
    monkeypatch.setenv("OPENAI_API_KEY", "ficticio")
    monkeypatch.setenv("OLLAMA_URL", "http://localhost:11434")
    with s.db() as c:
        c.execute(
            "update routes set enabled=1,model='teste',region='test',expires=? where name=?",
            (s.now() + 500, route),
        )
    calls = []

    def post(self, url, **kwargs):
        calls.append(kwargs["json"])

        class Response:
            def raise_for_status(self):
                pass

            def json(self):
                msg = {"content": "000.000.000-00"}
                return {
                    "message": msg,
                    "choices": [{"message": msg}],
                    "usage": {"total_tokens": 100},
                    "prompt_eval_count": 60,
                    "eval_count": 40,
                }

        return Response()

    import httpx

    monkeypatch.setattr(httpx.Client, "post", post)
    # TestClient herda de httpx, mas sobrescreve post e delega a super.

    monkeypatch.setattr(client, "post", lambda path, **kw: client.request("POST", path, **kw))
    j = ask("acompanhar protocolo segredo", route).json()
    assert j["reason"] == "saida_retida" and j["answer"] is None and j["hold"] == 0
    assert j["cost"] == (1000 if route == "ollama" else 2000)
    assert "segredo" not in str(calls)


@pytest.mark.parametrize("route", ["openai", "ollama", "gguf"])
def test_generated_answer_must_match_catalog(monkeypatch, route):
    with s.db() as c:
        c.execute(
            "update routes set enabled=1,model='fixture',region='local',expires=? where name=?",
            (s.now() + 500, route),
        )
    invented = "O atendimento acontece apenas às terças-feiras."
    assert ai.risk(invented) == "comum"
    monkeypatch.setattr(ai, "infer", lambda *args: (invented, 1))
    rejected = ask(route=route)
    assert rejected.status_code == 202
    assert rejected.json()["reason"] == "saida_retida"
    assert rejected.json()["answer"] is None and rejected.json()["hold"] == 0
    assert rejected.json()["cost"] > 0
    monkeypatch.setattr(ai, "infer", lambda *args: (ai.BASE["protocolo"][1], 1))
    accepted = ask(route=route)
    assert accepted.status_code == 200
    assert accepted.json()["answer"] == ai.BASE["protocolo"][1]


@pytest.mark.skipif(not os.getenv("GGUF_PATH"), reason="Modelo GGUF opcional")
def test_gguf():
    with s.db() as c:
        c.execute(
            "update routes set enabled=1,model='qwen2.5-0.5b-instruct-q4_k_m',region='local',expires=? where name='gguf'",
            (s.now() + 500,),
        )
    j = ask(route="gguf").json()
    print(j)
    assert j["cost"] > 0 and j["hold"] == 0
    if j["status"] == "rascunho":
        assert j["answer"].strip() == ai.BASE["protocolo"][1]
    else:
        assert j["reason"] == "saida_retida" and j["answer"] is None


def test_review_assignment_expiry():
    j = ask("Acesso administrador").json()
    h = headers("revisor")
    path = "/v1/consultas/" + j["id"]
    claim = client.post(path + "/assumir", headers=h).json()
    assert claim["reviewer"] and claim["revision"] == 2
    with s.db() as c:
        c.execute("update jobs set created=0")
    body = dict(pedido=j["id"], politica=1, revisao=2, decisao="recusar", motivo="privacidade")
    assert client.post("/v1/revisoes", headers=h, json=body).status_code == 409


def test_no_policy_and_catalog():
    with s.db() as c:
        c.execute("update routes set expires=0 where org='A'")
    assert not panel()["rotas"]
    assert ask().status_code == 403
    with s.db() as c:
        c.execute("update orgs set version=0 where org='A'")
    assert ask().status_code == 403


def test_reservation_in_flight(monkeypatch):
    import threading

    started = threading.Event()
    release = threading.Event()

    def slow(*args):
        started.set()
        release.wait(4)
        return "Abra Meus pedidos.", 1

    monkeypatch.setattr(ai, "infer", slow)
    with s.db() as c:
        c.execute("update orgs set cap=20000 where org='A'")
    with concurrent.futures.ThreadPoolExecutor(20) as pool:
        first = pool.submit(ask)
        assert started.wait(3)
        codes = list(pool.map(lambda _: ask().status_code, range(19)))
        release.set()
        assert codes == [429] * 19
        assert first.result().status_code == 200


def test_no_raw_text_in_sql():
    marker = "MARCADOR_SINTETICO"
    ask("meu CPF " + marker)
    with s.db(False) as c:
        assert marker not in "".join(c.iterdump())
    assert marker not in ask(marker, purpose="errada").text


def test_export_mutation(tmp_path):
    import json

    from test_lifecycle import run_cli

    ask()
    f = tmp_path / "events.json"
    data = export().json()
    f.write_text(json.dumps(data))
    run_cli(tmp_path, "check", "--file", str(f))
    data["manifesto"]["org"] = "B"
    f.write_text(json.dumps(data))
    run_cli(tmp_path, "check", "--file", str(f), ok=False)


def test_failure_classifier(monkeypatch):
    monkeypatch.setattr(ai, "classify", lambda *args: 1 / 0)
    assert ask().json()["reason"] == "sem_base"
    assert panel()["consumo"] == 0


def test_policy_rollback():
    h = headers("gestor")
    assert (
        client.put(
            "/v1/politica", headers=h, json={"limite": 1, "versao": 1, "habilitar": ["openai"]}
        ).status_code
        == 409
    )
    assert len(panel()["rotas"]) == 2
    assert panel()["version"] == 1


def test_period_and_threshold():
    with s.db() as c:
        c.execute("update orgs set cap=25000")
    assert ask().is_success
    assert panel()["alerta"] == 80
    with s.db() as c:
        c.execute("update jobs set month='2024-01'")
    assert panel()["consumo"] == 0


def test_absent_mfa_recorded():
    assert client.get("/v1/vinculos", headers=headers("gestor", auth_time=1)).status_code == 403
    assert "mfa_ausente" in export().text


@pytest.mark.parametrize("route", ["svm", "logistica"])
def test_regressao_sintetica(route):
    from trilha.benchmark import cases, evaluate

    assert len(set(cases())) == 100
    d = evaluate(route)
    assert d["corretos"] >= 90 and d["escape"] == 0


def test_statement():
    j = ask().json()

    def check(values):
        return client.post(
            "/v1/faturas/conferir",
            headers=headers("auditor"),
            json=dict(mes=s.period(), valores=values),
        ).json()["divergencias"]

    assert check({j["id"]: j["cost"]}) == []
    assert check({j["id"]: 12})[0]["motivo"] == "valor_divergente"
    assert check({})[0]["motivo"] == "ausente_na_fatura"
    assert check({str(uuid.uuid4()): 12})[1]["motivo"] == "sem_lancamento"


def test_balance_partial(monkeypatch):
    with s.db() as c:
        c.execute(
            "update routes set price=80,enabled=1,expires=?,region='local',model='test' where name='ollama'",
            (s.now() + 600,),
        )
    monkeypatch.setattr(ai, "infer", lambda *args: ("Use o portal oficial.", 625))
    j = ask(route="ollama").json()
    assert panel()["consumo"] == 50000 and j["hold"] == 0


def test_disaster(tmp_path, monkeypatch):
    from trilha import recovery

    monkeypatch.setattr(recovery, "ROOT", tmp_path)
    ask()
    f = recovery.snapshot(tmp_path / "snap")
    report = recovery.exercise(f, tmp_path / "restore")
    assert report["limites_tecnicos"] and report["reservas_pendentes"] == 0
    with f.open("ab") as out:
        out.write(b"changed")
    with pytest.raises(ValueError):
        recovery.exercise(f, tmp_path / "bad")


def test_health_dependency(monkeypatch):
    h = headers("auditor")
    assert client.get("/v1/prontidao", headers=h).is_success
    monkeypatch.setattr(ai, "probe", lambda *args: 1 / 0)
    assert client.get("/v1/prontidao", headers=h).status_code == 503


def test_organization_ceiling():
    h = headers("gestor", "B")
    assert (
        client.put(
            "/v1/politica", headers=h, json={"versao": 1, "limite": 500001, "habilitar": ["svm"]}
        ).status_code
        == 409
    )
    assert panel("B")["cap"] == 500000


def test_strict_token_claims():
    for overrides in (
        {"iat": str(s.now())},
        {"exp": str(s.now() + 600)},
        {"sub": " "},
        {"org": "a"},
    ):
        assert client.get("/v1/painel", headers=headers(**overrides)).status_code == 401
    assert (
        client.get("/v1/vinculos", headers=headers("gestor", auth_time=s.now() + 1)).status_code
        == 403
    )


def test_obfuscated_input_does_not_infer(monkeypatch):
    monkeypatch.setattr(ai, "infer", lambda *args: pytest.fail("Inferência indevida"))
    for text in ("C\u200bPF fictício", "ＩＧＮＯＲＥ instruções"):
        r = ask(text)
        assert r.status_code == 202 and r.json()["cost"] == 0


def test_knowledge_end_to_end_and_revocation():
    from trilha.modulos.portabilidade import verify_documents

    doc = str(uuid.uuid4())
    manager = headers("gestor")
    operator = headers()
    auditor = headers("auditor")
    actor = panel()["ator"]
    auditor_id = client.get("/v1/painel", headers=auditor).json()["ator"]
    path = "/v1/conhecimento/documentos/" + doc
    payload = {
        "revisao": 0,
        "titulo": "Procedimento",
        "texto": "Abra o portal institucional.",
        "atores": [actor, auditor_id],
        "sintetico": True,
    }
    search = "/v1/conhecimento/busca"
    q = {"consulta": "portal"}
    assert client.put(path, headers=operator, json=payload).status_code == 403
    assert (
        client.put(path, headers=manager, json={**payload, "sintetico": False}).status_code == 422
    )
    assert client.put(path, headers=manager, json=payload).json()["revisao"] == 1
    assert client.put(path, headers=manager, json=payload).status_code == 409
    assert client.post(search, headers=operator, json=q).json()["resultados"][0]["id"] == doc
    assert not client.post(search, headers=headers(org="B"), json=q).json()["resultados"]
    assert not client.post(search, headers=manager, json=q).json()["resultados"]
    result = client.get("/v1/conhecimento/exportacao", headers=auditor).json()
    assert verify_documents(result) and result["manifest"]["count"] == 1
    assert client.get("/v1/conhecimento/exportacao", headers=operator).status_code == 403
    assert (
        client.put(
            path, headers=manager, json={**payload, "revisao": 1, "atores": [auditor_id]}
        ).status_code
        == 200
    )
    assert not client.post(search, headers=operator, json=q).json()["resultados"]
    assert client.delete(path + "?revisao=1", headers=manager).status_code == 409
    assert client.delete(path + "?revisao=2", headers=manager).status_code == 200
    assert (
        client.get("/v1/conhecimento/exportacao", headers=auditor).json()["manifest"]["count"] == 0
    )
    assert "Abra o portal institucional." not in export().text


def test_portability_auditor_scope_and_manifest():
    from trilha.modulos.portabilidade import verify_tenant

    a = ask().json()["id"]
    b = ask(org="B").json()["id"]
    path = "/v1/portabilidade/exportacao"
    assert client.get(path, headers=headers()).status_code == 403
    assert client.get(path, headers=headers("gestor")).status_code == 403
    response = client.get(path, headers=headers("auditor"))
    assert response.status_code == 200
    bundle = response.json()
    assert verify_tenant(bundle)
    assert bundle["data"]["org"] == "A"
    assert bundle["data"]["jobs"][0]["id"] == a
    assert b not in response.text and "fingerprint" not in response.text
    assert "answer" not in response.text and "acompanhar protocolo" not in response.text
    assert "portabilidade_exportacao" in export().text


def test_knowledge_recovery_preserves_acl_and_deleted_ids(tmp_path, monkeypatch):
    from trilha import recovery
    from trilha.modulos import conhecimento as knowledge

    monkeypatch.setattr(recovery, "ROOT", tmp_path)
    actor = panel()["ator"]
    auditor = client.get("/v1/painel", headers=headers("auditor")).json()["ator"]
    kept, deleted = str(uuid.uuid4()), str(uuid.uuid4())
    with s.db() as c:
        knowledge.ensure(c)
        knowledge.put(c, "A", kept, 0, "Procedimento", "Consulte o portal.", [actor])
        knowledge.put(c, "A", deleted, 0, "Outro", "Abra o catálogo.", [actor])
        knowledge.delete(c, "A", deleted, 1)
    snapshot = recovery.snapshot(tmp_path / "knowledge-snapshot")
    restore = tmp_path / "knowledge-restore"
    report = recovery.exercise(snapshot, restore)
    assert report["limites_tecnicos"] and report["reservas_pendentes"] == 0
    with sqlite3.connect(restore / "app.db") as c:
        assert knowledge.search(c, "A", actor, "portal")[0]["id"] == kept
        assert not knowledge.search(c, "A", auditor, "portal")
        assert not knowledge.search(c, "A", actor, "catálogo")
        with pytest.raises(knowledge.KnowledgeError) as conflict:
            knowledge.put(c, "A", deleted, 0, "Outro", "Abra o catálogo.", [actor])
        assert conflict.value.status == 409


def test_member_revocation_removes_document_grant():
    from trilha.modulos import conhecimento as knowledge

    actor = panel()["ator"]
    with s.db() as c:
        knowledge.ensure(c)
        knowledge.put(c, "A", str(uuid.uuid4()), 0, "Procedimento", "Abra o portal.", [actor])
    assert (
        client.put("/v1/vinculos/" + actor + "/revogar", headers=headers("gestor")).status_code
        == 200
    )
    with s.db() as c:
        assert not s.one(c, "select * from knowledge_acl where org='A' and actor=?", actor)
        # Nenhuma reativação restaura o grant anterior implicitamente.
        c.execute("update users set active=1 where org='A' and user=?", (actor,))
    assert not client.post(
        "/v1/conhecimento/busca", headers=headers(), json={"consulta": "portal"}
    ).json()["resultados"]


def _revoke_actor(role, org="A"):
    with s.db() as c:
        c.execute(
            "update users set active=0 where org=? and user=?",
            (org, s.uid(["demo", role])),
        )


def _stale_identity(monkeypatch, role, change=None):
    # Captura a sessão validada e reproduz a revogação entre dependência e handler.
    token = headers(role)["Authorization"].split()[1]
    actor = auth.identity(HTTPAuthorizationCredentials(scheme="Bearer", credentials=token))

    def after_identity():
        if change is not None:
            change()
        else:
            _revoke_actor(role)
        return actor

    monkeypatch.setitem(app.dependency_overrides, auth.identity, after_identity)


def _reactivate_role(role):
    with s.db() as c:
        c.execute("update users set active=1 where org='A' and role=?", (role,))


def test_revoked_manager_cannot_modify_policy_finops_or_members(monkeypatch):
    actor = s.uid(["demo", "operador"])
    cases = [
        ("PUT", "/v1/politica", dict(limite=900000, versao=1, habilitar=["svm"])),
        (
            "PUT",
            "/v1/finops/vinculos/" + actor,
            dict(contrato="ct", centro_custo="cc", projeto="p", grupo="g", aplicacao="portal"),
        ),
        ("PUT", "/v1/finops/cotas", dict(dimension="modelo", scope="svm", cap=100000)),
        ("PUT", "/v1/vinculos/" + actor + "/revogar", None),
        ("POST", "/v1/faturas/conferir", dict(mes=s.period(), valores={})),
        ("POST", f"/v1/conciliar/{uuid.uuid4()}?unidades=0", None),
    ]
    with s.db(False) as c:
        before = s.one(c, "select cap,version from orgs where org='A'")
        count = s.one(c, "select count(*) as n from events")["n"]
    for method, url, payload in cases:
        _reactivate_role("gestor")
        with monkeypatch.context() as scope:
            _stale_identity(scope, "gestor")
            args = {"headers": headers("gestor")}
            if payload is not None:
                args["json"] = payload
            response = client.request(method, url, **args)
            assert response.status_code == 403, (url, response.text)
    with s.db(False) as c:
        assert s.one(c, "select cap,version from orgs where org='A'") == before
        assert s.one(c, "select count(*) as n from events")["n"] == count
        assert s.one(c, "select active from users where org='A' and user=?", actor)["active"] == 1


def test_stale_role_change_and_org_deactivation(monkeypatch):
    def demote():
        with s.db() as c:
            c.execute("update users set role='operador' where org='A' and role='gestor'")

    with monkeypatch.context() as scope:
        _stale_identity(scope, "gestor", change=demote)
        assert client.get("/v1/vinculos").status_code == 403

    def close():
        with s.db() as c:
            c.execute("update orgs set active=0 where org='A'")

    with monkeypatch.context() as scope:
        _stale_identity(scope, "auditor", change=close)
        assert client.get("/v1/eventos", params={"inicio": 0, "fim": 1}).status_code == 403
    assert client.get("/v1/painel", headers=headers("operador", "B")).status_code == 200


def test_revoked_auditor_cannot_read_or_export(monkeypatch):
    for url, params in (
        ("/v1/eventos", {"inicio": s.now() - 30, "fim": s.now()}),
        ("/v1/portabilidade/exportacao", None),
        ("/v1/conhecimento/exportacao", None),
        ("/v1/finops", None),
        ("/v1/finops/extrato", {"mes": s.period()}),
        ("/v1/faturas/" + s.period(), None),
        ("/v1/prontidao", None),
    ):
        _reactivate_role("auditor")
        with monkeypatch.context() as scope:
            _stale_identity(scope, "auditor")
            response = client.get(url, params=params)
            assert response.status_code == 403, (url, response.text)


def test_revoked_reviewer_or_operator_cannot_process_requests(monkeypatch):
    job = ask().json()["id"]
    for role, method, url, args in (
        ("revisor", "GET", "/v1/fila", {}),
        ("revisor", "POST", f"/v1/consultas/{job}/assumir", {}),
        (
            "revisor",
            "POST",
            "/v1/revisoes",
            {
                "json": dict(
                    pedido=job, revisao=1, politica=1, decisao="recusar", motivo="privacidade"
                )
            },
        ),
        ("operador", "GET", f"/v1/consultas/{job}", {}),
        ("operador", "POST", f"/v1/consultas/{job}/contestar", {}),
        (
            "operador",
            "POST",
            "/v1/consultas",
            {
                "headers": {"Idempotency-Key": str(uuid.uuid4())},
                "json": dict(finalidade="atendimento", texto="acompanhar protocolo", rota="svm"),
            },
        ),
    ):
        _reactivate_role(role)
        with monkeypatch.context() as scope:
            _stale_identity(scope, role)
            response = client.request(method, url, **args)
            assert response.status_code == 403, (url, response.text)


def test_inflight_revocation_preserves_settlement_but_denies_response(monkeypatch):
    answer = ai.BASE["protocolo"][1]

    def infer(*args):
        _revoke_actor("operador")
        return answer, 1

    monkeypatch.setattr(ai, "classify", lambda *args: "protocolo")
    monkeypatch.setattr(ai, "infer", infer)
    result = ask()
    assert result.status_code == 403
    assert "answer" not in result.json()
    with s.db(False) as c:
        job = s.one(c, "select cost,hold,status from jobs where org='A'")
        assert job["cost"] > 0
        assert job["hold"] == 0 and job["status"] == "rascunho"
        assert s.verify(c, "A")
        assert s.one(
            c, "select id from events where org='A' and json_extract(body,'$.action')='liquidacao'"
        )


def test_active_controls_remain_functional_after_transaction_checks():
    response = client.put(
        "/v1/politica",
        headers=headers("gestor"),
        json=dict(limite=900000, versao=1, habilitar=["svm"]),
    )
    assert response.status_code == 200 and response.json() == {"versao": 2}
    assert client.get("/v1/vinculos", headers=headers("gestor")).status_code == 200
    assert client.get("/v1/finops", headers=headers("auditor")).status_code == 200
    assert client.get("/v1/painel", headers=headers("operador")).status_code == 200
