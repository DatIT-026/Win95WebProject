# Verification report · Win95 Web Project 1.8

**31 December 2026** · Static site served at a project subpath and opened directly from disk. Reference environment was Linux, Chromium 159.0.8154.112 headless, Python 3.12, Playwright 1.62.0 and Node.js 24.24.0.

**38 logic tests and 67 Chromium tests passed across the suite and targeted runs.** The count represents automated test functions and parameterized inputs. A passing run establishes the scenarios below. It cannot establish zero defects under every device, network or provider configuration.

## Album checks

- File and the context menu opened the correct full image in a new tab on the local server. The opener remained null. A touch test of File at 393 × 852 also opened the selected image from disk and left the original album on that photo.
- A 500-entry test gallery at 360 × 640 initially requested 99 thumbnails with native lazy loading. Restricting work to the scrolled area and a 160 px margin reduced this to 21. Searching for `da lat #499` found `Đà Lạt #499.JPG` and loaded the right preview. The full-image link encoded the hash in the filename.
- A browser-managed temporary directory supplied two valid photos, one unreadable image and one text file. The helper added two ordered entries with 200 px WebP previews, reported the bad image and kept existing data. A second run produced the same list. Missing originals stopped the update. A blocked manifest write produced a downloadable list. The tests supplied the directory handle in place of the Windows picker.
- A separate viewport check kept the search controls within the album at nine viewport sizes from 240 × 320 through 1920 × 1080. Search and favorites combined correctly, including an empty result and Show all.

## Start menu acceptance

The original `cc2c86b` menu and 1.8 both measured 196 CSS pixels across at 100% and 195.6 at a 1.25 scale factor. The earlier 1.8 preview measured 190. At 100% the restored title band measures 166 pixels, inset 15 from the menu edge. The first four icons and labels keep the original spacing. Images and Browser increase the height from 221 to 301 pixels. For short screens the list scrolls above the taskbar. The 320 × 240 test checks entering from the bottom with Up, dismissing with Esc, opening at the top again and tapping the last item.

## What changed

| Finding in the reference version | Change and verification |
|---|---|
| Train Ride drew the scene but the frame blocked pointer lock. | Check pointer capture after a click and release on Esc. Compare a similar host and neighboring path. |
| Large touch overrides displaced the original controls. | Measure the bar, Start, clock, title controls and About links across four viewport sizes. |
| Desktop had no way to retry a failed icon without reloading the whole page. | Block the icon, make it available, press F5 and check there is no new page request. Exercise the menu with music and a game running. |
| One Enter keypress wrote the preview URL twice. The previous revision left the Home address empty. | Check one submission per request. Home displays `http://www.google.com/` and stays local on Enter, Go, Reload and Back. |
| Back accessed frame history and Reload used a blank page plus a timeout. | Private request stack. Check Back, Forward, branch changes and two rapid requests. |
| Title-bar dragging had no bounds or reliable release across frames. Maximizing used the full viewport. The viewer had a competing high stacking order. | Pointer capture, cancellation, bounded coordinates and one stack. Test both edges, release, restore, resize and clickable Start. |
| Start listed four shortcuts. The taskbar could not restore a hidden window. | Shared six-item catalog. Exercise eleven simultaneous windows, including all games and Image Viewer. |
| A page-wide observer interpreted style changes as media state. Close handlers were replaced at run time. | Explicit open and close events. Check continuing media time, frame identity, fresh game frames and a silent reopened player. |
| Album startup guessed filenames. Seven missing JPGs were requested. | A generated list and deferred thumbnails. Exercise all images and a missing image response. |
| Hover inherited the album title. Four labels had no commands. | Check the filename, tilt, hover transition, commands, manual copy fallback and a separate tab for the full image. |
| Releasing a held task button could cause a synthetic mouse action that dismissed the menu. | Consume the release after a hold. Test holding an icon, photo and active task, cancelling a swipe and rotating the viewport. |
| The player could previously show a black background during playback. | Check changing, colored canvas pixels with a running player from disk and over HTTP. When the AudioContext constructor is unavailable, verify that native playback and Pause work. |
| Game launch had an extra external link. | Verify the centered prompt fills the game area. Check all four games for extra links before load, after load and after reopening. |
| Dragging across About Me selected the profile. | Simulate a mouse drag, check the selection is empty, then open the GitHub link against a controlled page. |
| The player's pause event could clear a missing-track message during revision. | Preserve the recovery message and switch to a second track. |

