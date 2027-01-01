"""Build the offline desktop from a checkout with Python 3.10+."""
import argparse
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from prepare_local_radio import wrap_audio

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = 'Win95WebProject-1.8.2.0-Offline.zip'
NOTICES = ('LICENSE', 'assets/js/vendor/FOS-LICENSE.txt', 'assets/img/profile/LICENSE.txt')

# Only distribution files belong here. The album and playlist supply the media.
FILES = """
index.html assets/img/bg.png assets/img/favicon.png assets/css/desktop.css
assets/js/models/geometry.js assets/js/models/album.js assets/js/vendor/fos.js
assets/js/views/desktop.js assets/js/views/album.js
assets/js/controllers/pointer.js assets/js/controllers/desktop.js assets/js/controllers/album.js
assets/js/controllers/apps.js assets/js/controllers/context-menu.js
assets/img/thispc.png assets/img/about.png assets/img/games.png assets/img/radio.png assets/img/images.png assets/img/browser.png
assets/img/cmiyc.png assets/img/genius.png assets/img/invaderz.png assets/img/scramble.png assets/img/young-me.jpg
assets/img/small/cmiyc.webp assets/img/small/genius.webp assets/img/small/scramble.webp assets/img/small/young-me.webp
assets/img/profile/cd_audio_cd-0.png assets/img/profile/check-0.png
assets/img/profile/directory_open_file_mydocs_small-0.png assets/img/profile/envelope_closed-0.png
assets/img/profile/msagent-1.png assets/img/profile/user_computer-0.png assets/img/profile/world-0.png
app/browser/index.html app/browser/css/style.css app/browser/img/google-logo.jpg
app/browser/models/navigation.js app/browser/controllers/browser.js app/browser/views/browser.js
app/loadingAV/AV.htm app/loadingAV/styles.css app/loadingAV/script.js
app/radio/index.html app/radio/manifest.json app/radio/favicon.png app/radio/css/main.css
app/radio/js/Animation01.js app/radio/js/Animation02.js app/radio/js/Animation03.js
app/radio/js/Animation05.js app/radio/js/Animation06.js app/radio/js/Animation07.js
app/radio/radio-file/tracks.js app/radio/js/Radio.js app/radio/js/main.js app/radio/js/playback.js
3d/photos.js
""".split()


def media():
    source = (ROOT / '3d/photos.js').read_text(encoding='utf-8')
    entries = json.loads(source.split('=', 1)[1].strip().removesuffix(';'))
    for entry in entries:
        media_files = [('file', '3d/'), ('thumb', '3d/thumbs/')]
        if entry.get('compact'):
            media_files.append(('compact', '3d/thumbs/'))
        if 'preview' in entry:
            media_files.append(('preview', '3d/thumbs/'))
        for key, folder in media_files:
            name = entry[key]
            extensions = 'jpe?g|gif|png|webp|avif' + ('|mp4|webm' if key == 'file' else '')
            if not re.fullmatch(r'[^/\\:]+\.(?:' + extensions + ')', name, re.I):
                raise ValueError(f'Invalid album filename {name!r}')
            yield folder + name

    playlist = (ROOT / 'app/radio/radio-file/tracks.js').read_text(encoding='utf-8')
    for track in json.loads(playlist.split('=', 1)[1].strip().removesuffix(';')):
        name = track['file']
        if not re.fullmatch(r'[^/\\:]+\.mp3', name, re.I):
            raise ValueError(f'Invalid track filename {name!r}')
        yield 'app/radio/radio-file/' + name


def write_entry(archive, path, data):
    entry = ZipInfo('Win95WebProject/' + path, date_time=(1980, 1, 1, 0, 0, 0))
    entry.create_system = 3
    entry.external_attr = 0o100644 << 16
    archive.writestr(entry, data, compress_type=ZIP_DEFLATED, compresslevel=6)


def build(folder):
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / ARCHIVE
    paths = FILES + list(media())
    if len({path.casefold() for path in paths}) != len(paths):
        raise ValueError('Duplicate distribution path')
    with TemporaryDirectory(dir=folder) as temporary:
        temp = Path(temporary) / ARCHIVE
        with ZipFile(temp, 'w') as archive:
            for path in sorted(paths):
                source = (ROOT / path).resolve(strict=True)
                source.relative_to(ROOT)
                data = source.read_bytes()
                if path == 'index.html':
                    # Preserve all three notices in the page source.
                    for notice in NOTICES:
                        data += b'\n<!--\n' + (ROOT / notice).read_bytes() + b'\n-->\n'
                write_entry(archive, path, data)
                if path.lower().endswith('.mp3'):
                    wrapper = 'app/radio/radio-file/offline/' + source.stem + '.js'
                    write_entry(archive, wrapper, wrap_audio(data))
        with ZipFile(temp) as archive:
            bad = archive.testzip()
            if bad:
                raise ValueError(f'ZIP verification failed for {bad}')
            count = len(archive.namelist())
        temp.replace(target)
    print(f'{target} ({count} files, {target.stat().st_size:,} bytes)')
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'dist')
    build(parser.parse_args().output_dir)
