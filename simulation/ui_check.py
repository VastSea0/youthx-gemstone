from playwright.sync_api import sync_playwright
from server import Handler, ThreadingHTTPServer
from threading import Thread
from pathlib import Path


def run():
    errors = []
    out = Path("screens")
    out.mkdir(exist_ok=True)
    with (
        ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server,
        sync_playwright() as pw,
    ):
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1366, "height": 768})
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "console", lambda m: errors.append(m.text) if m.type == "error" else None
        )
        page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
        page.set_default_timeout(10000)
        page.goto("http://127.0.0.1:" + str(server.server_port))

        def shot(name):
            page.screenshot(path=out / (name + ".png"))

        def click(s):
            page.get_by_text(s, exact=True).first.click()

        def tick(n=2):
            for _ in range(n):
                with page.expect_response(lambda r: r.url.endswith("/tick")) as r:
                    pass
                d = r.value.json()
                assert "error" not in d, d
            return d

        try:
            initial = tick(4)
            assert initial["p"]["res"] == 1920
            assert initial["result"]["surface"]["fraction"] > 0.9
            assert not initial["result"]["surface"]["clipped"]
            assert not initial["result"]["stop"]
            shot("laboratuvar")
            print(
                "GPU",
                page.evaluate(
                    """async()=>[!!document.querySelector('#rig canvas'),!!(await navigator.gpu?.requestAdapter())]"""
                ),
            )
            page.click("#pull")
            assert tick(4)["state"]["x"] > 0
            page.click("#back")
            assert tick(4)["state"]["v"] < 0
            page.click("#reset")
            click("Kamera ve lens")
            click("115")
            assert tick()["result"]["surface"]["clipped"]
            click("Eni sığdır")
            assert not tick()["result"]["surface"]["clipped"]
            click("150")
            assert tick()["p"]["height"] == 150
            click("Kamera ve lens")
            for i, k in enumerate(["hole", "paint", "spot"]):
                page.select_option("#kind", k)
                page.fill("#size", str([6, 5, 2][i]))
                click("+ Kusur ekle")
                assert tick()["defects"][-1]["kind"] == k
                page.keyboard.press("d")
                page.keyboard.press("d")
                page.keyboard.press("d")
            click("Aydınlatma")
            page.check("#p_verifyPanel")
            pair = tick()["result"]["surface"]
            assert pair["panel"] == "Çift ışık"
            assert any(item.get("gain", 0) > 70 for item in pair["items"])
            page.uncheck("#p_verifyPanel")
            page.uncheck("#p_ledLeft")
            page.check("#p_shadow")
            assert tick()["p"]["shadow"] == 1
            click("Aydınlatma")
            click("Optik ve arızalar")
            page.check("#p_offline")
            assert "image" not in tick()
            page.uncheck("#p_offline")
            assert tick()["image"]
            click("Optik ve arızalar")
            page.set_viewport_size({"width": 1920, "height": 1080})
            click("Algoritmalar")
            page.select_option("#algorithm", "Guard")
            assert tick()["p"]["algorithm"] == "Guard"
            page.click("#rec")
            tick(5)
            page.click("#rec")
            shot("analiz")
            click("Kayıtlar")
            page.wait_for_selector(".index:not(:empty)")
            click("Oynat")
            page.wait_for_function("document.querySelector('.seek').value>0")
            click("Failure Hunter")
            page.fill(".n", "5")
            page.click(".go")
            page.wait_for_selector(".links a", timeout=45000)
            shot("arama")
            click("Raporlar")
            a = page.locator("#extra a").first
            assert page.request.get(a.evaluate("el=>el.href")).ok
            click("Simülasyon")
            page.select_option("#clock", label="Gemstone")
            assert tick(3)["state"]["temp"] is not None
            page.wait_for_timeout(2000)
            assert tick()["result"]
            assert not errors, errors
            print("UI PASS")
        except Exception:
            shot("error")
            print(errors[:5], page.locator("#log").text_content())
            raise
        finally:
            browser.close()
            server.shutdown()


if __name__ == "__main__":
    run()
