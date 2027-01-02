# Window, photo and audio performance

## Version 1.8.2.5, second hotfix

On Chromium 158, `tests/measure_controls.py` measured 36 toolbar and playlist interactions from pointer release through two animation frames. The test used 1 Mbps download, 150 ms latency and a 4× CPU slowdown. Mean response was 73.5 ms and the slowest response was 185 ms. The measurement excludes the time until audio becomes audible and the load time of third-party games.

| Radio width (CSS px) | Samples | Mean (ms) | Max (ms) |
| ---: | ---: | ---: | ---: |
| 393 | 12 | 63.0 | 185 |
| 768 | 12 | 80.6 | 133 |
| 640 | 12 | 76.9 | 171 |

## Version 1.8.2.5

The target is a mean of at most 300 ms for each action and every sample below 500 ms. The controls met both targets. The first visit and some uncached actions still exceeded the budget. These are local Chromium 159 measurements, with no production CDN or physical handset involved.

### Window readiness

Each run started a fresh browser context, opened the six apps in the order below and closed each before opening the next. The timer stopped at usable local content. External websites and game downloads were excluded. The phone ran at 393 × 852, the tablet at 768 × 1024 and the desktop at 1366 × 768. The normal profile used 10 Mbps and 80 ms latency. The weak profile used 1 Mbps, 150 ms latency and a 4× CPU slowdown.

| Action | Samples | Mean (ms) | Max (ms) | ≥ 500 ms |
| --- | ---: | ---: | ---: | ---: |
| Desktop startup, normal, desktop | 2 | 407.0 | 408 | 0 |
| Open a window, normal, desktop | 12 | 99.0 | 168 | 0 |
| Desktop startup, normal, phone | 2 | 414.0 | 419 | 0 |
| Open a window, normal, phone | 12 | 101.3 | 171 | 0 |
| Photo display copy, normal, phone | 10 | 143.2 | 180 | 0 |
| Desktop startup, weak, desktop | 2 | 1287.0 | 1307 | 2 |
| Open a window, weak, desktop | 12 | 292.2 | 444 | 0 |
| Desktop startup, weak, phone | 2 | 1272.5 | 1291 | 2 |
| Open a window, weak, phone | 12 | 287.4 | 435 | 0 |
| Photo display copy, weak, phone | 10 | 297.6 | 344 | 0 |
| Desktop startup, weak, tablet | 1 | 1336.0 | 1336 | 1 |
| Open a window, weak, tablet | 6 | 275.8 | 413 | 0 |
| Desktop startup, weak after 4 s idle, desktop | 1 | 1282.0 | 1282 | 1 |
| Open a window, weak after 4 s idle, desktop | 6 | 169.0 | 288 | 0 |
| Desktop startup, weak after 4 s idle, phone | 1 | 1264.0 | 1264 | 1 |
| Open a window, weak after 4 s idle, phone | 6 | 206.8 | 398 | 0 |

The window averages combine different applications. Here are the individual means in milliseconds. Idle time starts after desktop startup and only applies to the window measurements.

| Profile | PC Care | About | Games | Radio | Browser | Album |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Normal, desktop | 138.5 | 96.0 | 65.0 | 140.5 | 77.5 | 76.5 |
| Normal, phone | 118.5 | 98.0 | 86.5 | 163.5 | 75.5 | 66.0 |
| Weak, desktop | 390.5 | 180.0 | 123.0 | 420.5 | 314.0 | 325.5 |
| Weak, phone | 267.0 | 242.0 | 149.0 | 425.0 | 228.5 | 413.0 |
| Weak, tablet | 350.0 | 246.0 | 81.0 | 413.0 | 326.0 | 239.0 |
| Weak after 4 s, desktop | 288.0 | 137.0 | 50.0 | 240.0 | 177.0 | 122.0 |
| Weak after 4 s, phone | 232.0 | 90.0 | 61.0 | 305.0 | 398.0 | 155.0 |

Order matters. When Radio opened first in a separate weak phone run, it took 757 ms. The desktop can prepare some local resources while another app is in use. Loading the playlist does not download all the songs.

### Controls, photos and sound

The control timer starts on pointer release and checks the next painted state across 393, 640 and 768 px windows with the weak profile. Audio tests use the original MP3s, a fresh browser context per song and standard CPU speed. Signal timing stops at the first Web Audio sample above 0.005 in absolute amplitude. This excludes speaker and Bluetooth latency.

