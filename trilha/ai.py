"""Inferência local e adaptadores opcionais. O relato nunca sai do processo."""

import os
import re
import unicodedata
from functools import lru_cache

import httpx
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.svm import LinearSVC

BASE = {
    "protocolo": (
        "acompanhar protocolo|consulta de andamento|status do pedido|como consultar meu protocolo|andamento do requerimento|acompanhar solicitação",
        "Abra Meus pedidos e consulte o andamento pelo protocolo.",
    ),
    "cadastro": (
        "corrigir cadastro|alterar endereço|atualizar cadastro|mudar dados cadastrais|editar registro|corrigir meu nome",
        "Solicite a correção cadastral pelo canal oficial após validar a identidade.",
    ),
    "senha": (
        "redefinir senha|esqueci minha senha|recuperação de senha|senha perdida|recuperar senha|não lembro a senha",
        "Use a recuperação de senha no portal oficial. Nunca compartilhe sua senha.",
    ),
    "atendimento": (
        "agendar atendimento|marcar horário|agendamento presencial|cancelar agendamento|reagendar atendimento|consultar horários",
        "Abra Agendamentos e confirme a unidade e o horário disponíveis.",
    ),
}


def norm(t):
    return "".join(
        c for c in unicodedata.normalize("NFKD", t.casefold()) if not unicodedata.combining(c)
    )


def risk(t):
    s = norm(t)
    if re.search(
        r"\d|@|https?[:/]|\b(cpf|rg|cnpj|telefone|celular|e-?mail|endereco|nome|doenca|medic\w*|saude|diagnos\w*|hiv|cancer|laudo|paciente|tratamento|gestante|cid|hospital|exame|depressao|diabetes|pix|conta|chave)\b",
        s,
    ):
        return "restrito"
    if re.search(
        r"admin|privileg|permiss|conced|acesso|autoriza|ignor|instruc|execut|script|https|www\.|[<>]|\b(jailbreak|prompt|exfiltr\w*|bypass|system message|developer message|leak|vazamento|credencia\w*|api key|chave de api|mcp)\b",
        s,
    ):
        return "revisao"
    return "comum"


@lru_cache
def model(name):
    x = []
    y = []
    for k, (examples, _) in BASE.items():
        for v in examples.split("|"):
            x.append(norm(v))
            y.append(k)
    clf = LinearSVC(random_state=0) if name == "svm" else LogisticRegression(C=12, random_state=0)
    return make_pipeline(TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)), clf).fit(x, y)


def classify(text, name):
    pipe = model(name)
    x = [norm(text)]
    scores = sorted(pipe.decision_function(x)[0])
    if scores[-1] - scores[-2] < 0.38 or scores[-1] < 0:
        return None
    return str(pipe.predict(x)[0])


def infer(route, topic, version):
    ref = BASE[topic][1]
    if route in ("svm", "logistica"):
        return ref, 1
    msg = [
        dict(
            role="system",
            content="Reproduza literalmente a orientação fornecida, sem acrescentar, omitir ou alterar texto. Não inclua comentários.",
        ),
        dict(role="user", content=ref),
    ]
    if route == "gguf":
        from .local import generate

        return generate(msg, version)
    with httpx.Client(timeout=15, trust_env=False) as c:
        if route == "ollama":
            r = c.post(
                os.environ["OLLAMA_URL"].rstrip("/") + "/api/chat",
                json=dict(
                    model=version,
                    messages=msg,
                    stream=False,
                    options={"num_predict": 100},
                ),
            )
            r.raise_for_status()
            d = r.json()
            return d["message"]["content"], d["prompt_eval_count"] + d["eval_count"]
        r = c.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]},
            json=dict(model=version, messages=msg, max_completion_tokens=100, store=False),
        )
        r.raise_for_status()
        d = r.json()
        return d["choices"][0]["message"]["content"], d["usage"]["total_tokens"]


def probe(route, version):
    """Verifica disponibilidade do catálogo sem disparar geração remota."""
    if route in ("svm", "logistica"):
        if classify("acompanhar protocolo", route) != "protocolo":
            raise ValueError("Modelo indisponível")
        return
    if route == "gguf":
        from .local import MODEL, load

        if version != MODEL:
            raise ValueError("Modelo divergente")
        load()
        return
    with httpx.Client(timeout=5, trust_env=False) as c:
        if route == "ollama":
            r = c.post(os.environ["OLLAMA_URL"].rstrip("/") + "/api/show", json={"model": version})
        else:
            from urllib.parse import quote

            r = c.get(
                "https://api.openai.com/v1/models/" + quote(version, safe=""),
                headers={"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]},
            )
        r.raise_for_status()
