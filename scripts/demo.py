"""Inicializador apenas para localhost. Requer dependências instaladas."""

import os
import subprocess
import sys
from pathlib import Path

os.chdir(Path(__file__).resolve().parents[1])
if os.getenv("OIDC_ISSUER"):
    raise SystemExit("Use um ambiente sem configuração institucional.")
os.environ.update(TRILHA_DEMO="1", TRILHA_DIR="data/laboratorio", OPENBLAS_NUM_THREADS="1")
if Path("data/models/qwen2.5-0.5b-instruct-q4_k_m.gguf").exists():
    os.environ["GGUF_PATH"] = "data/models/qwen2.5-0.5b-instruct-q4_k_m.gguf"


def cli(*args):
    subprocess.run([sys.executable, "-m", "trilha", *args], check=True)


if not Path("data/laboratorio/app.db").exists():
    cli("init")
print(
    "Dados sintéticos. Cole o token do perfil desejado no portal. Não compartilhe a tela deste terminal.",
    flush=True,
)
for role in ["revisor", "gestor", "auditor", "operador"]:
    print("\nÓrgão A • " + role, flush=True)
    try:
        cli("demo", "--role", role)
    except subprocess.CalledProcessError:
        print("Vínculo indisponível. A revogação foi mantida.")
print("\nAbra http://127.0.0.1:8000 no navegador. CTRL+C encerra o servidor.", flush=True)
subprocess.run(
    [sys.executable, "-m", "uvicorn", "trilha.api:app", "--host", "127.0.0.1", "--no-access-log"],
    check=True,
)
