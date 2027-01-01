"""Check the actual distribution with Chromium offline, from a path with spaces."""
from base64 import b64decode
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
ZIP = ROOT / 'dist/Win95WebProject-1.8.2.5-Offline.zip'


def check_files(folder):
    files = {p.relative_to(folder) for p in folder.rglob('*') if p.is_file()}
    allowed = {'.js', '.jpg', '.jpeg', '.gif', '.avif', '.png', '.webp', '.css', '.html', '.htm', '.json', '.mp3', '.mp4', '.webm'}
    for rel in files:
        assert rel.parts[0] in {'app', '3d', 'assets', 'index.html'}, rel
        assert rel.suffix.lower() in allowed and not any(x.startswith('.') for x in rel.parts), rel
        if 'offline' in rel.parts:
            data = (folder / rel).read_bytes().split(b'base64,', 1)[1].split(b"'", 1)[0]
            assert b64decode(data, validate=True) == next(
                p for p in (ROOT / rel.parent.parent).iterdir()
                if p.stem == rel.stem and p.suffix.lower() == '.mp3').read_bytes()
        elif rel.name == 'index.html' and len(rel.parts) == 1:
            data = (folder / rel).read_bytes()
            assert data.startswith((ROOT / rel).read_bytes())
            for notice in ['LICENSE', 'assets/img/profile/LICENSE.txt', 'assets/js/vendor/FOS-LICENSE.txt']:
                assert (ROOT / notice).read_bytes() in data
        else:
            assert (folder / rel).read_bytes() == (ROOT / rel).read_bytes(), rel
    for name in ['app', '3d', 'assets']:
        for path in (ROOT / name).rglob('*'):
            if path.is_file() and path.suffix.lower() in allowed and 'offline' not in path.parts:
                assert path.relative_to(ROOT) in files, path
    print(len(files), 'runtime files verified')


def check_desktop(folder):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None)
        context = browser.new_context(offline=True, has_touch=True, viewport={'width': 393, 'height': 852})
        page = context.new_page()
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('request', lambda r: errors.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
        page.goto((folder / 'index.html').as_uri())

        def launch(app):
            page.locator(f'#mainDesktop > fos-icon[href="{app}"]').tap()
            win = page.locator(f'fos-window[name="{app}"]')
            expect(win).to_be_visible()
            return win

        for app in ['thispc', 'aboutme', 'games', 'browser', 'art3d', 'radio']:
            win = launch(app)
            if app == 'thispc':
                expect(win.frame_locator('iframe').locator('#progress-bar')).to_be_attached()
            elif app == 'aboutme':
                expect(win.locator('.w95-button')).to_have_count(4)
            elif app == 'games':
                expect(win.locator('fos-icon')).to_have_count(4)
            elif app == 'browser':
                expect(win.frame_locator('iframe').locator('#url-input')).to_have_value('http://www.google.com/')
            elif app == 'art3d':
                source = (folder / '3d/photos.js').read_text(encoding='utf-8')
                album = json.loads(source.split('=', 1)[1].strip().removesuffix(';'))
                tiles = win.locator('#art3dicons button')
                if album:
                    expect(tiles).to_have_count(len(album))
                    assert tiles.evaluate_all('tiles => tiles.map(tile => tile.title)') == [
                        entry['file'] for entry in album]
                    page.wait_for_function("document.querySelector('#art3dicons img').naturalWidth > 0")
                    tiles.first.tap()
                    if Path(album[0]['file']).suffix.lower() in {'.webm', '.mp4'}:
                        expect(page.locator('.image-area video')).to_be_visible()
                    else:
                        page.wait_for_function("document.getElementById('main-display-img').naturalWidth > 0")
                    page.locator('fos-window[name=imgviewer] #close').tap()
                else:
                    expect(win.locator('#album-status')).to_have_text('No matching photos.')
                    expect(tiles).to_have_count(0)
            elif app == 'radio':
                player = win.frame_locator('iframe')
                frame = win.locator('iframe').element_handle().content_frame()
                source = (folder / 'app/radio/radio-file/tracks.js').read_text(encoding='utf-8')
                tracks = json.loads(source.split('=', 1)[1].strip().removesuffix(';'))
                if not tracks:
                    expect(player.locator('body')).to_contain_text('No tracks')
                for i in range(len(tracks)):
                    player.locator('#showQueue').tap()
                    expect(player.locator('#playlist')).to_be_hidden()
                    player.locator('#songs button').nth(i).tap()
                    if player.locator('#queue').is_visible():
                        player.locator('#hideQueue').tap()
                    frame.wait_for_function("""() => radio.player.currentTime > .1 &&
                        radio.player.currentSrc.startsWith('data:audio/mpeg;base64,') &&
                        radio.analyser instanceof AnalyserNode""")
                    player.locator('canvas:visible').tap()
                    expect(player.locator('#stage.frozen')).to_be_visible()
                    expect(player.locator('#toggle')).to_have_attribute('aria-label', 'Play')
            win.locator('#close').tap()
            expect(win).to_be_hidden()
            print(app, 'OK')
        browser.close()
        assert not errors, errors


if __name__ == '__main__':
    with TemporaryDirectory(prefix='offline review ') as tmp:
        with ZipFile(sys.argv[1] if len(sys.argv) > 1 else ZIP) as bundle:
            assert bundle.testzip() is None
            assert all(name.startswith('Win95WebProject/') and '..' not in Path(name).parts
                       for name in bundle.namelist())
            assert len(bundle.namelist()) == len(set(bundle.namelist()))
            bundle.extractall(tmp)
        root = Path(tmp) / 'Win95WebProject'
        check_files(root)
        check_desktop(root)
