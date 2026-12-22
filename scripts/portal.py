"""Smoke test em banco temporário. Playwright e axe-core são opcionais na instalação normal."""

import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright


def test_ui():
    with tempfile.TemporaryDirectory() as d, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
        sock.close()
        env = {**os.environ, "TRILHA_DIR": d, "TRILHA_DEMO": "1"}
        env.pop("OIDC_ISSUER", None)
        py = env.get("APP_PYTHON", sys.executable)

        def cli(*args):
            return subprocess.check_output([py, "-m", "trilha", *args], env=env, text=True).strip()

        cli("init")
        tokens = {r: cli("demo", "--role", r) for r in ["operador", "revisor", "auditor", "gestor"]}
        server = subprocess.Popen(
            [py, "-m", "uvicorn", "trilha.api:app", "--no-access-log", "--port", str(port)], env=env
        )
        try:
            url = f"http://127.0.0.1:{port}"
            for _ in range(100):
                try:
                    urllib.request.urlopen(url + "/health", timeout=1).close()
                    break
                except OSError:
                    time.sleep(0.15)
            with sync_playwright() as w:
                b = w.chromium.launch(executable_path=env.get("CHROMIUM"))
                p = b.new_page(viewport={"width": 1280, "height": 920})
                p.set_default_timeout(7000)

                def check(label):
                    if env.get("AXE_PATH"):
                        p.evaluate(Path(env["AXE_PATH"]).read_text() + "\n;void 0;")
                        errs = p.evaluate(
                            """async()=> (await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}})).violations.map(v=>[v.id,v.nodes.map(n=>n.target)])"""
                        )
                        print(label, errs)
                        assert not errs
                    p.set_viewport_size({"width": 375, "height": 760})
                    assert p.evaluate("document.documentElement.scrollWidth<=innerWidth")
                    p.set_viewport_size({"width": 1280, "height": 920})

                def enter(role):
                    p.goto(url)
                    p.fill("#token", tokens[role])
                    p.press("#token", "Enter")
                    p.wait_for_selector("#" + role)

                p.goto(url)
                check("login")
                enter("gestor")
                p.select_option("#binding-user", index=0)
                for field, value in {
                    "contrato": "ct01",
                    "centro_custo": "cc01",
                    "projeto": "p01",
                    "grupo": "g01",
                    "aplicacao": "portal",
                }.items():
                    p.fill("#" + field, value)
                p.click("#binding-form button")
                p.locator("#notice").filter(has_text="Vínculo salvo").wait_for()
                p.select_option("#scope-dimension", "projeto")
                p.fill("#scope-code", "p01")
                p.fill("#scope-cap", "100000")
                p.click("#scope-form button")
                p.locator("#scope-list").filter(has_text="p01").wait_for()
                check("finops")
                enter("operador")
                p.press("#text", "Tab")
                assert p.evaluate("document.activeElement.matches('#request button')")
                p.keyboard.press("Enter")
                p.wait_for_selector("#appeal")
                assert "protocolo" in p.inner_text("#result")
                code = p.input_value("#code")
                check("operador")
                p.click("#appeal")
                p.locator("#result").filter(has_text="contestada").wait_for()
                enter("revisor")
                p.wait_for_selector("#queue button")
                check("revisor")
                p.get_by_role("button", name="Assumir").click()
                p.locator("#queue").filter(has_text="atribuído").wait_for()
                p.get_by_role("button", name="Usar catálogo").click()
                p.locator("#queue").filter(has_text="vazia").wait_for()
                enter("operador")
                p.fill("#code", code)
                p.click("#lookup button")
                p.locator("#result").filter(has_text="concluido").wait_for()
                enter("gestor")
                p.wait_for_selector("#members button")
                check("gestor")
                enter("auditor")
                p.wait_for_selector("#bill .item")
                check("auditor")
                p.locator("#scope-list").filter(has_text="p01").wait_for()
                with p.expect_download() as finops_download:
                    p.click("#scope-export")
                assert finops_download.value.suggested_filename.startswith("finops-")
                with p.expect_download() as event:
                    p.click("#download")
                cli("check", "--file", str(event.value.path()))
                b.close()
        finally:
            server.terminate()
            server.wait(timeout=10)
    print("Portal OK")


if __name__ == "__main__":
    test_ui()
