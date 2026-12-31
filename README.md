# Win95 Web Project 1.8

**An interactive desktop portfolio by Ha Nguyen Tien Dat** · Personal project · Frontend developer

[Live site](https://datit-026.github.io/Win95WebProject/) · [Functional specification](docs/requirements.md) · [QA results](docs/verification.md) · [Architecture](docs/architecture.md)

The live site follows the deployed branch. To run a fresh checkout, use the local server command below. The portable ZIP can also be opened directly from disk. The six shortcuts are **PC Care**, **About**, **Games**, **Radio**, **Images** and **Browser**. No build or package installation is required.

## Try 1.8

- Right-click or hold empty desktop space and choose **Refresh**. With the desktop or a desktop shortcut focused, F5 does the same. This retries icons, checks window bounds and updates the clock. Music, game frames, wallpaper and icon positions survive. Use **Arrange icons** to reset the grid.
- In Browser, open [Train Ride](https://datit-026.github.io/Train-Ride-Online-Demo/). Click inside the scene to look around. Press Esc to release the pointer.
- In Images, click a photo or press Enter to open it. Right-click or hold the photo and choose **Set as wallpaper**. **File → Save original as…** opens the full image in a separate tab so you can save it without leaving the album. File also shows dimensions and restores the desktop background. **Edit** finds photos by filename, marks favorites and filters the collection. The viewer and slide show follow the same filter. View starts a slide show. Help lists shortcuts. Swipe left or right in Image Viewer to move between photos. Tap the slide or press Space to pause. Esc returns to the album.

## Add photos

1. Copy new photos with unique filenames into [3d/](3d/). Leave existing files in place. JPG, JPEG, PNG, WebP, GIF and AVIF are supported when your browser can decode them.
2. Open [tools/update-album.html](tools/update-album.html) from the local checkout in desktop Edge or Chrome. Choose the **3d** folder and grant write access. The tool runs locally, keeps the current order, appends new names in natural order and writes WebP previews up to 200 px on the longer side. It leaves originals and existing thumbnails alone.
3. Reload the desktop and open Images. Check the new photos, then stage the originals, thumbnails and updated list together with `git add -- 3d` and review `git diff --cached --stat` before committing.

If script writes are blocked, use the tool's **Tải photos.js** link and replace **3d/photos.js** with the downloaded list. If a browser lacks a directory picker, append a matching file and thumbnail pair to [3d/photos.js](3d/photos.js) after placing the thumbnail in [3d/thumbs/](3d/thumbs/). The gallery reads the list on first open and loads previews near the visible area. Originals become public once deployed, including any embedded photo metadata. Review them before publishing.

Use **Ctrl+F** in My Album to search, including Vietnamese names without diacritics. Right-click or hold a photo to add or remove a favorite. **Edit → Favorites only** limits the gallery and viewer to starred items. **Show all** clears the filters. Favorites are saved by filename in this browser if local storage is available.

## A two-minute tour

1. Open Radio and press Play. Minimize it, then open Browser. The song continues.
2. Maximize Browser by double-clicking its title. Start and the open tasks stay accessible. Try a hostname or search phrase. Open a separate tab if the site refuses a preview.
3. Open Games and launch a title. Switch away and return. Close the game and reopen it to see a fresh launch prompt.
4. Open Images. Hover over a photo or focus it with Tab. Open it, browse with the arrow keys and press Esc. Use the numbered taskbar button to arrange the windows.
5. Open About for the original profile and social links. Read the [BA case study](docs/case-study.html) separately for an explanation of the session rules.

## Run and verify

Double-click desktop shortcuts with a mouse, tap on touch screens or press Enter on a focused shortcut. The Start menu has the original 1.7.2.0 width and lists all six apps. Focus Start and use the up or down arrow to enter the list, then press Enter to open an app. Right-click the desktop, an icon, a title bar, a task or a photo for quick actions. On a touchscreen, hold for about half a second. A swipe cancels the menu gesture. Shift+F10 opens it from a focused control and Esc dismisses it. On small screens, windows automatically fill the space above the taskbar.

On desktop, one click selects an icon and a double-click launches it. Icons start locked. Right-click a shortcut or empty desktop and choose **Unlock icons** to move them. A drag must travel at least 8 CSS pixels. The icon snaps to the grid and returns to its starting position if the destination is occupied. **Arrange icons** restores the default layout. About Me and PC Care have fixed sizes on desktop. Both can be moved, minimized and closed. Dragging across the profile leaves the text unselected. Its links remain clickable.

Click or tap the Radio animation to pause and return to the playlist. With Radio focused, Space or Enter also pauses playback. Selecting another track keeps the current effect until the next scheduled change. The original player chooses an effect every 7–14 seconds and can select the same one again.

Radio uses the browser's live Web Audio analyser. On GitHub Pages and local web servers it plays the MP3 files directly. When opening a local HTML file, some browsers restrict analysis of audio from disk. The portable ZIP includes a copy of each MP3 in a format the browser can load locally. To generate these optional files after cloning, run `python tools/prepare_local_radio.py`. The output is ignored by Git. If Web Audio or a local copy is unavailable, the track can still play with Play and Pause controls.

To test the HTTP version, start a local server from a clean copy of this tree and open [localhost](http://127.0.0.1:8000/).

```sh
python -m http.server 8000 --bind 127.0.0.1
```

Optional tests use Node.js 22+ and Python 3.12 with Playwright.

```sh
node --test tests/navigation.test.js
python -m pip install -r tests/requirements.txt
python -m playwright install chromium
python tools/prepare_local_radio.py
python tests/test_desktop.py
```

The desktop test starts a temporary loopback server. It exercises local playback with real MP3s and substitutes controlled pages for outside services. The checks workflow also supports manual runs and pull requests.

For the extended layout check, run each engine separately. Each run opens eleven windows and visits 60 viewport sizes, including portrait, landscape and desktop breakpoints.

```sh
python -m playwright install firefox webkit
python tests/test_desktop.py --layout chromium
python tests/test_desktop.py --layout firefox
python tests/test_desktop.py --layout webkit
python tests/test_desktop.py --firefox-touch
```

The last command checks the language selector and confirmation button separately in a Firefox file preview. It uses local test content for the remote page.

## Scope and credits

- The in-app Browser is a preview with its own request history. HTTPS previews depend on the remote site. Searches use Google in a separate tab. Games require access to itch.io.
- About uses seven icons with the original [Win98 Icons](https://win98icons.alexmeub.com/) filenames, bundled from [Win98-Icons](https://github.com/zhaotianff/Win98-Icons) with the [repository notice](img/profile/LICENSE.txt). The desktop uses the original three-pixel RGB overlay in `bg.png`.
- The Lucky shortcut displays `http://thu-khoa-ly/` in the address bar. Its preview and external link both use [the original HTTPS page](https://datit-026.github.io/thu-khoa-ly-mobile-version/).
- The Browser displays `http://www.google.com/` for the local, historic homepage. Submitting this address returns to that page without an HTTP request. Forward appears after Back when a later entry exists. Its email field is decorative and disabled. Subscribe opens the [portfolio archive](https://datit-026.github.io/dattos-archive/). No email is sent or stored.
- PC Care animates a progress bar and displays a fixed result. It does not read files or assess the device’s security.
- The [project license](LICENSE) and [FOS notice](js/vendor/FOS-LICENSE.txt) accompany the code. This revision adapts the bundled [FOS Web Components by Victor Ribeiro](https://github.com/victorqribeiro/fos).
- The standalone Radio shader credits BigWings in [Animation07.js](app/radio/js/Animation07.js). Third-party media, icons, logos and embedded games have their own terms. Confirm rights for the bundled music and photos before redistributing a public copy.

[GitHub profile](https://github.com/DatIT-026) · [Email](mailto:tiendatha2006@gmail.com)
