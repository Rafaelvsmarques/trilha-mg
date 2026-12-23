"""Instala GGUF opcional, verifica SHA-256 e registra somente após validação."""

import argparse
import hashlib
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path
from tempfile import TemporaryDirectory

# Execução como python scripts/model.py, sem instalação editável.
# O diretório raiz é o projeto de laboratório.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from trilha.model_registry import MODELS  # noqa: E402


def validate(file, expected):
    with file.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected:
            raise SystemExit("Modelo inválido. Verifique a origem.")


def install(route, folder, env):
    spec = MODELS[route]
    path = folder / spec["file"]
    if not path.exists():
        with TemporaryDirectory(dir=folder) as tmp:
            part = Path(tmp) / path.name
            url = f"https://huggingface.co/{spec['repo']}/resolve/{spec['revision']}/{path.name}"
            with urllib.request.urlopen(url, timeout=60) as response, part.open("wb") as f:
                shutil.copyfileobj(response, f)
            validate(part, spec["sha256"])
            part.replace(path)
    validate(path, spec["sha256"])
    subprocess.run(
        [
            sys.executable,
            "-m",
            "trilha",
            "register",
            "--route",
            route,
            "--model",
            spec["model"],
            "--region",
            "local",
            "--price",
            "10",
        ],
        env=env,
        check=True,
    )
    print("Modelo verificado e registrado:", spec["model"])


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--all", action="store_true", help="Instala os três GGUF de laboratório")
    p.add_argument("--route", choices=tuple(MODELS), default="gguf")
    args = p.parse_args()
    folder = Path("data/models")
    folder.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, "TRILHA_DIR": "data/laboratorio"}
    if not Path("data/laboratorio/app.db").exists():
        subprocess.run([sys.executable, "-m", "trilha", "init"], env=env, check=True)
    for route in MODELS if args.all else [args.route]:
        install(route, folder, env)


if __name__ == "__main__":
    main()
