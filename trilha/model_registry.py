"""Catálogo laboratorial de artefatos fixados por revisão e SHA-256.

Os pesos não fazem parte do repositório nem são ativados por padrão.
"""

MODELS = {
    "gguf": {
        "model": "qwen2.5-0.5b-instruct-q4_k_m",
        "repo": "Qwen/Qwen2.5-0.5B-Instruct-GGUF",
        "revision": "9217f5db79a29953eb74d5343926648285ec7e67",
        "file": "qwen2.5-0.5b-instruct-q4_k_m.gguf",
        "sha256": "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db",
        "license": "Apache-2.0",
    },
    "gguf-smol135": {
        "model": "smollm2-135m-instruct-q4_k_m",
        "repo": "lmstudio-community/SmolLM2-135M-Instruct-GGUF",
        "revision": "04f7f8a05a8e4bc208e88d11e8c9122be36c2f9b",
        "file": "SmolLM2-135M-Instruct-Q4_K_M.gguf",
        "sha256": "bda484992f9655d22504b14e57985257fa6a86937c61f957cf99c10a3bcae169",
        "license": "Apache-2.0",
    },
    "gguf-smol360": {
        "model": "smollm2-360m-instruct-q8_0",
        "repo": "HuggingFaceTB/SmolLM2-360M-Instruct-GGUF",
        "revision": "593b5a2e04c8f3e4ee880263f93e0bd2901ad47f",
        "file": "smollm2-360m-instruct-q8_0.gguf",
        "sha256": "48ab3034d0dd401fbc721eb1df3217902fee7dab9078992d66431f09b7750201",
        "license": "Apache-2.0",
    },
}
GENERATIVE = ("openai", "ollama", *MODELS)
