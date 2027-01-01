"""Build optional local MP3 wrappers for browsers with opaque file origins."""
from base64 import b64encode
from pathlib import Path


def prepare(folder):
    output = folder / 'offline'
    output.mkdir(exist_ok=True)
    for track in sorted(p for p in folder.iterdir() if p.is_file() and p.suffix.lower() == '.mp3'):
        target = output / (track.stem + '.js')
        target.write_bytes(wrap_audio(track.read_bytes()))


def wrap_audio(data):
    """Classic scripts also work where fetch of a local file is blocked."""
    return b"document.currentScript.audio = 'data:audio/mpeg;base64," + b64encode(data) + b"';\n"


if __name__ == '__main__':
    prepare(Path(__file__).resolve().parents[1] / 'app' / 'radio' / 'radio-file')
