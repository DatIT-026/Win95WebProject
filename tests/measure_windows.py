"""Measure local app readiness with an empty Chromium cache and fixed network conditions."""
import argparse
from functools import partial
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
from statistics import median
from threading import Thread

from playwright.sync_api import sync_playwright
from test_desktop import ROOT, Server


class BenchmarkServer(ThreadingHTTPServer):
    # A burst of six parallel HTTP/1.1 connections can exceed the default queue.
    request_queue_size = 64


class TimedServer(Server):
    protocol_version = 'HTTP/1.1'

    def handle(self):
        try:
            super().handle()
        except (ConnectionResetError, BrokenPipeError):
            # Switching tracks and closing a page cancel open media requests.
            pass

    def end_headers(self):
        self.send_header('Cache-Control', 'max-age=600')
        super().end_headers()


# Start immediately before activation. A title bar alone does not count.
OPEN = """async name => {
  const win = document.querySelector('fos-window[name="' + name + '"]');
  const frame = () => new Promise(r => requestAnimationFrame(r));
  const start = performance.now();
  const timeout = new Promise((_, reject) => setTimeout(() => reject(Error(name)), 20000));
  async function ready() {
    win.open();
    const embedded = win.querySelector('iframe');
    if (embedded) {
      await new Promise(r => embedded.addEventListener('load', r, {once:true}));
      const doc = embedded.contentDocument;
      const control = {radio:'#btnPlay', browser:'#url-input', thispc:'button'}[name];
      const empty = name === 'radio' && doc?.body.textContent.includes('No tracks');
      if (!doc?.querySelector(control) && !empty) throw Error('No ' + control);
      await Promise.all([...doc.images].map(i => i.decode()));
    } else if (name === 'art3d') {
      const gallery = win.querySelector('#art3dicons');
      while (!gallery.children.length && !document.querySelector('#album-status').textContent.startsWith('No matching')) await frame();
      const bounds = gallery.getBoundingClientRect();
      const visible = [...gallery.querySelectorAll('img')].filter(i => {
        const box = i.getBoundingClientRect();
        return box.top < bounds.bottom && box.bottom > bounds.top;
      });
      while (visible.some(i => !i.src || !i.complete)) await frame();
      await Promise.all(visible.map(i => i.decode()));
    } else {
      const images = [...win.querySelectorAll('img')];
      while (images.some(i => !i.complete || !i.naturalWidth)) await frame();
      await Promise.all(images.map(i => i.decode()));
    }
    await frame();
    return Math.round(performance.now() - start);
  }
  return Promise.race([ready(), timeout]);
}"""

PHOTO = """async index => {
  const start = performance.now();
  document.querySelector(index ? '#next' : '#art3dicons button').click();
  const img = document.querySelector('#main-display-img');
  const clip = document.querySelector('.image-area video');
  if (clip) {
    const poster = new Image();
    poster.src = clip.poster;
    await poster.decode();
    await new Promise(requestAnimationFrame);
    return ['poster/' + clip.getAttribute('aria-label'), Math.round(performance.now() - start)];
  }
  while (!img.hasAttribute('src')) {
    if (performance.now() - start > 15000) throw Error('Image never loaded');
    await new Promise(requestAnimationFrame);
  }
  await img.decode();
  await new Promise(r => requestAnimationFrame(r));
  return [img.alt, Math.round(performance.now() - start)];
}"""


def measure(browser, url, mobile, idle, photos, tablet=False, weak=False, cpu=1):
    viewport = dict(width=393, height=852) if mobile else dict(width=1366, height=768)
    if tablet:
        viewport = dict(width=768, height=1024)
    density = 2 if tablet else 3 if mobile else 1
    page = browser.new_page(viewport=viewport, is_mobile=mobile, has_touch=mobile,
                            device_scale_factor=density)
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('response', lambda r: errors.append(r.url) if r.status >= 400 else None)
    cdp = page.context.new_cdp_session(page)
    cdp.send('Emulation.setCPUThrottlingRate', {'rate': cpu})
    cdp.send('Network.enable')
    cdp.send('Network.emulateNetworkConditions', dict(offline=False, latency=150 if weak else 80,
             downloadThroughput=125000 if weak else 1250000, uploadThroughput=250000))
    pending = set()
    page.on('request', lambda request: pending.add(request.url))
    page.on('requestfinished', lambda request: pending.discard(request.url))
    page.on('requestfailed', lambda request: pending.discard(request.url))
    try:
        page.goto(url)
    except Exception as error:
        raise RuntimeError(f'Navigation failed with pending requests {sorted(pending)}') from error
    row = {'desktop': page.evaluate("""async () => {
      const icons = [...document.querySelectorAll('#mainDesktop > fos-icon img')];
      if (icons.length !== 6) throw Error('Missing desktop shortcut');
      await Promise.all(icons.map(i => i.decode()));
      return Math.round(performance.now());
    }""")}
    page.wait_for_timeout(idle)
    for name in ('thispc', 'aboutme', 'games', 'radio', 'browser', 'art3d'):
        row[name] = page.evaluate(OPEN, name)
        if name == 'art3d' and photos:
            count = page.locator('#art3dicons button').count()
            for index in range(count):
                filename, ms = page.evaluate(PHOTO, index)
                row['photo/' + filename] = ms
        page.evaluate('name => document.querySelector("fos-window[name=" + name + "]").close()', name)
    page.close()
    if errors:
        raise RuntimeError(errors)
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--runs', type=int, default=3)
    parser.add_argument('--idle', type=int, default=0, help='Milliseconds after startup before opening apps')
    parser.add_argument('--photos', action='store_true', help='Open every photo once on the first mobile run')
    parser.add_argument('--tablet', action='store_true', help='Run only the 768 × 1024 touch profile')
    parser.add_argument('--cpu', type=int, default=1, help='Chromium CPU slowdown factor')
    parser.add_argument('--weak', action='store_true', help='Use 1 Mbps download and 150 ms latency')
    parser.add_argument('--strict', action='store_true', help='Fail at 500 ms or a mean above 300 ms per operation')
    args = parser.parse_args()
    if args.runs < 1 or args.idle < 0 or args.cpu < 1:
        parser.error('Use a positive run count and a nonnegative idle delay.')
    handler = partial(TimedServer, directory=str(args.root.resolve(strict=True)))
    too_slow = False
    with BenchmarkServer(('127.0.0.1', 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        url = 'http://127.0.0.1:%d/Win95WebProject/' % server.server_port
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None)
        print('Chromium', browser.version, '1 Mbps, 150 ms' if args.weak else '10 Mbps, 80 ms', 'idle', args.idle, 'ms, CPU slowdown', args.cpu)
        for mobile in ((True,) if args.tablet else (False, True)):
            print('Tablet' if args.tablet else 'Phone' if mobile else 'Desktop', flush=True)
            rows = []
            for n in range(args.runs):
                row = measure(browser, url, mobile, args.idle, args.photos and mobile and n == 0, args.tablet, args.weak, args.cpu)
                print(json.dumps(row), flush=True)
                rows.append(row)
            for key in rows[0]:
                values = [r[key] for r in rows if key in r]
                worst = max(values)
                avg = sum(values) / len(values)
                too_slow |= worst >= 500 or avg > 300
                label = 'OVER LIMIT' if worst >= 500 else 'CHECK' if avg > 300 else 'OK'
                print(key, 'mean', round(avg, 1), 'median', median(values), 'ms, max', worst, 'ms', label)
        browser.close()
        server.shutdown()
    if args.strict and too_slow:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
