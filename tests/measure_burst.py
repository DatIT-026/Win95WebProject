"""Measure decoded tile feedback separately from full display copies during rapid navigation."""
import os
from measure_windows import BenchmarkServer, TimedServer, Thread, partial, sync_playwright, ROOT, OPEN

def run(browser, url, rate, latency):
    page = browser.new_page(viewport=dict(width=393, height=852), is_mobile=True, has_touch=True)
    session = page.context.new_cdp_session(page)
    session.send('Network.enable')
    session.send('Network.emulateNetworkConditions', dict(offline=False, latency=latency,
                downloadThroughput=rate * 125000, uploadThroughput=100000))
    page.goto(url)
    print(rate, 'Mbps, Browser cold (ms)', page.evaluate(OPEN, 'browser'))
    page.evaluate("document.querySelector('[name=browser]').close()")
    print('Album (ms)', page.evaluate(OPEN, 'art3d'))
    print(page.evaluate("""async () => {
      const tiles = [...document.querySelectorAll('#art3dicons button')];
      if (!tiles.length) return 'Empty album';
      const img = document.querySelector('#main-display-img');
      const quick = document.querySelector('.quick-photo');
      const frame = () => new Promise(requestAnimationFrame);
      const samples = [];
      let t, lastClip;
      const count = Math.min(10, tiles.length);
      for(let i=0; i<count; i++){
        t=performance.now();
        (i ? document.querySelector('#next') : tiles[0]).click();
        lastClip = document.querySelector('.image-area video');
        if (lastClip) {
          if (lastClip.getAttribute('aria-label') !== tiles[i].title) throw Error('Stale clip');
          const poster = new Image();
          poster.src = lastClip.poster;
          await poster.decode();
          await frame();
          samples.push(Math.round(performance.now()-t));
          await new Promise(r=>setTimeout(r,65));
          continue;
        }
        const visible = quick.hidden ? img : quick;
        await visible.decode();
        await frame();
        if (img.alt !== tiles[i].title || getComputedStyle(visible).visibility !== 'visible')
          throw Error('Stale viewer');
        if (visible === quick && quick.currentSrc !== tiles[i].querySelector('img').currentSrc)
          throw Error('Wrong preview');
        samples.push(Math.round(performance.now()-t));
        await new Promise(r=>setTimeout(r,65));
      }
      if (lastClip) return {feedbackMs:samples, finalPosterMs:samples.at(-1)};
      while (!img.hasAttribute('src') || !quick.hidden) {
        if (performance.now()-t > 15000) throw Error('Display copy timed out');
        await frame();
      }
      await img.decode();
      if(img.alt !== tiles[count-1].title) throw Error('Wrong final selection');
      return {feedbackMs:samples, finalMs:Math.round(performance.now()-t)};
    }"""))
    page.close()

if __name__ == '__main__':
    handler = partial(TimedServer, directory=str(ROOT))
    with BenchmarkServer(('127.0.0.1', 0), handler) as server, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None)
        for rate, latency in [(10,80), (1,150)]:
            run(browser, 'http://127.0.0.1:%d/Win95WebProject/' % server.server_port, rate, latency)
        browser.close()
        server.shutdown()
