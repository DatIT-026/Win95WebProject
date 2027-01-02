# Verification report

## Version 1.8.2.5, second hotfix

The follow-up Edge recording shows repeated title bar fragments in an exposed part of the game even with the desktop texture removed. The second fix changes window movement and requests a new composite of the remote surface.

- The regression uses a still canvas with color and text in a nested cross-origin frame at 125% scale. It compares the exposed area before, during and after movement, then sends a click into the original document. It covers a maximized game under PC Care and a restored game under Radio.
- A separate Chromium 158 check of the extracted ZIP compared exposed regions across all four game windows, Browser, paused Radio, My Album, the photo viewer and PC Care. The sampled regions matched their original pixels. The online embeds used controlled WebGL responses. This Linux environment could not reproduce the original Windows graphics artifact. Repeat the [manual Edge check](release.md#manual-acceptance) before closing the issue.
- In the same six Next actions on each offline build, the original picker appeared in 79 of 196 animation frame samples. The updated build recorded zero picker appearances and zero missing canvases in 152 samples. Sampling counts depend on playback and rendering speed.
- The HTTP and disk tests hold the next media response, compare the drawing buffer, then check automatic advance, a playlist choice and rapid changes. A separate check cancels a pending start and verifies that a late file cannot restart playback.
- The archive check opened six apps without networking and verified all five tracks. Live third-party games still require connectivity.

## Version 1.8.2.5 hotfix

The Edge recording shows bright RGB bands above windows that cover part of Catch Me If You Can. Chromium 158 on Linux rendered the original texture over the test frame but did not reproduce the full intensity seen in the recording. The regression checks measure the pixels that the desktop adds to a controlled black frame. They run without a live game server.

- Open CMIYC, then overlap About Me, PC Care and Games. Check the exposed region above the front window during and after a drag, change focus and close the windows individually. The black region must remain black.
- Load Genius over CMIYC. Genius must retain the original RGB pattern. Minimize and restore CMIYC and confirm the same frame remains connected.
- Open Radio and expand Playlist. Confirm the track selector is hidden and the drawing area keeps its width. Pause, resize and resume. Check that playback resumes at the saved position and that dragging back to zero while paused returns to the picker.

For a device check, repeat the window sequence in Edge on Windows at 125% display scaling with the real CMIYC title screen. Bring each foreground window to the front without dragging, then drag each one. Look for colored rectangles in the exposed area and confirm that the game still accepts input.

## Version 1.8.2.5

The desktop regression suite ran with the local site, its disk equivalent and controlled responses for external embeds. Timing results and missed targets are reported separately in [performance](performance.md).

| Area | Result |
| --- | --- |
| Logic | All 44 Node checks passed for the album and browser navigation. |
| Desktop | 87 Chromium tests passed. Two groups of 43 covered the existing desktop and new Radio regressions. A separate case used a 120-entry test list. |
| Screen sizes | Chromium 159, Firefox 153 and WebKit 26.5 each passed the 60-viewport layout sweep with 11 windows open. Each also passed playlist placement, keyboard focus, Browser touch controls and About Me with the album menus. |
| Radio drawing | Checked waveform sample spacing while maximizing, restoring and toggling the list during playback. Checked the actual WebGL viewport and resolution uniform from 393 × 710 up to 3840 × 2160. A separate 1280 × 470 shader draw returned no WebGL error. |
| Playlist | Checked a long list at 320 × 480 with 120 test entries pointing to one local song. The last entry could be selected by touch and remained visible after reopening the list. |
| Profile | Verified the education dates, the YouTube destination and alignment at eight widths from 280 to 1366 CSS pixels. |
| Offline archive | Verified all 109 runtime files, including the five local audio copies. Opened the six applications and played all five tracks with Chromium offline. The set of file paths matches the 1.8.2.0 archive. |

The six drawing files, music catalog, recordings and album assets match commit `e8ded9b`. Browser emulation does not validate a physical iPhone, the production CDN or the availability of external websites and games.

## Version 1.8.2.0

| Area | Check |
| --- | --- |
| Application logic | 44 Node tests passed. The clip cases cover mixed-case extensions, search, favorites and encoded original paths. |
| Desktop | 83 Chromium tests passed in two groups. The playlist layout and classic touch checks also passed in Firefox and WebKit. |
| Radio | Tested local and HTTP playback, switching, stop, restart, progress, keyboard access, the current selection after rapid taps and the direct audio fallback. |
| Maintenance tools | Used real browser storage handles with the folder picker substituted. Tested MP3 additions, same-name replacement, deletion, invalid input and an empty catalog. |
| Mixed album | A separate temporary collection contained JPEG, PNG, WebP, MP4 and WebM. Both clips played over HTTP and from disk. Test media stays outside the release. |
| Offline ZIP | Compared packaged files and playback copies with the checkout. Opened all six apps with networking disabled and played every included track. |

See the [timing report](performance.md) for the performance budget, measurements and misses. Touch emulation cannot establish the behavior of every real iPhone or tablet. The native operating system folder picker and production hosting still require a manual check.

## Previous mobile fixes following 939a304

The input regression exercises profile text at eight widths and opens File, Edit, View and Help with both mouse and touch. It checks Properties, Find, List, Thumbnails and Help on Chromium, WebKit and Firefox. Physical iPhone validation remains outstanding. The album sync test checks that compact copies are tracked, repaired and cleaned up with their sources.

The new timing limits are goals. See [the current measurements](performance.md) for the conditions where these limits were missed.

## Version 1.8.1.0

The release candidate was tested against the public 1.8 source at `5b97ee8`. See [performance measurements](performance.md) for timings, environmental limits and reproduction steps.

| Check | Result |
| --- | --- |
| Application logic | 42 Node tests passed for album data and navigation. |
| Desktop and apps | 78 Chromium tests passed across two groups of 39. External pages in this suite use controlled responses. |
| Responsive layout | The 60-size sweep with 11 open windows passed on Chromium 159, Firefox 153 and WebKit 26.5. |
| Browser controls | The search button and both link buttons share the same height, type and border in the touch profiles. The width checks cover 320, 375, 393, 430 and 768 CSS pixels. A tap focuses the input, then a submit opens the expected search URL. |
| Distribution | The extracted ZIP contains 94 runtime files. All six launchers and five tracks passed the offline checks in Chromium. |

The first Firefox touch run focused the frame instead of the search field. The controller now requests focus only when a click leaves the field unfocused. The targeted test passed on all three engines after that change. WebKit tests use an emulated viewport. Confirm the search form, address field and keyboard on a physical iPhone before publishing.

## Earlier release

**Win95 Web Project 1.8** · 31 December 2026 · Baseline `cc2c86b`

The checks cover the source checkout and the separately extracted offline archive. Automated results apply to the recorded browser builds and fixtures. They cannot establish that every device, remote site or future browser version will behave identically.

## Album synchronization checks

The original release measurements below use the six-photo reference collection. The desktop tests now create a temporary six-photo fixture so replacing or deleting those original files will not invalidate keyboard and navigation checks. The package test exercises the actual collection.

- The sync test combines addition, deletion and a same-name replacement of equal byte length. It checks natural ordering, preview repair, repeated runs and preservation of unrelated files.
- The recovery tests exercise a corrupt replacement, a blocked catalog write, manual recovery and confirmation before clearing the album. Browser-managed storage stands in for the native directory picker.
- A separate check synchronized a copy of the reference album, removed five files, replaced one and added a Vietnamese filename containing a space and a hash sign. The 69-file ZIP contained the expected two originals and two previews. All six shortcuts worked offline.

## Reference results

| Check | Observed result |
| --- | --- |
| Node 24.24.0 | 41 of 41 tests passed across navigation, geometry and album state. |
| Chromium 159.0.8154.112 | All 72 desktop scenarios passed in two groups of 36. The updated case study also passed its narrow layout check. |
| Layout sweep | Chromium, Firefox 153.0 and WebKit 26.5 were exercised at 60 distinct sizes with 11 windows open. See the WebKit note below. |
| Firefox file preview | The language selector and confirmation interaction passed with controlled content in both orientations. |
| Visual comparison | 24 of 24 Chromium captures matched the previous candidate at 393 × 852, 768 × 1024 and 1366 × 768. |
| Offline archive | All 77 paths verified. All six shortcuts opened from disk with networking disabled. All five tracks played from generated data URLs. |

Chromium and Firefox passed the full layout sweep. The first WebKit run exceeded the 15-second wait for the active task to enter view at 240 × 320. A focused repeat at 240 × 320, 280 × 653 and 393 × 852 passed. The full 60-size WebKit rerun then passed with the same code, timeout and assertions. The initial timeout could not be reproduced.

The sweep ranges from 240 × 320 to 3840 × 2160. It checks the active task, window and close-button bounds, frame fit, menu width and position, icon collisions and horizontal overflow. It uses browser viewports with touch enabled.

For visual comparison the same Chromium environment opened the previous portable candidate and the extracted release from disk. The clock was fixed and screenshot animations were disabled. Each viewport covered the desktop, Start, PC Care, About, Games, Browser home, the Radio playlist and My Album. This covers static appearance. Playback and gestures have separate tests.

## Reproduced defects

The four checks below failed on the previous candidate and passed after the fixes. They are part of the desktop suite.

| Reproduction | Expected behavior after the fix | Regression check |
| --- | --- | --- |
| Open a photo, return to the album and type a search with no match | Closing the viewer keeps the entire query and keyboard focus in the search box. | `test_filter_keeps_focus_after_empty_result` |
| Supply a catalog with one valid entry followed by a null entry | Reject the list before creating tiles. Restore the file and reopen successfully. | `test_album_bad_entry_retries_cleanly` |
| Delay a clipboard failure until another photo has focus | The previous filename does not appear or take focus. | `test_late_copy_does_not_replace_selection` |
| Open Properties with search active | The underlying search field cannot receive edits. | `test_search_is_not_editable_behind_properties` |

The album controller now loads on first use. `test_album_script_retries_once` interrupts that request, reopens the window and checks that another reopen reuses the loaded script.

## Startup and repeated use

Three fresh Chromium pages per build loaded the project under `/Win95WebProject/` at 1280 × 800. Measurements cover the first two seconds after navigation. External requests were blocked. All three runs agreed for each build.

| Build | Local requests | Unique local file bytes | Failed local responses | External attempts | App frames |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1.7.2.0 | 47 | 10,383,414 | 7 | 7 | 3 |
| Previous candidate, RC2 | 16 | 97,665 | 0 | 0 | 0 |
| 1.8 checkout | 19 | 89,409 | 0 | 0 | 0 |
| 1.8 offline files served for measurement | 19 | 92,645 | 0 | 0 | 0 |

The checkout requested 8,256 fewer local bytes than RC2, with three additional local requests for separated scripts. Both 1.8 packages meet the 100,000-byte budget. Inline notices account for the difference between the two packages. These figures sum distinct requested files on disk. They do not measure compressed traffic, load time, memory or frame rate.

- The 500-photo fixture requested 21 initial previews at 360 × 640. The test also found the last item by a Vietnamese filename without typed accents.
- Twelve open, minimize, restore and close cycles across Browser, PC Care and Radio left zero application frames, task buttons and visible stack entries. No MP3 was requested in that sequence.
- All 23 Radio files in the extracted package matched RC2. The six animation scripts, Radio entry script and five MP3s matched the 1.7.2.0 baseline. The 36 image assets from RC2 were accounted for, including two historical graphics retained with the documentation.

## Coverage map

The [requirements](requirements.md) define the IDs. See the [Node tests](../tests/navigation.test.js), [album model tests](../tests/album.test.js), [desktop suite](../tests/test_desktop.py) and [archive check](../tests/test_release.py).

| Criteria | Representative checks |
| --- | --- |
| WIN-01–04, UI-01–05 | `test_switch_minimize_and_arrange`, `test_drag_resize_and_restore`, `test_responsive_windows`, `test_start_menu_short_screen`, `test_icon_lock_and_snap`, `test_desktop_refresh`, focus regression above |
| INPUT-01–02 | `test_long_press_touch`, `test_touch_scrolling`, `test_viewer_swipes`, `test_keyboard_and_input` |
| WEB-01–04 | `test_browser_navigation`, `test_browser_request_race`, `test_file_touch_language`, `test_train_pointer_lock` |
| MEDIA-01–02, GAME-01, PC-01 | `test_all_tracks`, `test_radio_offline_visual`, `test_missing_track_recovers`, `test_radio_canvas_fit`, `test_games`, `test_scan_reset` |
| IMG-01–07 | `test_album_menu`, `test_album_tools`, `test_album_favorites`, `test_album_slides`, `test_large_album`, `test_add_photos` and the four regressions above |
| PERF-01, PKG-01 | `test_startup`, `test_reopen_stress`, [startup measurement](../tests/measure_startup.py), extracted archive test |

## Remaining validation

Third-party pages and games in the automated suite use controlled responses. Native mobile pickers, hardware audio, live embedding policies, external availability and the eventual GitHub Pages deployment require direct checks. PC Care displays a predetermined result. Its test covers the progress control and reset behavior.

See the [release guide](release.md) for commands and manual acceptance steps.
