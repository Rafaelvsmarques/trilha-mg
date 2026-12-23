"""Valida nova demonstração no Chromium, sem rede externa, com dois tamanhos."""

import json
import os
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1] / "docs/online"


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, *_):
        pass


with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}"
    with sync_playwright() as p:
        browser = p.chromium.launch(
            executable_path=os.getenv("CHROMIUM_PATH") or None, args=["--no-sandbox"]
        )
        page = browser.new_page(viewport={"width": 1366, "height": 900}, accept_downloads=True)
        errors, external = [], []
        page.on("pageerror", lambda e: errors.append(str(e)))

        def route(r):
            if r.request.url.startswith(url + "/"):
                r.continue_()
            else:
                external.append(r.request.url)
                r.abort()

        page.route("**/*", route)
        page.goto(url + "/enterprise.html")
        page.locator("#source").select_option("siconfi")
        page.locator("#run").click()
        page.get_by_text("6/6 controles aprovados no navegador.", exact=False).wait_for()
        assert page.locator("#checks .pass").count() == 6
        assert page.locator("#passed").inner_text() == "6/6"
        with page.expect_download() as dl:
            page.locator("#download").click()
        evidence = json.loads(Path(dl.value.path()).read_text())
        assert evidence["origem_referencia"] == "Siconfi"
        assert evidence["consumo_microrreais_ficticios"] == {"A": 20000, "B": 0}
        assert evidence["chamadas_externas"] == 0
        page.locator("#reset").click()
        assert page.locator("#download").is_disabled()
        page.set_viewport_size({"width": 390, "height": 844})
        page.locator("#source").select_option("grp")
        page.locator("#run").click()
        page.get_by_text("6/6 controles aprovados no navegador.", exact=False).wait_for()
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        assert not errors and not external, (errors, external)
        browser.close()
    server.shutdown()
print("Chromium: desktop e celular, 6 controles, seleção, reset, JSON, sem rede externa: OK")
