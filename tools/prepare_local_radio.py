"""Build optional local MP3 wrappers for browsers with opaque file origins."""
from base64 import b64encode
from pathlib import Path


def prepare(folder):
    output = folder / 'offline'
    output.mkdir(exist_ok=True)
    for track in sorted(folder.glob('*.mp3')):
        # A classic script can read local data even where fetch(file:) is blocked.
        target = output / (track.stem + '.js')
        target.write_bytes(b"document.currentScript.audio = 'data:audio/mpeg;base64,"
                           + b64encode(track.read_bytes()) + b"';\n")


if __name__ == '__main__':
    prepare(Path(__file__).resolve().parents[1] / 'app' / 'radio' / 'radio-file')
