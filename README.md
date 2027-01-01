# Win95 Web Project

**1.8.2.5** · A desktop portfolio with a music player, a photo and video album, and an offline edition.

Explore Ha Nguyen Tien Dat’s portfolio through a Windows 95 desktop in your browser. Open **About** to meet the author, browse the photo album or play music while you explore. No installation or account is required.

[Open the desktop](https://datit-026.github.io/Win95WebProject/) · [Quick start](#quick-start) · [Documentation](#documentation) · [How it works](#how-it-works) · [Testing](#testing) · [Known limitations](#known-limitations)

<img src="assets/img/thispc.png" width="42" alt="PC Care"> <img src="assets/img/about.png" width="42" alt="About"> <img src="assets/img/games.png" width="42" alt="Games"> <img src="assets/img/radio.png" width="42" alt="Radio"> <img src="assets/img/images.png" width="42" alt="Images"> <img src="assets/img/browser.png" width="42" alt="Browser">

## Quick start

### Explore the desktop

1. [Open the site](https://datit-026.github.io/Win95WebProject/). Double-click an icon with a mouse, tap it on a phone or choose an application from **Start**.
2. In **Radio**, select **Playlist** and choose a song. Press **Esc** to hide the list. Use the controls below the waveform to pause, seek, restart or switch songs.
3. Open **Images** and select a photo. Swipe or use the arrow keys to browse. Right-click or hold a photo to set it as wallpaper. A play badge marks a video when the album includes clips.
4. Return to **Radio** from the taskbar. Minimizing keeps your session alive. Closing the window ends it.

### Run offline

Download the **Offline.zip** asset from [Releases](https://github.com/DatIT-026/Win95WebProject/releases). Extract the entire folder and open `Win95WebProject/index.html`. Keep the folders together. The offline release includes the local music player and the complete playlist. GitHub’s automatic source ZIP omits the generated audio files.

## Documentation

| Document | What you can learn |
| --- | --- |
| [Portfolio case study](https://datit-026.github.io/Win95WebProject/docs/case-study.html) | Why the desktop was built and how the project evolved |
| [Requirements](docs/requirements.md) | User goals, business rules and acceptance criteria |
| [Architecture](docs/architecture.md) | Window lifecycle, touch input and application boundaries |
| [Verification](docs/verification.md) | Test coverage and the defects behind the regression tests |
| [Performance](docs/performance.md) | Time to usable content, audio startup and slow network results |
| [Album guide](docs/album.md) | Add, replace or remove photos and short clips |
| [Radio guide](docs/radio.md) | Change the music folder and sync the playlist with one button |
| [Release guide](docs/release.md) | Run the checks and build the offline ZIP |

## How it works

The main design challenge is switching tasks on a phone that can show only one window at a time. For example, a visitor should be able to browse photos without interrupting a song.

1. The desktop maps each shortcut and Start item to the same window. A taskbar button restores the existing window and its state.
2. Each embedded application loads on first use. Radio prepares the selected track and waits for **Play** or a playlist selection before starting audio.
3. The album shows a cached thumbnail while a larger image loads. A video loads only after **Play clip**. Rapid swipes skip intermediate downloads. **Save original as…** opens the original in a new tab.
4. Closing a window releases its embedded page. The desktop stays available throughout.

The [desktop](assets/js/controllers/desktop.js) uses HTML, CSS, JavaScript and Web Components. The [album](assets/js/controllers/album.js) and [Browser](app/browser/) separate data, rendering and input handling. Audio analysis uses Web Audio and Canvas. There is no application server or build step for the live site.

## Testing

For a local preview, run `python -m http.server 8000 --bind 127.0.0.1` from the repository root and visit [localhost](http://127.0.0.1:8000/).

For automated checks, use Node.js 22+ and Python 3.10+ in a virtual environment.

```sh
python -m pip install -r tests/requirements.txt
python -m playwright install chromium
python tools/prepare_local_radio.py
npm test
python tests/test_desktop.py
python tests/measure_burst.py
python tests/measure_controls.py
python tools/build_release.py
python tests/test_release.py
```

The [pull request workflow](.github/workflows/checks.yml) checks both the source and the extracted release. See the [release guide](docs/release.md) for Firefox and WebKit.

## Known limitations

| Situation | What to expect |
| --- | --- |
| Slow connection | A first visit, opening an uncached app or loading a photo can take over 500 ms. The album can show a lower-resolution copy while you browse. |
| Radio starts quietly | A browser may defer buffering. Some tracks also begin with a quiet introduction. |
| Offline or blocked website | Games and external pages require a connection. Use **Open in new tab** if a site blocks embedding. |
| PC Care | The progress display is decorative. It does not inspect your device or detect malware. |

## License and responsible use

Publishing an album makes the originals and their embedded metadata public. Review your media and confirm you have permission to share it.

The [window components](assets/js/vendor/fos.js) adapt [FOS by Victor Ribeiro](https://github.com/victorqribeiro/fos). The profile uses [Win98 icons](https://github.com/zhaotianff/Win98-Icons) and Radio credits BigWings in [Animation07.js](app/radio/js/Animation07.js). See the [MIT license](LICENSE), [FOS notice](assets/js/vendor/FOS-LICENSE.txt) and [icon notice](assets/img/profile/LICENSE.txt). Photos, music, trademarks and third-party games may have separate rights.

## Author

[Ha Nguyen Tien Dat](https://github.com/DatIT-026) · Software Engineering, FPT University · [Email](mailto:tiendatha2006@gmail.com)
