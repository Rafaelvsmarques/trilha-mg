import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(os.getenv("TRILHA_DIR", "data"))


def now():
    return int(time.time())


def period():
    return time.strftime("%Y-%m", time.gmtime())


def digest(v):
    return hmac.new(
        (ROOT / "audit.key").read_bytes(),
        json.dumps(v, sort_keys=True).encode(),
        hashlib.sha256,
    ).hexdigest()


def uid(sub):
    return digest(["user", sub])[:24]


@contextmanager
def db(write=True):
    c = sqlite3.connect(ROOT / "app.db", timeout=12)
    c.row_factory = sqlite3.Row
    try:
        if write:
            c.execute("begin immediate")
        yield c
        c.commit()
    except Exception:
        c.rollback()
        raise
    finally:
        c.close()


def one(c, sql, *vals):
    r = c.execute(sql, vals).fetchone()
    return dict(r) if r else {}


def rows(c, sql, *vals):
    return [dict(r) for r in c.execute(sql, vals)]


def event(c, o, u, action, **meta):
    prev = one(c, "select mac from events where org=? order by id desc limit 1", o).get("mac", "")
    body = json.dumps(dict(org=o, actor=u, action=action, utc=now(), **meta), sort_keys=True)
    c.execute(
        "insert into events(org,body,mac) values(?,?,?)",
        (o, body, digest([prev, body])),
    )


def verify(c, o):
    prev = ""
    for row in c.execute("select body,mac from events where org=? order by id", (o,)):
        if (
            not hmac.compare_digest(row["mac"], digest([prev, row["body"]]))
            or json.loads(row["body"])["org"] != o
        ):
            return False
        prev = row["mac"]
    return True


def init():
    ROOT.mkdir(mode=0o700, parents=True, exist_ok=True)
    if (ROOT / "app.db").exists():
        raise SystemExit("Banco já existe")
    for file in ("audit.key", "demo.key"):
        with (ROOT / file).open("xb") as f:
            f.write(secrets.token_bytes(48))
        (ROOT / file).chmod(0o600)
    with db(False) as c:
        c.executescript("""
  pragma journal_mode=WAL;
  create table orgs(org text primary key,cap integer,version integer,active integer,ceiling integer);
  create table users(org text,user text,role text,active integer,reviewed integer,primary key(org,user));
  create table routes(org text,name text,model text,region text,expires integer,price integer,enabled integer,primary key(org,name));
  create table jobs(id text primary key,org text,actor text,idem text,fingerprint text,route text,model text,policy integer,month text,status text,reason text,ref text,answer text,created integer,hold integer,cost integer,price integer,units integer,revision integer default 1,reviewer text,unique(org,actor,idem));
  create index scope on jobs(org,month);
  create table events(id integer primary key,org text,body text,mac text);
  create index trail on events(org,id);
  create trigger noedit before update on events begin select raise(abort,'append only'); end;
  create trigger nodelete before delete on events begin select raise(abort,'append only'); end;
  pragma user_version=2;
  """)
        for o, cap in [("A", 1000000), ("B", 500000)]:
            create_org(c, o, cap, initial=True)


def create_org(c, o, cap, initial=False):
    c.execute("insert into orgs values(?,?,1,1,?)", (o, cap, cap))
    for name, price in [
        ("svm", 20000),
        ("logistica", 30000),
        ("ollama", 10),
        ("gguf", 10),
        ("openai", 20),
    ]:
        local = name in ("svm", "logistica")
        c.execute(
            "insert into routes values(?,?,?,?,?,?,?)",
            (
                o,
                name,
                "1.0" if local else "",
                "local" if local else "",
                now() + 31536000 if local else 0,
                price,
                int(initial and local and (o == "A" or name == "svm")),
            ),
        )
    event(c, o, "system", "inicio", cap=cap, rotas=rows(c, "select * from routes where org=?", o))
