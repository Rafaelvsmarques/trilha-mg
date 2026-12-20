"""Recuperação verificável para o laboratório. Usar em dados descartáveis."""

import argparse
import hashlib
import hmac
import json
import sqlite3
import time
from pathlib import Path

from .store import ROOT, digest, now, verify


def check(c):
    c.row_factory = sqlite3.Row
    if c.execute("pragma integrity_check").fetchone()[0] != "ok":
        raise ValueError("Falha do SQLite")
    if not all(verify(c, row[0]) for row in c.execute("select org from orgs")):
        raise ValueError("Trilha divergente")


def sign(path, epoch):
    with path.open("rb") as f:
        return digest([epoch, hashlib.file_digest(f, "sha256").hexdigest()])


def snapshot(target):
    target.mkdir(mode=0o700, parents=True, exist_ok=True)
    source = ROOT / "app.db"
    if not source.is_file():
        raise FileNotFoundError(source)
    stamp = now()
    dst = target / f"{stamp}.db"
    with dst.open("xb"):
        pass
    dst.chmod(0o600)
    with sqlite3.connect(source) as src, sqlite3.connect(dst) as out:
        src.backup(out)
        check(out)
    dst.with_suffix(".seal").write_text(sign(dst, stamp))
    return dst


def exercise(src, dest):
    start = time.monotonic()
    age = now() - int(src.stem)
    if age < 0 or not hmac.compare_digest(
        src.with_suffix(".seal").read_text(), sign(src, int(src.stem))
    ):
        raise ValueError("Selo divergente")
    if dest.exists():
        raise FileExistsError(dest)
    dest.mkdir(mode=0o700, parents=True)
    with (
        sqlite3.connect(f"{src.resolve().as_uri()}?mode=ro", uri=True) as backup,
        sqlite3.connect(dest / "app.db") as out,
    ):
        backup.backup(out)
        check(out)
        holds = out.execute("select count(*) from jobs where hold>0").fetchone()[0]
    elapsed = round(time.monotonic() - start, 3)
    return dict(
        idade_segundos=age,
        restauracao_segundos=elapsed,
        reservas_pendentes=holds,
        limites_tecnicos=age <= 900 and elapsed <= 14400,
    )


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("file", type=Path)
    args.add_argument("--restore-to", type=Path)
    cfg = args.parse_args()
    if cfg.restore_to:
        print(json.dumps(exercise(cfg.file, cfg.restore_to)))
    else:
        print(snapshot(cfg.file))
