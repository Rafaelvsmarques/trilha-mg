import os
import shutil
import sqlite3
import subprocess
import sys


def run_cli(folder, *args, ok=True):
    p = subprocess.run(
        [sys.executable, "-m", "trilha", *args],
        env={**os.environ, "TRILHA_DEMO": "1", "TRILHA_DIR": str(folder)},
        capture_output=True,
        text=True,
    )
    assert (p.returncode == 0) == ok, p.stderr
    return p.stdout


def test_lifecycle(tmp_path):
    a = tmp_path / "original"
    b = tmp_path / "restored"
    file = tmp_path / "snapshot.db"
    run_cli(a, "init")
    run_cli(a, "demo", "--org", "A")
    run_cli(
        a,
        "register",
        "--org",
        "B",
        "--route",
        "ollama",
        "--model",
        "qwen2.5:0.5b",
        "--region",
        "local",
        "--price",
        "10",
    )
    run_cli(a, "backup", "--file", str(file))
    b.mkdir(mode=0o700)
    shutil.copy(a / "audit.key", b)
    run_cli(b, "restore", "--file", str(file))
    run_cli(b, "verify")
    with sqlite3.connect(b / "app.db") as db:
        assert db.execute("select count(*) from users where org='A'").fetchone()[0] == 1
        assert (
            db.execute("select enabled from routes where org='B' and name='ollama'").fetchone()[0]
            == 1
        )
    run_cli(b, "close", "--org", "A")
    run_cli(b, "demo", "--org", "A", ok=False)
    run_cli(b, "verify")
    with sqlite3.connect(b / "app.db") as db:
        assert db.execute("select count(*) from users where org='A'").fetchone()[0] == 0
        assert db.execute("select count(*) from routes where org='B'").fetchone()[0] > 0


def test_org(tmp_path):
    run_cli(tmp_path, "init")
    run_cli(tmp_path, "create", "--org", "C", "--cap", "42000")
    run_cli(tmp_path, "demo", "--org", "C", "--sub", "example")
    with sqlite3.connect(tmp_path / "app.db") as c:
        assert c.execute("select sum(enabled) from routes where org='C'").fetchone()[0] == 0
    run_cli(tmp_path, "unbind", "--org", "C", "--sub", "example")
    run_cli(tmp_path, "demo", "--org", "C", "--sub", "example", ok=False)


def test_close_and_unbind_remove_knowledge_scope(tmp_path):
    from trilha.modulos import conhecimento as k

    run_cli(tmp_path, "init")
    for org in ("A", "B"):
        run_cli(tmp_path, "demo", "--org", org, "--sub", "fixture")
    with sqlite3.connect(tmp_path / "app.db") as c:
        k.ensure(c)
        for org in ("A", "B"):
            actor = c.execute("select user from users where org=?", (org,)).fetchone()[0]
            k.put(c, org, "doc", 0, "Procedimento", "Abra o portal.", [actor])
    run_cli(tmp_path, "unbind", "--org", "A", "--sub", "fixture")
    with sqlite3.connect(tmp_path / "app.db") as c:
        assert c.execute("select count(*) from knowledge_acl where org='A'").fetchone()[0] == 0
        assert c.execute("select count(*) from knowledge_acl where org='B'").fetchone()[0] == 1
    run_cli(tmp_path, "close", "--org", "A")
    with sqlite3.connect(tmp_path / "app.db") as c:
        for table in ("knowledge_docs", "knowledge_deleted", "knowledge_acl"):
            assert c.execute(f"select count(*) from {table} where org='A'").fetchone()[0] == 0
        assert c.execute("select count(*) from knowledge_docs where org='B'").fetchone()[0] == 1
