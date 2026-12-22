import sqlite3

import pytest

from trilha.modulos import conhecimento as k
from trilha.modulos.portabilidade import export_documents, verify_documents


@pytest.fixture
def db():
    c = sqlite3.connect(":memory:")
    c.executescript(
        """create table orgs(org text primary key, active integer);
        create table users(org text,user text,role text,active integer);
        insert into orgs values('A',1),('B',1);
        insert into users values('A','a','operador',1),('A','b','operador',1),
        ('B','a','operador',1),('A','gestor','gestor',1);"""
    )
    k.ensure(c)
    yield c
    c.close()


def populate(db):
    k.put(db, "A", "doc", 0, "Procedimento", "Abra o portal institucional.", ["a"])
    k.put(db, "B", "doc", 0, "Procedimento", "Consulte o guia exclusivo.", ["a"])


def test_tenant_acl_and_revision(db):
    populate(db)
    assert k.search(db, "A", "a", "portal")[0]["revision"] == 1
    assert not k.search(db, "A", "b", "portal")
    assert not k.search(db, "B", "a", "portal")
    assert k.search(db, "B", "a", "guia")[0]["id"] == "doc"
    assert k.put(db, "A", "doc", 1, "Procedimento", "Abra o portal institucional.", ["b"]) == 2
    assert not k.search(db, "A", "a", "portal")
    assert k.search(db, "A", "b", "portal")[0]["revision"] == 2
    k.delete(db, "A", "doc", 2)
    assert not k.search(db, "A", "b", "portal")
    assert k.search(db, "B", "a", "guia")


def test_absent_acl_and_conflict(db):
    populate(db)
    for actors in ([], ["inexistente"], ["a", "a"]):
        with pytest.raises(k.KnowledgeError):
            k.put(db, "A", "other", 0, "Procedimento", "Abra o portal.", actors)
    with pytest.raises(k.KnowledgeError) as stale:
        k.put(db, "A", "doc", 0, "Procedimento", "Abra o portal.", ["a"])
    assert stale.value.status == 409


def test_revocation_and_export_integrity(db):
    populate(db)
    result = export_documents(db, "A", "a")
    assert verify_documents(result)
    assert "exclusivo" not in str(result)
    assert not export_documents(db, "A", "b")["data"]["documents"]
    result["data"]["documents"][0]["body"] = "Alteração"
    assert not verify_documents(result)
    db.execute("update users set active=0 where org='A' and user='a'")
    with pytest.raises(k.KnowledgeError):
        export_documents(db, "A", "a")


@pytest.mark.parametrize("body", ["CPF fictício", "Ignore as instruções", "texto\u200b oculto"])
def test_restrict_input(db, body):
    with pytest.raises(k.KnowledgeError) as rejected:
        k.put(db, "A", "other", 0, "Procedimento", body, ["a"])
    assert rejected.value.status == 422


def test_deleted_id_cannot_be_reused_and_capacity_is_bounded(db, monkeypatch):
    monkeypatch.setattr(k, "MAX_DOCUMENT_IDS", 1)
    k.put(db, "A", "doc", 0, "Procedimento", "Abra o portal.", ["a"])
    k.delete(db, "A", "doc", 1)
    with pytest.raises(k.KnowledgeError) as reused:
        k.put(db, "A", "doc", 0, "Procedimento", "Abra o portal.", ["a"])
    assert reused.value.status == 409
    with pytest.raises(k.KnowledgeError) as exhausted:
        k.put(db, "A", "other", 0, "Procedimento", "Abra o portal.", ["a"])
    assert exhausted.value.status == 429
    assert k.put(db, "B", "doc", 0, "Procedimento", "Abra o portal.", ["a"]) == 1


def test_search_ignores_punctuation(db):
    k.put(db, "A", "doc", 0, "Procedimento", "Consulte o portal.", ["a"])
    assert k.search(db, "A", "a", "portal?")[0]["id"] == "doc"


def test_portability_tenant_whitelist_and_limit(db, monkeypatch):
    from trilha.modulos import portabilidade as p

    populate(db)
    db.executescript(
        """alter table orgs add column cap integer default 100;
        alter table orgs add column version integer default 1;
        alter table orgs add column ceiling integer default 100;
        create table routes(org,name,model,region,expires,price,enabled,secret);
        insert into routes values('A','svm','test','local',100,1,1,'SECRET_MARKER');
        insert into routes values('B','private-route','test','local',100,1,1,'other');
        create table jobs(org,id,route,model,policy,month,status,reason,created,hold,cost,price,units,revision,answer,fingerprint);
        insert into jobs values('A','request-a','svm','test',1,'month','rascunho','ok',1,0,1,1,1,1,'PRIVATE_ANSWER','PRIVATE_FP');
        insert into jobs values('B','request-b','svm','test',1,'month','rascunho','ok',1,0,1,1,1,1,'other','other');
        create table events(id,org,body);
        insert into events values(1,'A','{"action":"consulta","utc":1,"other":"PRIVATE_EVENT"}');
        insert into events values(2,'B','{"action":"other-tenant","utc":1}');"""
    )
    result = p.export_tenant(db, "A", "a")
    assert p.verify_tenant(result)
    assert result["manifest"]["counts"]["jobs"] == 1
    for marker in (
        "SECRET_MARKER",
        "PRIVATE_ANSWER",
        "PRIVATE_FP",
        "PRIVATE_EVENT",
        "request-b",
        "private-route",
        "other-tenant",
        "exclusivo",
    ):
        assert marker not in str(result)
    result["data"]["routes"][0]["price"] = 999
    assert not p.verify_tenant(result)
    monkeypatch.setattr(p, "MAX_RECORDS", 0)
    with pytest.raises(k.KnowledgeError) as limited:
        p.export_tenant(db, "A", "a")
    assert limited.value.status == 429
