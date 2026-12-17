"""Exercise the built UI against a disposable session store, including paused edits."""

from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch
from playwright.sync_api import sync_playwright, expect
from server import Handler, ThreadingHTTPServer


def run():
    with (
        TemporaryDirectory() as tmp,
        patch("server.RUNS", Path(tmp)),
        ThreadingHTTPServer(("127.0.0.1", 0), Handler) as srv,
        sync_playwright() as pw,
    ):
        Thread(target=srv.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page(viewport={"width": 1366, "height": 768})
        page.set_default_timeout(5000)
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on(
            "console", lambda m: errors.append(m.text) if m.type == "error" else None
        )
        page.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)

        def click(name):
            page.get_by_text(name, exact=True).first.click()

        def count(n):
            expect(page.locator("#pins span")).to_have_count(n)
            expect(page.locator("#markList>div")).to_have_count(n)

        def shot(name):
            page.screenshot(path=Path(".tools") / (name + ".png"))

        def place(selector, x, y):
            box = page.locator(selector).bounding_box()
            page.mouse.click(box["x"] + x * box["width"], box["y"] + y * box["height"])

        try:
            page.goto(f"http://127.0.0.1:{srv.server_port}")
            page.wait_for_selector("#cam[src]")
            page.click("#play")
            click("Kusur laboratuvarı")
            page.wait_for_selector("#surface[src]")
            count(0)
            # The exposed left strip is plate. It must reject placement.
            place("#surface", 0.01, 0.5)
            expect(page.locator("#markNote")).to_contain_text("kumaşın dışında")
            count(0)
            page.click("#rec")
            for i, kind in enumerate(
                ["hole", "paint", "spot", "thread", "oil", "object", "thin"]
            ):
                page.select_option("#kind", kind)
                page.fill("#size", str([5, 6, 2, 10, 6, 5, 8][i]))
                if kind == "paint":
                    page.locator("#size").press("Tab")
                    page.locator("#settings details details summary").first.click()
                    page.select_option("#color", "blue")
                page.click("#addMark")
                count(i + 1)
            page.click("#rec")
            page.select_option("#kind", "hole")
            place("#surface", 0.22, 0.31)
            count(8)
            place("#cam", 0.72, 0.65)
            count(9)
            shot("editor")
            page.get_by_text("Sil", exact=True).first.click()
            count(8)
            page.click("#undo")
            count(7)
            page.click("#clear")
            count(0)
            page.click("#scatter")
            count(1)
            page.click("#clear")
            count(0)
            click("Simülasyon")
            page.mouse.dblclick(765, 420)
            expect(page.locator("#stats")).to_contain_text("1 kusur")
            expect(page.locator("#rigPins span")).to_be_visible()
            shot("three")
            click("Kusur laboratuvarı")
            click("Kadrajla")
            count(1)
            click("Kayıtlar")
            page.wait_for_selector(".idx:not(:empty)")
            page.click("#addMark")
            expect(page.locator("#markNote")).to_contain_text("Canlıya dön")
            page.locator(".seek").press("End")
            expect(page.locator("#stats")).to_contain_text("7 kusur")
            page.click(".again")
            expect(page.locator(".info")).to_contain_text("Yeni analiz")
            page.click(".live")
            expect(page.locator("#stats")).to_contain_text("1 kusur")
            page.set_viewport_size({"width": 1920, "height": 1080})
            click("Kamera")
            page.wait_for_selector("#largeCamera[src]")
            place("#largeCamera", 0.5, 0.5)
            expect(page.locator("#stats")).to_contain_text("2 kusur")
            click("Kusur laboratuvarı")
            page.click("#clear")
            count(0)
            # Kadrajla moved the textile laterally. The optical axis is on fabric.
            place("#surface", 0.5, 0.33)
            count(1)
            assert not errors, errors
            print("DEFECT UI PASS")
        except Exception:
            shot("defect-error")
            print(errors[:4], page.inner_text("#markNote"), page.inner_text("#log"))
            raise
        finally:
            browser.close()
            srv.shutdown()


if __name__ == "__main__":
    run()
