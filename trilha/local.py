"""Adaptador opcional. Carrega somente os artefatos conhecidos e verificados."""

import hashlib
import os
import threading
from functools import lru_cache
from pathlib import Path

from .inference import receipt
from .model_registry import MODELS

LOCK = threading.Lock()
MODEL = MODELS["gguf"]["model"]


@lru_cache(maxsize=1)
def load(version=MODEL):
    from llama_cpp import Llama

    spec = next((item for item in MODELS.values() if item["model"] == version), None)
    if not spec:
        raise ValueError("Modelo não autorizado")
    path = (
        Path(os.environ["GGUF_PATH"])
        if version == MODEL and os.getenv("GGUF_PATH")
        else Path(os.getenv("GGUF_MODEL_DIR", "data/models")) / spec["file"]
    )
    with path.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != spec["sha256"]:
            raise ValueError("Arquivo divergente")
    return Llama(model_path=str(path), n_ctx=1024, n_threads=2, verbose=False, chat_format="chatml")


def generate(messages, version):
    # Limita um carregamento simultâneo no laboratório e mantém a mesma janela de custo.
    with LOCK:
        d = load(version).create_chat_completion(messages=messages, max_tokens=100, temperature=0)
    return receipt(
        d["choices"][0]["message"]["content"],
        d["usage"]["total_tokens"],
        d["usage"].get("prompt_tokens"),
        d["usage"].get("completion_tokens"),
    )
