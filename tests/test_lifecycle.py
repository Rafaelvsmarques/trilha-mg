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