Titles on window hosts also produced misleading native tooltips. Caption and accessible name now use separate attributes. PC Care and About Me have fixed desktop dimensions. The icon lock, grid and occupied-cell checks protect against accidental drags. The restoration test also exposed fractional pointer coordinates. Snapping geometry to whole CSS pixels prevents a half-pixel jump on restore.

## Traceability

The [criteria](requirements.md) map to methods in [test_desktop.py](../tests/test_desktop.py). The pure input, history and geometry cases are in [navigation.test.js](../tests/navigation.test.js).

| Coverage | Browser test methods, omitting the test_ prefix |
|---|---|
| BR-01 | shortcuts_and_menu, focus_inside_frame, keyboard_and_input |
| BR-02 | drag_resize_and_restore, drag_cancel_and_resize_viewport, real_viewport_and_taskbar |
| BR-03, BR-04 | switch_minimize_and_arrange, small_screen, mobile_embedded_windows, responsive_windows |
| BR-05 to BR-07 | browser_navigation, browser_invalid_and_blocked, browser_request_race, search, local_file, classic_home_from_disk, browser_hosted_project, browser_mobile_scrollbar_and_focus, file_touch_language |
| BR-08 | radio_http, radio_file, all_tracks, missing_track_recovers, radio_pause_and_resume |
| BR-09, BR-10 | games, scan_reset |
| BR-11, BR-12 | album, album_menu, copy_fallback, missing_image_recovers, original_from_disk |
| BR-13 | image_viewer_never_covers_bar |
| BR-14 to BR-16 | context_desktop, context_photo, long_press_touch, phone_layout, viewer_swipes, touch_scrolling |
| BR-17 to BR-19 | caption_not_tooltip, pc_care_fixed, about_fixed_and_no_selection, icon_lock_and_snap |
| NFR-01, app cleanup | startup, reopen_stress |
| BR-20 to BR-22 | classic_desktop, classic_window_geometry, classic_apps, browser_classic_links, album_menu, radio_reduced_motion, radio_file_reduced_motion, radio_web_audio_unavailable, radio_offline_visual |
| BR-23 | desktop_refresh, refresh_repairs_failed_icon, long_press_touch |
| BR-24 | train_pointer_lock |
| BR-25 | taskbar_classic_sizes, start_menu_short_screen, icon_lock_and_snap, desktop_refresh |
| BR-26 | album_tools, album_slides, album_menu, context_photo |
| Radio effect selection and sizing | radio_original_effects, radio_change_preserves_bars, radio_offline_missing_copy, radio_canvas_fit |
| BR-27, BR-28 | album_favorites, album_tools, large_album, add_photos |
| Portfolio | case_study |

## Startup measurements

The reference is version 1.7.2.0 at `cc2c86b`. Three cold runs of each version produced the same counts. Each uses a new context at 1280 × 800 and waits two seconds after load with no user input. External requests are recorded and blocked. A local file counts once at its full on-disk size if requested, including any partial media request. This is a measure of requested file footprint. It does not measure wire bytes, elapsed time, decoded images, CPU or memory.

| Metric | Reference | Revised |
|---|---:|---:|
| Unique local file bytes requested | 10,383,414 | 97,665 |
| Local requests including missing paths | 47 | 16 |
| Missing local paths | 7 | 0 |
| External requests attempted | 7 | 0 |
| Initial app frames | 3 | 0 |
| Album files on disk, including thumbnails | 7,112,862 B | 1,082,329 B |
| Five MP3 files on disk | 17,421,391 B | 17,421,391 B |

The requested file footprint at startup fell by 99.06%. Compared with 1.8 RC1 the footprint increased from 91,153 to 97,665 bytes, a 6,512-byte change. Both 1.8 builds use 16 internal requests and stay within the 100,000-byte budget. The four renamed desktop icons retain identical decoded RGBA values. The original `bg.png` also matches the source.

