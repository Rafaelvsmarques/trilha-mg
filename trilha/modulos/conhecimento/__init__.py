"""Repositório sintético local, com ACL positiva por órgão e ator, sem cache."""

import re
import unicodedata

from trilha.modulos.seguranca import classify_risk

MAX_DOCUMENT_IDS = 200


class KnowledgeError(ValueError):
    def __init__(self, status: int):
        self.status = status
        super().__init__("Operação documental indisponível")


def ensure(c):
    c.execute(
        """create table if not exists knowledge_docs (
        org text not null, id text not null, revision integer not null,
        title text not null, body text not null, primary key(org,id))"""
    )
    c.execute(
        """create table if not exists knowledge_acl (
        org text not null, id text not null, actor text not null,
        primary key(org,id,actor))"""
    )
    c.execute(
        """create table if not exists knowledge_deleted (
        org text not null, id text not null, revision integer not null, primary key(org,id))"""
    )


def active(c, org, actor):
    return (
        c.execute(
            """select 1 from users join orgs using(org)
        where org=? and user=? and users.active and orgs.active""",
            (org, actor),
        ).fetchone()
        is not None
    )


def _valid_text(value, length):
    return (
        isinstance(value, str)
        and 0 < len(value.strip()) <= length
        and classify_risk(value) == "comum"
    )


def put(c, org, doc_id, expected, title, body, actors):
    if not _valid_text(title, 160) or not _valid_text(body, 4000):
        raise KnowledgeError(422)
    if not actors or len(actors) > 100 or len(set(actors)) != len(actors):
        raise KnowledgeError(422)
    if not all(active(c, org, actor) for actor in actors):
        raise KnowledgeError(404)
    old = c.execute(
        "select revision from knowledge_docs where org=? and id=?", (org, doc_id)
    ).fetchone()
    if (old[0] if old else 0) != expected:
        raise KnowledgeError(409)
    if not old:
        if c.execute(
            "select 1 from knowledge_deleted where org=? and id=?", (org, doc_id)
        ).fetchone():
            raise KnowledgeError(409)
        total = c.execute(
            """select (select count(*) from knowledge_docs where org=?)
            + (select count(*) from knowledge_deleted where org=?)""",
            (org, org),
        ).fetchone()[0]
        if total >= MAX_DOCUMENT_IDS:
            raise KnowledgeError(429)
    revision = expected + 1
    c.execute(
        """insert into knowledge_docs values(?,?,?,?,?)
        on conflict(org,id) do update set revision=excluded.revision,
        title=excluded.title,body=excluded.body""",
        (org, doc_id, revision, title.strip(), body.strip()),
    )
    c.execute("delete from knowledge_acl where org=? and id=?", (org, doc_id))
    c.executemany(
        "insert into knowledge_acl values(?,?,?)", [(org, doc_id, actor) for actor in actors]
    )
    return revision


def delete(c, org, doc_id, expected):
    row = c.execute(
        "select revision from knowledge_docs where org=? and id=?", (org, doc_id)
    ).fetchone()
    if not row:
        raise KnowledgeError(404)
    if row[0] != expected:
        raise KnowledgeError(409)
    c.execute("delete from knowledge_acl where org=? and id=?", (org, doc_id))
    c.execute("delete from knowledge_docs where org=? and id=?", (org, doc_id))
    c.execute("insert into knowledge_deleted values(?,?,?)", (org, doc_id, expected))


def visible(c, org, actor):
    if not active(c, org, actor):
        raise KnowledgeError(403)
    return [
        dict(id=row[0], revision=row[1], title=row[2], body=row[3])
        for row in c.execute(
            """select d.id,d.revision,d.title,d.body from knowledge_docs d
            join knowledge_acl a on a.org=d.org and a.id=d.id
            where d.org=? and a.actor=? order by d.id""",
            (org, actor),
        )
    ]


def _words(text):
    text = unicodedata.normalize("NFKD", text.casefold())
    clean = "".join(c for c in text if not unicodedata.combining(c))
    return set(re.findall(r"[^\W_]+", clean, flags=re.UNICODE))


def search(c, org, actor, query):
    if not _valid_text(query, 300):
        raise KnowledgeError(422)
    terms = _words(query)
    hits = []
    for doc in visible(c, org, actor):
        score = len(terms & _words(doc["title"] + " " + doc["body"]))
        if score:
            hits.append((score, doc))
    hits.sort(key=lambda row: (-row[0], row[1]["id"]))
    return [
        {
            "id": doc["id"],
            "revision": doc["revision"],
            "title": doc["title"],
            "excerpt": doc["body"],
        }
        for _, doc in hits[:10]
    ]
