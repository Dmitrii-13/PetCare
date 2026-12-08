"""Смоук-тест PetCare: проходит основные сценарии на компьютере и iPhone 13.

Установка (один раз):  pip install playwright  &&  python -m playwright install chromium
Запуск из корня проекта:  python tools/smoke_test.py
Скрипт сам поднимает локальный сервер на порту 8765 и печатает ошибки страницы.
"""
import http.server
import os
import socketserver
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PORT = 8765


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve():
    handler = lambda *a, **k: Quiet(*a, directory=ROOT, **k)
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def main():
    httpd = serve()
    url = f"http://127.0.0.1:{PORT}/index.html"
    errors = []
    with sync_playwright() as p:
        browser = p.chromium.launch()

        page = browser.new_page(viewport={"width": 1280, "height": 900})
        page.on("pageerror", lambda e: errors.append(f"desktop: {e}"))
        page.goto(url)
        page.evaluate("localStorage.clear()")
        page.reload()
        page.click("text=Посмотреть на примере")
        if page.locator("aside [data-tab=check]").count():
            errors.append("desktop: пример открылся без согласия на обработку данных")
        page.check("#consf [name=terms]")
        page.check("#consf [name=pd]")
        page.click("text=Посмотреть на примере")
        page.click(".tick >> nth=0")
        for tab in ["check", "ai", "plan", "journal", "history", "pets", "trip", "family"]:
            page.click(f"aside [data-tab={tab}]")
        page.click("aside [data-tab=check]")
        page.click("[data-sym=diar]")
        page.click("[data-act=assess]")
        page.click("aside [data-tab=ai]")
        page.fill("#askq", "Можно ли собаке шоколад?")
        page.press("#askq", "Enter")
        page.click("aside [data-tab=trip]")
        page.click("#tripf button")
        for view in ["pack", "day", "there", "prep"]:
            page.click(f"[data-tv={view}]")
        page.click("#tbtn")
        page.click("aside [data-tab=legal]")
        page.click("#lg-privacy summary")
        page.click("[data-act=wipe]")
        page.click("#mf button[type=submit]")
        page.wait_for_timeout(100)
        if not page.locator("#consf").count():
            errors.append("desktop: после удаления данных не вернулся экран согласия")

        phone = browser.new_context(**{k: v for k, v in p.devices["iPhone 13"].items() if k != "default_browser_type"})
        m = phone.new_page()
        m.on("pageerror", lambda e: errors.append(f"phone: {e}"))
        m.goto(url)
        m.evaluate("localStorage.clear()")
        m.reload()
        m.check("#consf [name=terms]")
        m.check("#consf [name=pd]")
        m.click("text=Посмотреть на примере")
        m.click(".tabbar [data-act=more]")
        m.click(".more [data-tab=legal]")
        m.click(".tabbar [data-act=more]")
        m.click(".more [data-tab=trip]")
        width = m.evaluate("document.documentElement.scrollWidth")
        if width > 390:
            errors.append(f"phone: страница шире экрана ({width}px)")
        browser.close()
    httpd.shutdown()

    if errors:
        print("ОШИБКИ:")
        print("\n".join(errors))
        sys.exit(1)
    print("OK: все сценарии прошли без ошибок")


if __name__ == "__main__":
    main()
