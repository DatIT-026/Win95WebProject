"""Measure requested file sizes for one or more local project directories."""

import os
from functools import partial
from http.server import ThreadingHTTPServer
from pathlib import Path
import sys
from threading import Thread
from urllib.parse import unquote, urlsplit

from playwright.sync_api import sync_playwright
from test_desktop import ROOT, Server


def measure(browser, directory):
    handler = partial(Server, directory=str(directory))
    server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
    Thread(target=server.serve_forever, daemon=True).start()
    base = 'http://127.0.0.1:%d/Win95WebProject/' % server.server_port
    try:
        for run in range(1, 4):
            page = browser.new_page(viewport={'width': 1280, 'height': 800})
            files, external, failures = [], [], []

            def observe(route):
                url = route.request.url
                if url.startswith(base):
                    filename = unquote(urlsplit(url).path.removeprefix('/Win95WebProject/'))
                    files.append(directory / (filename or 'index.html'))
                    route.continue_()
                else:
                    external.append(url)
                    route.abort()

            page.route('**/*', observe)
            page.on('response', lambda r: failures.append(r.url) if r.status >= 400 else None)
            page.goto(base)
            page.wait_for_timeout(2000)
            print(directory.name, run, {
                'requests': len(files),
                'external_blocked': len(external),
                'failed_responses': len(failures),
                'unique_file_bytes': sum(f.stat().st_size for f in set(files) if f.is_file()),
                'frames_in_desktop': page.locator('iframe').count(),
            }, flush=True)
            page.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None)
        print('Chromium', browser.version)
        for folder in sys.argv[1:] or [ROOT]:
            measure(browser, Path(folder).resolve(strict=True))
        browser.close()
