"""Gemensamma fixturer för alla tester: en lokal webbserver för sajten och en Chromium-webbläsare.
Sätt CHROMIUM_PATH om du vill använda en redan installerad Chromium."""
import functools, http.server, os, socketserver, threading

import pytest
from playwright.sync_api import sync_playwright

W = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(scope="session")
def bas():
    class Tyst(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.TCPServer(("127.0.0.1", 0), functools.partial(Tyst, directory=W))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/"
    srv.shutdown()


@pytest.fixture(scope="session")
def webblasare():
    with sync_playwright() as p:
        exe = os.environ.get("CHROMIUM_PATH")  # valfritt: egen Chromium
        b = p.chromium.launch(executable_path=exe) if exe else p.chromium.launch()
        yield b
        b.close()


