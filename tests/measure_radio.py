"""Compare Play to the media event and to the first Web Audio peak, in milliseconds."""
import argparse
import os
from measure_windows import BenchmarkServer, TimedServer, Thread, partial, sync_playwright, ROOT

PROBE = """() => {
  const audio = radio.player;
  window.timing = {};
  document.getElementById('btnPlay').addEventListener('click', () => {
    const start = performance.now();
    const elapsed = () => Math.round(performance.now() - start);
    audio.addEventListener('playing', () => timing.playing = elapsed(), {once:true});
    const samples = new Float32Array(256);
    const timer = setInterval(() => {
      if (!radio.analyser) return;
      radio.analyser.getFloatTimeDomainData(samples);
      if (samples.some(value => Math.abs(value) > 0.005)) {
        timing.signal = elapsed();
        clearInterval(timer);
      }
    }, 8);
  }, {capture:true, once:true});
}"""

def measure(browser, url, index, delay, speed, latency):
    page = browser.new_page(viewport=dict(width=393, height=852), is_mobile=True, has_touch=True)
    try:
        session = page.context.new_cdp_session(page)
        session.send('Network.enable')
        session.send('Network.emulateNetworkConditions', dict(offline=False, latency=latency,
                     downloadThroughput=speed * 125000, uploadThroughput=100000))
        page.goto(url)
        page.evaluate(PROBE)
        if index:
            page.select_option('#playlist', str(index))
        page.wait_for_timeout(delay)
        page.tap('#btnPlay')
        page.wait_for_function('timing.signal && timing.playing', timeout=10000)
        print(speed, 'Mbps', index, page.evaluate('timing'), flush=True)
    finally:
        page.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--delay', type=int, default=600, help='Milliseconds before tapping Play')
    args = parser.parse_args()
    handler = partial(TimedServer, directory=str(ROOT))
    with BenchmarkServer(('127.0.0.1', 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None)
        url = 'http://127.0.0.1:%d/app/radio/index.html' % server.server_port
        for speed, latency in [(10, 80), (1, 150)]:
            import json
            src = (ROOT / 'app/radio/radio-file/tracks.js').read_text(encoding='utf-8')
            for index in range(len(json.loads(src.split('=', 1)[1].strip().removesuffix(';')))):
                measure(browser, url, index, args.delay, speed, latency)
        browser.close()
        server.shutdown()
