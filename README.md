# Win95 Web Project 1.8

[Live desktop](https://datit-026.github.io/Win95WebProject/) · [Case study](docs/case-study.html) · [Requirements](docs/requirements.md) · [Architecture](docs/architecture.md) · [Test results](docs/verification.md) · [Release guide](docs/release.md)

Ha Nguyen Tien Dat’s personal portfolio runs as a Windows 95-style desktop in a browser. Start a song, open a photo, then switch back to Radio. The song keeps playing. Close Radio and reopen it to start a new session. That distinction between switching and closing drives the window manager.

## Run it

| What you have | What to do |
| --- | --- |
| Offline release | Extract **Win95WebProject-1.8-Offline.zip** in full and open **Win95WebProject/index.html**. Keep the folders together. |
| Source checkout | From the repository root, run `python -m http.server 8000 --bind 127.0.0.1` and visit [localhost](http://127.0.0.1:8000/). |
| Source checkout without a server | Run `python tools/prepare_local_radio.py` once for local audio visualization, then open `index.html`. |

The site uses HTML, CSS, JavaScript and Web Components. Visitors need no build tools. The live link follows the branch currently deployed to GitHub Pages.

## Explore the desktop

Double-click a shortcut, tap it on a touch screen or focus it and press Enter. Start lists all six applications. Right-click, hold or press Shift+F10 for actions on the current item. The numbered taskbar button lists open windows.

| Shortcut | Try this | Connectivity |
| --- | --- | --- |
| PC Care | Start a progress cycle and reopen the window to reset it. The result is fixed. The page never examines your device. | Local |
| About | View the profile and contact options. | Local profile, external links |
| Games | Pick one of four titles, then choose **Load Game**. | Local launcher, online itch.io games |
| Radio | Pick a track, press Play, minimize the window and restore it. Select the visualization to pause. | Five local tracks |
| Images | Search by filename with Ctrl+F. Star a photo, filter favorites and try a slide show. | Local |
| Browser | Use the period-style home page, Back and Forward. If a site declines an embedded preview, open its link separately. | Local home, online sites and searches |

**Refresh** on the desktop retries icons, checks window bounds and updates the clock. It preserves open sessions and wallpaper. Use **Arrange icons** to reset positions. A full browser reload starts a new desktop session.

## What changed since 1.7.2.0

- One task per window keeps running apps reachable on narrow screens. Desktop, tablet and phone layouts share the same controls.
- Browser tracks explicit requests, handles late responses and keeps the requested address available when embedding fails.
- My Album loads its controller and photo list on demand. The viewer follows the filtered photo order. Favorites persist by filename where browser storage is available.
- The reference Chromium run requested **89,409 bytes** of unique local files before opening any app. The baseline requested **10,383,414 bytes**. The [measurement notes](docs/verification.md) explain the test conditions and limits.

## Maintain the project

- [Add, replace or remove photos](docs/album.md) with the local folder tool.
- [Review window behavior](docs/requirements.md) and [trace it to tests](docs/verification.md).
- [Run the checks and package the offline ZIP](docs/release.md). GitHub’s automatic source archive and the offline release serve different purposes.

The [original desktop capture](docs/assets/win95.png) and [alternate icon](docs/assets/favicon1.png) remain available for historical reference.

## Credits

The desktop adapts [FOS by Victor Ribeiro](https://github.com/victorqribeiro/fos). The profile uses seven [Win98 icons](https://github.com/zhaotianff/Win98-Icons). The Radio shader credits BigWings in [Animation07.js](app/radio/js/Animation07.js). See the [project license](LICENSE), [FOS notice](assets/js/vendor/FOS-LICENSE.txt) and [icon notice](assets/img/profile/LICENSE.txt). Check the permissions for photos, music, logos and embedded content before redistributing them.

[GitHub](https://github.com/DatIT-026) · [Contact](mailto:tiendatha2006@gmail.com)