## Repeated use

The automated session test opens Browser, Radio and PC Care, waits for their frames, minimizes each, restores it and closes it, twelve times. No application frame, task button or visible stack entry remained. No MP3 was requested.

A separate Chromium run repeated the same batch three times without reloading the desktop. It sampled the browser's DOM counters and JavaScript heap after two explicit garbage collections at each checkpoint. The main document is included. No song was started in this test.

| Cycles | Documents | DOM nodes | Event listeners | Used JS heap, bytes |
|---:|---:|---:|---:|---:|
| 0 | 1 | 808 | 246 | 1,886,204 |
| 12 | 1 | 809 | 246 | 2,104,964 |
| 24 | 1 | 809 | 246 | 2,131,360 |
| 36 | 1 | 809 | 246 | 2,133,312 |

The last two checkpoints differ by 1,952 heap bytes. Node and listener counts remained steady after the first batch. These samples cover one short session. They do not rule out long-running leaks or measure GPU memory during playback.

## Reproduce startup measurements

To reproduce the comparison, extract the reference into a separate directory and supply both roots to the measurement script. Each directory should contain its own index page.

```sh
python tests/measure_startup.py ../before .
```

## Radio and PC Care regression checks

- The sequence from the reference recording starts on Lemon Tree, pauses on the green bars and switches to Spectre. The test chooses the bars for its first effect, then checks that changing tracks preserves the same effect object and interval on both HTTP and file URLs.
- The five original MP3s, all six effect scripts and the Radio main script match the reference byte for byte. Decoding each portable copy yields exactly the original MP3. No generated track copies are requested over HTTP.
- Check the exact PC Care result, the accessible progress label and the absence of a button tooltip. Verify that closing and reopening clears the status.

## Portable preview regression checks

Earlier 1.8 investigations below provide context for the retained Browser and Radio behavior. The new automated run uses controlled external pages.

- With native scrollbars enabled at 125% scaling, the previous Radio window reported an inner viewport of 641 × 446 and a usable area of 626 × 430. With the CSS change, both reported 641 × 446. Four window sizes at 100%, 110%, 125% and 150% had no scroll range on either axis.
- Test the photo context action with a different photo previously selected, Shift + F10 and a touch hold. Check the background, both restore paths, direct opening, keyboard focus and the original photo in a separate tab.
- On 375 × 667 at 2× and 360 × 800 at 2.25×, use a controlled cross-origin document with a button at its lower right. Compare the viewport to its host and tap relative to the host edge. Repeat in landscape with the same page and all four games. Check that minimizing and restoring Browser preserves the tap count.
- Real-site spot checks in Chromium included Catch Me If You Can at 375 × 667, Genius at 360 × 800 and the language picker at 375 × 667. The game menus and language picker filled their available frames. These checks used Chromium 158. Confirm separately on Edge for Windows.

## Cross-site frames in Chromium 159

With a 1.25 host scale and a 375 × 667 device at 2×, Chromium 159.0.8154.112 gave a 372 × 497 CSS pixel slot a child viewport of only 233 × 311. The corrected preview fills the slot, with rounding at fractional scales. The check now samples the rendered bottom-right button as well as testing its tap handler. The same probe detects no mismatch on Chromium 158 or with equal host and emulated scales.

