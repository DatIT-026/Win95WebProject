"""Time input to the next painted Radio control state, separate from audio onset."""
import os
from statistics import mean
from measure_windows import BenchmarkServer, TimedServer, Thread, partial, sync_playwright, ROOT

# Time a real tap, then check the result just past the next paint boundary.
WATCH = """selector => {
  const button = document.querySelector(selector);
  window.responseMs = null;
  button.addEventListener('pointerup', () => {
    const start = performance.now();
    button.addEventListener('click', () => requestAnimationFrame(() =>
      requestAnimationFrame(() => window.responseMs = Math.round(performance.now() - start))
    ), {once:true});
  }, {once:true});
}"""


def measure(browser, url, width, height):
    page = browser.new_page(viewport=dict(width=width, height=height), is_mobile=True, has_touch=True)
    session = page.context.new_cdp_session(page)
    session.send('Network.enable')
    session.send('Network.emulateNetworkConditions', dict(offline=False, latency=150,
                 downloadThroughput=125000, uploadThroughput=100000))
    session.send('Emulation.setCPUThrottlingRate', {'rate': 4})
    page.goto(url)
    count = page.locator('#songs button').count()
    if not count:
        raise RuntimeError('This check needs a nonempty playlist')
    times = []

    def tap(selector, condition):
        page.evaluate(WATCH, selector)
        page.tap(selector)
        page.wait_for_function('window.responseMs !== null')
        assert page.evaluate(condition), selector
        times.append(page.evaluate('window.responseMs'))

    tap('#showQueue', '!queue.hidden')
    tap('#hideQueue', 'queue.hidden')
    tap('#toggle', '!radio.player.paused')
    page.wait_for_function('radio.player.currentTime > .1')
    tap('#toggle', 'radio.player.paused')
    tap('#restart', '!radio.player.paused && radio.player.currentTime < 1')
    for index in range(1, 6):
        tap('#forward', f'playlist.selectedIndex === {index % count}')
    tap('#prev', f'playlist.selectedIndex === {4 % count}')
    tap('#stop', 'radio.player.paused && radio.player.currentTime < .1')
    print(width, 'ms', times, 'mean', round(mean(times), 1), 'max', max(times), flush=True)
    page.close()
    return mean(times) <= 300 and max(times) < 500


if __name__ == '__main__':
    with BenchmarkServer(('127.0.0.1', 0), partial(TimedServer, directory=str(ROOT))) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None)
        url = f'http://127.0.0.1:{server.server_port}/app/radio/index.html'
        results = [measure(browser, url, w, h) for w, h in [(393, 700), (768, 920), (640, 445)]]
        browser.close()
        server.shutdown()
    if not all(results):
        raise SystemExit(1)