| Action | Samples | Mean (ms) | Max (ms) | ≥ 500 ms |
| --- | ---: | ---: | ---: | ---: |
| Radio control feedback, weak profile | 36 | 60.1 | 135 | 0 |
| Rapid photo preview, 1 Mbps | 10 | 17.0 | 24 | 0 |
| Audio signal, 10 Mbps, immediate Play | 5 | 300.4 | 480 | 0 |
| Audio signal, 1 Mbps, immediate Play | 5 | 586.6 | 736 | 4 |
| Audio signal, 10 Mbps, 600 ms before Play | 5 | 224.4 | 376 | 0 |
| Audio signal, 1 Mbps, 600 ms before Play | 5 | 229.0 | 384 | 0 |

In a separate 1 Mbps run at normal CPU speed, opening Browser first took 465 ms. Opening My Album immediately afterwards took 874 ms. Once the tiles were available, the ten rapid previews took at most 24 ms each. The last photo display copy arrived in 341 ms. The 600 ms audio run measures from the tap after an existing selection has had time to buffer. The player never adds a mandatory 600 ms wait.

### Extracted release

A separate offline Chromium check used the ZIP on disk at three viewport sizes (1917 × 913, 393 × 852 and 768 × 1024). Across 18 window opens the mean was 124.9 ms and the maximum was 298 ms. The timing includes automation overhead for cross-origin file frames. With several browser suites active on the same machine, one PC Care launch reached 525 ms and one Radio launch reached 506 ms.

### Reproduce the web profiles

```sh
python tests/measure_windows.py --runs 2 --photos
python tests/measure_windows.py --runs 2 --photos --weak --cpu 4
python tests/measure_windows.py --runs 1 --weak --cpu 4 --idle 4000
python tests/measure_windows.py --runs 1 --weak --cpu 4 --tablet
python tests/measure_controls.py
python tests/measure_burst.py
python tests/measure_radio.py --delay 0
python tests/measure_radio.py --delay 600
```

## Version 1.8.2.0

The target is a mean of 300 ms or less for each action and every sample below 500 ms. **Cold starts and audio onset still miss this target.** The following measurements use Chromium 159 on a local HTTP/1.1 server. A cold run uses a new browser context. All profiles retain the same desktop and media files.

### What visitors can expect

| Action in milliseconds | Mean | Highest | Samples |
| --- | ---: | ---: | ---: |
| Radio controls, 1 Mbps and 4× CPU slowdown | 74.7 | 164 | 36 taps |
| Open an app on a phone, 10 Mbps | 182.5 | 316 | 6 windows |
| Open an app on a phone, 1 Mbps and 4× CPU slowdown | 396.5 | 524 | 6 windows |
| Same profile after four seconds on the desktop | 190 | 307 | 6 windows |
| Phone photo display copy, 10 Mbps | 145.6 | 182 | 10 photos |
| Phone photo display copy, 1 Mbps and 4× CPU slowdown | 300.5 | 358 | 10 photos |
| First audio signal with immediate Play, 1 Mbps | 624.2 | 736 | 5 tracks |
| First audio signal with 600 ms of prior preparation, 1 Mbps | 267.6 | 395 | 5 tracks |

The control check measures pointer release through two animation frames and verifies the resulting state. It exercises the playlist, Play, Pause, Restart, five quick advances, Previous and Stop at widths of 393, 768 and 640 pixels. The standalone rain effect took 1,076 ms on a software WebGL renderer in a separate diagnostic run. Known software renderers now use the same five effects as the embedded desktop. The original drawing files are unchanged.

The window rows summarize different actions in one fixed sequence. They do not establish a per-action guarantee. Each run opens PC Care, About, Games, Radio, Browser and My Album once. The desktop startup column measures navigation through decoded shortcut icons. A separate first-launch test opened Browser directly in 588 ms at 1 Mbps with no CPU slowdown. The album burst test showed a decoded preview in at most 19 ms at that network speed, with the last display copy ready in 338 ms.

| Profile in milliseconds | Desktop startup | PC Care | About | Games | Radio | Browser | Album |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Desktop, 10 Mbps | 431 | 212 | 219 | 125 | 337 | 113 | 64 |
| Phone, 10 Mbps | 404 | 199 | 204 | 127 | 316 | 140 | 109 |
| Desktop, 1 Mbps and 4× slowdown | 1,293 | 526 | 510 | 442 | 461 | 297 | 237 |
| Phone, 1 Mbps and 4× slowdown | 1,284 | 443 | 491 | 490 | 524 | 242 | 189 |
| Desktop, same slow profile after 4 s idle | 1,544 | 410 | 168 | 81 | 354 | 226 | 199 |
| Phone, same slow profile after 4 s idle | 1,502 | 161 | 133 | 72 | 307 | 201 | 266 |

