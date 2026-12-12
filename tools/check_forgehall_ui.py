"""Optional Edge smoke check. Run with python -m tools.check_forgehall_ui."""
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

from src.research.workstation.server import make_server
from src.research.workstation.store import Store


def exercise(page, port, scout):
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(f"http://127.0.0.1:{port}/")
    page.wait_for_selector(".title-menu")
    for width, height in [(390, 844), (1280, 720), (1920, 1080), (2560, 1350)]:
        page.set_viewport_size({"width": width, "height": height})
        assert page.evaluate("[document.documentElement.scrollWidth, "
                             "document.documentElement.scrollHeight]") == [width, height]
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    assert page.input_value("#forge-question")
    if scout:
        page.click("#scout-settings summary")
        page.check("#comparison")
    else:
        page.check("input[value=demo]")
    page.click("#forge-submit")
    if scout:
        for width, height in [(390, 844), (1280, 720), (2560, 1350)]:
            page.set_viewport_size({"width": width, "height": height})
            assert page.evaluate("document.documentElement.scrollWidth") == width
        page.click("#blind-sheet")
        page.wait_for_selector(".modal-card")
        assert page.locator(".modal-card details").count() == 6
        page.keyboard.press("Escape")
        assert page.locator(".proposals article").count() == 2
    page.click("#stock-btn")
    page.wait_for_selector("#seal-owner", timeout=180000)
    campaign = page.url.rsplit("/", 1)[-1]
    assert campaign.startswith("CAM-")
    assert page.input_value("#seal-owner") == "James"
    assert page.is_disabled("#seal-submit")
    page.click("#anvil-detail summary")
    assert page.locator(".exp-row").count() == (2 if scout else 3)

    # Only the isolated synthetic fixture created in this process is sealed.
    page.fill("#seal-hash", page.locator("[data-copy]").first.get_attribute("data-copy"))
    page.click("#seal-submit")
    page.wait_for_selector("[data-experiment]", timeout=180000)
    assert page.locator("[data-experiment]").count() == (2 if scout else 3)
    page.locator("[data-experiment]").first.click()
    page.wait_for_selector(".modal-card")
    page.keyboard.press("Escape")
    page.click("[data-route=blade]")
    page.locator(f'.build-chip[href="#/blade/{campaign}"]').click()
    page.wait_for_selector(".results")
    page.click("[data-route=armoury]")
    page.wait_for_selector(".column")
    page.locator(".outcome").first.click()
    page.wait_for_selector(".bundle")
    assert page.locator(".record").count() > 0
    assert not errors, errors


def main():
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        store = Store(root=Path(tmp) / "hall", repo=Path(__file__).resolve().parents[1])
        with make_server(store) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                browser = pw.chromium.launch(channel="msedge")
                for scout in (True, False):
                    page = browser.new_page()
                    exercise(page, server.server_port, scout)
                    page.close()
                browser.close()
            finally:
                server.shutdown()
                thread.join()
                store.dispose()
    print("Forge Hall synthetic browser check passed")


if __name__ == "__main__":
    main()
