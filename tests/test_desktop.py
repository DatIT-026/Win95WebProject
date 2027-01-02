"""Offline Playwright regression checks. External sites are deterministic fixtures."""
import json
import os
import re
import shutil
import sys
from base64 import b64encode
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
import unittest
from urllib.parse import unquote, urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
# Use a repeatable gallery for keyboard, touch and filename assertions.
# test_release.py opens the actual collection from the packaged site.
ALBUM = [{'file': f'{i}.jpg', 'thumb': f'{i}.jpg'} for i in range(1, 7)]
PHOTO_COUNT = len(ALBUM)



def radio_fixture(target):
    # Transport tests exercise five fixed positions and particular failure paths.
    # Only the temporary fixture uses stand-ins if a maintainer changes the music.
    # The release test always plays the actual catalog.
    folder = target / 'app/radio/radio-file'
    manifest = folder / 'tracks.js'
    tracks = json.loads(manifest.read_text(encoding='utf-8').split('=', 1)[1].strip().removesuffix(';'))
    original = [
        ('Lemon-Tree.mp3', 'Lemon Tree - Fool❜s Garden'),
        ('Never_Gonna_Give_You_Up_Rick_Astley.mp3', 'Never Gonna Give You Up - Rick Astley'),
        ('AlanWalker-Fade.mp3', 'Fade - Alan Walker'),
        ('AlanWalker-Spectre.mp3', 'Spectre - Alan Walker'),
        ('AlanWalker-All_Falls_Down.mp3', 'All Fall Down - ft. Noah Cyrus & Digital Farm Animals'),
    ]
    if [(t['file'], t['name']) for t in tracks] == original:
        return
    import io
    import wave
    from hashlib import sha256
    # A short PCM signal avoids requiring an encoder on CI. Chromium detects
    # the WAV header even at the fixed test URLs.
    data = io.BytesIO()
    with wave.open(data, 'wb') as stream:
        stream.setparams((1, 1, 8000, 0, 'NONE', ''))
        stream.writeframes(bytes([128, 160, 192, 160, 128, 96, 64, 96]) * 24000)
    tone = data.getvalue()
    offline = folder / 'offline'
    offline.mkdir(exist_ok=True)
    rows = []
    for name, title in original:
        path = folder / name
        if not path.exists():
            path.write_bytes(tone)
        raw = path.read_bytes()
        (offline / (path.stem + '.js')).write_bytes(
            b"document.currentScript.audio = 'data:audio/mpeg;base64," + b64encode(raw) + b"';\n")
        rows.append(dict(file=name, name=title, slug=path.stem,
                         version=sha256(raw).hexdigest()[:16], seconds=24))
    manifest.write_text('window.radioTracks = ' + json.dumps(rows) + ';', encoding='utf-8')


def make_desktop_fixture(target):
    shutil.copyfile(ROOT / 'index.html', target / 'index.html')
    for name in ('app', 'assets', 'tools', 'docs'):
        shutil.copytree(ROOT / name, target / name)
    radio_fixture(target)
    folder = target / '3d'
    (folder / 'thumbs').mkdir(parents=True)
    for photo in ALBUM:
        shutil.copyfile(ROOT / 'assets/img/young-me.jpg', folder / photo['file'])
        shutil.copyfile(ROOT / 'app/browser/img/google-logo.jpg', folder / 'thumbs' / photo['thumb'])
    (folder / 'photos.js').write_text('window.albumPhotos = ' + json.dumps(ALBUM) + ';', encoding='utf-8')


def layout_sizes():
    phones_and_tablets = [
        (240, 320), (280, 653), (320, 480), (320, 568), (375, 667), (375, 812),
        (360, 800), (390, 844), (393, 852), (412, 915), (430, 932), (414, 896),
        (480, 854), (540, 720), (600, 960), (768, 1024), (800, 1280),
        (820, 1180), (912, 1368), (1024, 1366),
    ]
    yield from phones_and_tablets
    yield from ((h, w) for w, h in phones_and_tablets)
    yield from [
        (529, 320), (530, 320), (649, 421), (650, 420), (651, 421), (799, 421),
        (800, 421), (801, 421), (802, 422), (1024, 600), (1280, 720), (1280, 800),
        (1366, 768), (1440, 900), (1536, 864), (1600, 900), (1917, 913),
        (1920, 1080), (2560, 1440), (3440, 1440), (3840, 2160),
    ]


