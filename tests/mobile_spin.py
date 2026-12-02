"""Run: python -m playwright install chromium && python tests/mobile_spin.py."""
import os
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright

project = Path(__file__).resolve().parents[1]

with ThreadingHTTPServer(
    ("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=project)
) as server, sync_playwright() as playwright:
    Thread(target=server.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/"
    browser = playwright.chromium.launch(
        executable_path=os.getenv("CHROMIUM_EXECUTABLE") or None
    )
    try:
        for width in (320, 390, 768, 900, 901, 1440):
            page = browser.new_page(
                viewport={"width": width, "height": 850},
                reduced_motion="reduce",
                device_scale_factor=1,
            )
            page.route(
                "**/*",
                lambda route: route.continue_()
                if route.request.url.startswith(url)
                else route.abort(),
            )
            page.goto(url, wait_until="load")
            before = page.locator("#resultText").inner_text()
            page.locator("#spinButton").click()
            page.wait_for_function("!document.querySelector('#spinAgainButton').disabled")
            assert page.locator("#resultText").inner_text() != before
            measured = page.evaluate("document.documentElement.scrollWidth")
            assert measured == width, f"Spin at {width}px created a {measured}px document"
            page.set_viewport_size({"width": width + 4, "height": 850})
            page.wait_for_function(
                "() => {const wheel = document.querySelector('#wheel');"
                "return wheel.width === wheel.clientWidth;}"
            )
            page.close()
    finally:
        browser.close()
        server.shutdown()