The four game tests use a controlled first-level frame. A live itch.io game can also contain another cross-site frame. Chromium 159 can clip that deeper layer even when the itch.io toolbar reaches the bottom of the window. Match the emulated DPR to the host DPR to check that case. See [Chromium issue 590532657](https://issues.chromium.org/issues/590532657).

### Browser scrollbars and focus

- With native scrollbars enabled and the host at 125%, the old FrameFix build reserved 36 CSS pixels for a scrollbar at 393 × 852 (3×) and 24 at 768 × 1024 (2×). The revised Browser reserved 15 at both sizes. A separate regression test compares a frame with its own native scroll area and verifies that scrolling the page still works.
- The language prompt on the Lucky page could scroll the outer preview by 890 or 523 CSS pixels after focus. Both offsets now stay at zero. Back, Forward, Enter, Esc and Reload keep the historic label separate from the requested HTTPS address.
- RC1 could send a tap 39 CSS pixels too high when opening the file with a 3× emulated phone on a 1.25× host in Chromium 159. At 393 × 852 and 768 × 1024, a separate test of the actual Lucky page with the revised disk preview hit the language selector, chose English via keyboard, tapped OK and confirmed the following prompt. The resulting English page appeared on both. A regression fixture covers portrait and landscape taps, correct history labels and the original HTTPS link. This special path depends on the public project allowing the HTML request. A blocked request falls back to normal framing.
- Firefox 153 in the local file test reported zero touch points, and the embedded document received no taps. A minimal page with a remote iframe also failed. The same controlled content at the hosted project origin received both taps. In the revised disk preview, both controls received their expected pointer events at 393 × 852 and 768 × 1024 in both orientations. The Firefox test taps the selector, sets its option through Playwright and taps OK. It checks the selected value after confirmation. Physical hardware and the native picker need separate testing.
- A separate set of controlled gesture tests covered 13 phone and tablet sizes in both orientations, including the 393 × 852 and 768 × 1024 layouts. Chromium used touch input for the viewer and vertical page scrolling. WebKit used touch taps and scripted pointer sequences for the viewer, with a separate retry at 820 × 1180 after an automation timeout. Hardware gestures still require direct testing.

## Screen sizes and touch

The separate `--layout` check kept eleven windows open while switching between 60 viewport sizes from 240 × 320 and 320 × 240 through 3440 × 1440 and 3840 × 2160. Chromium 159.0.8154.112, Firefox 153.0 and WebKit 26.5 each passed all 60 size checks with emulated touch. The layout check covers icon overlap, window and close-button bounds, horizontal overflow, iframe fit, menu placement, Start and clock bounds, and visibility of the active task. About and Games can scroll vertically when their content is taller than the available area. This is separate from the full Chromium suite. See the [README](../README.md) for the three commands.

The touch tests cover swiping in both directions, wraparound, small and diagonal movements, a second finger, cancellation, pause, scrolling the task strip and vertical scrolling in the album. Touch targets use existing gaps around the menu and navigation controls.

## Earlier 1.8 checks outside the automated suite

- A separate Chromium check used the unmodified HTML downloaded from [Train Ride](https://datit-026.github.io/Train-Ride-Online-Demo/). The test supplied it at the requested URL through Playwright because direct Chromium navigation failed in the test environment. The previous build logged a sandbox pointer lock error. With 1.8, the canvas acquired pointer lock, received relative mouse events, released on Esc and opened its map. The downloaded page is excluded from this project.
- Compared the original and revised Radio playlist and Play button at 640 × 445, 389 × 771 and 930 × 510. Their bounds, fonts, padding, border radii, shadows and background gradients matched. The standalone player ran the sixth effect with software WebGL. Both checks use Chromium and cover specific rendering conditions.
- Inspected the phone and tablet layouts with emulated touch. On a 393 × 852 viewport, About uses a 124 px portrait frame, 28 px contact buttons and a centered title. Menu actions also fit at 320 px wide.

## Limits and next checks

- The test harness uses controlled external responses, including a refused embed, Google search popup and controlled itch.io frames. It checks requested URLs, launch boundaries and replacement. Actual external content, redirects and game progress remain provider-dependent.
- Input included mouse, keyboard and simulated touch. Viewports included 1917 × 909, 1917 × 913, 1280 × 800, 720 × 500, 360 × 640, 320 × 568, 390 × 844, 393 × 852, 768 × 1024, 1024 × 768, 568 × 320 and 844 × 390. Actual Windows display scaling, touch hardware, Safari, Edge, a deployed Pages build and audible speaker output still need separate confirmation.
- On local file URLs, WebKit logged a blocked frame access during initialization of the original Radio script. The playback clock advanced and the canvas occupied the expected 640 × 445 area. The Radio files match the previous MobileFix package. A local HTTP server provides a common origin.
- For release acceptance, verify each external game loads on the intended connection. Preview a permitted site, then a site that refuses embedding. Confirm the new-tab link. Check audible playback after minimizing, closing, changing audio devices and returning from sleep. Confirm rights for bundled content before publication.
