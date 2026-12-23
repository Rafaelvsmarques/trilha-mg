"""Percorre a demo web pública em Chromium real, sem rede externa."""

import http.server
import os
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1] / "docs/online"


class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def log_message(self, *_):
        pass


def main():
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path=os.getenv("CHROMIUM_PATH") or None, args=["--no-sandbox"]
            )
            context = browser.new_context(viewport={"width": 1366, "height": 900})
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{server.server_port}/")
            page.get_by_text("Laboratório pronto.", exact=False).wait_for()
            before_jury = page.locator("#used").inner_text()
            page.get_by_role("button", name="Executar 7 ensaios locais").click()
            page.get_by_text("7 de 7 ensaios conformes", exact=False).wait_for()
            assert page.locator("#jury-results li").count() == 7
            assert page.locator('#jury-results li[data-passed="true"]').count() == 7
            assert page.locator("#used").inner_text() == before_jury
            page.get_by_role("button", name="Executar 7 ensaios locais").click()
            page.get_by_text("7 de 7 ensaios conformes", exact=False).wait_for()
            assert page.locator("#jury-results li").count() == 7
            # The projection is distinct from the operational ledger.
            before = page.locator("#used").inner_text()
            page.locator("#projection-budget").fill("1000")
            page.get_by_text("Projeção acima do orçamento", exact=False).wait_for()
            assert "100,00" in page.locator("#projection-available").inner_text()
            page.locator("#projection-budget").fill("0")
            assert page.locator("#projection-utilization").inner_text() == "Não aplicável"
            page.locator("#projection-budget").fill("1500")
            page.locator("#projection-count").fill("1000")
            page.locator("#projection-share").fill("0")
            assert "30,00" in page.locator("#projection-used").inner_text()
            page.locator("#projection-count").fill("50000")
            page.locator("#projection-share").fill("80")
            assert page.locator("#used").inner_text() == before
            page.get_by_text("Roteiro de avaliação técnica (Batalha de IA)", exact=True).click()
            page.get_by_text("1 · Identidade e tenants", exact=True).wait_for()
            page.get_by_text("Roteiro de avaliação técnica (Batalha de IA)", exact=True).click()
            page.get_by_role("button", name="Processar consulta").click()
            page.get_by_text("Rascunho autorizado", exact=True).first.wait_for()
            page.get_by_role("button", name="Repetir mesma chave").click()
            page.get_by_text("Repetição idempotente:", exact=False).wait_for()
            page.get_by_role("button", name="Dado restrito").click()
            page.get_by_role("button", name="Processar consulta").click()
            page.get_by_text("Retido para revisão", exact=True).first.wait_for()
            page.locator("#role").select_option("revisor")
            page.get_by_role("button", name="Encaminhar").click()
            page.get_by_text("Fila vazia.").wait_for()
            page.locator("#role").select_option("gestor")
            page.get_by_role("button", name="Criar rascunho").click()
            page.get_by_text("Rascunho criado.", exact=False).wait_for()
            page.locator("#role").select_option("revisor")
            page.get_by_role("button", name="Aprovar", exact=True).click()
            page.get_by_text("Agente aprovado.", exact=True).wait_for()
            page.locator("#role").select_option("operador")
            page.get_by_role("button", name="Executar agente").click()
            page.get_by_text("Agente executado:", exact=False).wait_for()
            page.locator("#role").select_option("auditor")
            page.get_by_role("button", name="Verificar integridade").click()
            page.get_by_text("Integridade verificada:", exact=False).wait_for()
            with page.expect_download() as download:
                page.get_by_role("button", name="Exportar JSON assinado").click()
            page.locator("#import").set_input_files(download.value.path())
            page.get_by_text("Extrato desta sessão íntegro.", exact=True).wait_for()
            page.locator("#org").select_option("B")
            page.get_by_text("Nenhum evento neste órgão.").wait_for()
            page.locator("#role").select_option("operador")
            page.get_by_text("Nenhuma consulta para este órgão.").wait_for()
            page.set_viewport_size({"width": 390, "height": 844})
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            assert not errors, errors
            browser.close()
        server.shutdown()
    print("Demonstração web: Chromium, quatro perfis, isolamento, exportação e layout móvel OK")


if __name__ == "__main__":
    main()
