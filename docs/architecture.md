# Architecture and design decisions

**Scope** · Version 1.8.2.5 keeps a static desktop, three standalone applications and remote game frames. The application must run both from a GitHub Pages subdirectory and from an extracted folder.

## How a window opens

1. The [desktop controller](../assets/js/controllers/desktop.js) builds Start and the shortcuts from the same six entries.
2. A launcher resolves its window by name. The [FOS components](../assets/js/vendor/fos.js) manage the visible stack, geometry, focus and title controls.
3. The first open emits `fos-open`. A task button appears. A standalone application receives an iframe. The album requests its three scripts and catalog in parallel. The controller validates the list before creating tiles. A game waits for an explicit launch.
4. A focus change emits `fos-focus`. The taskbar updates its pressed states. Minimizing preserves the application. Closing emits `fos-close` and releases the associated frame or viewer resources.

The visible stack has one active window when nonempty. Closing a background window leaves focus in the current control. That rule matters when filtering the album closes the image viewer while the visitor is still typing.

## Window preparation

The initial page contains the desktop shell. The browser can discover the six shortcut icons during HTML parsing. Static files for unopened apps can enter the HTTP cache on hover, on touch or during idle time. A visitor who opens an app immediately also starts the warmup. When a frame opens, the browser can fetch its CSS and scripts in parallel with the HTML. Data Saver and slow connection hints suppress speculative requests. A hint never creates an iframe, instantiates Radio, starts a game or downloads original media. The album catalog contains up to 12 small tile previews. Each app still has a normal first-open path if the hint is ignored. [Performance measurements](performance.md) cover both paths.

## Model, view and controller boundaries

The desktop, album and Browser each have a small model that can run in Node without the DOM. Views own repeatable rendering. Controllers connect events to state changes and manage browser APIs. HTML and CSS supply the static layouts. The local FOS adaptation still owns each component’s internal DOM and lifecycle.

| Area | Model | View | Controller |
| --- | --- | --- | --- |
| Desktop | [Window bounds](../assets/js/models/geometry.js) | [Shortcuts and tasks](../assets/js/views/desktop.js), [desktop styles](../assets/css/desktop.css) | [Sessions and clock](../assets/js/controllers/desktop.js), [pointer capture](../assets/js/controllers/pointer.js), [context actions](../assets/js/controllers/context-menu.js), [application loading](../assets/js/controllers/apps.js) |
| My Album | [Catalog, selection, search and favorites](../assets/js/models/album.js) | [Tiles, labels and properties](../assets/js/views/album.js) | [Commands, persistence and viewer](../assets/js/controllers/album.js) |
| Browser | [Address parsing and history](../app/browser/models/navigation.js) | [Toolbar and preview layout](../app/browser/views/browser.js) | [Navigation events and preview requests](../app/browser/controllers/browser.js) |

The [desktop entry point](../index.html) and [Browser entry point](../app/browser/index.html) use ordered classic scripts. This keeps local file support and avoids a runtime dependency on a module server. An application that already has one small task can remain self-contained. PC Care has a single progress controller. Radio keeps the original effects and a separate playback adapter.

## Session and input rules

- The work area ends above the taskbar. Size and position calculations operate on CSS pixels. Pointer capture follows the primary pointer until release, cancellation or loss of capture. During a drag a temporary translation moves the whole window. Release or cancellation commits the last valid position and clears the transform. A viewport change rechecks the bounds.
- The album model keeps stable indices into the original catalog. A separate ordered list contains matches. Search, favorites, counters, arrow keys and slides use that same list. A missing selection is represented by `-1`.
- After the initial inline previews, each thumbnail starts loading when it approaches the gallery viewport. A 160-pixel vertical margin allows nearby previews to arrive before scrolling. Without IntersectionObserver, native lazy loading takes over. A failed photo thumbnail falls back to its original. A missing poster never fetches a video.
- A selection change invalidates pending clipboard feedback. Reading image dimensions also checks that the result belongs to the current request. Closing the viewer cancels the slide timer.
- The clock schedules its next update at a minute boundary. The repeating RGB mask ignores pointer events. Refresh retries icons and window bounds without rebuilding application frames.
- When a loaded Catch Me If You Can window is visible, CSS puts the desktop mask behind the windows and repeats the tile on their own surfaces. Only the CMIYC title bar gets the tile in that window. This keeps the transparent texture off its game frame even when several windows overlap. Minimizing or closing CMIYC restores the usual single overlay. The game iframe, stacking order and input handlers remain unchanged.

## Embedded pages

A still game can remain unchanged for many frames while another window moves over it. A stale composite can retain fragments of that window. The desktop isolates game and Browser content from window chrome. For a loaded game or external Browser preview it watches geometry changes on windows higher in the stack. A stack change also refreshes the monitored surfaces.

The workaround alternates two near-neutral brightness filters on the content wrapper, at most once per animation frame. They request a new composite while rounding to the same 8-bit color values. The next idle frame removes the filter and stops scheduling work. No iframe is resized or reloaded for this purpose. The observer watches window attributes only, so drawing a new frame in a game cannot trigger the workaround.

Browser records up to 100 explicit requests. Internal navigation in an external frame is outside its history. The preview reports a requested address and keeps an external link available. A frame load event alone cannot establish that a website rendered.

When a touch device reports a high pixel density, the desktop can measure an isolated frame. A measured mismatch triggers a size correction for the affected preview. The wrapper resets its own scroll offset after focus so the inner page receives gestures. Closing the last visible embed stops the density check.

The Lucky and Fumo projects have compatibility paths for local previews. On affected file origins the controller can fetch the public HTML from those two exact URLs, add the project base URL and load an isolated document. A failed request falls back to HTTPS. Pending work is cancelled on navigation. The hosted portfolio can use native sizing for those project links. Only the designated Train Ride project receives pointer-lock permission.

## Radio and offline distribution

The [music catalog](../app/radio/radio-file/tracks.js) supplies names, file paths, durations and content versions. The player uses one active media element for the toolbar and playlist. The latest selection owns pending local reads.

The [playback adapter](../app/radio/js/playback.js) prepares the selected track. On local file origins a generated classic script supplies an audio data URL to Web Audio. If that copy or Web Audio is unavailable, the MP3 can still play through a separate media element without the effect. The normal web path uses the MP3 directly.

The transport and automatic advance keep the current drawing buffer when changing the source. The media element can report a paused state or time zero during this transition. The renderer waits for the playing event before resuming. An explicit seek to zero while paused, the end of the list or a playback error can return the user to the picker.

Playlist floats over the visualization and replaces the entire centered picker while open. The drawing surface keeps its full width. From 560 CSS pixels, the list sits on the right. It grows with the number of tracks until the list needs to scroll. Narrower windows use an overlay and dismiss it on selection. Software WebGL renderers that would stall during shader compilation use the five original 2D effects.

The six original animation files are unchanged. A CSS grid reserves space for the toolbar. The [renderer](../app/radio/js/main.js) observes the remaining area and updates the waveform sample spacing, center, WebGL viewport and shader resolution. A single scale factor preserves the aspect ratio. The 2D drawing buffer is capped at 2560 × 1440 and the rain shader at 1280 × 720. Resizing leaves the audio source and animation loop running.

The [release builder](../tools/build_release.py) derives local wrappers from the actual playlist and the album files from [the catalog](../3d/photos.js). Local audio wrappers stay out of version control. The catalog and both sizes of generated image assets ship with the site.