The 10 Mbps profile uses 80 ms latency. The 1 Mbps profile uses 150 ms. CPU slowdown applies only where marked. Window timings include local content and exclude external site and game downloads. Audio measurements start on Play and stop at a Web Audio peak above 0.005. The preparation interval is excluded. Hardware speaker latency is outside this test. A quiet introduction can take several hundred milliseconds even when playback has started. The release keeps the original MP3 bytes.

### Repeat the measurements

Run the commands separately to limit contention. Increase the run count for trend comparisons. The strict window check evaluates individual operations and reports threshold failures.

```sh
python tests/measure_controls.py
python tests/measure_windows.py --runs 1 --photos
python tests/measure_windows.py --runs 1 --photos --weak --cpu 4 --strict
python tests/measure_windows.py --runs 1 --photos --weak --cpu 4 --idle 4000
python tests/measure_burst.py
python tests/measure_radio.py --delay 0
python tests/measure_radio.py --delay 600
```

## Previous mobile fixes following 939a304

The target is a mean of 300 ms or less with no sample above 500 ms. The target is **not met across all conditions**. These are local Chromium measurements at 393 × 852 with network emulation. They do not predict every phone or GitHub Pages response.

| Observation in milliseconds | 10 Mbps, 80 ms | 1 Mbps, 150 ms |
| --- | ---: | ---: |
| Browser opened first, cold | 261 | 642 |
| Browser opened after the other local apps | 212 | 100 |
| Radio controls, opening sequence | 389 | 929 |
| Album grid, opening sequence | 388 | 1,074 |
| Ten mobile photos, sequential mean | 155.3 | 276.3 |
| Slowest sequential photo | 215 | 331 |
| Longest thumbnail feedback during a burst | 18 | 55 |
| Final display copy after the last press | 210 | 510 |

One pass per profile and scenario. The opening sequence uses the order in the historical table below. Background caching can benefit later launches. A burst waits 65 ms after each displayed frame before selecting the next photo. The final measurement includes the 90 ms delay that prevents loading every skipped image. A ready thumbnail is not a full display copy.

### Radio diagnosis

The first two columns after the title measure different things. The file column uses the first 10 ms mono PCM block above −45 dBFS RMS at 16 kHz. The playback column starts at Play and ends at the browser's playing event. The last two columns use the first Web Audio sample peak above 0.005, polled every 8 ms. All times are milliseconds. No device speaker latency is measured.

| Track | File onset | Playing immediately, 1 Mbps | Signal immediately, 1 Mbps | Signal after 600 ms preparation, 1 Mbps |
| --- | ---: | ---: | ---: | ---: |
| Lemon Tree | 30 | 425 | 464 | 85 |
| Never Gonna Give You Up | 370 | 385 | 752 | 416 |
| Fade | 170 | 367 | 545 | 184 |
| Spectre | 170 | 345 | 560 | 200 |
| All Falls Down | 310 | 364 | 712 | 328 |

The preparation interval is excluded from the last column. Each row uses a fresh context. Immediate playback also had an outlier of 1,315 ms for All Falls Down at 10 Mbps. Media buffering and scheduling can dominate the file introduction. None of the tracks were trimmed. The browser can ignore metadata hints or fetch more than the header. The adapter skips the hint for file URLs, hidden documents and reported Data Saver.

Run the following from the source folder with Chromium installed. The strict flag checks each operation separately and can exit with a failure on a slow run.

```sh
python tests/measure_windows.py --weak --photos --strict
python tests/measure_burst.py
python tests/measure_radio.py --delay 0
python tests/measure_radio.py --delay 600
```

## Historical results at 939a304

The remaining results, byte counts and thresholds describe the preceding build. The current strict check flags a mean above 300 ms or any observation above 500 ms.