class Server(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def translate_path(self, path):
        if path.startswith('/Win95WebProject/'):
            path = path[len('/Win95WebProject'):]
        return super().translate_path(path)

    def send_head(self):
        # SimpleHTTPRequestHandler ignores byte ranges. Chrome reports a
        # zero-length seekable range even when the whole MP3 has arrived.
        path = Path(self.translate_path(self.path))
        self.remaining = None
        if path.suffix.lower() not in {'.mp3', '.webm', '.mp4'} or not path.is_file():
            return super().send_head()
        gate = getattr(self.server, 'media_gate', None)
        if gate and path.name == gate[0]:
            gate[1].wait(10)
        size = path.stat().st_size
        match = re.fullmatch(r'bytes=(\d+)-(\d*)', self.headers.get('Range', ''))
        start = int(match[1]) if match else 0
        end = min(size - 1, int(match[2])) if match and match[2] else size - 1
        if end < start:
            self.send_error(416)
            return None
        self.send_response(206 if match else 200)
        self.send_header('Accept-Ranges', 'bytes')
        if match:
            self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        self.remaining = end - start + 1
        self.send_header('Content-Length', str(self.remaining))
        self.send_header('Content-Type', self.guess_type(str(path)))
        self.end_headers()
        stream = path.open('rb')
        stream.seek(start)
        return stream

    def copyfile(self, source, outputfile):
        try:
            if self.remaining is None:
                return super().copyfile(source, outputfile)
            while self.remaining:
                chunk = source.read(min(65536, self.remaining))
                if not chunk:
                    break
                outputfile.write(chunk)
                self.remaining -= len(chunk)
        except (ConnectionResetError, BrokenPipeError):
            pass  # Media frames can be closed during transfer.


class Desktop(unittest.TestCase):
    layout_engine = None

    @classmethod
    def setUpClass(cls):
        fixture = TemporaryDirectory()
        cls.addClassCleanup(fixture.cleanup)
        cls.root = Path(fixture.name)
        make_desktop_fixture(cls.root)
        cls.server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Server, directory=str(cls.root)))
        Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = 'http://127.0.0.1:%d/Win95WebProject/' % cls.server.server_port
        cls.pw = sync_playwright().start()
        engine = getattr(cls.pw, cls.layout_engine or 'chromium')
        options = {}
        if engine.name == 'chromium':
            options['executable_path'] = os.getenv('CHROMIUM_PATH') or None
            if cls.layout_engine:
                options['ignore_default_args'] = ['--hide-scrollbars']
        else:
            options['executable_path'] = engine.executable_path
        cls.browser = engine.launch(**options)
        print(engine.name, cls.browser.version, flush=True)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.pw.stop()
        cls.server.shutdown()
        cls.server.server_close()

    def setUp(self):
        self.external = []
        self.requests = []
        self.errors = []
        self.context = self.browser.new_context(viewport={'width': 1280, 'height': 800}, has_touch=True)
        self.context.route('**/*', self.route)
        self.page = self.context.new_page()
        self.page.set_default_timeout(15000 if self.layout_engine else 6500)
        self.page.on('pageerror', lambda error: self.errors.append(str(error)))
        self.page.on('response', lambda r: self.errors.append(r.url)
                     if r.status >= 400 and r.url.startswith(self.base) else None)
        self.page.goto(self.base)
        self.page.wait_for_selector('#mainDesktop > fos-icon')

    def route(self, route):
        url = route.request.url
        if url.startswith('file:'):
            route.continue_()
        elif url.startswith(self.base):
            self.requests.append(url)
            route.continue_()
        else:
            self.external.append(url)
            headers = {'X-Frame-Options': 'DENY'} if 'blocked.test' in url else {}
            route.fulfill(status=200, content_type='text/html', headers=headers,
                          body='<h1>Preview fixture</h1><button>Example</button>')

    def tearDown(self):
        self.context.close()
        self.assertFalse(self.errors)

    def win(self, name):
        return self.page.locator('fos-window[name="' + name + '"]')

    def task(self, name):
        return self.page.locator('#tasks button[data-window="' + name + '"]')

    def launch(self, name):
        self.page.locator('fos-menu').click()
        self.page.locator('fos-menu-item[href="' + name + '"]').click()
        expect(self.win(name)).to_be_visible()
        return self.win(name)

    def test_startup(self):
        self.page.wait_for_load_state('networkidle')
        expect(self.page.locator('#mainDesktop > fos-icon')).to_have_count(6)
        expect(self.page.locator('fos-menu-item')).to_have_count(6)
        expect(self.page.locator('iframe')).to_have_count(0)
        self.assertFalse(self.external)
        files = {unquote(urlsplit(url).path.removeprefix('/Win95WebProject/')) or 'index.html'
                 for url in self.requests}
        self.assertFalse([f for f in files if f.startswith(('3d/', 'app/'))])
        size = sum((self.root / f).stat().st_size for f in files)
        print('Cold start:', len(self.requests), 'requests,', size, 'unique local file bytes', flush=True)
        self.assertNotIn('assets/js/controllers/album.js', files)
        self.assertLess(size, 100_000)

    def test_shortcuts_and_menu(self):
        for name in ('thispc', 'aboutme', 'games', 'radio', 'art3d', 'browser'):
            self.page.locator('#mainDesktop > fos-icon[href="' + name + '"]').dblclick()
            win = self.win(name)
            expect(win).to_be_visible()
            self.launch(name)
            expect(self.task(name)).to_have_count(1)
            win.locator('#close').click()
            expect(win).to_be_hidden()
            expect(self.task(name)).to_have_count(0)

    def test_drag_resize_and_restore(self):
        win = self.launch('browser')
        title = win.locator('#winTitle')
        mouse = self.page.mouse
        area = self.page.locator('#mainDesktop').bounding_box()
        bar = self.page.locator('fos-bar').bounding_box()
        self.assertEqual(area['height'], bar['y'])
        title.hover()
        mouse.down()
        mouse.move(1278, 799, steps=8)
        mouse.up()
        box = win.bounding_box()
        self.assertEqual(box['x'] + box['width'], 1280)
        self.assertEqual(box['y'] + box['height'], bar['y'])
        mouse.move(600, 350)
        self.assertEqual(box, win.bounding_box())
        title.hover()
        mouse.down()
        mouse.move(1, 1, steps=5)
        mouse.up()
        self.assertEqual((win.bounding_box()['x'], win.bounding_box()['y']), (0, 0))
        grip = win.locator('#grip').bounding_box()
        mouse.move(grip['x'] + grip['width'] - 3, grip['y'] + grip['height'] - 2)
        mouse.down()
        mouse.move(650, 410, steps=5)
        mouse.up()
        normal = win.bounding_box()
        self.assertLess(normal['width'], box['width'])
        title.dblclick()
        self.assertEqual(win.bounding_box(), area)
        win.locator('#max').click()
        self.assertEqual(win.bounding_box(), normal)
        win.locator('#max').click()
        self.page.set_viewport_size({'width': 850, 'height': 510})
        self.assertEqual(win.bounding_box(), self.page.locator('#mainDesktop').bounding_box())
        win.locator('#max').click()
        self.assertLessEqual(win.bounding_box()['height'], self.page.locator('fos-bar').bounding_box()['y'])

    def test_switch_minimize_and_arrange(self):
        self.page.set_viewport_size({'width': 720, 'height': 500})
        for name in ('thispc', 'aboutme', 'games', 'radio', 'art3d', 'browser'):
            self.launch(name)
        for name in ('cmiyc', 'genius', 'invaderz', 'scramble'):
            self.task('games').click()
            self.page.locator('#gamesIcons fos-icon[href="' + name + '"]').dblclick()
        self.task('art3d').click()
        self.page.locator('#art3dicons button').first.click()
        expect(self.page.locator('#tasks button')).to_have_count(11)
        self.page.locator('#all-tasks').click()
        expect(self.page.locator('#window-options button')).to_have_count(11)
        self.page.locator('#minimize-all').click()
        expect(self.page.locator('fos-window:visible')).to_have_count(0)
        self.page.locator('#all-tasks').click()
        self.page.locator('#window-options button').filter(has_text='PC Care').click()
        expect(self.win('thispc')).to_be_visible()
        self.page.locator('#all-tasks').click()
        self.page.locator('#arrange').click()
        expect(self.page.locator('fos-window:visible')).to_have_count(11)
        for win in self.page.locator('fos-window').all():
            box = win.bounding_box()
            self.assertGreaterEqual(min(box['x'], box['y']), 0)
            self.assertLessEqual(box['x'] + box['width'], 720)
            self.assertLessEqual(box['y'] + box['height'], self.page.locator('fos-bar').bounding_box()['y'])
        expect(self.page.locator('fos-window[active]')).to_have_count(1)

    def test_browser_navigation(self):
        win = self.launch('browser')
        ui = win.frame_locator('iframe')
        address = ui.locator('#url-input')
        expect(address).to_have_value('http://www.google.com/')
        expect(ui.locator('#back')).to_be_disabled()
        address.fill('example.test')
        address.press('Enter')
        preview = ui.frame_locator('#browser-frame')
        expect(preview.locator('h1')).to_have_text('Preview fixture')
        self.assertEqual(self.external, ['https://example.test/'])
        address.fill('https://two.test/path?q=2')
        ui.locator('.go-btn').click()
        expect(preview.locator('h1')).to_be_visible()
        ui.locator('#back').click()
        expect(address).to_have_value('https://example.test/')
        ui.locator('#forward').click()
        expect(address).to_have_value('https://two.test/path?q=2')
        ui.locator('#reload').click()
        expect(preview.locator('h1')).to_be_visible()
        ui.locator('#home').click()
        expect(ui.locator('#start')).to_be_visible()
        ui.locator('a', has_text='Linux').click()
        expect(address).to_have_value('https://oldlinux.org/')
        self.task('browser').click()
        self.task('browser').click()
        expect(address).to_have_value('https://oldlinux.org/')
        win.locator('#close').click()
        self.launch('browser')
        expect(address).to_have_value('http://www.google.com/')
        expect(ui.locator('#back')).to_be_disabled()
        self.assertEqual(self.page.url, self.base)

    def test_train_pointer_lock(self):
        demo = 'https://datit-026.github.io/Train-Ride-Online-Demo/'
        self.page.route(demo, lambda route: route.fulfill(content_type='text/html', body="""
          <canvas id="ride" width="290" height="190"></canvas>
          <script>
            const ride = document.querySelector('#ride');
            ride.onpointerdown = () => ride.requestPointerLock();
            // Model the demo's Escape handling in headless Chromium.
            document.onkeydown = e => { if (e.key === 'Escape') document.exitPointerLock(); };
          </script>"""))
        self.page.goto((self.root / 'index.html').as_uri())
        ui = self.launch('browser').frame_locator('iframe')
        address = ui.locator('#url-input')
        address.fill(demo)
        address.press('Enter')
        frame = ui.locator('#browser-frame')
        expect(frame).to_have_attribute('sandbox', 'allow-scripts allow-pointer-lock')
        ride = ui.frame_locator('#browser-frame').locator('#ride')
        box = ride.bounding_box()
        self.page.mouse.click(box['x'] + 50, box['y'] + 50)
        inner = frame.element_handle().content_frame()
        inner.wait_for_function("document.pointerLockElement === document.querySelector('#ride')")
        self.page.keyboard.press('Escape')
        inner.wait_for_function('!document.pointerLockElement')
        for path in [demo.replace('Demo/', 'Demo-copy/'), demo.replace('.io/', '.io.example.test/')]:
            address.fill(path)
            address.press('Enter')
            expect(frame).to_have_attribute('sandbox', 'allow-scripts')

    def test_taskbar_classic_sizes(self):
        for w, h, bar_height in [(1280, 800, 40), (393, 852, 42), (768, 1024, 42), (1024,768,40)]:
            self.page.set_viewport_size(dict(width=w, height=h))
            bar = self.page.locator('fos-bar').bounding_box()
            y = h - (bar_height + 32) / 2
            self.assertEqual(bar['height'], bar_height)
            self.assertEqual(self.page.locator('.start-label').bounding_box(),dict(x=10,y=y,width=72,height=32))
            self.assertEqual(self.page.locator('#clock').bounding_box(),dict(x=w-72,y=y,width=62,height=32))
            self.page.locator('fos-menu').tap()
            expect(self.page.locator('.menu-list strong')).to_have_text('Menu (1.8.2.5)')
            # Reference 1.7.2.0 at 100%: 162px content, 16px insets, 1px borders.
            box = self.page.locator('.menu-list').bounding_box()
            label = self.page.locator('.menu-list strong').bounding_box()
            self.assertEqual((box['width'], label['width'], label['x'] - box['x']), (196, 166, 15))
            self.assertEqual(box['y'] + box['height'], bar['y'])
            self.page.locator('fos-menu-item[href=aboutme]').tap()
            win = self.win('aboutme')
            self.assertEqual(win.locator('#winTitle').bounding_box()['height'],25)
            expect(win.locator('#winTitle')).to_have_css('text-align', 'center')
            self.assertEqual(win.locator('#close').bounding_box()['width'],24)
            self.assertEqual(win.locator('.w95-button').first.bounding_box()['height'],28)
            if w == 393:
                self.assertEqual(win.locator('.w95-avatar-frame').bounding_box()['width'],124)
            win.locator('#close').tap()

    def test_start_menu_short_screen(self):
        self.page.set_viewport_size({'width': 320, 'height': 240})
        start = self.page.locator('fos-menu')
        menu = self.page.locator('.menu-list')
        items = menu.locator('fos-menu-item')
        start.press('ArrowUp')
        expect(items.last).to_be_focused()
        expect(items.last).to_be_in_viewport()
        self.assertGreaterEqual(menu.bounding_box()['y'], 0)
        self.assertGreater(menu.evaluate('el => el.scrollTop'), 0)
        self.page.keyboard.press('Escape')
        expect(menu).to_be_hidden()
        start.tap()
        expect(menu).to_have_js_property('scrollTop', 0)
        expect(items.first).to_be_in_viewport()
        self.assertEqual(menu.evaluate('el => el.scrollWidth - el.clientWidth'), 0)
        items.last.tap()
        expect(self.win('browser')).to_be_visible()
        expect(menu).to_be_hidden()

    def test_refresh_repairs_failed_icon(self):
        icon_url = self.base + 'assets/img/about.png'
        self.page.route(icon_url, lambda route: route.abort())
        self.page.reload()
        icon = self.page.locator('#mainDesktop > fos-icon[href=aboutme] img')
        expect(icon).to_have_js_property('naturalWidth', 0)
        self.page.unroute(icon_url)
        self.page.mouse.click(1190, 670)
        expect(self.page.locator('#mainDesktop')).to_be_focused()
        with self.page.expect_response(icon_url):
            self.page.keyboard.press('F5')
        self.page.wait_for_function(
            "document.querySelector('fos-icon[href=aboutme] img').naturalWidth > 0")
        self.assertEqual(self.requests.count(self.base), 2)

    def test_desktop_refresh(self):
        icon = self.page.locator('fos-icon[href=aboutme]')
        icon.hover()
        expect(icon).to_have_css('background-color','rgba(0, 0, 128, 0.533)')
        self.page.locator('#mainDesktop').evaluate('el => el.removeAttribute("icons-locked")')
        icon.evaluate('el => el.place(96, 220)')
        pos = icon.bounding_box()
        win = self.launch('radio')
        win.frame_locator('iframe').locator('#btnPlay').click()
        frame = win.locator('iframe').element_handle().content_frame()
        frame.wait_for_function('radio.player.currentTime > .15')
        self.launch('games').locator('fos-icon[href="genius"]').dblclick()
        game = self.win('genius')
        game.locator('.game-placeholder button').click()
        game_frame = game.locator('iframe').element_handle()
        self.page.mouse.click(1190, 670, button='right')
        self.page.locator('#context-actions').get_by_text('Refresh',exact=True).click()
        self.assertEqual(icon.bounding_box(), pos)
        first = frame.evaluate('radio.player.currentTime')
        self.page.locator('#clock').evaluate("el => el.textContent='--:--'")
        self.page.keyboard.press('F5')
        self.assertNotEqual(self.page.locator('#clock').inner_text(), '--:--')
        self.assertEqual(icon.bounding_box(), pos)
        self.assertTrue(game_frame.evaluate('e=>e.isConnected'))
        frame.wait_for_function('t=>radio.player.currentTime > t',arg=first)
        expect(self.page.locator('#tasks button')).to_have_count(3)

    def rewind_paused(self, ui):
        expect(ui.locator('#stage.frozen canvas:visible')).to_have_count(1)
        expect(ui.locator('#state')).to_have_text('Paused')
        expect(ui.locator('#playlist')).to_be_hidden()
        expect(ui.locator('#toggle')).to_have_attribute('aria-label', 'Play')
        ui.locator('#seek').press('Home')
        expect(ui.locator('#state')).to_have_text('Ready')
        expect(ui.locator('#playlist')).to_be_visible()

    def test_radio_original_effects(self):
        win = self.launch('radio')
        ui = win.frame_locator('iframe')
        expect(ui.locator('#playlist option')).to_have_text([
            'Lemon Tree - Fool❜s Garden', 'Never Gonna Give You Up - Rick Astley',
            'Fade - Alan Walker','Spectre - Alan Walker','All Fall Down - ft. Noah Cyrus & Digital Farm Animals'])
        expect(ui.locator('#btnPlay')).to_have_css('font-size', '15px')
        frame = win.locator('iframe').element_handle().content_frame()
        ui.locator('#btnPlay').click()
        frame.wait_for_function('radio.player.currentTime > .15')
        self.assertEqual(frame.evaluate('listAnimations.map(a=>a.anim.name)'),
                         ['Animation01','Animation02','Animation03','Animation05','Animation06'])
        for i in range(5):
            frame.evaluate("""i => {
              Math.random = () => (i + .5) / listAnimations.length;
              ini = Date.now() - 15000;
            }""", i)
            frame.wait_for_function('i => animation instanceof listAnimations[i].anim && ini !== null', arg=i)
            delay = frame.evaluate('time')
            self.assertTrue(7000 <= delay <= 14000)
            expect(ui.locator('canvas').first).to_be_visible()
        win.locator('#max').click()
        frame.wait_for_function("""() => canvas.width === innerWidth &&
            canvas.height === document.querySelector('footer').offsetTop && canvas.height < innerHeight""")
        self.assertEqual(frame.evaluate('animation.constructor.name'),'Animation06')
        ui.locator('canvas:visible').click()
        self.rewind_paused(ui)

    def test_radio_resize_during_playback(self):
        win = self.launch('radio')
        frame = win.locator('iframe').element_handle().content_frame()
        frame.wait_for_selector('#btnPlay')
        # Run the same waveform through the sequence in the desktop recording.
        frame.evaluate("Math.random = () => 0.05")
        frame.locator('#btnPlay').click()
        frame.wait_for_function('radio.player.currentTime > .1 && animation instanceof Animation01')
        for action in (win.locator('#max'), frame.locator('#showQueue'),
                       frame.locator('#hideQueue'), win.locator('#max')):
            before = frame.evaluate('radio.player.currentTime')
            action.click()
            frame.wait_for_function("""start => {
                const rect = canvas.getBoundingClientRect();
                const matrix = c.getTransform();
                return rect.width === innerWidth && !radio.player.paused && radio.player.currentTime > start &&
                    Math.abs(canvas.width - rect.width) <= 1 && Math.abs(canvas.height - rect.height) <= 1 &&
                    matrix.a === matrix.d && Math.abs(animation.sliceWidth * radio.bufferLength * matrix.a - rect.width) <= 1;
            }""", arg=before)

    def test_radio_rain_resolution(self):
        # Exercise the standalone shader even when the normal software path
        # skips it. Inspect its actual viewport and uniform without timing a draw.
        self.page.goto(self.base + 'app/radio/index.html')
        if not self.page.evaluate('!!gl'):
            self.skipTest('WebGL is unavailable')
        self.page.evaluate("""() => {
            animation = new Animation07();
            changeCanvas('webgl');
            document.querySelector('#showQueue').click();
        }""")
        for width, height in [(640, 450), (1917, 836), (393, 710), (710, 320), (3840, 2160)]:
            self.page.set_viewport_size(dict(width=width, height=height))
            self.page.wait_for_function("""() => {
                const rect = canvasgl.getBoundingClientRect();
                const {program, uniformLocations} = animation.programInfo;
                const [x, y] = gl.getUniform(program, uniformLocations.resolution);
                const [, , vw, vh] = gl.getParameter(gl.VIEWPORT);
                return rect.width === innerWidth && x === vw && y === vh && vw === gl.drawingBufferWidth && vh === gl.drawingBufferHeight &&
                    Math.abs(vw / rect.width - vh / rect.height) <= 1 / Math.min(rect.width, rect.height) &&
                    canvas.width <= 2560 && canvas.height <= 1440 &&
                    Math.abs(canvas.width / rect.width - canvas.height / rect.height) <= 1 / Math.min(rect.width, rect.height) &&
                    vw <= 1280 && vh <= 720 && rect.bottom === document.querySelector('footer').getBoundingClientRect().top;
            }""")

    def test_radio_canvas_fit(self):
        # A fractional desktop scale can round innerWidth up and trigger both scrollbars.
        browser = self.pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,
            args=['--force-device-scale-factor=1.25', '--disable-features=OverlayScrollbar'],
            ignore_default_args=['--hide-scrollbars'])
        self.addCleanup(browser.close)
        page = browser.new_page(viewport={'width': 1536, 'height': 780}, device_scale_factor=1.25)
        page.set_default_timeout(7000)
        page.goto(self.base)
        page.locator('fos-icon[href=radio]').dblclick()
        win = page.locator('fos-window[name=radio]')
        frame = win.locator('iframe').element_handle().content_frame()
        for index, width, height in [(0, 644, 484), (3, 585.5, 403.6)]:
            frame.locator('#playlist').select_option(index=index)
            frame.locator('#btnPlay').click()
            frame.wait_for_function('radio.player.currentTime > .1')
            win.evaluate("""(el, size) => {
                el.style.width = size[0] + 'px';
                el.style.height = size[1] + 'px';
            }""", [width, height])
            frame.wait_for_function("""() => {
                const root = document.scrollingElement;
                const rect = canvas.getBoundingClientRect();
                return root.clientWidth === innerWidth && root.clientHeight === innerHeight &&
                    root.scrollWidth === root.clientWidth && root.scrollHeight === root.clientHeight &&
                    Math.abs(canvas.width - rect.width) < 1 && Math.abs(canvas.height - rect.height) < 1 &&
                    Math.abs(rect.width - innerWidth) < 1 && Math.abs(rect.bottom - document.querySelector('footer').getBoundingClientRect().top) < 1;
            }""")
            frame.locator('canvas:visible').click()
            self.rewind_paused(frame)

    def test_classic_home_from_disk(self):
        self.page.goto((self.root / 'index.html').as_uri())
        ui = self.launch('browser').frame_locator('iframe')
        address = ui.locator('#url-input')
        home = 'http://www.google.com/'
        expect(address).to_have_value(home)
        expect(ui.locator('#forward')).to_be_hidden()
        address.click()
        self.assertEqual(address.evaluate('e => e.value.slice(e.selectionStart,e.selectionEnd)'), home)
        address.fill('draft')
        address.press('Escape')
        expect(address).to_have_value(home)
        address.press('Enter')
        ui.locator('.go-btn').click()
        ui.locator('#reload').click()
        expect(ui.locator('#start')).to_be_visible()
        expect(ui.locator('#back')).to_be_disabled()
        self.assertFalse(self.external)
        address.fill('example.test')
        address.press('Enter')
        ui.locator('#back').click()
        expect(address).to_have_value(home)
        ui.locator('#forward').click()
        expect(address).to_have_value('https://example.test/')
        ui.locator('#home').click()
        expect(address).to_have_value(home)
        expect(ui.locator('#forward')).to_be_hidden()

    def test_browser_invalid_and_blocked(self):
        ui = self.launch('browser').frame_locator('iframe')
        address = ui.locator('#url-input')
        for value in ('', 'file:///tmp', 'javascript:void(0)', 'https://', 'https://a:b@test.net'):
            address.fill(value)
            address.press('Enter')
            expect(ui.locator('#error')).to_be_visible()
            expect(ui.locator('#back')).to_be_disabled()
        self.assertFalse(self.external)
        address.fill('http://demo.test')
        address.press('Enter')
        expect(ui.locator('#outside')).to_be_visible()
        expect(ui.locator('#external')).to_have_attribute('href', 'http://demo.test/')
        address.fill('blocked.test')
        address.press('Enter')
        expect(ui.locator('#external')).to_have_attribute('href', 'https://blocked.test/')
        expect(ui.locator('#external')).to_be_visible()
        expect(ui.locator('#browser-frame')).to_have_attribute('sandbox', 'allow-scripts')
        ui.locator('#home').click()
        expect(ui.locator('#browser-frame')).to_have_count(0)
        self.assertEqual(self.page.url, self.base)

    def test_classic_touch_controls(self):
        self.page.set_viewport_size({'width': 393, 'height': 852})
        ui = self.launch('browser').frame_locator('iframe')
        terms = ui.locator('#terms')
        expect(terms).to_have_css('border-top-style', 'solid')
        expect(terms).to_have_css('appearance', 'none')
        controls = ui.locator('#search button, #start a.classic-btn')
        expect(controls).to_have_count(3)
        for width in [320, 375, 393, 430, 768]:
            with self.subTest(width=width):
                self.page.set_viewport_size({'width': width, 'height': 852})
                styles = controls.evaluate_all("""els => els.map(el => {
                    const s = getComputedStyle(el);
                    return [s.appearance, s.color, s.backgroundColor, s.borderTopWidth,
                            s.borderRadius, s.fontSize, s.lineHeight, el.offsetHeight];
                })""")
                self.assertEqual(styles[0][0], 'none')
                self.assertEqual(styles, [styles[0]] * 3)
                self.assertTrue(ui.locator('main').evaluate('el => el.scrollWidth <= el.clientWidth'))
        terms.tap()
        expect(terms).to_be_focused()
        terms.fill('touch test')
        with self.context.expect_page() as popup:
            ui.locator('#search button').tap()
        popup.value.wait_for_load_state()
        self.assertEqual(popup.value.url, 'https://www.google.com/search?q=touch+test')
        popup.value.close()

    def test_search(self):
        ui = self.launch('browser').frame_locator('iframe')
        ui.locator('#terms').fill('BA & #1')
        with self.context.expect_page(timeout=4000) as popup:
            ui.locator('#terms').press('Enter')
        dest = popup.value
        dest.wait_for_load_state()
        self.assertEqual(dest.url, 'https://www.google.com/search?q=BA+%26+%231')
        self.assertTrue(dest.evaluate('window.opener === null'))
        dest.close()
        ui.locator('#back').click()
        ui.locator('#forward').click()
        ui.locator('#reload').click()
        expect(ui.locator('#external')).to_be_visible()
        self.assertEqual(len(self.context.pages), 1)

    def test_filter_keeps_focus_after_empty_result(self):
        album = self.launch('art3d')
        album.locator('#art3dicons button').first.click()
        self.task('art3d').click()
        album.press('Control+f')
        query = album.locator('#photo-query')
        query.press_sequentially('zzzz')
        expect(self.win('imgviewer')).to_be_hidden()
        self.assertEqual(query.input_value(), 'zzzz')
        self.assertTrue(query.evaluate('el=>document.activeElement===el'))
        query.press('Escape')
        expect(album.locator('#art3dicons button:visible')).to_have_count(PHOTO_COUNT)

    def test_album_script_retries_once(self):
        self.page.route('**/assets/js/controllers/album.js', lambda r: r.abort(), times=1)
        album = self.launch('art3d')
        expect(album.locator('#album-status')).to_contain_text('unavailable')
        for _ in range(2):
            album.locator('#close').click()
            self.launch('art3d')
            expect(album.locator('#art3dicons button')).to_have_count(PHOTO_COUNT)
        scripts = [url for url in self.requests if url.endswith('/assets/js/controllers/album.js')]
        self.assertEqual(len(scripts), 1)

    def test_album_bad_entry_retries_cleanly(self):
        url = '**/3d/photos.js'
        self.page.route(url, lambda r: r.fulfill(content_type='text/javascript',
            body='window.albumPhotos=[{"file":"1.jpg","thumb":"1.webp"}, null];'))
        album = self.launch('art3d')
        expect(album.locator('#album-status')).to_contain_text('unavailable', timeout=1800)
        expect(album.locator('#art3dicons button')).to_have_count(0)
        expect(album.locator('#slideshow')).to_be_disabled()
        album.locator('#close').click()
        self.page.unroute(url)
        self.launch('art3d')
        expect(album.locator('#art3dicons button')).to_have_count(PHOTO_COUNT)

    def test_late_copy_does_not_replace_selection(self):
        self.page.evaluate("""() => Object.defineProperty(navigator, 'clipboard', {value:{
            writeText: () => new Promise((resolve, reject) => {window.rejectCopy=reject})
        }})""")
        album = self.launch('art3d')
        tiles = album.locator('#art3dicons button')
        tiles.first.focus()
        album.locator('summary').nth(1).click()
        album.locator('#copy-name').click()
        tiles.nth(1).focus()
        self.page.evaluate('() => window.rejectCopy(new Error("denied"))')
        self.assertTrue(album.locator('#manual-copy').is_hidden())
        expect(tiles.nth(1)).to_be_focused()

    def test_search_is_not_editable_behind_properties(self):
        album = self.launch('art3d')
        tile = album.locator('#art3dicons button').first
        tile.press('Control+f')
        query = album.locator('#photo-query')
        query.fill('1.jpg')
        album.locator('summary').first.click()
        album.locator('#photo-properties').click()
        expect(album.locator('#property-name')).to_contain_text('1.jpg')
        self.assertFalse(query.is_visible())
        album.locator('#dismiss-help').click()
        expect(query).to_have_value('1.jpg')
        expect(query).to_be_visible()

    def test_album(self):
        self.launch('art3d')
        tiles = self.page.locator('#art3dicons button')
        expect(tiles).to_have_count(PHOTO_COUNT)
        tiles.first.click()
        expect(self.page.locator('#img-counter')).to_have_text(f'1/{PHOTO_COUNT}')
        self.page.keyboard.press('ArrowLeft')
        expect(self.page.locator('#img-counter')).to_have_text(f'{PHOTO_COUNT}/{PHOTO_COUNT}')
        for _ in range(min(PHOTO_COUNT, 6)):
            self.page.locator('#next').click()
            self.page.wait_for_function("document.querySelector('#main-display-img').naturalWidth > 0")
        self.launch('browser').frame_locator('iframe').locator('#url-input').press('ArrowRight')
        expect(self.page.locator('#img-counter')).to_have_text(f'{min(PHOTO_COUNT, 6)}/{PHOTO_COUNT}')
        self.task('imgviewer').click()
        self.page.keyboard.press('Escape')
        expect(self.win('imgviewer')).to_be_hidden()

    def test_games(self):
        self.launch('games')
        for name in ('cmiyc', 'genius', 'invaderz', 'scramble'):
            icon = self.page.locator('#gamesIcons fos-icon[href="' + name + '"]')
            win = self.win(name)
            icon.dblclick()
            expect(win.locator('a')).to_have_count(0)
            expect(win.locator('.game-placeholder p')).to_have_text('Click to load game')
            expect(win.locator('.game-placeholder button')).to_have_text('Load Game')
            self.assertEqual(win.locator('.game-placeholder').bounding_box(), win.locator('#content').bounding_box())
            expect(win.locator('iframe')).to_have_count(0)
            win.locator('.game-placeholder button').click()
            expect(win.frame_locator('iframe').locator('h1')).to_be_visible()
            expect(win.locator('a')).to_have_count(0)
            handle = win.locator('iframe').element_handle()
            self.task(name).click()
            self.task(name).click()
            self.assertTrue(handle.evaluate('el => el.isConnected'))
            win.locator('#close').click()
            self.assertFalse(handle.evaluate('el => el.isConnected'))
            icon.dblclick()
            expect(win.locator('iframe')).to_have_count(0)
            expect(win.locator('a')).to_have_count(0)
            expect(win.locator('.game-placeholder button')).to_be_visible()
            win.locator('.game-placeholder button').click()
            expect(win.frame_locator('iframe').locator('h1')).to_be_visible()
            self.assertFalse(handle.evaluate('el => el.isConnected'))
            win.locator('#close').click()
        self.assertEqual(len(self.external), 8)
        self.assertEqual(len(set(self.external)), 4)

    def test_game_pixels_during_window_drag(self):
        # A still, opaque embed makes even a single extra RGB pass measurable.
        self.page.route('https://itch.io/**', lambda r: r.fulfill(
            content_type='text/html', body='<body style="background:black">'))
        games = self.launch('games')
        games.locator('fos-icon[href=cmiyc]').dblclick()
        game = self.win('cmiyc')
        games.evaluate('win => win.minimize()')
        game.evaluate('win => win.fit(560, 24)')
        mask = self.page.locator('#fgbg')
        expect(mask).to_have_css('z-index', '9999')
        game.locator('.game-placeholder button').click()
        frame = game.locator('iframe').element_handle()
        expect(game.frame_locator('iframe').locator('body')).to_have_css('background-color', 'rgb(0, 0, 0)')
        box = game.locator('iframe').bounding_box()
        region = dict(x=box['x'] + 38, y=box['y'] + 24, width=510, height=72)

        def check_pixels(masked=False):
            png = self.page.screenshot(clip=region)
            peak = self.page.evaluate("""async png => {
                const img = new Image();
                img.src = 'data:image/png;base64,' + png;
                await img.decode();
                const canvas = document.createElement('canvas');
                canvas.width = img.width;
                canvas.height = img.height;
                const ctx = canvas.getContext('2d');
                ctx.drawImage(img, 0, 0);
                const bytes = ctx.getImageData(0, 0, img.width, img.height).data;
                let peak = 0;
                for (let i = 0; i < bytes.length; i += 4)
                    peak = Math.max(peak, bytes[i], bytes[i+1], bytes[i+2]);
                return peak;
            }""", b64encode(png).decode('ascii'))
            if masked:
                self.assertGreater(peak, 0, 'Other games should retain the original texture')
            else:
                self.assertEqual(peak, 0, 'RGB texture reached the CMIYC surface')

        check_pixels()
        # Recreate the overlapping stack in the report. About Me covers the
        # lower left of the game, then PC Care moves across both windows.
        about = self.launch('aboutme')
        about.evaluate('win => win.fit(296, 192)')
        check_pixels()
        care = self.launch('thispc')
        care.evaluate('(win, pos) => win.fit(pos.x, pos.y)', box)
        mouse = self.page.mouse
        mouse.move(box['x'] + 100, box['y'] + 12)
        mouse.down()
        mouse.move(box['x'] + 100, box['y'] + 180, steps=12)
        check_pixels()
        mouse.up()
        check_pixels()
        self.task('games').click()
        games.evaluate('win => win.fit(780, 190)')
        check_pixels()
        games.locator('#close').click()
        check_pixels()
        care.locator('#close').click()
        check_pixels()
        about.locator('#close').click()
        # Check another game's mask with and without CMIYC underneath.
        other = self.win('genius')
        other.evaluate('win => { win.open(); win.fit(560, 24); }')
        other.locator('.game-placeholder button').click()
        expect(other.frame_locator('iframe').locator('body')).to_have_css('background-color', 'rgb(0, 0, 0)')
        check_pixels(masked=True)
        game.evaluate('win => win.minimize()')
        expect(mask).to_have_css('z-index', '9999')
        check_pixels(masked=True)
        other.locator('#close').click()
        self.task('cmiyc').click()
        self.assertTrue(frame.evaluate('node => node.isConnected'))
        check_pixels()
        game.locator('#close').click()
        expect(mask).to_have_css('z-index', '9999')

    def test_game_exposed_surface_after_drag(self):
        # The recording shows blue title-bar fragments over a *still* game.
        # A black-only test cannot detect missing parts of the original image.
        page = self.page
        session = self.context.new_cdp_session(page)
        session.send('Emulation.setDeviceMetricsOverride', {
            'mobile': False, 'width': 1536, 'height': 734, 'deviceScaleFactor': 1.25})
        page.route('https://itch.io/**', lambda r: r.fulfill(content_type='text/html',
            body='<style>body{margin:0}iframe{width:100%;height:100%;border:none}</style>'
                 '<iframe src="https://game.test/still"></iframe>'))
        page.route('https://game.test/still', lambda r: r.fulfill(content_type='text/html',
            body="""<body style="margin:0;background:black"><canvas width="640" height="300"></canvas>
            <script>
              const ctx = document.querySelector('canvas').getContext('2d');
              ctx.fillStyle = '#137faa';
              ctx.fillRect(20,10,300,92);
              ctx.fillStyle = '#fff';
              ctx.font = 'bold 28px Arial';
              ctx.fillText('STATIC FRAME',42,66);
              window.hits = 0;
              document.onclick = () => hits++;
            </script>"""))
        launcher = self.launch('games')
        launcher.locator('fos-icon[href=cmiyc]').dblclick()
        game = self.win('cmiyc')
        game.locator('.game-placeholder button').click()
        inner = game.frame_locator('iframe').frame_locator('iframe').locator('canvas')
        expect(inner).to_be_visible()
        frame = inner.element_handle()
        mouse = page.mouse
        for maximized, name in [(True, 'thispc'), (False, 'radio')]:
            game.evaluate('w => {w.bringFront(); w.maximize(); w.fit(660, 20)}')
            self.assertEqual(game.get_attribute('maximized') is not None, maximized)
            box = inner.bounding_box()
            x, y = int(box['x']), int(box['y'])
            region = dict(x=x+32, y=y+16, width=460, height=94)
            def sample():
                return page.screenshot(clip=region)
            baseline = sample()
            launcher.evaluate('w => {w.open(); w.fit(300, 214)}')
            front = self.launch(name)
            front.evaluate('(w,[x,y]) => w.fit(x,y)', [x, y])
            self.assertNotEqual(sample(), baseline)
            game.evaluate("""w => {
                window.repaints = 0;
                new MutationObserver(() => repaints++).observe(
                    w.shadowRoot.getElementById('content'), {attributeFilter:['style']});
            }""")
            mouse.move(x+105, y+12)
            mouse.down()
            mouse.move(x+162, y+168, steps=10)
            self.assertEqual(sample(), baseline)
            mouse.up()
            self.assertEqual(sample(), baseline)
            self.assertGreater(page.evaluate('repaints'), 1)
            expect(front).to_have_css('transform', 'none')
            expect(game.locator('#content')).to_have_css('filter', 'none')
            front.locator('#close').click()
            self.assertEqual(sample(), baseline)
            mouse.click(x+62, y+56)
            self.assertEqual(frame.evaluate('() => hits'), 1 if maximized else 2)
            self.assertEqual(game.locator('iframe').count(), 1)

    def test_small_screen(self):
        self.page.set_viewport_size({'width': 360, 'height': 640})
        self.page.locator('fos-icon[href="browser"]').tap()
        win = self.win('browser')
        expect(win).to_be_visible()
        self.assertEqual(win.bounding_box(), self.page.locator('#mainDesktop').bounding_box())
        ui = win.frame_locator('iframe')
        expect(ui.locator('.go-btn')).to_be_visible()
        self.assertTrue(ui.locator('body').evaluate('b => b.scrollWidth <= b.clientWidth'))
        win.locator('#min').tap()
        self.task('browser').tap()
        win.locator('#close').tap()
        expect(win).to_be_hidden()

    def test_browser_hosted_project(self):
        # Exercise the published origin without going online.
        site = 'https://datit-026.github.io/'
        root = site + 'Win95WebProject/'
        target = site + 'thu-khoa-ly-mobile-version/'

        def pages(route):
            url = route.request.url
            if url.startswith(root):
                path = self.root / (url[len(root):] or 'index.html')
                return route.fulfill(path=path)
            route.fulfill(content_type='text/html', body="""<!doctype html>
                <button style="position:fixed;top:50%;left:20%;height:32px"
                        onclick="this.textContent='Ready'">OK</button>""")

        self.page.route('https://**/*', pages)
        session = self.context.new_cdp_session(self.page)
        session.send('Emulation.setDeviceMetricsOverride', {
            'mobile': True, 'width': 393, 'height': 852, 'deviceScaleFactor': 3})
        self.page.goto(root)
        self.page.locator('fos-icon[href=browser]').tap()
        ui = self.win('browser').frame_locator('iframe')
        ui.locator('#start a', has_text="I'm feeling lucky").tap()
        frame = ui.locator('#browser-frame')
        expect(frame).to_have_attribute('src', target)
        ok = frame.content_frame.locator('button')
        ok.tap()
        expect(ok).to_have_text('Ready')
        addr = ui.locator('#url-input')
        for other in [target + 'other/', target.replace('.io/', '.io.example.org/')]:
            addr.fill(other)
            addr.press('Enter')
            expect(frame).to_have_attribute('src', other)
            expect(frame).to_have_attribute('sandbox', 'allow-scripts')
            ui.locator('#back').tap()
            expect(addr).to_have_value('http://thu-khoa-ly/')
            expect(frame).to_have_attribute('src', target)
            expect(frame).to_have_attribute('sandbox', 'allow-scripts allow-same-origin')
            self.assertIsNone(ui.locator('#preview').get_attribute('data-frame-fit'))

    def test_browser_mobile_scrollbar_and_focus(self):
        # The usual headless flag hides precisely the gutter this check needs.
        browser = self.pw.chromium.launch(
            executable_path=os.getenv('CHROMIUM_PATH') or None,
            ignore_default_args=['--hide-scrollbars'],
            args=['--force-device-scale-factor=1.25', '--disable-features=OverlayScrollbar'])
        self.addCleanup(browser.close)
        target = 'https://datit-026.github.io/thu-khoa-ly-mobile-version/'
        fixture = """<!doctype html><style>body{margin:0;height:300vh}
                     button{position:fixed;top:84vh}</style><button>Continue</button>"""
        for w, h, dpr in [(393, 852, 3), (768, 1024, 2)]:
            page = browser.new_page(viewport={'width': w, 'height': h}, has_touch=True,
                                    is_mobile=True, device_scale_factor=dpr)
            page.route('https://**/*', lambda r: r.fulfill(content_type='text/html', body=fixture))
            page.goto((self.root / 'index.html').as_uri())
            page.locator('fos-icon[href=browser]').tap()
            ui = page.frame_locator('fos-window[name=browser] iframe')
            ui.locator('#start a', has_text="I'm feeling lucky").tap()
            frame = ui.locator('#browser-frame')
            expect(frame).to_have_attribute('src', target)
            expect(frame).to_have_attribute('sandbox', 'allow-scripts')
            expect(ui.locator('#url-input')).to_have_value('http://thu-khoa-ly/')
            expect(frame.content_frame.locator('button')).to_be_visible()
            child = frame.element_handle().content_frame()
            box = ui.locator('main').bounding_box()
            child.wait_for_function('''([w,h]) => Math.abs(innerWidth-w) < 2 &&
                                       Math.abs(innerHeight-h) < 2''',
                                    arg=[box['width'], box['height']])
            gutter, native = child.evaluate('''() => {
                const ref = document.createElement('div');
                ref.style.cssText = 'position:absolute;width:100px;height:80px;overflow:scroll';
                document.body.append(ref);
                return [innerWidth-document.documentElement.clientWidth, ref.offsetWidth-ref.clientWidth];
            }''')
            if gutter:
                self.assertAlmostEqual(gutter, native, delta=1)
                if ui.locator('#preview').get_attribute('data-frame-fit') is not None:
                    self.assertAlmostEqual(child.evaluate('devicePixelRatio'), dpr, delta=.02)
            # Force a focus request near the bottom, as in the Lucky page dialog.
            child.evaluate("document.querySelector('button').focus()")
            child.evaluate('window.scrollTo(0,140)')
            child.wait_for_function('scrollY > 100')
            wrapper = ui.locator('#preview')
            wrapper.evaluate('''async e => {
                e.scrollTo(40, 280);
                await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
            }''')
            expect(wrapper).to_have_js_property('scrollTop', 0)
            expect(wrapper).to_have_js_property('scrollLeft', 0)
            self.assertGreater(child.evaluate('scrollY'), 100)
            self.assertAlmostEqual(frame.bounding_box()['y'], box['y'], delta=1)
            page.close()

    def test_file_touch_language(self):
        # Use the host coordinates of the visible controls, even when the embed
        # lives in a different process with a different device scale.
        firefox = self.layout_engine == 'firefox'
        if firefox:
            browser = self.browser
        else:
            browser = self.pw.chromium.launch(
                executable_path=os.getenv('CHROMIUM_PATH') or None,
                args=['--force-device-scale-factor=1.25', '--site-per-process'])
            self.addCleanup(browser.close)
        html = """<!doctype html><html><head><style>
            body{margin:0;height:100vh;display:grid;place-content:center;gap:16px}
            select,button{width:128px;height:38px}</style></head><body>
            <select id="language"><option>VI</option><option>EN</option></select>
            <button onclick="this.textContent=document.querySelector('select').value+'.OK'">OK</button>
            <script>window.hit=[]; window.onpointerdown=e=>hit.push(e.target.tagName)</script>
            </body></html>"""
        target = 'https://datit-026.github.io/thu-khoa-ly-mobile-version/'
        for w, h, dpr in [(393, 852, 3), (768, 1024, 2)]:
            page = browser.new_page(viewport=dict(width=w, height=h), has_touch=True,
                                    is_mobile=not firefox, device_scale_factor=dpr)
            page.set_default_timeout(15000)
            page.route('https://**/*', lambda route: route.fulfill(body=html, content_type='text/html',
                       headers={'Access-Control-Allow-Origin': '*'}))
            page.goto((self.root / 'index.html').as_uri())
            page.locator('fos-icon[href=browser]').tap()
            ui = page.frame_locator('fos-window[name=browser] iframe')
            ui.locator('#start a.classic-btn').first.tap()
            child = ui.frame_locator('#browser-frame')
            expect(child.locator('select')).to_be_visible()
            expect(ui.locator('#url-input')).to_have_value('http://thu-khoa-ly/')
            expect(ui.locator('#external')).to_have_attribute('href', target)
            frame = ui.locator('#browser-frame').element_handle().content_frame()
            self.assertEqual(frame.evaluate('origin'), 'null')
            for width, height in [(w, h), (h, w)]:
                page.set_viewport_size(dict(width=width, height=height))
                box = ui.locator('main').bounding_box()
                frame.wait_for_function('([w,h])=>Math.abs(innerWidth-w)<2 && Math.abs(innerHeight-h)<2',
                                        arg=[box['width'], box['height']])
                frame.evaluate('() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))')
                def tap(selector):
                    x, y = child.locator(selector).evaluate(
                        'el=>{const b=el.getBoundingClientRect();return [b.x+b.width/2,b.y+b.height/2]}')
                    page.touchscreen.tap(box['x']+x, box['y']+y)

                tap('select')
                frame.wait_for_function("hit.at(-1)==='SELECT'")
                if firefox:
                    # Playwright cannot drive the Firefox OS picker with arrow keys.
                    page.keyboard.press('Escape')
                    child.locator('select').select_option(label='EN' if width == w else 'VI')
                else:
                    expect(child.locator('select')).to_be_focused()
                    page.keyboard.press('ArrowDown' if width == w else 'ArrowUp')
                    page.keyboard.press('Enter')
                tap('button')
                frame.wait_for_function("hit.at(-1)==='BUTTON'")
                expect(child.locator('button')).to_have_text('EN.OK' if width == w else 'VI.OK')
            ui.locator('#home').tap()
            expect(ui.locator('#start')).to_be_visible()
            page.close()

    def test_mobile_embedded_windows(self):
        # Tap relative to the host, not the iframe, to catch a short or offset surface.
        fixture = """<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1">
            <style>body{margin:0}button{position:fixed;right:0;bottom:0;width:40px;height:40px;
            background:#00ff44;color:black;border:0}</style>
            <button onclick="this.textContent=Number(this.textContent)+1">0</button>"""
        self.page.route('https://**/*', lambda r: r.fulfill(content_type='text/html', body=fixture))
        session = self.context.new_cdp_session(self.page)

        def resize(width, height, dpr):
            session.send('Emulation.setDeviceMetricsOverride', {
                'mobile': True, 'width': width, 'height': height, 'deviceScaleFactor': dpr,
                'screenWidth': width, 'screenHeight': height})
            self.page.wait_for_function('w => Math.abs(visualViewport.width - w) < 2', arg=width)

        def check(host, frame, taps):
            button = frame.content_frame.locator('button')
            expect(button).to_be_visible()
            box = host.bounding_box()
            rect = frame.bounding_box()
            for key in ('x', 'y'):
                self.assertAlmostEqual(rect[key], box[key], delta=1)
            self.assertGreaterEqual(box['width'], self.page.evaluate('visualViewport.width') - 6)
            bar = self.page.locator('fos-bar').bounding_box()
            self.assertLessEqual(box['y'] + box['height'], bar['y'])
            self.assertAlmostEqual(bar['y'] + bar['height'],
                                   self.page.evaluate('visualViewport.height'), delta=1.5)
            self.assertTrue(self.page.evaluate('''() =>
                document.elementFromPoint(20,visualViewport.height-18)?.closest('fos-bar') != null'''))
            # On affected Chromium versions the element can be larger than the
            # drawing surface. Check the isolated document's actual viewport.
            child = frame.element_handle().content_frame()
            child.wait_for_function('''([w,h]) => Math.abs(innerWidth-w) <= 1.5 &&
                                     Math.abs(innerHeight-h) <= 1.5''',
                                    arg=[box['width'], box['height']])
            self.page.touchscreen.tap(box['x'] + box['width'] - 16, box['y'] + box['height'] - 16)
            expect(button).to_have_text(str(taps))
            # A correct child viewport can still be partly blank on screen.
            # Sample the button in the composited page, away from the label.
            png = session.send('Page.captureScreenshot', {
                'format': 'png', 'fromSurface': True, 'captureBeyondViewport': False})['data']
            painted = self.page.evaluate('''async ([png, x, y]) => {
                const image = new Image();
                image.src = 'data:image/png;base64,' + png;
                await image.decode();
                const context = document.createElement('canvas').getContext('2d');
                context.drawImage(image, -Math.round(x), -Math.round(y),
                                  visualViewport.width, visualViewport.height);
                const [r,g,b] = context.getImageData(0,0,1,1).data;
                return g - r > 100 && g - b > 75;
            }''', [png, box['x'] + box['width'] - 10, box['y'] + box['height'] - 10])
            self.assertTrue(painted, 'Bottom right of embedded page is not painted')

        for width, height, dpr in [(375, 667, 2), (360, 800, 2.25)]:
            resize(width, height, dpr)
            self.page.goto((self.root / 'index.html').as_uri())
            self.page.locator('fos-icon[href=browser]').tap()
            browser = self.win('browser')
            ui = browser.frame_locator('iframe')
            for url in ['https://datit-026.github.io/fumo/', 'https://about.google/']:
                ui.locator('#url-input').fill(url)
                ui.locator('#url-input').press('Enter')
                expect(ui.locator('#browser-frame')).to_have_attribute('src', url)
                expect(ui.locator('#status')).to_contain_text('Blank or blocked')
                check(ui.locator('main'), ui.locator('#browser-frame'), 1)
            resize(height, width, dpr)
            check(ui.locator('main'), ui.locator('#browser-frame'), 2)
            browser.locator('#min').tap()
            resize(width, height, dpr)
            self.task('browser').tap()
            check(ui.locator('main'), ui.locator('#browser-frame'), 3)
            browser.locator('#close').tap()
            self.page.wait_for_function('w => Math.abs(innerWidth - w) < 2', arg=width)
            self.page.locator('fos-icon[href=games]').tap()
            for name in ['cmiyc', 'genius', 'invaderz', 'scramble']:
                self.page.locator('#gamesIcons fos-icon[href="' + name + '"]').tap()
                game = self.win(name)
                game.locator('.game-placeholder button').tap()
                check(game.locator('#content'), game.locator('iframe'), 1)
                resize(height, width, dpr)
                check(game.locator('#content'), game.locator('iframe'), 2)
                resize(width, height, dpr)
                game.locator('#close').tap()

    def test_local_file(self):
        self.page.goto((self.root / 'index.html').as_uri())
        self.page.locator('fos-icon[href="browser"]').press('Enter')
        ui = self.win('browser').frame_locator('iframe')
        expect(ui.locator('#start')).to_be_visible()
        ui.locator('#url-input').fill('example.test')
        ui.locator('#url-input').press('Enter')
        expect(ui.frame_locator('#browser-frame').locator('h1')).to_be_visible()
        ui.locator('#back').click()
        expect(ui.locator('#start')).to_be_visible()
        self.win('browser').locator('#close').click()
        self.launch('art3d')
        expect(self.page.locator('#art3dicons button')).to_have_count(PHOTO_COUNT)

    def check_playback(self):
        win = self.launch('radio')
        ui = win.frame_locator('iframe')
        play = ui.locator('#btnPlay')
        expect(play).to_have_text('Play')
        # Opening Radio may prime only the selected track. Never autoplay.
        self.assertFalse([u for u in self.requests if urlsplit(u).path.lower().endswith('.mp3') and not urlsplit(u).path.endswith('/Lemon-Tree.mp3')])
        self.assertTrue(ui.locator('#btnPlay').evaluate('() => radio.player.paused'))
        play.click()
        expect(play).to_be_hidden(timeout=7000)
        frame = win.locator('iframe').element_handle().content_frame()
        frame.wait_for_function("radio.player.currentTime > 0.05", timeout=6000)
        expect(ui.locator('#pause')).to_be_hidden()
        # The original player may use the second canvas for WebGL on file URLs.
        expect(ui.locator('canvas:visible')).to_have_count(1)
        frame.wait_for_function("radio.data.some(value => value !== 128)", timeout=6000)
        self.launch('aboutme')
        self.task('radio').click()
        win.locator('#min').click()
        expect(win).to_be_hidden()
        # Animation callbacks may stop in a minimized iframe. Poll the actual media clock.
        start = frame.evaluate("radio.player.currentTime")
        frame.wait_for_function("radio.player.currentTime > " + str(start + .25), polling=100, timeout=6000)
        self.task('radio').click()
        frame.wait_for_function("""() => {
            const target = animation.context === 'webgl' ? canvasgl : canvas;
            return target.style.display === 'block' && pause.style.display === 'none' && fin > 0;
        }""")
        win.locator('#max').click()
        self.assertTrue(frame.evaluate("!radio.player.paused"))
        ui.locator('canvas:visible').click()
        self.rewind_paused(ui)
        ui.locator('#playlist').select_option('1')
        play.click()
        expect(play).to_be_hidden()
        win.locator('#close').click()
        expect(win.locator('iframe')).to_have_count(0)
        self.assertTrue(frame.is_detached())
        self.launch('radio')
        expect(play).to_have_text('Play')
        expect(ui.locator('#playlist')).to_have_value('0')
        self.assertTrue(win.locator('iframe').element_handle().content_frame().evaluate(
            'radio.player.paused && radio.player.currentTime === 0'))

    def test_radio_change_preserves_bars(self):
        # Repeat the reference sequence with the original green bars selected.
        for url in (self.base, (self.root / 'index.html').as_uri()):
            self.page.goto(url)
            win = self.launch('radio')
            ui = win.frame_locator('iframe')
            ui.locator('#btnPlay').wait_for()
            frame = win.locator('iframe').element_handle().content_frame()
            frame.evaluate("""() => {
                const rolls = [.95, 3.5 / listAnimations.length, .24];
                const random = Math.random;
                Math.random = () => rolls.length ? rolls.shift() : random();
            }""")
            ui.locator('#btnPlay').click()
            frame.wait_for_function('radio.player.currentTime > .15 && animation instanceof Animation05')
            frame.evaluate('window.bars = animation; true')
            for track in ['3', '4']:
                ui.locator('canvas:visible').click()
                self.rewind_paused(ui)
                ui.locator('#playlist').select_option(track)
                ui.locator('#btnPlay').click()
                frame.wait_for_function("""radio.player.currentTime > .15 &&
                    radio.analyser instanceof AnalyserNode && radio.data.some(x => x !== 128)""")
                self.assertTrue(frame.evaluate('animation === window.bars'))
                self.assertEqual(frame.evaluate("time"), 13650)
            win.locator('#close').click()

    def test_radio_http(self):
        self.check_playback()

    def test_radio_file(self):
        self.page.goto((self.root / 'index.html').as_uri())
        self.check_playback()

    def test_scan_reset(self):
        win = self.launch('thispc')
        ui = win.frame_locator('iframe')
        ui.locator('button').click()
        expect(ui.locator('button')).to_be_disabled()
        expect(ui.locator('[role=status]')).to_have_text('0 viruses found', timeout=6000)
        expect(ui.locator('[role=progressbar]')).to_have_accessible_name('Scan progress')
        self.assertIsNone(ui.locator('button').get_attribute('title'))
        self.assertIsNone(ui.locator('button').get_attribute('aria-description'))
        expect(ui.locator('[role=status]')).to_be_visible()
        expect(ui.locator('[role=progressbar]')).to_have_attribute('aria-valuenow', '0')
        ui.locator('button').click()
        win.locator('#close').click()
        self.launch('thispc')
        expect(ui.locator('[role=status]')).to_be_hidden()
        expect(ui.locator('[role=progressbar]')).to_have_attribute('aria-valuenow', '0')
        expect(ui.locator('button')).to_be_enabled()

    def test_drag_cancel_and_resize_viewport(self):
        win = self.launch('aboutme')
        title = win.locator('#winTitle')
        mouse = self.page.mouse
        for cancel in ('pointercancel', 'blur'):
            title.hover()
            mouse.down()
            mouse.move(1080, 650, steps=4)
            box = win.bounding_box()
            if cancel == 'pointercancel':
                title.dispatch_event('pointercancel', {'pointerId': 1, 'isPrimary': True})
            else:
                self.page.evaluate("window.dispatchEvent(new Event('blur'))")
            mouse.move(40, 20, steps=3)
            mouse.up()
            self.assertEqual(box, win.bounding_box())
        self.page.set_viewport_size({'width': 840, 'height': 530})
        self.page.wait_for_function("""() => {
          const b = document.querySelector('[name=aboutme]').getBoundingClientRect();
          return b.right <= innerWidth && b.bottom <= document.querySelector('fos-bar').getBoundingClientRect().top;
        }""", timeout=3000)
        win.locator('#close').click()
        expect(win).to_be_hidden()

    def test_keyboard_and_input(self):
        menu = self.page.locator('fos-menu')
        menu.focus()
        self.page.keyboard.press('Enter')
        self.page.keyboard.press('ArrowDown')
        self.page.keyboard.press('Enter')
        expect(self.win('aboutme')).to_be_visible()
        self.page.locator('fos-icon[href=browser]').press('Enter')
        frame = self.win('browser').frame_locator('iframe')
        address = frame.locator('#url-input')
        address.fill('https://example.test/page')
        address.press('Enter')
        expect(frame.frame_locator('#browser-frame').locator('button')).to_be_visible()
        address.fill('invalid://demo')
        address.press('Enter')
        expect(frame.locator('#error')).to_be_visible()
        address.press('Escape')
        expect(address).to_have_value('https://example.test/page')
        expect(frame.locator('#error')).to_be_hidden()

    def test_reopen_stress(self):
        # Exercise the same close path used by title-bar buttons. No remote documents.
        result = self.page.evaluate("""async () => {
          const nodes = ['browser','radio','thispc'].map(id => document.querySelector('fos-window[name='+id+']'));
          for (let i = 0; i < 12; i++) {
            const loads = nodes.map(node => {
              node.open();
              return new Promise(resolve => node.querySelector('iframe').addEventListener('load', resolve, {once:true}));
            });
            await Promise.all(loads);
            for (const node of nodes) {
              node.minimize();
              node.open();
              node.close();
            }
          }
          return [document.querySelectorAll('iframe').length,
                  document.querySelectorAll('#tasks button').length,
                  document.querySelector('#mainDesktop').stack.length];
        }""")
        self.assertEqual(result, [0, 0, 0])
        self.assertEqual(len(self.page.frames), 1)
        self.assertFalse([url for url in self.requests if urlsplit(url).path.lower().endswith('.mp3')])

    def test_browser_request_race(self):
        ui = self.launch('browser').frame_locator('iframe')
        address = ui.locator('#url-input')
        address.fill('https://one.test/')
        address.press('Enter')
        expect(ui.frame_locator('#browser-frame').locator('h1')).to_be_visible()
        address.fill('https://new.test/')
        expect(ui.locator('#external')).to_be_hidden()
        address.press('Escape')
        expect(ui.locator('#external')).to_have_attribute('href', 'https://one.test/')
        ui.locator('#reload').evaluate("""button => {
          button.click();
          const input = document.getElementById('url-input');
          input.value = 'https://two.test/';
          input.form.requestSubmit();
        }""")
        expect(ui.frame_locator('#browser-frame').locator('h1')).to_be_visible()
        expect(ui.locator('#browser-frame')).to_have_attribute('src', 'https://two.test/')
        expect(ui.locator('#browser-frame')).to_have_count(1)
        ui.locator('#back').click()
        expect(address).to_have_value('https://one.test/')
        ui.locator('#home').click()
        expect(ui.locator('#forward')).to_be_disabled()

    def test_real_viewport_and_taskbar(self):
        self.page.set_viewport_size({'width': 1917, 'height': 909})
        self.page.goto((self.root / 'index.html').as_uri())
        win = self.launch('browser')
        ui = win.frame_locator('iframe')
        ui.locator('#url-input').fill('https://datit-026.github.io/Train-Ride/')
        ui.locator('#url-input').press('Enter')
        expect(ui.frame_locator('#browser-frame').locator('h1')).to_be_visible()
        win.locator('#winTitle').hover()
        mouse = self.page.mouse
        mouse.down()
        mouse.move(1916, 840, steps=8)
        mouse.up()
        box = win.bounding_box()
        self.assertLessEqual(box['x'] + box['width'], 1917)
        self.assertLessEqual(box['y'] + box['height'], self.page.locator('fos-bar').bounding_box()['y'])
        win.locator('#max').click()
        expect(self.task('browser')).to_be_visible()
        self.launch('radio')
        self.task('browser').click()
        self.assertEqual(win.bounding_box(), self.page.locator('#mainDesktop').bounding_box())
        win.locator('#max').click()
        self.assertEqual(win.bounding_box(), box)
        win.locator('#close').click()

    def test_case_study(self):
        win = self.launch('aboutme')
        expect(win.get_by_text('BA case study')).to_have_count(0)
        expect(win.locator('.w95-legend')).to_have_text(['User Profile', 'Contact & Social'])
        expect(win.locator('.w95-button')).to_have_count(4)
        study = self.context.new_page()
        study.goto(self.base + 'docs/case-study.html')
        expect(study.locator('h1')).to_contain_text('window')
        study.set_viewport_size({'width': 360, 'height': 640})
        self.assertTrue(study.locator('body').evaluate('b => b.scrollWidth <= b.clientWidth'))
        study.close()

    def test_classic_desktop(self):
        overlay = self.page.locator('#fgbg')
        expect(overlay).to_have_css('pointer-events', 'none')
        self.assertEqual(overlay.bounding_box(), dict(x=0, y=0, width=1280, height=800))
        self.assertTrue(overlay.evaluate("el => getComputedStyle(el).backgroundImage.includes('bg.png')"))
        self.page.wait_for_function("""async () => {
          const image = new Image();
          image.src = 'assets/img/bg.png';
          await image.decode();
          return image.width === 3 && image.height === 1;
        }""")
        about = self.launch('aboutme')
        expect(about.locator('#winTitle')).to_have_css('text-align', 'center')
        self.page.wait_for_function("""() => [...document.querySelectorAll('.profile img')]
            .every(icon => icon.complete && icon.naturalWidth > 0)""")
        self.assertFalse(self.external)
        self.assertTrue(about.locator('#content').evaluate(
            'el => el.clientWidth === el.scrollWidth && el.scrollHeight <= el.clientHeight'))
        for width in [320,360,390,414]:
            self.page.set_viewport_size({'width':width,'height':630})
            self.assertTrue(about.locator('#content').evaluate('el => el.scrollWidth <= el.clientWidth'), width)

    def test_classic_apps(self):
        care = self.launch('thispc').frame_locator('iframe')
        expect(care.locator('h1')).to_have_text('Antivirus')
        expect(care.locator('button')).to_have_text('Scan Now')
        expect(care.locator('[role=progressbar]')).to_have_css('border-radius','0px')
        ui = self.launch('browser').frame_locator('iframe')
        expect(ui.locator('#search label')).to_have_text('Search the web using Google!')
        expect(ui.locator('.box')).to_have_count(3)
        expect(ui.locator('footer')).to_be_hidden()
        expect(ui.locator('#start a', has_text='BA case study')).to_have_count(0)
        ui.locator('#start a', has_text="I'm feeling lucky").click()
        target = 'https://datit-026.github.io/thu-khoa-ly-mobile-version/'
        address = ui.locator('#url-input')
        expect(address).to_have_value('http://thu-khoa-ly/')
        expect(ui.locator('#browser-frame')).to_have_attribute('src', target)
        expect(ui.locator('#external')).to_be_visible()
        address.fill('an unfinished edit')
        expect(ui.locator('#external')).to_be_hidden()
        address.press('Escape')
        expect(address).to_have_value('http://thu-khoa-ly/')
        address.press('Enter')
        ui.locator('#reload').click()
        expect(ui.locator('#browser-frame')).to_have_attribute('src', target)
        ui.locator('#back').click()
        expect(ui.locator('#start')).to_be_visible()
        ui.locator('#forward').click()
        expect(address).to_have_value('http://thu-khoa-ly/')
        expect(ui.locator('#external')).to_have_attribute('href', target)
        self.assertFalse(any(url.startswith('http://thu-khoa-ly/') for url in self.external))

    def check_visible_waveform(self):
        # Fix just the random effect choice for this pixel check.
        self.context.add_init_script("if (location.pathname.includes('/radio/')) Math.random = () => .3;")
        win = self.launch('radio')
        ui = win.frame_locator('iframe')
        frame = win.locator('iframe').element_handle().content_frame()
        play = ui.locator('#btnPlay')
        play.click()
        expect(play).to_be_hidden()
        expect(ui.locator('#pause')).to_be_hidden()
        expect(ui.locator('canvas').first).to_be_visible()
        # A running media clock alone missed the original black-screen regression.
        frame.wait_for_function("""() => {
          if (radio.player.currentTime < .15 || !(animation instanceof Animation02) ||
              !radio.data.some(v => v !== 128)) return false;
          const rgba = c.getImageData(0, 0, w, h).data;
          let painted = 0;
          for (let i = 0; i < rgba.length; i += 4) {
            if (Math.max(rgba[i], rgba[i+1], rgba[i+2]) > 30 && ++painted > 200) return true;
          }
          return false;
        }""", timeout=6000)
        frame.evaluate("window.initialPixels = canvas.toDataURL(); true")
        frame.wait_for_function('canvas.toDataURL() !== window.initialPixels', polling=120)
        ui.locator('canvas:visible').click()
        expect(ui.locator('#stage.frozen canvas:visible')).to_have_count(1)
        expect(ui.locator('#toggle')).to_have_attribute('aria-label', 'Play')
        expect(play).to_be_hidden()

    def test_radio_reduced_motion(self):
        self.page.emulate_media(reduced_motion='reduce')
        self.check_visible_waveform()

    def test_radio_file_reduced_motion(self):
        self.page.emulate_media(reduced_motion='reduce')
        self.page.goto((self.root / 'index.html').as_uri())
        self.check_visible_waveform()

    def test_radio_web_audio_unavailable(self):
        self.context.add_init_script("""window.AudioContext = class {
          constructor() { throw new Error('unavailable'); }
        };
        const play = HTMLMediaElement.prototype.play;
        HTMLMediaElement.prototype.play = function() {
            window.media = this;
            return play.call(this);
        };""")
        win = self.launch('radio')
        ui = win.frame_locator('iframe')
        ui.locator('#btnPlay').click()
        frame = win.locator('iframe').element_handle().content_frame()
        frame.wait_for_function('window.media?.currentTime > .15 && !radio.canPlay')
        expect(ui.locator('#btnPlay')).to_have_text('Pause')
        ui.locator('#btnPlay').click()
        expect(ui.locator('#btnPlay')).to_have_text('Play')
        self.assertTrue(frame.evaluate('window.media.paused'))

    def test_radio_offline_missing_copy(self):
        self.page.route('**/offline/AlanWalker-Fade.js', lambda route: route.abort())
        self.page.goto((self.root / 'index.html').as_uri())
        win = self.launch('radio')
        ui = win.frame_locator('iframe')
        frame = win.locator('iframe').element_handle().content_frame()
        play = ui.locator('#btnPlay')
        play.click()
        frame.wait_for_function('radio.player.currentTime > .1')
        ui.locator('canvas:visible').click()
        self.rewind_paused(ui)
        ui.locator('#playlist').select_option('2')
        play.click()
        expect(play).to_have_text('Pause')
        play.click()
        expect(play).to_have_text('Play')
        ui.locator('#playlist').select_option('3')
        play.click()
        frame.wait_for_function('radio.player.currentTime > .1 && radio.data.some(v => v !== 128)')
        expect(ui.locator('canvas:visible')).to_have_count(1)

    def test_radio_offline_visual(self):
        self.page.goto((self.root / 'index.html').as_uri())
        win = self.launch('radio')
        ui = win.frame_locator('iframe')
        frame = win.locator('iframe').element_handle().content_frame()
        for index in [0, 2, 3, 4, 1]:
            ui.locator('#playlist').select_option(str(index))
            ui.locator('#btnPlay').click()
            frame.wait_for_function("""() => radio.player.currentTime > .1 &&
                radio.player.currentSrc.startsWith('data:audio/mpeg;base64,') &&
                radio.analyser instanceof AnalyserNode && radio.data.some(value => value !== 128)""",timeout=7000)
            expect(ui.locator('#pause')).to_be_hidden()
            self.page.keyboard.press('Enter')
            self.rewind_paused(ui)

    def test_radio_handoff_keeps_canvas(self):
        for local in (False, True):
            with self.subTest(local=local):
                if local:
                    self.page.goto((self.root / 'index.html').as_uri())
                win = self.launch('radio')
                frame = win.locator('iframe').element_handle().content_frame()
                frame.locator('#btnPlay').click()
                frame.wait_for_function("radio.player.currentTime > .2 && fin > 0")
                frame.evaluate("""() => {
                    window.flashes = 0;
                    function sample(){
                        if (pause.getClientRects().length ||
                            ![canvas,canvasgl].some(el => el.getClientRects().length)) flashes++;
                        requestAnimationFrame(sample);
                    }
                    sample();
                }""")
                if local:
                    # Delay an offline copy before inserting the actual script.
                    frame.evaluate("""() => {
                        const head = document.head;
                        head.append = script => {
                            delete head.append;
                            window.releaseCopy = () => head.append(script);
                        };
                    }""")
                else:
                    gate = Event()
                    self.server.media_gate = ('Never_Gonna_Give_You_Up_Rick_Astley.mp3', gate)
                    self.addCleanup(gate.set)
                    self.addCleanup(delattr, self.server, 'media_gate')
                frame.locator('#forward').click()
                expect(frame.locator('#state')).to_have_text('Loading')
                expect(frame.locator('#stage.frozen canvas:visible')).to_have_count(1)
                frame.evaluate('window.heldImage = canvas.toDataURL(); true')
                self.page.wait_for_timeout(220)
                self.assertTrue(frame.evaluate('heldImage === canvas.toDataURL()'))
                self.assertEqual(frame.evaluate('flashes'), 0)
                if local:
                    frame.evaluate('releaseCopy()')
                else:
                    gate.set()
                frame.wait_for_function("radio.player.currentTime > .12 && playlist.value === '1'")
                frame.evaluate('radio.player.currentTime = radio.player.duration - .1')
                frame.wait_for_function("radio.player.currentTime > .12 && playlist.value === '2'")
                frame.locator('#showQueue').click()
                frame.locator('#songs button').last.click()
                frame.locator('#hideQueue').click()
                frame.evaluate('() => { forward.click(); forward.click(); prev.click(); }')
                frame.wait_for_function("radio.player.currentTime > .12 && playlist.value === '0'")
                expect(frame.locator('#stage.frozen')).to_have_count(0)
                self.assertEqual(frame.evaluate('flashes'), 0)
                win.locator('#close').click()

    def test_radio_cancel_pending_switch(self):
        self.page.goto((self.root / 'index.html').as_uri())
        frame = self.launch('radio').locator('iframe').element_handle().content_frame()
        frame.locator('#btnPlay').click()
        frame.wait_for_function("radio.player.currentTime > .1")
        frame.evaluate("""() => {
            const head = document.head;
            head.append = script => {
                delete head.append;
                window.releaseCopy = () => head.append(script);
            };
        }""")
        frame.locator('#forward').click()
        expect(frame.locator('#toggle')).to_have_attribute('aria-label', 'Pause')
        frame.locator('canvas:visible').click()
        frame.evaluate('releaseCopy()')
        expect(frame.locator('#state')).to_have_text('Ready')
        self.assertTrue(frame.evaluate('radio.player.paused && radio.player.currentTime === 0'))
        frame.locator('#toggle').click()
        frame.wait_for_function("radio.player.currentTime > .1 && playlist.value === '1'")

    def test_radio_pause_and_resume(self):
        win = self.launch('radio')
        ui = win.frame_locator('iframe')
        frame = win.locator('iframe').element_handle().content_frame()
        ui.locator('#btnPlay').press('Enter')
        frame.wait_for_function("radio.player.currentTime > .2 && fin > 0")
        expect(ui.locator('#pause')).to_be_hidden()
        self.page.keyboard.press('Space')
        expect(ui.locator('#stage.frozen')).to_be_visible()
        stopped = frame.evaluate("[radio.player.currentTime, fin]")
        frame.evaluate("window.frozenImage = canvas.toDataURL(); true")
        win.locator('#max').click()
        self.page.wait_for_timeout(240)
        self.assertEqual(frame.evaluate("[radio.player.currentTime, fin]"), stopped)
        self.assertTrue(frame.evaluate("window.frozenImage === canvas.toDataURL()"))
        ui.locator('canvas:visible').click()
        frame.wait_for_function("t => radio.player.currentTime > t[0] && fin > t[1]", arg=stopped)
        expect(ui.locator('#pause')).to_be_hidden()
        self.assertFalse([url for url in self.requests if '/radio-file/offline/' in url])

    def test_radio_end_of_playlist(self):
        win = self.launch('radio')
        frame = win.locator('iframe').element_handle().content_frame()
        frame.locator('#playlist').select_option('4')
        frame.locator('#btnPlay').click()
        frame.wait_for_function('radio.player.currentTime > .1')
        frame.evaluate('radio.player.currentTime = radio.player.duration - .12')
        expect(frame.locator('#state')).to_have_text('Ready')
        expect(frame.locator('#playlist')).to_be_visible()
        expect(frame.locator('#playlist')).to_have_value('4')
        self.assertTrue(frame.evaluate('radio.player.paused && radio.player.currentTime === 0'))

    def test_browser_classic_links(self):
        archive = 'https://datit-026.github.io/dattos-archive/'
        expect(self.win('aboutme').get_by_text('My Website')).to_have_attribute('href', archive)
        ui = self.launch('browser').frame_locator('iframe')
        links = ui.locator('#start a')
        expect(links).to_have_count(9)
        for name in ('About', 'Subscribe'):
            expect(ui.locator('#start').get_by_role('link', name=name, exact=True)).to_have_attribute('href', archive)
        expect(ui.locator('.box input')).to_be_disabled()
        for anchor in links.all():
            url = anchor.get_attribute('href')
            anchor.click()
            label = 'http://thu-khoa-ly/' if "I'm feeling lucky" in anchor.inner_text() else url
            expect(ui.locator('#url-input')).to_have_value(label)
            expect(ui.locator('#external')).to_have_attribute('href', url)
            ui.locator('#back').click()
            expect(ui.locator('#start')).to_be_visible()
            expect(ui.locator('footer')).to_be_hidden()
        self.assertEqual(len(self.context.pages), 1)

    def test_all_tracks(self):
        radio = self.launch('radio')
        ui = radio.frame_locator('iframe')
        for index in range(5):
            ui.locator('#playlist').select_option(str(index))
            ui.locator('#btnPlay').click()
            expect(ui.locator('#btnPlay')).to_be_hidden(timeout=7000)
            radio.locator('iframe').element_handle().content_frame().wait_for_function(
                "radio.player.currentTime > 0.05", timeout=6000)
            ui.locator('canvas:visible').click()
            self.rewind_paused(ui)
        self.assertEqual(len(set(url for url in self.requests if urlsplit(url).path.lower().endswith('.mp3'))), 5)

    def check_original_tab(self, link, name):
        before = self.page.url
        with self.context.expect_page() as opened:
            link.click()
        new_tab = opened.value
        new_tab.wait_for_load_state()
        self.assertEqual(new_tab.url, self.base + '3d/' + name)
        self.assertTrue(new_tab.evaluate('window.opener === null'))
        self.assertGreater(new_tab.locator('img').evaluate('img=>img.naturalWidth'), 0)
        new_tab.close()
        self.assertEqual(self.page.url, before)
        expect(self.win('art3d')).to_be_visible()

    def test_profile_and_album_inputs(self):
        self.page.set_viewport_size(dict(width=393, height=852))
        profile = self.launch('aboutme')
        expect(profile.locator('.identity li').first).to_have_text('FPT University (2024 - Present)')
        expect(profile.get_by_role('link', name='YouTube Channel')).to_have_attribute(
            'href', 'https://www.youtube.com/@firehelper_team1236')
        for width in [280, 320, 360, 375, 393, 430, 768, 1366]:
            self.page.set_viewport_size(dict(width=width, height=852))
            self.assertTrue(profile.locator('.identity li').evaluate_all("""rows => rows.every(row => {
                const icon = row.querySelector('img').getBoundingClientRect();
                const text = row.querySelector('span').getBoundingClientRect();
                const box = row.closest('fieldset').getBoundingClientRect();
                return icon.left >= box.left && icon.right <= text.left && text.right <= box.right + 1
                    && row.scrollWidth <= row.clientWidth + 1;
            })"""), width)
        profile.locator('#close').click()
        album = self.launch('art3d')
        expect(album.locator('#art3dicons button').first).to_be_visible()
        for width, action in [(1366,'click'), (393,'tap'), (768,'tap')]:
            self.page.set_viewport_size(dict(width=width, height=852))
            for n, target, result in [(0,'photo-properties','album-info'),(1,'find-photos','photo-query'),
                                     (2,'list-mode','art3dicons button span'),(2,'thumb-mode','art3dicons'),
                                     (3,'album-help','album-info')]:
                getattr(album.locator('summary').nth(n), action)()
                getattr(album.locator('#'+target), action)()
                expect(album.locator('#'+result).first).to_be_visible()
                expect(album.locator('details[open]')).to_have_count(0)
                if result == 'album-info':
                    getattr(album.locator('#dismiss-help'), action)()
                elif result == 'photo-query':
                    album.locator('#photo-query').press('Escape')
                elif target == 'thumb-mode':
                    expect(album.locator('#art3dicons button span').first).to_be_hidden()

    def test_album_menu(self):
        album = self.launch('art3d')
        photos = album.locator('#art3dicons button')
        tile = photos.nth(1)
        thumb = tile.locator('img')
        expect(tile).to_have_attribute('title', '2.jpg')
        expect(thumb).to_have_css('transition-duration', '0.2s')
        self.assertNotEqual(thumb.evaluate("img => getComputedStyle(img).transform"), 'none')
        tile.hover()
        expect(thumb).to_have_css('transform', 'matrix(1.05, 0, 0, 1.05, 0, 0)')
        expect(album.locator('#winTitle')).to_have_text('2.jpg')
        expect(album.locator('#album-status')).to_contain_text('2.jpg')
        self.page.mouse.move(2, 2)
        expect(album.locator('#winTitle')).to_have_text('My Album')
        tile.focus()
        expect(album.locator('#winTitle')).to_have_text('2.jpg')
        tile.press('ArrowRight')
        expect(photos.nth(2)).to_be_focused()
        expect(album.locator('#album-status')).to_contain_text('3.jpg')
        bar = album.locator('.folder-menubar')
        expect(bar).to_have_css('background-color', 'rgb(192, 192, 192)')
        expect(bar).to_have_css('font-size', '11px')
        expect(bar).to_have_css('column-gap', '15px')
        menu = album.locator('summary')
        menu.nth(2).click()
        album.locator('#list-mode').click()
        expect(tile.locator('span')).to_be_visible()
        menu.nth(2).click()
        album.locator('#thumb-mode').click()
        expect(tile.locator('span')).to_be_hidden()
        menu.nth(3).click()
        album.locator('#album-help').click()
        expect(album.locator('#album-info')).to_be_visible()
        album.locator('#dismiss-help').click()
        menu.nth(1).click()
        album.locator('#select-next').click()
        expect(photos.nth(3)).to_be_focused()
        menu.first.click()
        self.check_original_tab(album.locator('#download-photo'), '4.jpg')
        photos.nth(3).press('Enter')
        expect(self.win('imgviewer').locator('#winTitle')).to_contain_text('4.jpg')
        self.page.keyboard.press('Escape')
        expect(photos.nth(3)).to_be_focused()
        menu.first.click()
        album.locator('#close-album').click()
        expect(album).to_be_hidden()

    def test_album_tools(self):
        album = self.launch('art3d')
        tile = album.locator('#art3dicons button').nth(1)
        tile.focus()
        self.page.keyboard.press('Alt+f')
        expect(album.locator('#download-photo')).to_be_focused()
        expect(album.locator('.folder-menubar').get_by_text('Open selected', exact=True)).to_have_count(0)
        expect(album.locator('.folder-menubar').get_by_text('Set as wallpaper', exact=True)).to_have_count(0)
        self.page.keyboard.press('ArrowDown')
        self.page.keyboard.press('Enter')
        expect(album.locator('#property-name')).to_have_text('2.jpg · JPEG')
        expect(album.locator('#property-size')).to_contain_text('pixels')
        album.locator('#dismiss-help').click()
        menu = album.locator('summary')
        album.locator('#art3dicons button').first.focus()
        tile.click(button='right')
        self.page.locator('#context-actions').get_by_text('Set as wallpaper', exact=True).click()
        expect(self.win('imgviewer')).to_be_hidden()
        desktop = self.page.locator('#mainDesktop')
        self.assertIn('3d/2.jpg', desktop.evaluate('e=>e.style.backgroundImage'))
        self.page.mouse.click(1190, 670, button='right')
        self.page.locator('#context-actions').get_by_text('Restore wallpaper').click()
        self.assertEqual(desktop.evaluate('e=>e.style.backgroundImage'), '')
        menu.nth(1).click()
        album.locator('#toggle-favorite').click()
        expect(tile).to_have_class('favorite')
        menu.nth(1).click()
        album.locator('#favorites-only').click()
        expect(album.locator('#art3dicons button:visible')).to_have_count(1)
        tile.click()
        viewer = self.win('imgviewer')
        image = viewer.locator('#main-display-img')
        expect(viewer.locator('#img-counter')).to_have_text('1/1')
        expect(viewer.locator('#image-status')).to_contain_text('navigate')
        frame, photo = viewer.locator('.image-area').bounding_box(), image.bounding_box()
        self.assertGreater(photo['height'], 10)
        for start, length in [('x', 'width'), ('y', 'height')]:
            self.assertGreaterEqual(photo[start], frame[start])
            self.assertLessEqual(photo[start]+photo[length], frame[start]+frame[length])
        self.page.keyboard.press('ArrowLeft')
        expect(image).to_have_attribute('alt', '2.jpg')
        self.page.keyboard.press('Escape')
        expect(tile).to_be_focused()
        album.locator('#show-all').click()
        tile.press('Control+f')
        field = album.locator('#photo-query')
        expect(field).to_be_focused()
        field.fill('does not exist')
        expect(album.locator('#album-status')).to_have_text('No matching photos.')
        expect(album.locator('#photo-properties')).to_be_disabled()
        self.assertIsNone(album.locator('#download-photo').get_attribute('href'))
        field.fill('2.JPG')
        expect(tile).to_be_visible()
        field.press('Escape')
        expect(album.locator('#art3dicons button:visible')).to_have_count(PHOTO_COUNT)
        tile.focus()
        menu.nth(2).press('ArrowRight')
        expect(album.locator('#album-help')).to_be_focused()
        self.page.keyboard.press('ArrowDown')
        self.page.keyboard.press('Enter')
        expect(album.locator('#album-shortcuts')).to_be_visible()
        self.page.keyboard.press('Escape')
        expect(tile).to_be_focused()

    def test_original_from_disk(self):
        self.page.goto((self.root / 'index.html').as_uri())
        self.page.set_viewport_size({'width': 393, 'height': 852})
        self.page.locator('fos-icon[href=art3d]').tap()
        album = self.win('art3d')
        album.locator('#art3dicons button').nth(2).focus()
        album.locator('summary').first.tap()
        with self.context.expect_page() as opened:
            album.locator('#download-photo').tap()
        tab = opened.value
        tab.wait_for_load_state()
        self.assertEqual(tab.url, (self.root / '3d/3.jpg').as_uri())
        self.assertGreater(tab.locator('img').evaluate('e=>e.naturalWidth'), 0)
        tab.close()
        expect(album).to_be_visible()
        expect(album.locator('button[title="3.jpg"]')).to_have_attribute('aria-pressed', 'true')

    def test_large_album(self):
        # Measure actual thumbnail requests before filtering a large gallery.
        names = [{'file': f'Đà Lạt #{i}.JPG', 'thumb': f'photo-{i}.webp'} for i in range(500)]
        received = []
        self.page.route('**/3d/photos.js', lambda route: route.fulfill(
            content_type='text/javascript', body='window.albumPhotos = ' + json.dumps(names) + ';'))

        def image(route):
            received.append(route.request.url)
            route.fulfill(path=self.root / '3d/thumbs/1.jpg')

        self.page.route('**/3d/thumbs/*', image)
        self.page.set_viewport_size({'width': 360, 'height': 640})
        album = self.launch('art3d')
        expect(album.locator('#art3dicons button')).to_have_count(500)
        self.page.wait_for_function("document.querySelector('#art3dicons img').naturalWidth > 0")
        self.page.wait_for_load_state('networkidle')
        self.assertLess(len(received), 50)
        print('Initial thumbnails for 500 photos:', len(received), flush=True)
        album.locator('summary').nth(1).tap()
        album.locator('#find-photos').tap()
        album.locator('#photo-query').fill('da lat #499')
        expect(album.locator('#photo-count')).to_have_text('1/500')
        tile = album.locator('#art3dicons button:visible')
        expect(tile).to_have_attribute('title', 'Đà Lạt #499.JPG')
        expect(tile.locator('img')).to_have_attribute('src', '3d/thumbs/photo-499.webp')
        path = album.locator('#download-photo').get_attribute('href')
        self.assertTrue(path.endswith('%23499.JPG'))
        self.assertEqual(unquote(urlsplit(path).path.split('/')[-1]), names[-1]['file'])
        album.locator('#show-all').tap()
        expect(album.locator('#art3dicons button:visible')).to_have_count(500)
        self.assertTrue(album.evaluate('e=>e.scrollWidth<=e.clientWidth+1'))

    def album_folder(self):
        # Only the native folder picker is substituted. All reads and writes use
        # actual File System Access handles in an isolated temporary storage area.
        self.page.goto(self.base + 'tools/update-album.html')
        self.page.evaluate("""async ([one, two]) => {
            window.dir = await navigator.storage.getDirectory();
            window.thumbs = await dir.getDirectoryHandle('thumbs', {create:true});
            window.put = async (folder, name, data) => {
                const fh = await folder.getFileHandle(name, {create:true});
                const writer = await fh.createWritable();
                await writer.write(data);
                await writer.close();
            };
            window.read = async (name, folder=dir) => (await folder.getFileHandle(name)).getFile();
            window.showDirectoryPicker = async () => dir;
            const decode = data => Uint8Array.from(atob(data), c => c.charCodeAt(0));
            const [a, b] = [decode(one), decode(two)];
            window.small = new Uint8Array(Math.max(a.length, b.length));
            window.large = new Uint8Array(small.length);
            small.set(a);
            large.set(b);
            await put(dir, 'photos.js', 'window.albumPhotos = [{"file":"first.jpg","thumb":"1.webp"}];');
            await put(dir, 'first.jpg', small);
            await put(thumbs, '1.webp', 'old preview');
            await put(thumbs, 'personal.webp', 'not managed');
            await put(dir, 'ignore.txt', 'a note');
            window.catalog = async () => {
                const text = await (await read('photos.js')).text();
                return JSON.parse(text.split(' = ')[1].trim().slice(0,-1));
            };
            window.thumbNames = async () => {
                const names = [];
                for await (const name of thumbs.keys()) names.push(name);
                return names.sort();
            };
        }""", [b64encode((self.root / name).read_bytes()).decode('ascii')
               for name in ('assets/img/young-me.jpg', 'app/browser/img/google-logo.jpg')])

    def synchronize(self):
        button = self.page.locator('#update')
        button.click()
        expect(button).to_be_enabled()
        return self.page.locator('#result').inner_text()

    def test_playlist_layout(self):
        win = self.launch('radio')
        frame = win.locator('iframe').element_handle().content_frame()
        frame.locator('#showQueue').click()
        for width, height in [(393, 852), (852, 393), (320, 480), (240, 320), (768, 1024), (1366, 768)]:
            self.page.set_viewport_size(dict(width=width, height=height))
            frame.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
            result = frame.evaluate("""() => {
              const bounds = id => document.querySelector(id).getBoundingClientRect();
              const bar = bounds('footer');
              const queue = bounds('aside');
              const buttons = [...document.querySelectorAll('footer button, #hideQueue')];
              return {
                singlePicker: bounds('#pause').width === 0 && bounds('#btnPlay').width === 0 &&
                    bounds('#stage').width === innerWidth && document.querySelector('#pause').inert,
                fit: document.body.scrollWidth <= innerWidth + 1 &&
                     document.body.scrollHeight <= innerHeight + 1 &&
                     Math.abs(bar.top - queue.bottom) < 1 && queue.left >= -1 && queue.height > 0,
                reachable: buttons.every(b => {
                  const rect = b.getBoundingClientRect();
                  const hit = document.elementFromPoint(rect.x + rect.width / 2, rect.y + rect.height / 2);
                  return rect.width >= 23 && rect.top >= 0 && rect.bottom <= innerHeight + 1 &&
                         rect.left >= 0 && rect.right <= innerWidth + 1 && b.contains(hit);
                }),
                scrolling: document.querySelector('#songs').scrollWidth <= document.querySelector('#songs').clientWidth + 1
              };
            }""")
            self.assertTrue(all(result.values()), (width, height, result))
        frame.locator('#hideQueue').click()
        expect(frame.locator('#queue')).to_be_hidden()
        expect(frame.locator('#playlist')).to_be_visible()
        self.assertTrue(frame.evaluate('''() => [playlist,btnPlay].every(el => {
            const box = el.getBoundingClientRect();
            return Math.abs(box.left + box.width / 2 - innerWidth / 2) < 1;
        })'''))

    def test_playlist_keyboard_and_size(self):
        win = self.launch('radio')
        frame = win.locator('iframe').element_handle().content_frame()
        toggle = frame.locator('#showQueue')
        toggle.press('Enter')
        rows = frame.locator('#songs button')
        expect(rows.first).to_be_focused()
        rows.first.press('End')
        expect(rows.last).to_be_focused()
        rows.last.press('ArrowDown')
        expect(rows.first).to_be_focused()
        rows.first.press('ArrowUp')
        expect(rows.last).to_be_focused()
        expect(frame.locator('#playlist')).to_have_value('0')
        expect(frame.locator('#count')).to_have_text('5 tracks')
        rows.last.press('Escape')
        expect(toggle).to_be_focused()
        expect(frame.locator('#queue')).to_be_hidden()
        win.locator('#max').click()
        toggle.click()
        self.assertTrue(frame.evaluate("""() => {
            const list = document.querySelector('#queue').getBoundingClientRect();
            const area = document.querySelector('#stage').getBoundingClientRect();
            return area.width === innerWidth && list.right <= area.right && list.height < area.height &&
                   songs.scrollHeight <= songs.clientHeight + 1;
        }"""))

    def test_playlist_long_catalog(self):
        # Reuse one local recording so a long list does not require extra media.
        titles = [{'name': f'Track {i} • ' + 'Nhạc' * 13, 'file': 'Lemon-Tree.mp3',
                   'seconds': 186, 'version': str(i)} for i in range(120)]
        self.page.route('**/radio-file/tracks.js', lambda r: r.fulfill(
            content_type='application/javascript', body='window.radioTracks = ' + json.dumps(titles)))
        self.page.set_viewport_size(dict(width=320, height=480))
        win = self.launch('radio')
        frame = win.locator('iframe').element_handle().content_frame()
        frame.locator('#showQueue').tap()
        expect(frame.locator('#count')).to_have_text('120 tracks')
        rows = frame.locator('#songs button')
        rows.first.press('End')
        expect(rows.last).to_be_focused()
        self.assertTrue(frame.evaluate("""() => {
            const songs = document.getElementById('songs');
            const list = songs.getBoundingClientRect();
            const last = songs.lastElementChild.getBoundingClientRect();
            return songs.scrollTop > 0 && songs.scrollWidth <= songs.clientWidth &&
                   last.bottom <= list.bottom + 1 && list.bottom <= document.querySelector('footer').offsetTop;
        }"""))
        rows.last.tap()
        expect(frame.locator('#queue')).to_be_hidden()
        expect(frame.locator('#playlist')).to_have_value('119')
        frame.wait_for_function("radio.player.currentTime > .05")
        frame.locator('#showQueue').tap()
        expect(rows.last).to_have_attribute('aria-current', 'true')
        expect(rows.last).to_be_in_viewport()

    def test_playlist_controls(self):
        for url, width, height in ((self.base, 1280, 800), ((self.root / 'index.html').as_uri(), 393, 852)):
            self.page.set_viewport_size(dict(width=width, height=height))
            self.page.goto(url)
            win = self.launch('radio')
            frame = win.locator('iframe').element_handle().content_frame()
            frame.locator('#showQueue').tap()
            expect(frame.locator('#queue')).to_be_visible()
            frame.locator('#songs button').nth(1).tap()
            frame.wait_for_function("radio.player.currentTime > .15 && !radio.player.paused")
            expect(frame.locator('#playlist')).to_have_value('1')
            if width < 560:
                expect(frame.locator('#queue')).to_be_hidden()
            else:
                frame.locator('#hideQueue').click()
            frame.locator('#toggle').tap()
            frame.wait_for_function('radio.player.paused')
            frame.evaluate("""() => {
                const slider = document.querySelector('#seek');
                for (const second of [5, 10, 15]) {
                    slider.value = second;
                    slider.dispatchEvent(new Event('input'));
                }
            }""")
            self.assertLess(frame.evaluate('radio.player.currentTime'), 5)
            expect(frame.locator('#seek')).to_have_attribute('aria-valuetext', '0:15')
            frame.locator('#seek').dispatch_event('change')
            frame.wait_for_function('radio.player.currentTime >= 14.8')
            frame.locator('#restart').tap()
            frame.wait_for_function('!radio.player.paused && radio.player.currentTime < 3')
            frame.locator('#forward').tap()
            frame.wait_for_function("radio.player.currentTime > .1 && playlist.value === '2'")
            frame.locator('#prev').tap()
            frame.wait_for_function("radio.player.currentTime > .1 && playlist.value === '1'")
            frame.evaluate("() => { for (let i=0;i<4;i++) document.getElementById('forward').click(); }")
            frame.wait_for_function("radio.player.currentTime > .1 && playlist.value === '0'")
            expect(frame.locator('#stop')).to_have_count(0)
            frame.locator('#toggle').tap()
            self.rewind_paused(frame)
            frame.wait_for_function("radio.player.paused && radio.player.currentTime < .1")
            expect(frame.locator('#message')).to_have_count(0)
            win.locator('#close').tap()

    def test_music_sync(self):
        # Real browser file handles. Only substitute the native folder picker.
        self.page.goto(self.base + 'tools/update-radio.html')
        source = self.root / 'app/radio/radio-file/Lemon-Tree.mp3'
        self.page.evaluate("""async data => {
            window.dir = await navigator.storage.getDirectory();
            window.showDirectoryPicker = async () => dir;
            window.writeFile = async (name, bytes) => {
                const writer = await (await dir.getFileHandle(name, {create:true})).createWritable();
                await writer.write(bytes);
                await writer.close();
            };
            window.readTracks = async () => JSON.parse((await (await (await dir.getFileHandle('tracks.js'))
                .getFile()).text()).slice('window.radioTracks = '.length).trim().slice(0, -1));
            window.mp3 = Uint8Array.from(atob(data), c => c.charCodeAt(0));
            await writeFile('tracks.js', 'window.radioTracks = [];');
            await writeFile('Bài #10.MP3', mp3);
            await writeFile('Bài #2.mp3', mp3);
        }""", b64encode(source.read_bytes()[:128000]).decode())
        self.assertIn('Added 2', self.synchronize())
        before = self.page.evaluate('readTracks()')
        self.assertEqual([t['file'] for t in before], ['Bài #2.mp3', 'Bài #10.MP3'])
        self.assertIn('Added 0', self.synchronize())
        self.page.evaluate("""async () => {
            await dir.removeEntry('Bài #2.mp3');
            await writeFile('Bài #10.MP3', mp3.slice(0,-1000));
            await writeFile('01 space.mp3', mp3);
        }""")
        message = self.synchronize()
        for outcome in ['Replaced 1', 'Removed 1', 'Added 1']:
            self.assertIn(outcome, message)
        after = self.page.evaluate('readTracks()')
        self.assertEqual(after[0]['file'], before[1]['file'])
        self.assertNotEqual(after[0]['version'], before[1]['version'])
        self.assertEqual(self.page.evaluate("""async () => {
            const names = [];
            for await (const key of (await dir.getDirectoryHandle('offline')).keys()) names.push(key);
            return names.sort();
        }"""), ['01 space.js', 'Bài #10.js'])
        self.page.evaluate("writeFile('broken.mp3', 'invalid')")
        self.assertIn('Cannot read', self.synchronize())
        self.assertEqual(self.page.evaluate('readTracks()'), after)
        self.page.evaluate("""async () => {
            for (const name of ['Bài #10.MP3', '01 space.mp3', 'broken.mp3']) await dir.removeEntry(name);
        }""")
        self.page.once('dialog', lambda dialog: dialog.accept())
        self.assertIn('Removed 2', self.synchronize())
        self.assertEqual(self.page.evaluate('readTracks()'), [])

    def test_album_clip(self):
        self.album_folder()
        # Record a temporary WebM so the test needs no checked-in video or external services.
        data = self.page.evaluate("""async () => {
            const canvas = document.createElement('canvas');
            canvas.width = 160;
            canvas.height = 90;
            const ctx = canvas.getContext('2d');
            const stream = canvas.captureStream(20);
            const recorder = new MediaRecorder(stream, {mimeType:'video/webm;codecs=vp8'});
            const chunks = [];
            recorder.ondataavailable = e => chunks.push(e.data);
            recorder.start();
            for (let i=0;i<15;i++) {
                ctx.fillStyle = i%2 ? 'blue' : 'green';
                ctx.fillRect(0,0,160,90);
                await new Promise(r => setTimeout(r,50));
            }
            await new Promise(r => {recorder.onstop = r; recorder.stop();});
            stream.getTracks().forEach(t=>t.stop());
            const blob = new Blob(chunks, {type:'video/webm'});
            await put(dir, 'Clip #1.webm', blob);
            return Array.from(new Uint8Array(await blob.arrayBuffer()));
        }""")
        self.assertIn('Added 1', self.synchronize())
        rows = self.page.evaluate('catalog()')
        self.assertEqual((rows[1]['width'], rows[1]['height']), (160, 90))
        self.assertIn('No changes', self.synchronize())
        self.page.route('**/3d/photos.js', lambda r: r.fulfill(content_type='application/javascript',
                         body='window.albumPhotos = ' + json.dumps(rows) + ';'))
        fetched = []
        def video(route):
            fetched.append(route.request.url)
            route.fulfill(content_type='video/webm', body=bytes(data))
        self.page.route('**/3d/first.jpg', lambda r: r.fulfill(path=self.root / 'assets/img/young-me.jpg'))
        self.page.route('**/*.webm', video)
        self.page.goto(self.base)
        album = self.launch('art3d')
        album.locator('[data-clip]').tap()
        expect(self.page.locator('.play-clip')).to_be_visible()
        self.assertFalse(fetched)
        self.page.locator('.play-clip').tap()
        self.page.wait_for_function("document.querySelector('.image-area video').currentTime > 0")
        self.assertIn('Clip%20%231.webm', fetched[0])
        self.page.locator('#previous').tap()
        expect(self.page.locator('.image-area video')).to_have_count(0)
        expect(self.page.locator('#main-display-img')).to_be_visible()

    def test_add_photos(self):
        self.album_folder()
        self.page.evaluate("""async () => {
            await put(dir, 'Hội An #10.JPG', small);
            await put(dir, 'Hội An #2.jpg', small);
            await put(dir, 'invalid.png', 'not an image');
        }""")
        message = self.synchronize()
        self.assertIn('Added 2', message)
        self.assertIn('invalid.png', message)
        before = self.page.evaluate('catalog()')
        self.assertEqual([row['file'] for row in before], ['first.jpg', 'Hội An #2.jpg', 'Hội An #10.JPG'])
        self.assertEqual(self.page.evaluate("""async () => {
            const f = await read((await catalog())[0].thumb, thumbs);
            const bmp = await createImageBitmap(f);
            const original = new Uint8Array(await (await read('first.jpg')).arrayBuffer());
            return [f.type, Math.max(bmp.width,bmp.height), original.every((v,i) => v === small[i])];
        }"""), ['image/webp', 200, True])
        self.assertIn('No changes', self.synchronize())
        self.assertEqual(before, self.page.evaluate('catalog()'))
        self.page.evaluate("""async () => {
            await dir.removeEntry('Hội An #2.jpg');
            await put(dir, 'first.jpg', large);
            await put(dir, 'new.jpg', small);
        }""")
        message = self.synchronize()
        for value in ['Added 1', 'Removed 1', 'Replaced 1']:
            self.assertIn(value, message)
        after = self.page.evaluate('catalog()')
        self.assertEqual([p['file'] for p in after], ['first.jpg', 'Hội An #10.JPG', 'new.jpg'])
        self.assertNotEqual(before[0]['thumb'], after[0]['thumb'])
        self.assertEqual(before[2], after[1])
        managed = [row[key] for row in after for key in ('thumb','preview','compact') if row.get(key)]
        self.assertEqual(self.page.evaluate('thumbNames()'), sorted(managed + ['personal.webp']))
        self.page.evaluate("""async () => {
            const rows = await catalog();
            await thumbs.removeEntry(rows[0].thumb);
            await put(thumbs, rows[1].thumb, 'damaged');
        }""")
        self.assertIn('Repaired 2', self.synchronize())
        self.assertIn('No changes', self.synchronize())
        self.assertEqual(after, self.page.evaluate('catalog()'))

    def test_sync_preserves_prior_catalog(self):
        self.album_folder()
        self.assertIn('Sync complete', self.synchronize())
        old = self.page.evaluate('catalog()')
        self.page.evaluate("put(dir, 'first.jpg', 'damaged')")
        self.assertIn('Cannot read the replacement', self.synchronize())
        self.assertEqual(old, self.page.evaluate('catalog()'))
        self.page.evaluate("""async () => {
            await put(dir, 'first.jpg', large);
            const create = FileSystemFileHandle.prototype.createWritable;
            window.restoreWrites = () => FileSystemFileHandle.prototype.createWritable = create;
            FileSystemFileHandle.prototype.createWritable = function() {
                if (this.name === 'photos.js') return Promise.reject(new Error('read only'));
                return create.call(this);
            };
        }""")
        self.assertIn('Download photos.js', self.synchronize())
        self.assertEqual(old, self.page.evaluate('catalog()'))
        self.assertIn(old[0]['thumb'], self.page.evaluate('thumbNames()'))
        with self.page.expect_download() as download:
            self.page.locator('#result a').click()
        self.assertEqual(download.value.suggested_filename, 'photos.js')
        self.page.evaluate("""async text => {
            restoreWrites();
            await put(dir, 'photos.js', text);
        }""", download.value.path().read_text(encoding='utf-8'))
        self.synchronize()
        self.assertNotIn(old[0]['thumb'], self.page.evaluate('thumbNames()'))
        self.assertNotEqual(old, self.page.evaluate('catalog()'))

    def test_sync_handles_empty_album(self):
        self.album_folder()
        self.page.evaluate("dir.removeEntry('first.jpg')")
        self.page.once('dialog', lambda dialog: dialog.dismiss())
        self.assertIn('Cancelled', self.synchronize())
        self.assertEqual(len(self.page.evaluate('catalog()')), 1)
        self.page.once('dialog', lambda dialog: dialog.accept())
        self.assertIn('Sync complete. Items in album · 0', self.synchronize())
        self.assertEqual(self.page.evaluate('catalog()'), [])
        self.assertEqual(self.page.evaluate('thumbNames()'), ['personal.webp'])
        self.page.evaluate("put(dir, 'back.jpg', small)")
        self.assertIn('Added 1', self.synchronize())

    def test_album_favorites(self):
        tile = self.launch('art3d').locator('#art3dicons button').nth(2)
        tile.click(button='right')
        self.page.get_by_role('menuitem', name='Add to favorites').click()
        self.page.reload()
        self.launch('art3d')
        expect(tile).to_have_class('favorite')
        tile.click(button='right')
        self.page.get_by_role('menuitem', name='Remove from favorites').click()
        expect(tile).not_to_have_class('favorite')

    def test_album_slides(self):
        album = self.launch('art3d')
        self.page.clock.install()
        album.locator('summary').nth(2).click()
        album.locator('#slideshow').click()
        viewer = self.win('imgviewer')
        counter = viewer.locator('#img-counter')
        expect(counter).to_have_text(f'1/{PHOTO_COUNT}')
        self.page.clock.fast_forward(4100)
        expect(counter).to_have_text(f'2/{PHOTO_COUNT}')
        viewer.locator('.image-area').tap()
        expect(viewer.locator('#image-status')).to_contain_text('Paused')
        self.page.clock.fast_forward(4400)
        expect(counter).to_have_text(f'2/{PHOTO_COUNT}')
        self.page.keyboard.press('Space')
        self.page.clock.fast_forward(4100)
        expect(counter).to_have_text(f'3/{PHOTO_COUNT}')
        viewer.locator('#min').click()
        self.page.clock.fast_forward(4400)
        expect(counter).to_have_text(f'3/{PHOTO_COUNT}')
        self.task('imgviewer').click()
        self.page.clock.fast_forward(4100)
        expect(counter).to_have_text(f'4/{PHOTO_COUNT}')
        self.page.keyboard.press('Escape')
        expect(viewer).to_be_hidden()
        self.page.clock.fast_forward(4400)
        expect(counter).to_have_text(f'4/{PHOTO_COUNT}')

    def test_copy_fallback(self):
        self.page.evaluate("Object.defineProperty(navigator, 'clipboard', {value: undefined})")
        album = self.launch('art3d')
        album.locator('#art3dicons button').last.focus()
        album.locator('summary').nth(1).click()
        album.locator('#copy-name').click()
        expect(album.locator('#manual-copy input')).to_have_value(ALBUM[-1]['file'])
        expect(album.locator('#manual-copy')).to_be_visible()
        self.page.keyboard.press('Escape')
        expect(album.locator('#manual-copy')).to_be_hidden()

    def test_image_viewer_never_covers_bar(self):
        self.page.set_viewport_size({'width': 1917, 'height': 913})
        self.launch('art3d').locator('#art3dicons button').nth(3).click()
        viewer = self.win('imgviewer')
        mouse = self.page.mouse
        viewer.locator('#winTitle').hover()
        mouse.down()
        mouse.move(1840, 912, steps=5)
        mouse.up()
        for width, height in [(1917, 913), (920, 540), (375, 667), (1280, 800)]:
            self.page.set_viewport_size({'width': width, 'height': height})
            self.page.wait_for_function("""() => {
              const win = document.querySelector('fos-window[name=imgviewer]').getBoundingClientRect();
              const bar = document.querySelector('fos-bar').getBoundingClientRect();
              return win.bottom <= bar.top && win.right <= innerWidth &&
                  document.elementFromPoint(innerWidth / 2, bar.top + 5).closest('fos-bar');
            }""")
            self.task('imgviewer').click()
            expect(viewer).to_be_hidden()
            self.task('imgviewer').click()
            expect(viewer).to_be_visible()
        viewer.locator('#max').click()
        self.assertEqual(viewer.bounding_box(), self.page.locator('#mainDesktop').bounding_box())
        self.page.locator('fos-menu').click()
        expect(self.page.locator('fos-menu-item[href=browser]')).to_be_visible()
        self.page.locator('fos-menu-item[href=browser]').click()
        expect(self.win('browser')).to_have_attribute('active', '')

    def test_focus_inside_frame(self):
        win = self.launch('browser')
        other = self.launch('thispc')
        win.frame_locator('iframe').locator('#url-input').click(position={'x': 520, 'y': 12})
        expect(self.task('browser')).to_have_attribute('aria-pressed', 'true')
        self.assertFalse(other.evaluate("el => el.hasAttribute('active')"))
        expect(self.page.locator('fos-window[active]')).to_have_count(1)

    def test_display_copy_fallback(self):
        preview = 'view-' + 'a' * 24 + '-' + 'b' * 16 + '.webp'
        photos = [dict(ALBUM[0], width=4080, height=3060, preview=preview), ALBUM[1]]
        self.page.route('**/3d/photos.js', lambda r: r.fulfill(
            content_type='text/javascript', body='window.albumPhotos=' + json.dumps(photos)))
        self.page.route('**/' + preview, lambda r: r.abort())
        album = self.launch('art3d')
        expect(album.locator('#art3dicons button')).to_have_count(2)
        album.locator('summary').first.click()
        album.locator('#photo-properties').click()
        expect(album.locator('#property-size')).to_have_text('4080 × 3060 pixels')
        self.assertFalse(any(url.endswith('/3d/1.jpg') for url in self.requests))
        album.locator('#dismiss-help').click()
        album.locator('#art3dicons button').first.click()
        expect(self.page.locator('#image-status')).to_contain_text('navigate')
        expect(self.page.locator('#main-display-img')).to_have_attribute('src', '3d/1.jpg')
        expect(album.locator('#download-photo')).to_have_attribute('href', '3d/1.jpg')

    def test_sync_display_copy(self):
        self.album_folder()
        self.page.evaluate("""async () => {
            const canvas = document.createElement('canvas');
            canvas.width = 2048;
            canvas.height = 1200;
            const jpeg = await new Promise(ok => canvas.toBlob(ok, 'image/jpeg'));
            await put(dir, 'big.jpg', new Blob([jpeg, new Uint8Array(360000)]));
        }""")
        self.assertIn('Added 1', self.synchronize())
        row = self.page.evaluate('catalog()')[1]
        self.assertEqual([row['width'], row['height']], [2048, 1200])
        self.assertTrue(row['preview'].startswith('view-'))
        self.assertTrue(row['compact'].startswith('compact-'))
        self.page.evaluate('p => thumbs.removeEntry(p)', row['compact'])
        self.assertIn('Repaired', self.synchronize())
        self.assertIn(row['compact'], self.page.evaluate('thumbNames()'))
        self.assertIn('No changes', self.synchronize())
        self.page.evaluate('p => thumbs.removeEntry(p)', row['preview'])
        self.assertIn('Repaired 1', self.synchronize())
        self.assertIn(row['preview'], self.page.evaluate('thumbNames()'))
        self.page.evaluate("put(dir, 'big.jpg', small)")
        self.assertIn('Replaced 1', self.synchronize())
        self.assertNotIn('preview', self.page.evaluate('catalog()')[1])
        self.assertNotIn(row['preview'], self.page.evaluate('thumbNames()'))

    def test_desktop_idle_budget(self):
        self.page.wait_for_timeout(3300)
        self.assertFalse(self.external)
        expect(self.page.locator('iframe')).to_have_count(0)
        paths = {unquote(urlsplit(u).path.removeprefix('/Win95WebProject/')) for u in self.requests}
        self.assertFalse([f for f in paths if f.endswith('.mp3') or
                          (f.startswith('3d/') and f != '3d/photos.js')])
        total = sum((self.root / f).stat().st_size for f in paths if f)
        self.assertLess(total, 360000)

    def test_missing_image_recovers(self):
        self.page.route('**/3d/2.jpg', lambda route: route.abort())
        self.launch('art3d').locator('#art3dicons button').nth(1).click()
        expect(self.page.locator('#image-status')).to_contain_text('unavailable')
        self.page.locator('#next').click()
        expect(self.page.locator('#image-status')).to_contain_text('navigate')
        expect(self.page.locator('#main-display-img')).to_have_attribute('alt', '3.jpg')

    def test_missing_track_recovers(self):
        self.page.route('**/Lemon-Tree.mp3*', lambda route: route.abort())
        ui = self.launch('radio').frame_locator('iframe')
        ui.locator('#btnPlay').click()
        expect(ui.locator('#message')).to_contain_text('another track')
        ui.locator('#playlist').select_option('1')
        ui.locator('#btnPlay').click()
        expect(ui.locator('#btnPlay')).to_be_hidden(timeout=7000)
        expect(ui.locator('#message')).to_have_count(0)

    def test_context_desktop(self):
        menu = self.page.locator('#context-actions')
        self.page.mouse.click(1278, 755, button='right')
        expect(menu).to_be_visible()
        bounds = menu.bounding_box()
        self.assertLessEqual(bounds['x'] + bounds['width'], 1280)
        self.assertLessEqual(bounds['y'] + bounds['height'], self.page.locator('fos-bar').bounding_box()['y'])
        self.page.keyboard.press('Escape')
        expect(menu).to_be_hidden()
        icon = self.page.locator('fos-icon[href=games]')
        icon.press('Shift+F10')
        expect(menu).to_be_visible()
        self.page.keyboard.press('ArrowDown')
        self.page.keyboard.press('ArrowUp')
        self.page.keyboard.press('Enter')
        games = self.win('games')
        expect(games).to_be_visible()
        games.locator('#winTitle').click(button='right')
        menu.get_by_text('Maximize', exact=True).click()
        self.assertEqual(games.bounding_box(), self.page.locator('#mainDesktop').bounding_box())
        self.task('games').click(button='right')
        menu.get_by_text('Minimize', exact=True).click()
        expect(games).to_be_hidden()
        self.task('games').click(button='right')
        menu.get_by_text('Switch to window').click()
        expect(games).to_be_visible()
        self.task('games').click(button='right')
        menu.get_by_text('Close window').click()
        expect(self.task('games')).to_have_count(0)
        self.page.mouse.click(800, 430, button='right')
        self.page.mouse.click(620, 420)
        expect(menu).to_be_hidden()

    def test_context_photo(self):
        menu = self.page.locator('#context-actions')
        album = self.launch('art3d')
        photo = album.locator('#art3dicons button').nth(2)
        photo.press('Shift+F10')
        menu.get_by_text('Set as wallpaper').click()
        desktop = self.page.locator('#mainDesktop')
        self.assertIn('3d/3.jpg', desktop.evaluate('e=>e.style.backgroundImage'))
        album.locator('summary').first.click()
        album.locator('#restore-wallpaper').click()
        self.assertEqual(desktop.evaluate('e=>e.style.backgroundImage'), '')
        photo.click(button='right')
        expect(menu).to_be_visible()
        self.check_original_tab(menu.get_by_text('Save image as…'), '3.jpg')
        photo.click(button='right')
        menu.get_by_text('Open 3.jpg').click()
        viewer = self.win('imgviewer')
        expect(viewer.locator('#winTitle')).to_contain_text('3.jpg')
        viewer.locator('#winTitle').click(button='right')
        menu.get_by_text('Next image').click()
        expect(viewer.locator('#winTitle')).to_contain_text('4.jpg')
        viewer.locator('#winTitle').click(button='right')
        menu.get_by_text('Close window').click()
        expect(viewer).to_be_hidden()

    def test_touch_scrolling(self):
        self.page.set_viewport_size(dict(width=360, height=800))
        touch = self.context.new_cdp_session(self.page)

        def drag(x, y, dx, dy):
            def send(kind, points):
                touch.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': points})
            send('touchStart', [{'x': x, 'y': y}])
            for i in range(1, 7):
                send('touchMove', [{'x': x+dx*i/6, 'y': y+dy*i/6}])
            send('touchEnd', [])

        for name in ['aboutme','games','thispc','radio','browser','art3d']:
            self.launch(name)
        strip = self.page.locator('#tasks')
        self.page.wait_for_function('document.getElementById("tasks").scrollLeft > 0')
        rect = strip.bounding_box()
        drag(rect['x']+16, rect['y']+16, 105, 0)
        self.page.wait_for_function('document.getElementById("tasks").scrollLeft < 5')
        expect(self.win('art3d')).to_have_attribute('active', '')
        expect(self.page.locator('#context-actions')).to_be_hidden()
        self.page.set_viewport_size(dict(width=480, height=270))
        album = self.win('art3d')
        photo = album.locator('#art3dicons button').first.bounding_box()
        drag(photo['x']+35, photo['y']+78, 2, -70)
        self.page.wait_for_function('document.getElementById("art3dicons").scrollTop > 0')
        expect(self.win('imgviewer')).to_be_hidden()
        expect(self.page.locator('#context-actions')).to_be_hidden()
        album.locator('#art3dicons button').last.tap()
        expect(self.win('imgviewer').locator('#img-counter')).to_have_text(f'{PHOTO_COUNT}/{PHOTO_COUNT}')

    def test_viewer_swipes(self):
        session = self.context.new_cdp_session(self.page)
        self.page.set_viewport_size(dict(width=375, height=667))
        album = self.launch('art3d')
        album.locator('summary').nth(2).tap()
        album.locator('#slideshow').tap()
        viewer = self.win('imgviewer')
        area = viewer.locator('.image-area')
        counter = viewer.locator('#img-counter')
        status = viewer.locator('#image-status')
        area.tap()
        expect(status).to_contain_text('Paused')

        def gesture(dx, dy=0, cancel=False, pinch=False):
            box = area.bounding_box()
            x, y = int(box['x'] + box['width']/2), int(box['y'] + box['height']/2)

            def send(kind, *points):
                session.send('Input.dispatchTouchEvent', {'type': kind, 'touchPoints': [
                    {'x': a, 'y': b, 'id': i} for i, (a,b) in enumerate(points)]})

            send('touchStart', (x, y))
            if pinch:
                send('touchStart', (x, y), (x+20, y))
                send('touchMove', (x+dx, y), (x+20-dx, y))
            else:
                send('touchMove', (x+dx/2, y+dy/2))
                send('touchMove', (x+dx, y+dy))
            send('touchCancel' if cancel else 'touchEnd')
            expect(self.page.locator('#context-actions')).to_be_hidden()

        for width, height in [(375,667), (667,375), (768,1024), (1280,800)]:
            self.page.set_viewport_size(dict(width=width, height=height))
            gesture(-90)
            expect(counter).to_have_text(f'2/{PHOTO_COUNT}')
            expect(status).to_contain_text('Paused')
            gesture(90)
            expect(counter).to_have_text(f'1/{PHOTO_COUNT}')
            gesture(80)
            expect(counter).to_have_text(f'{PHOTO_COUNT}/{PHOTO_COUNT}')
            gesture(-90)
            expect(counter).to_have_text(f'1/{PHOTO_COUNT}')
        for args in [(-22,), (-45,80), (-90,0,True), (-50,0,False,True)]:
            gesture(*args)
            expect(counter).to_have_text(f'1/{PHOTO_COUNT}')
            expect(status).to_contain_text('Paused')
        area.tap()
        expect(status).to_contain_text('Slide show')
        viewer.locator('#next').tap()
        expect(counter).to_have_text(f'2/{PHOTO_COUNT}')

    def test_responsive_windows(self):
        self.page.evaluate("""() => {
            for (const w of document.querySelectorAll('fos-window:not([name=imgviewer])')) {
                w.open();
                w.querySelector('.game-placeholder button')?.click();
            }
        }""")
        self.page.locator('#art3dicons button').first.wait_for(state='attached')
        self.page.evaluate("""() => {
            document.querySelector('#art3dicons button').click();
            document.querySelector('fos-window[name=browser]').open();
        }""")
        expect(self.page.locator('#tasks button')).to_have_count(11)
        sizes = [(3840,2160), (3440,1440), (1920,1080), (1366,768), (1024,768),
                 (912,1368), (801,600), (800,1280), (768,1024), (651,421),
                 (650,420), (568,320), (530,320), (529,320), (320,480),
                 (280,653), (240,320), (1280,720)]
        if self.layout_engine:
            sizes = list(dict.fromkeys(layout_sizes()))
            print(len(sizes), 'viewports with 11 open windows', flush=True)
        for width, height in sizes:
            with self.subTest(width=width, height=height):
                self.page.set_viewport_size(dict(width=width, height=height))
                self.page.wait_for_function("""() => {
                    const strip = document.querySelector('#tasks').getBoundingClientRect();
                    const active = document.querySelector('#tasks [aria-pressed=true]').getBoundingClientRect();
                    return active.left >= strip.left-1 && active.right <= strip.right+1;
                }""")
                issues = self.page.evaluate("""async () => {
                    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
                    const rect = el => el.getBoundingClientRect();
                    const bottom = rect(document.querySelector('fos-bar')).top;
                    const errors = [];
                    function check(name, el) {
                        const r = rect(el);
                        if (r.left < -1 || r.top < -1 || r.right > innerWidth+1 || r.bottom > bottom+1 ||
                            r.width < 1 || r.height < 1) errors.push(name);
                    }
                    for (const w of document.querySelectorAll('fos-window[open]')) {
                        check(w.name, w);
                        check(w.name + ' close', w.shadowRoot.querySelector('#close'));
                        const c = w.shadowRoot.querySelector('#content');
                        if (c.scrollWidth > c.clientWidth + 1) errors.push(w.name + ' overflow');
                        const f = w.querySelector('iframe');
                        if (f && ['x','y','width','height'].some(k => Math.abs(rect(f)[k]-rect(c)[k]) > 1))
                            errors.push(w.name + ' frame');
                    }
                    const icons = [...document.querySelectorAll('#mainDesktop > fos-icon')];
                    for (const [i, icon] of icons.entries()) {
                        check('icon', icon);
                        const a = rect(icon);
                        for (const b of icons.slice(i+1).map(rect)) {
                            if (Math.min(a.right,b.right) > Math.max(a.left,b.left)+1 &&
                                Math.min(a.bottom,b.bottom) > Math.max(a.top,b.top)+1) errors.push('overlap');
                        }
                    }
                    for (const menu of document.querySelectorAll('.folder-menubar details')) {
                        menu.open = true;
                        check('album menu', menu.querySelector('.dropdown'));
                        menu.open = false;
                    }
                    const start = document.querySelector('fos-menu');
                    const menu = start.querySelector('.menu-list');
                    start.visible = true;
                    check('Start menu', menu);
                    if (Math.abs(rect(menu).width - 196) > 1.1 || menu.scrollWidth > menu.clientWidth + 1)
                        errors.push('Start menu width');
                    if (Math.abs(rect(menu).bottom - bottom) > 1.5) errors.push('Start menu gap');
                    menu.scrollTop = menu.scrollHeight;
                    check('last Start item', menu.querySelector('fos-menu-item:last-child'));
                    start.visible = false;
                    for (const el of [document.querySelector('#clock'), start.querySelector('.start-label')]) {
                        const r = rect(el);
                        if (r.left < -1 || r.top < bottom - 1 || r.right > innerWidth + 1 ||
                            r.bottom > innerHeight + 1 || r.width < 1 || r.height < 1)
                            errors.push(el.id || 'Start button');
                    }
                    if (document.documentElement.scrollWidth > innerWidth + 1) errors.push('desktop overflow');
                    return errors;
                }""")
                self.assertEqual(issues, [])

    def test_long_press_touch(self):
        self.page.set_viewport_size({'width': 360, 'height': 640})
        menu = self.page.locator('#context-actions')
        touch = self.context.new_cdp_session(self.page)

        def send(kind, *points):
            touch.send('Input.dispatchTouchEvent',
                       {'type': kind, 'touchPoints': [{'x': x, 'y': y} for x, y in points]})

        def hold(item):
            box = item.bounding_box()
            send('touchStart', (int(box['x'] + box['width'] / 2), int(box['y'] + box['height'] / 2)))
            self.page.wait_for_timeout(650)
            send('touchEnd')
            self.page.wait_for_timeout(100)
            expect(menu).to_be_visible()

        icon = self.page.locator('fos-icon[href=art3d]')
        hold(icon)
        expect(self.win('art3d')).to_be_hidden()
        menu.get_by_text('Open Images').tap()
        expect(self.win('art3d')).to_be_visible()
        hold(self.page.locator('#art3dicons button').nth(2))
        menu.get_by_text('Set as wallpaper').tap()
        self.assertIn('3d/3.jpg', self.page.locator('#mainDesktop').evaluate('e=>e.style.backgroundImage'))
        expect(self.win('imgviewer')).to_be_hidden()
        hold(self.page.locator('#art3dicons button').first)
        expect(self.win('imgviewer')).to_be_hidden()
        menu.get_by_text('Open 1.jpg').tap()
        expect(self.win('imgviewer')).to_be_visible()
        hold(self.task('imgviewer'))
        expect(self.win('imgviewer')).to_be_visible()
        menu.get_by_text('Close window').tap()
        expect(self.win('imgviewer')).to_be_hidden()
        self.win('art3d').locator('#close').tap()
        send('touchStart', (170, 520))
        send('touchMove', (170, 440))
        self.page.wait_for_timeout(650)
        send('touchEnd')
        expect(menu).to_be_hidden()
        send('touchStart', (351, 567))
        self.page.wait_for_timeout(640)
        send('touchEnd')
        expect(menu).to_be_visible()
        expect(menu.get_by_text('Refresh', exact=True)).to_be_visible()
        clip = menu.bounding_box()
        self.assertLessEqual(clip['x'] + clip['width'], 360)
        self.assertLessEqual(clip['y'] + clip['height'], self.page.locator('fos-bar').bounding_box()['y'])
        self.page.locator('#clock').evaluate("el => el.textContent='--:--'")
        menu.get_by_text('Refresh', exact=True).tap()
        expect(menu).to_be_hidden()
        expect(self.page.locator('#clock')).not_to_have_text('--:--')
        send('touchStart', (351, 567))
        self.page.wait_for_timeout(640)
        send('touchEnd')
        expect(menu).to_be_visible()
        self.page.set_viewport_size({'width': 640, 'height': 360})
        expect(menu).to_be_hidden()

    def test_phone_layout(self):
        for width, height in [(320, 568), (390, 844), (844, 390), (568, 320)]:
            self.page.set_viewport_size({'width': width, 'height': height})
            self.page.wait_for_function("""() => Array.from(document.querySelectorAll('#mainDesktop > fos-icon')).every(
                icon => icon.getBoundingClientRect().right <= innerWidth)""")
            bar = self.page.locator('fos-bar').bounding_box()
            icons = [icon.bounding_box() for icon in self.page.locator('#mainDesktop > fos-icon').all()]
            self.assertEqual(len({(b['x'],b['y']) for b in icons}), 6)
            for box in icons:
                self.assertLessEqual(box['y'] + box['height'], bar['y'])
            for name in ['browser', 'games', 'radio', 'aboutme', 'art3d', 'thispc']:
                win = self.launch(name)
                box = win.bounding_box()
                self.assertLessEqual(box['x'] + box['width'], width)
                self.assertLessEqual(box['y'] + box['height'], bar['y'])
                if name in ['browser','radio','thispc']:
                    body = win.frame_locator('iframe').locator('body')
                    self.assertTrue(body.evaluate('b => b.scrollWidth <= b.clientWidth'), (name, width))
                if name == 'browser':
                    expect(win.frame_locator('iframe').locator('.go-btn')).to_be_visible()
                win.locator('#close').tap()


    def test_caption_not_tooltip(self):
        windows = self.page.locator('fos-window')
        expect(windows).to_have_count(11)
        for win in windows.all():
            self.assertIsNone(win.get_attribute('title'))
            self.assertTrue(win.get_attribute('aria-label'))
            self.assertEqual(win.get_attribute('aria-label'), win.get_attribute('data-caption'))
        about = self.launch('aboutme')
        for link in about.locator('a').all():
            link.hover()
            self.assertIsNone(link.evaluate('link => link.closest("[title]")'))
        self.launch('art3d')
        tile = self.page.locator('#art3dicons button').last
        tile.hover()
        expect(self.win('art3d').locator('#winTitle')).to_have_text(ALBUM[-1]['file'])
        tile.click()
        self.assertIsNone(self.win('imgviewer').get_attribute('title'))
        expect(self.win('imgviewer').locator('#winTitle')).to_contain_text(ALBUM[-1]['file'])

    def test_about_fixed_and_no_selection(self):
        win = self.launch('aboutme')
        box = win.bounding_box()
        self.assertEqual((box['width'], box['height']), (409, 379))
        expect(win.locator('#max')).to_be_hidden()
        expect(win.locator('#grip')).to_be_hidden()
        title = win.locator('#winTitle')
        title.dblclick()
        self.assertEqual(win.bounding_box(), box)
        title.click(button='right')
        menu = self.page.locator('#context-actions')
        expect(menu).to_be_visible()
        expect(menu.get_by_text('Maximize')).to_have_count(0)
        self.page.keyboard.press('Escape')
        self.assertLessEqual(win.locator('.identity li').last.bounding_box()['height'], 38)
        win.locator('.w95-legend').first.hover()
        mouse = self.page.mouse
        mouse.down()
        mouse.move(box['x'] + 380, box['y'] + 354, steps=10)
        mouse.up()
        self.assertEqual(self.page.evaluate('window.getSelection().toString()'), '')
        self.assertEqual(win.bounding_box(), box)
        for link in win.locator('a').all():
            link.click(trial=True)
        with self.page.expect_popup() as tab:
            win.get_by_text('GitHub Repo').click()
        tab.value.wait_for_url('https://github.com/DatIT-026')
        tab.value.close()
        win.locator('#min').click()
        expect(win).to_be_hidden()
        self.task('aboutme').click()
        self.assertEqual(win.bounding_box(), box)

    def test_classic_window_geometry(self):
        self.assertEqual(self.page.locator('fos-bar').bounding_box()['height'], 40)
        icons = self.page.locator('#mainDesktop > fos-icon img').all()
        for index, icon in enumerate(icons):
            box = icon.bounding_box()
            self.assertEqual((box['x'], box['width']), (8 + 96 * index, 64))
            self.assertAlmostEqual(box['y'] + box['height'] / 2, 40, delta=0.1)
        for app, w, h in [('games', 374, 284), ('browser', 754, 554), ('radio', 644, 484),
                          ('art3d', 554, 454)]:
            win = self.launch(app)
            controls = win.locator('#buttons button:visible')
            self.assertEqual(controls.evaluate_all('buttons => buttons.map(b => b.id)'), ['min', 'max', 'close'])
            for button in controls.all():
                self.assertEqual(button.bounding_box()['width'], 24)
            expect(win.locator('#top')).to_have_css('background-color', 'rgb(1, 0, 129)')
            expect(win.locator('#winTitle')).to_have_css('font-size', '16px')
            self.assertEqual(win.locator('#winTitle').bounding_box()['height'], 25)
            self.assertEqual(win.locator('#border').bounding_box()['height'], 10)
            box = win.bounding_box()
            self.assertEqual((box['width'], box['height']), (w, h))
            win.locator('#close').click()

    def test_pc_care_fixed(self):
        win = self.launch('thispc')
        expect(win.locator('#max')).to_be_hidden()
        expect(win.locator('#grip')).to_be_hidden()
        box = win.bounding_box()
        self.assertEqual((box['width'], box['height']), (379, 279))
        win.locator('#winTitle').dblclick()
        self.assertEqual(win.bounding_box(), box)
        win.locator('#winTitle').click(button='right')
        menu = self.page.locator('#context-actions')
        expect(menu).to_be_visible()
        expect(menu.get_by_text('Maximize')).to_have_count(0)
        self.page.keyboard.press('Escape')
        win.locator('#winTitle').hover()
        self.page.mouse.down()
        self.page.mouse.move(800, 355, steps=4)
        self.page.mouse.up()
        moved = win.bounding_box()
        self.assertNotEqual(moved['x'], box['x'])
        self.assertEqual((moved['width'], moved['height']), (379, 279))
        win.locator('#min').click()
        expect(win).to_be_hidden()
        self.task('thispc').click()
        self.assertEqual(win.bounding_box(), moved)

    def test_icon_lock_and_snap(self):
        icon = self.page.locator('fos-icon[href=aboutme]')
        menu = self.page.locator('#context-actions')
        box = icon.bounding_box()
        self.assertGreaterEqual(box['width'], 80)
        self.assertGreaterEqual(box['height'], 100)

        def drag(dx, dy):
            pos = icon.bounding_box()
            x, y = pos['x'] + 30, pos['y'] + 45
            self.page.mouse.move(x, y)
            self.page.mouse.down()
            self.page.mouse.move(x + dx, y + dy, steps=4)
            self.page.mouse.up()

        drag(150, 120)
        self.assertEqual(icon.bounding_box(), box)
        icon.click(button='right')
        menu.get_by_text('Unlock icons').click()
        drag(4, 3)
        self.assertEqual(icon.bounding_box(), box)
        drag(-96, 0)
        self.assertEqual(icon.bounding_box(), box)
        drag(114, 128)
        placed = icon.bounding_box()
        self.assertEqual((placed['x'] - box['x'], placed['y'] - box['y']), (96, 110))
        self.page.mouse.click(770, 410, button='right')
        menu.get_by_text('Lock icons').click()
        drag(160, 130)
        self.assertEqual(icon.bounding_box(), placed)
        icon.click(button='right')
        menu.get_by_text('Arrange icons').click()
        self.assertEqual(icon.bounding_box(), box)
        icon.dblclick(position={'x': 8, 'y': 85})
        expect(self.win('aboutme')).to_be_visible()


if __name__ == '__main__':
    # Other tests use Chromium-specific media and input instrumentation.
    if sys.argv[1:2] == ['--layout']:
        if len(sys.argv) != 3 or sys.argv[2] not in ('chromium', 'firefox', 'webkit'):
            raise SystemExit('Usage: python tests/test_desktop.py --layout chromium|firefox|webkit')
        Desktop.layout_engine = sys.argv[2]
        sys.argv[1:] = ['Desktop.test_classic_touch_controls', 'Desktop.test_responsive_windows', 'Desktop.test_playlist_layout']
    elif sys.argv[1:] == ['--firefox-touch']:
        Desktop.layout_engine = 'firefox'
        sys.argv[1:] = ['Desktop.test_file_touch_language']
    unittest.main(verbosity=2)
