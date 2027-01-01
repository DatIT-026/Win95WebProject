<div align="center">

<img src="assets/img/thispc.png" height="40" alt=""><img src="assets/img/about.png" height="40" alt=""><img src="assets/img/games.png" height="40" alt=""><img src="assets/img/radio.png" height="40" alt=""><img src="assets/img/images.png" height="40" alt=""><img src="assets/img/browser.png" height="40" alt="">

# Win95 Web Project

**A personal portfolio you can explore as a Windows 95 desktop.**

[Open the desktop](https://datit-026.github.io/Win95WebProject/) · [Browse releases](https://github.com/DatIT-026/Win95WebProject/releases) · [Read the case study](https://datit-026.github.io/Win95WebProject/docs/case-study.html)

**Ha Nguyen Tien Dat** · Frontend development & requirements analysis · **1.8.1.0**

</div>

[Quick start](#quick-start) · [Feature tour](#feature-tour) · [Performance](#performance) · [Design decisions](#design-decisions) · [Testing](#testing) · [Known limitations](#known-limitations)

## Try it in a minute

1. Open **Radio**, choose a track and press **Play**. Minimize the window.
2. Open **Images**. Star a photo, filter by favorites and start a slide show.
3. Switch back to **Radio** on the taskbar. The same track is still playing. Close Radio, then reopen it. The player starts a fresh session.

This interaction defines the central design problem. A visitor can switch between several applications without losing work, even when a phone only has room for one window. The desktop manages focus, geometry and session lifetime. Each application owns its content.

## Feature tour

Double-click a shortcut, tap it on a touch screen or focus it and press Enter. Start lists all six applications. Right-click, long-press or use Shift+F10 for context actions.

| Application | What to explore | Works offline |
| --- | --- | --- |
| **PC Care** | Run the progress indicator and close the window to reset it. The result is fixed and the app never inspects your device. | Yes |
| **About** | View the profile, education and contact options. | Profile only |
| **Games** | Pick one of four titles. Each game waits for **Load Game** before contacting itch.io. | Launcher only |
| **Radio** | Play five tracks with Web Audio and canvas visualizations. Tap the visualization to pause. | Yes |
| **Images** | Search filenames with Ctrl+F, swipe between photos, save an original or set the wallpaper. | Yes |
| **Browser** | Navigate from a period-style home page. Use a separate tab when a site blocks embedded viewing. | Home page only |

The numbered taskbar button lists running windows. Desktop **Refresh** redraws shortcuts and checks window positions while preserving sessions. **Arrange icons** restores the grid.

## Performance

Version 1.8.1.0 addresses two different waits. The desktop now discovers its icons earlier and loads the album code on demand. The viewer uses smaller WebP copies for large still photos. **Save original as…** continues to open the source file in a separate tab.

| Measurement | 1.8 | 1.8.1.0 |
| --- | ---: | ---: |
| Initial desktop requests | 19 | 17 |
| Initial local file bytes, before compression | 89,409 | 87,696 |
| First album open on a phone, median | 459 ms | 374 ms |
| Image bytes to view all ten photos once | 56.94 MB | 2.02 MB |

Across the desktop, phone and tablet profiles, the slowest local application opened in **409 ms**. Including the final touch fix check, desktop startup peaked at **431 ms** and the slowest photo opened in **466 ms**.

The album timing comes from three fresh Chromium contexts at 393 × 852 with 10 Mbps download and 80 ms latency on a local server. The photo comparison uses the same ten originals and excludes the thumbnail grid. [See the full measurements](docs/performance.md) for each window, cache behavior and limits on what these numbers predict.

## Design decisions

| User need | Implementation | Evidence |
| --- | --- | --- |
| Keep typing when a background photo closes | The window stack preserves focus in the active search field. | [Focus case study](docs/case-study.html) · [WIN-04](docs/requirements.md#acceptance-criteria) |
| Move between applications on a narrow screen | A shared taskbar restores existing window instances. A compact layout fits them above the bar. | [Window lifecycle](docs/requirements.md#window-lifecycle) |
| Replace photos without editing JavaScript | A local tool checks file contents, regenerates changed previews and verifies the catalog before cleanup. | [Album maintenance](docs/album.md) |
| Preserve local audio playback when opening a ZIP from disk | The release builder packages the playlist and generates browser-readable audio copies. | [Offline distribution](docs/architecture.md#radio-and-offline-distribution) |

### Technology and structure

The application runs on static hosting using HTML, CSS, JavaScript, Web Components, Canvas and Web Audio. It requires no build step for visitors.

| Location | Responsibility |
| --- | --- |
| [Desktop components](assets/js/vendor/fos.js) and [styles](assets/css/desktop.css) | Window stack, input controls and classic layout |
| [Models](assets/js/models/) · [Views](assets/js/views/) · [Controllers](assets/js/controllers/) | State and geometry, DOM rendering and event handling |
| [Applications](app/) | Browser, Radio and PC Care, each with an independent document |
| [Photo catalog](3d/photos.js) and [tools](tools/) | Album synchronization and offline packaging |
| [Tests](tests/) and [documentation](docs/) | Acceptance criteria, regression coverage and release procedures |

[Architecture notes](docs/architecture.md) explain how these parts interact and where each application keeps its state.

## Quick start

**For visitors**, open the [live site](https://datit-026.github.io/Win95WebProject/) or download the **Win95WebProject-1.8.1.0-Offline.zip** asset from a [release](https://github.com/DatIT-026/Win95WebProject/releases). Extract the entire folder and open `Win95WebProject/index.html`. Keep the folders together.

**For development**, serve a local checkout with Python 3.10 or later.

```sh
git clone https://github.com/DatIT-026/Win95WebProject.git
cd Win95WebProject
python -m http.server 8000 --bind 127.0.0.1
```

Open [localhost on port 8000](http://127.0.0.1:8000/). To open a source checkout directly from disk, run `python tools/prepare_local_radio.py` once to generate the local playback files.

## Testing

With Node.js 22+ and Python 3.10+ installed, run the following from the project root. Python dependencies can be installed in a virtual environment.

```sh
python -m pip install -r tests/requirements.txt
python -m playwright install chromium
python tools/prepare_local_radio.py
npm test
python tests/test_desktop.py
python tests/measure_windows.py --photos --strict
python tools/build_release.py
python tests/test_release.py
```

The [pull request checks](.github/workflows/checks.yml) exercise the application and its offline package. Run timing checks on a quiet machine. See the [release guide](docs/release.md) for Firefox and WebKit coverage, packaging and recovery, and the [verification report](docs/verification.md) for historical results.

## Known limitations

- The application controls its own window and bundled content. Remote games, embedded sites and audio streaming depend on network conditions and the provider.
- Browsers may skip background requests. The album loads the original if a display copy is unavailable.
- Publishing the album makes every committed original downloadable, including any embedded metadata. Use the [photo guide](docs/album.md) before adding a new batch.

## Author and credits

Maintained by **Ha Nguyen Tien Dat** · [GitHub](https://github.com/DatIT-026) · [Email](mailto:tiendatha2006@gmail.com)

The [window components](assets/js/vendor/fos.js) adapt [FOS by Victor Ribeiro](https://github.com/victorqribeiro/fos). The profile uses [Win98 icons](https://github.com/zhaotianff/Win98-Icons) and Radio credits BigWings in [Animation07.js](app/radio/js/Animation07.js). See the [MIT license](LICENSE), [FOS notice](assets/js/vendor/FOS-LICENSE.txt) and [icon notice](assets/img/profile/LICENSE.txt). Photos, music, trademarks and third-party games may have separate rights.
