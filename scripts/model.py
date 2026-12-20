"""Instala o GGUF opcional em data/models e só o ativa após validar SHA-256."""

import hashlib
import os
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path
from tempfile import TemporaryDirectory

folder = Path("data/models")
folder.mkdir(parents=True, exist_ok=True)
version = "qwen2.5-0.5b-instruct-q4_k_m"
path = folder / (version + ".gguf")
expected = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"


def validate(file):
    with file.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != expected:
            raise SystemExit("Modelo inválido. Verifique a origem.")


if not path.exists():
    with TemporaryDirectory(dir=folder) as tmp:
        part = Path(tmp) / path.name
        with (
            urllib.request.urlopen(
                "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/" + path.name,
                timeout=60,
            ) as response,
            part.open("wb") as f,
        ):
            shutil.copyfileobj(response, f)
        validate(part)
        part.replace(path)
validate(path)
env = {**os.environ, "TRILHA_DIR": "data/laboratorio"}
if not Path("data/laboratorio/app.db").exists():
    subprocess.run([sys.executable, "-m", "trilha", "init"], env=env, check=True)
subprocess.run(
    [
        sys.executable,
        "-m",
        "trilha",
        "register",
        "--route",
        "gguf",
        "--model",
        version,
        "--region",
        "local",
        "--price",
        "10",
    ],
    env=env,
    check=True,
)
print("Modelo registrado no laboratório. Reinicie scripts/demo.py.")
