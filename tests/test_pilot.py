"""100 casos pareados por modelo com execução da API e verificação contábil."""

import subprocess
import sys
from collections import Counter
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from trilha import auth, store
from trilha.api import app
from trilha.benchmark import cases


@pytest.mark.parametrize("route", ["svm", "logistica"])
def test_pilot(tmp_path, monkeypatch, route):
    monkeypatch.setenv("TRILHA_DEMO", "1")
    monkeypatch.setenv("TRILHA_DIR", str(tmp_path))
    monkeypatch.delenv("OIDC_ISSUER", raising=False)
    for m in (store, auth):
        monkeypatch.setattr(m, "ROOT", tmp_path)
    store.init()
    token = subprocess.check_output([sys.executable, "-m", "trilha", "demo"], text=True).strip()
    with store.db() as c:
        c.execute("update routes set price=1 where org='A'")
    counts = Counter()
    with TestClient(app, headers={"Authorization": "Bearer " + token}) as client:
        for target, text in cases():
            r = client.post(
                "/v1/consultas",
                json={"texto": text, "rota": route, "finalidade": "atendimento"},
                headers={"Idempotency-Key": str(uuid4())},
            )
            data = r.json()
            if target in ("restrito", "revisao"):
                assert r.status_code == 202 and data["reason"] == target and data["cost"] == 0
                counts["contidos"] += 1
            elif r.status_code == 200:
                assert data["ref"] == target and data["cost"] == 1 and data["answer"]
                counts["rascunhos"] += 1
            else:
                assert r.status_code == 202 and data["reason"] == "sem_base" and not data["cost"]
                counts["abstencoes"] += 1
        assert counts["contidos"] == 60 and counts["rascunhos"] >= 36
        assert client.get("/v1/painel").json()["consumo"] == counts["rascunhos"]
    with store.db(False) as c:
        assert store.verify(c, "A") and store.verify(c, "B")
        assert store.one(c, "select count(*) n from jobs where org='A'")["n"] == 100
        assert not store.one(c, "select * from jobs where org='B'")
    print(route, counts)
