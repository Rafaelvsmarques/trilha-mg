"""Adaptador opcional. Carrega somente o artefato conhecido e verificado."""

import hashlib
import os
import threading
from functools import lru_cache

LOCK = threading.Lock()
MODEL = "qwen2.5-0.5b-instruct-q4_k_m"


@lru_cache
def load():
    from llama_cpp import Llama

    path = os.environ["GGUF_PATH"]
    with open(path, "rb") as f:
        if (
            hashlib.file_digest(f, "sha256").hexdigest()
            != "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
        ):
            raise ValueError("Arquivo divergente")
    return Llama(model_path=path, n_ctx=1024, n_threads=2, verbose=False, chat_format="chatml")


def generate(messages, version):
    if version != MODEL:
        raise ValueError("Modelo não autorizado")
    with LOCK:
        d = load().create_chat_completion(messages=messages, max_tokens=100, temperature=0)
    return d["choices"][0]["message"]["content"], d["usage"]["total_tokens"]