**1.8.1.0 · 1 January 2027** · Compared with [1.8 at 5b97ee8](https://github.com/DatIT-026/Win95WebProject/commit/5b97ee812d78cf02e3641027c64abd118096f12e)

## What the visitor waits for

The target is under **500 ms** for a usable local window. A result above **1,000 ms** fails the strict benchmark. A window with an empty frame does not pass. The test waits for usable controls inside each embedded app, decoded images for About and Games, and decoded visible thumbnails for the album. It then waits for an animation frame. Desktop startup includes the initial document and the six shortcut images.

## First use

These are medians in milliseconds from three fresh Chromium 159.0.8154.112 contexts per viewport. Each run opened the six applications once in the order below, starting immediately after desktop readiness. The last column is the slowest of the nine 1.8.1.0 observations per row.

| Surface | Desktop 1366 × 768 | Phone 393 × 852 | Tablet 768 × 1024 | Maximum |
| --- | ---: | ---: | ---: | ---: |
| Desktop startup | 403 | 401 | 403 | 420 |
| PC Care | 197 | 191 | 209 | 227 |
| About | 215 | 205 | 202 | 216 |
| Games launcher | 213 | 215 | 212 | 228 |
| Radio controls | 311 | 303 | 306 | 365 |
| Browser home | 228 | 225 | 229 | 296 |
| My Album | 390 | 374 | 383 | 409 |

The server ran locally over HTTP/1.1 with a 600-second cache lifetime. Chromium emulated 10 Mbps down, 2 Mbps up and 80 ms latency. The phone and tablet profiles enabled touch at device pixel ratios of 3 and 2. There was no CPU throttling. The clock starts immediately before the window manager opens a window. The input gesture itself is outside the measurement.

## How the change affects first opens

The initial desktop now requests 17 files totaling 87,696 uncompressed bytes, down from 19 files and 89,409 bytes in 1.8. Three startup checks found no frames, failed responses or external requests during the first two seconds.

The browser can prepare same-origin interface resources after 100 ms of deliberate mouse hover or 2.5 seconds after page load when idle. In the extra profile below, the benchmark waited 3.7 seconds before opening the first window. That wait is excluded from each activation time. All columns show phone medians in milliseconds.

| Application | 1.8 immediate | 1.8.1.0 immediate | 1.8.1.0 after idle |
| --- | ---: | ---: | ---: |
| PC Care | 194 | 191 | 37 |
| About | 204 | 205 | 39 |
| Games | 212 | 215 | 44 |
| Radio | 305 | 303 | 54 |
| Browser | 233 | 225 | 43 |
| My Album | 459 | 374 | 290 |

The clearest improvement on an immediate phone open was My Album. For the other five applications, the medians moved by at most eight milliseconds in either direction. The largest gains came when the browser had time to fill its cache.

**Cost of preparation.** The current checkout can request up to 36 additional files totaling 259,250 uncompressed bytes, including the portrait and game icons. This can consume data for applications a visitor never opens. The browser may decline the hints. The application skips them for file URLs, hidden tabs, offline sessions, reported Data Saver and reported 2G or 3G connections. The list excludes MP3s, album pictures, remote pages and game downloads. Background requests cannot start playback or create hidden windows.

## Viewing photos

In 1.8, viewing a high-resolution photo could request 13,086,569 bytes for an image displayed at 343 × 193 CSS pixels on a phone. The new catalog selects a 239,758-byte WebP for that image and records the original dimensions for Properties.

- Opening each of the ten photos once requires **2,023,887 image bytes** instead of 56,940,316, a reduction of **96.4%**. Both totals exclude the grid, whose thumbnails total 67,116 bytes.
- One phone pass measured **247–409 ms** from selection through decoding and an animation frame. This covers the ten photos in the tested catalog, with one observation per photo.
- The viewer and wallpaper can display a lower-resolution copy. The ten full originals remain available through **Save original as…**. The viewer retries the original if a copy fails. Large originals, animated formats and future photos can exceed the timing budget.

## Final touch fix check

The three-run tables above were recorded before the Browser focus fallback. A separate check after that fix repeated one cold run per profile and one phone pass over the ten photos. The largest observed times in that final check were 431 ms for startup, 376 ms for a local application and 466 ms for a photo. These observations are separate from the medians above.

## Reproduce

Install [the test dependencies](release.md#2-verify-the-checkout) first. Run each profile separately on an otherwise quiet machine.

```sh
python tests/measure_startup.py
python tests/measure_windows.py --photos --strict
python tests/measure_windows.py --tablet --strict
python tests/measure_windows.py --idle 3700 --strict
```

To compare against the release that introduced the ten-photo catalog, use the current benchmark with a separate checkout.

```sh
git worktree add --detach ../win95-v18 5b97ee8
python tests/measure_windows.py --root ../win95-v18
```

The script prints each run. **CHECK** means a result reached 500 ms. **OVER LIMIT** means it exceeded 1,000 ms. One preliminary local run timed out during navigation. After increasing the test server's connection queue and adding pending-request diagnostics, all six idle-profile runs completed. The cause of that timeout was not confirmed.

## What to check after deployment

These measurements are local. They do not account for DNS, a TLS handshake, a distant GitHub Pages edge, slow hardware, audio buffering or third-party services. On the published 1.8 site, a request for the Catch Me If You Can frame took more than 14 seconds in one retry. Opening the local Games launcher and starting a remote game are distinct operations.

After publishing, test a first visit and a repeat visit on the target network. Check the initial HTML request separately, open the six applications, then select a photo and start a track. Verify the file sizes and cache behavior in the Network panel. Test third-party previews and games separately.
