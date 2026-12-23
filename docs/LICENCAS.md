# Proveniência e licenças — inventário técnico

O projeto é disponibilizado publicamente para avaliação profissional
e apresentação institucional. **Não há arquivo de licença próprio declarado.**
A decisão sobre licenciamento e autorização de redistribuição/revenda do
código pertence ao titular, não é presumida neste inventário. Visibilidade
pública não equivale a uma declaração de licença de código aberto.

## Dependências

`requirements.txt` fixa o ambiente de laboratório; `requirements.in`
registra as dependências de entrada. A tabela abaixo usa os metadados
de distribuição instalados no ambiente de validação de governança (22/12/2026);
é um apontamento de proveniência, não um parecer jurídico, SBOM completo
de um contêiner ou garantia de compatibilidade entre todos os termos.

| Pacote | Versão testada | Licença declarada nos metadados |
|---|---:|---|
| annotated-doc | 0.0.7 | MIT |
| annotated-types | 0.8.0 | MIT |
| anyio | 4.16.0 | MIT |
| certifi | 2026.11.20 | License :: OSI Approved :: Mozilla Public License 2.0 (MPL 2.0) |
| cffi | 2.1.1 | MIT-0 |
| click | 8.5.1 | BSD-3-Clause |
| cloudpickle | 3.1.3 | BSD-3-Clause |
| cryptography | 51.0.1 | Apache-2.0 OR BSD-3-Clause |
| diskcache | 5.6.4 | License :: OSI Approved :: Apache Software License |
| fastapi | 0.168.3 | MIT |
| greenlet | 3.5.6 | MIT AND PSF-2.0 |
| h11 | 0.16.0 | License :: OSI Approved :: MIT License |
| httpcore | 1.0.9 | BSD-3-Clause |
| httpx | 0.28.1 | License :: OSI Approved :: BSD License |
| idna | 3.22 | BSD-3-Clause |
| iniconfig | 2.3.1 | MIT |
| Jinja2 | 3.1.6 | License :: OSI Approved :: BSD License |
| joblib | 1.6.0 | BSD-3-Clause |
| llama_cpp_python | 0.3.38 | MIT |
| MarkupSafe | 3.0.4 | BSD-3-Clause |
| numpy | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 |
| opentelemetry-api | 1.46.2 | Apache-2.0 |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause |
| pip | 26.3 | MIT |
| playwright | 1.66.1 | Apache-2.0 |
| pluggy | 1.7.0 | License :: OSI Approved :: MIT License |
| pycparser | 3.12 | BSD-3-Clause |
| pydantic | 2.14.4 | MIT |
| pydantic_core | 2.50.5 | MIT |
| Pygments | 2.21.0 | BSD-2-Clause |
| PyJWT | 2.15.1 | MIT |
| pytest | 9.2.0 | MIT |
| ruff | 0.17.8 | MIT |
| scikit-learn | 1.8.0 | BSD-3-Clause |
| scipy | 1.18.1 | License :: OSI Approved :: BSD License |
| starlette | 1.11.2 | BSD-3-Clause |
| threadpoolctl | 3.8.0 | BSD-3-Clause |
| typing-inspection | 0.4.5 | MIT |
| typing_extensions | 4.16.0 | PSF-2.0 |
| uvicorn | 0.58.0 | BSD-3-Clause |

## Modelos opcionais

| Artefato | Origem fixada | Licença declarada no card |
|---|---|---|
| Qwen2.5-0.5B-Instruct Q4_K_M | [Qwen](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF) | Apache-2.0 |
| SmolLM2-135M-Instruct Q4_K_M | [Conversão lmstudio-community](https://huggingface.co/lmstudio-community/SmolLM2-135M-Instruct-GGUF) | Apache-2.0 |
| SmolLM2-360M-Instruct Q8_0 | [HuggingFaceTB](https://huggingface.co/HuggingFaceTB/SmolLM2-360M-Instruct-GGUF) | Apache-2.0 |

O registro de [revisões imutáveis e SHA-256](../trilha/model_registry.py)
é a fonte para baixar e conferir cada artefato. Os pesos não são
versionados. Antes de redistribuir dependências, modelos, imagens de
contêiner, código ou artefatos de terceiros, conferir os textos integrais,
avisos e obrigações vigentes do publicador. Este documento não altera
ou concede uma licença ao projeto.
