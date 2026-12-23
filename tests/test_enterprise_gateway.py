import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx
import pytest

from trilha import ai
from trilha.gateway import endpoint


@pytest.fixture
def lab_gateway(monkeypatch):
    calls = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send_json(self, status, data):
            payload = json.dumps(data).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def do_GET(self):
            calls.append((self.path, self.headers["Authorization"], None))
            self.send_json(200, {"id": "gateway-lab"})

        def do_POST(self):
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            calls.append((self.path, self.headers["Authorization"], data))
            if data["model"] == "blocked":
                self.send_json(429, {"error": "quota"})
                return
            self.send_json(
                200,
                {
                    "choices": [{"message": {"content": data["messages"][1]["content"]}}],
                    "usage": {"total_tokens": 27, "prompt_tokens": 20, "completion_tokens": 7},
                },
            )

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    monkeypatch.setenv("TRILHA_GATEWAY_URL", f"http://127.0.0.1:{server.server_port}/v1")
    monkeypatch.setenv("TRILHA_GATEWAY_KEY", "gateway-lab-secret")
    monkeypatch.setenv("OPENAI_API_KEY", "provider-secret-not-forwarded")
    try:
        yield calls
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_gateway_http_contract(lab_gateway):
    ai.probe("openai", "gateway-lab")
    r = ai.infer("openai", "protocolo", "gateway-lab")
    assert (r.units, r.input_tokens, r.output_tokens) == (27, 20, 7)
    assert r.answer == ai.BASE["protocolo"][1]
    assert [c[0] for c in lab_gateway] == ["/v1/models/gateway-lab", "/v1/chat/completions"]
    assert all(c[1] == "Bearer gateway-lab-secret" for c in lab_gateway)
    body = lab_gateway[-1][2]
    assert body["store"] is False
    assert body["messages"][1]["content"] == ai.BASE["protocolo"][1]
    assert "provider-secret" not in json.dumps(body)


def test_gateway_quota_no_direct_fallback(lab_gateway):
    with pytest.raises(httpx.HTTPStatusError) as e:
        ai.infer("openai", "protocolo", "blocked")
    assert e.value.response.status_code == 429
    assert len(lab_gateway) == 1


@pytest.mark.parametrize(
    "url",
    [
        "",
        "http://remote.example/v1",
        "https://user:pass@remote.example/v1",
        "https://remote.example/wrong",
        "https://remote.example/v1?secret=x",
        "https://remote.example/v1#x",
        "file:///v1",
    ],
)
def test_invalid_configuration(monkeypatch, url):
    monkeypatch.setenv("TRILHA_GATEWAY_URL", url)
    monkeypatch.setenv("TRILHA_GATEWAY_KEY", "key")
    monkeypatch.setenv("OPENAI_API_KEY", "otherwise-valid")
    with pytest.raises(ValueError):
        endpoint()


def test_gateway_requires_own_key(monkeypatch):
    monkeypatch.setenv("TRILHA_GATEWAY_URL", "https://gateway.example/v1")
    monkeypatch.delenv("TRILHA_GATEWAY_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "must-not-use")
    with pytest.raises(ValueError):
        endpoint()


def test_default_endpoint_unchanged(monkeypatch):
    monkeypatch.delenv("TRILHA_GATEWAY_URL", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "original")
    assert endpoint() == ("https://api.openai.com/v1", "original")
