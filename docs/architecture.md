# Architecture decision · Feature modules and Web Components

**Decision** · Retain a static site and a local FOS adaptation. Use small files organized around window behavior and individual applications. No bundler or runtime dependency is required.

## Where MVC helps

Model–View–Controller works in client-side JavaScript. Browser already separates much of that work. The Navigation class in `app/browser/navigation.js` stores the history and applies Back and Forward rules without a DOM. The HTML and CSS present the form and preview. `browser.js` handles input and also renders changes, so this is a partial separation. The navigation rules can be tested in Node independently of iframe behavior.

Version 1.8 keeps modules grouped by feature. Moving every app into three global directories would spread changes to one feature across unrelated folders. The Radio renderer also has a byte-for-byte compatibility requirement. Keep its internal code intact.

Revisit the split in My Album if multiple collections, saved rotations or favorites need a shared state model. Start by moving the selected photo and rotation rules out of `js/album.js` and testing them without the DOM. Keep event handlers and rendering near the gallery and compare keyboard, swipe and slideshow behavior before and after the change.

The desktop and Browser use ordered classic scripts with scoped functions. This lets the extracted project run under a local file URL as well as a GitHub Pages subpath. The small logic files also expose CommonJS exports for Node tests.

| Responsibility | Implementation |
|---|---|
| Desktop markup and styles | `index.html`, `css/desktop.css` |
| FOS elements, active window stack, minimize/restore, drag handles | `js/vendor/fos.js`, a maintained adaptation of the bundled code at cc2c86b |
| Coordinate bounds, resize and pointer capture | `js/geometry.js` |
| Shortcuts, Start, task buttons, window list, clock and Refresh | `js/main.js` |
| Context actions, touch gestures and keyboard menu | `js/context-menu.js` |
| Lazy app frames and game launch/reset | `js/apps.js` |
| Gallery, menu commands, viewer and selection | `js/album.js` |
| Input parsing, preview eligibility and request history | `app/browser/navigation.js` |
| Browser form, preview lifecycle and feedback | `app/browser/browser.js` |
| Media graph, playback and visualizer | `app/radio/js/Radio.js`, `app/radio/js/main.js` |
| Radio file loading, media errors and fallback playback | `app/radio/js/playback.js` |
| PC Care progress control | `app/loadingAV/` |

## Contracts

1. Only a transition from closed to open emits `fos-open`. The app creates content and the taskbar creates a button. Selecting an existing task reuses both.
2. The visible windows form a stack. The last element is active. `fos-focus` updates pressed states. Focus changes update attributes without rebuilding shadow content.
3. Minimizing removes a window from the visible stack while leaving its content mounted. `fos-close` removes the task and lets each app release its own state. No page-wide style observer, replacement of a window method or arbitrary initialization delay is needed.
4. The work area is the measured desktop rectangle. The taskbar is outside that rectangle. A pointer gesture owns its listeners until release, cancellation, capture loss or blur. A resize observer rechecks bounds.
5. A browser request creates one preview. Replacing a preview cancels its old timer. Cross-origin content never controls the desktop's address field. Requested sites and searches have an external link. The historic address `http://www.google.com/` resolves to the local Home entry before any preview is created.
6. Refresh is a desktop action. It reclamps the current icon and window positions, asks the browser to resolve the existing icon resources and repaints the clock. Only the original clock timer schedules the next minute. No app is remounted. No command changes the order of windows during Refresh.
7. Preview frames use a script-only sandbox by default. The requested HTTPS origin and path for Train Ride also receive `allow-pointer-lock`. Permissions apply to that frame for its lifetime. A fresh navigation from the toolbar creates a fresh sandbox. Only on touch devices on the original Pages origin, the two exact project URLs (Lucky and Fumo) listed in `browser.js` keep their own origin and use the native frame size as in 1.7.2.0. These pages are trusted application code. Scripts with same-origin access can interact with the parent. Keep third-party addresses outside this list. A copy opened from disk never enables this permission.
8. Album preview rotation and wallpaper are local to the page. The photo menu passes the exact tile to the wallpaper action. The viewer owns one slide timer. A pause, a hidden document or an inactive viewer cancels that timer. A return to the active viewer schedules a new four-second interval. Close releases the timer and image.

## Frame sizing

An app iframe fills the space between the title and the lower window border. The Browser preview fills the flexible middle grid row, which shrinks when the toolbar or footer wraps. Both use positioned containers so that the intrinsic iframe size cannot enlarge a window or leave an unused corner. Resizing leaves the same browsing context mounted. The embedded document controls its own scrolling. A focus request can scroll an overflow-hidden ancestor when a compensated frame extends past its container. The preview wrapper resets its own scroll offsets without touching the embedded page.

The existing isolated probe measures the frame and its scrollbar gutter in one pass. On a device with matching dimensions the frame fills its slot at 100%. Where Chromium emulation underestimates the frame and reserves a gutter, only its width and height are corrected. This preserves the page pixel ratio and native scrollbar thickness. For overlay scrollbars the previous touch sizing is retained.

## Maintenance notes

The folder names for standalone sub-apps and existing media URLs were kept. To add a photo, add the JPEG under `3d/`, a WebP thumbnail of the same stem under `3d/thumbs/`, and its filename to `js/album.js`. Update count expectations in the tests. The three large JPEGs are delivery copies limited to a 1,600-pixel long edge. The original JPEGs remain available at `cc2c86b`. The historic desktop capture `win95.png` and alternate icon `img/ico/favicon1.png` are preserved at their original paths. They do not load at startup.

The local FOS file is a project-specific fork. Its application events and geometry contract require review before replacing it with upstream code.

## Radio

Radio uses the original version 1.7.2.0 renderer. All six `Animation*.js` files and `js/main.js` match commit `cc2c86b` byte for byte. The stylesheet sizes the canvas display to the player viewport. This prevents its integer drawing buffer from creating two scrollbars in a fractional CSS pixel area. The original player chooses from five effects in an ordinary embedded window. It adds the sixth when WebGL is available and `window.frameElement` is null. This can also occur with local file origins. It keeps the effect across song changes, and its timer chooses again after 7–14 seconds.

The web player requests the selected MP3 on Play. Local files can have opaque origins, which can silence media when connected to a Web Audio graph. For direct file use, `python tools/prepare_local_radio.py` writes a script for each track under `app/radio/radio-file/offline/`. Each script carries the full MP3 as a data URL. The portable release includes these five generated files, which occupy 23,228,818 bytes. They are excluded from Git. Run the generator again after replacing a track.

When the local playlist changes, only the selected copy loads. A late response from a previous selection is ignored. The original analyser reads live audio using the same code as on the web. If a local copy is missing or the browser cannot create a working AudioContext, a separate audio element plays the MP3 without a visualization. Closing the window releases playback.

The classic CRT mask is a static, repeating, pointer-transparent PNG. There is no animation loop for the mask.
