# Functional specification

**Product** · Win95 Web Project 1.8.2.5

**Audience** · Visitors, maintainers and reviewers

**Baseline** · Version 1.8, commit `5b97ee8`

## Goal

Visitors can explore a personal portfolio, listen to music and switch activities without losing their place. Maintainers can update photos, clips and music and prepare a portable copy without editing the desktop application. The project has no account service or backend.

## Window lifecycle

| Event | Radio | Game | Browser | Album and viewer |
| --- | --- | --- | --- | --- |
| Open | Await Play | Await Load Game | Show local Home | Read the catalog on demand |
| Switch or minimize | Keep playback state | Retain the same frame | Retain history and preview | Retain selection and suspend inactive slides |
| Restore | Reuse the player | Reuse the game | Show the previous request | Resume eligible slides |
| Close | Release the player | Remove the embedded game | Discard the frame and history | Closing the viewer releases the displayed image |
| Reopen | First track, silent | Fresh launch prompt | Home with empty Back history | Reuse the loaded catalog during this visit |

Maximizing changes size independently of focus. Minimized windows remain reachable from the taskbar. Refresh preserves sessions. Reloading the outer page begins a new visit. Saved favorites depend on local storage. External game providers control persistent saves.

## Acceptance criteria

| ID | Scenario | Observable result |
| --- | --- | --- |
| WIN-01 | Open an existing app from a shortcut or Start | Exactly one task exists for the window. Activating it brings the existing instance forward. |
| WIN-02 | Drag, resize, cancel a pointer gesture or rotate the device | Windows stay in the work area. Dragging stops on cancellation. The close button and taskbar remain reachable. |
| WIN-03 | Keep all eleven windows open | The numbered list gives access to each task. Minimize all keeps sessions. Arrange windows restores them. |
| WIN-04 | Close a background viewer during a search | The active input retains focus through the entire typed query. |
| WIN-05 | Drag PC Care or Radio across a still game with other windows open | The newly exposed area matches the game. No title bar fragments remain after release. Game state and input survive. |
| UI-01 | Compare the classic desktop at 100% scale | Start menu width is 196 CSS pixels, with a 166-pixel title band. The title bar is 25 pixels high. The clock and Start controls are 32 pixels high. |
| UI-02 | Use a screen up to 800 CSS pixels wide or 420 high | Windows fill the work area above the bar. All six Start items remain reachable. Embedded content fills its available space. |
| UI-03 | Open PC Care or About on a desktop | Their fixed sizes are 379 × 279 and 409 × 379 pixels respectively. Both allow moving, minimizing and closing. |
| UI-04 | Unlock and drag a desktop shortcut | A drag beyond the threshold snaps to the 96 × 110 grid. An occupied position is rejected. A fresh visit locks icons. |
| UI-05 | Choose Refresh or press F5 with desktop focus | Retry failed icons and refresh the clock while preserving valid positions, wallpaper, tasks, games and playback. |
| INPUT-01 | Right-click, hold for 520 ms or press Shift+F10 | Open actions for the target within the work area. A cancelled gesture or movement beyond 10 CSS pixels cancels the pending hold. |
| INPUT-02 | Swipe, tap, scroll or use a keyboard | Horizontal viewer swipes move one photo. Short or diagonal movements preserve the current image. Scrolling a task strip does not activate a task. |
| WEB-01 | Enter a host, search phrase, malformed URL or local alias | Apply the address rules below. A stale response must never overwrite a newer selection. |
| WEB-02 | Navigate Back, Forward, Reload and Home | Keep up to 100 explicit requests. Branching after Back clears Forward. History traversal never opens a search tab. |
| WEB-03 | Open the Lucky project on a touch device | A tap reaches the selector and the confirmation button. Focusing a field leaves the outer wrapper in place. |
| WEB-04 | Click in the Train Ride demo | The exact project path can request pointer lock. Escape releases it. Neighboring sites keep the standard sandbox. |
| MEDIA-01 | Play any bundled track over HTTP or from the extracted release | Playback advances and the canvas fits without scrollbars. Changing tracks preserves the effect. Clicking the canvas pauses playback and freezes the picture. A second click resumes from the saved position. |
| MEDIA-02 | A track is missing or Web Audio is unavailable | The next available track remains playable. Direct playback may omit the visualizer. |
| MEDIA-03 | Switch songs and use the toolbar | The selected title, playback state and position follow the active source. Only the last requested song plays after rapid changes. The player retains the last visual frame through the transition without showing the song picker. |
| MEDIA-04 | Sync the MP3 folder | Preserve retained titles and order. Confirm clearing an empty folder. Rebuild local playback copies without changing the source MP3s. |
| MEDIA-05 | Maximize, restore, rotate or open Playlist during playback | The canvas keeps the full width above the controls. Circles stay round. Playback continues and the toolbar remains reachable. |
| MEDIA-06 | Browse the playlist | The playlist hides the centered disc, selector and Play button together. The toolbar remains usable. Each row identifies a track and duration. Arrow keys move focus, Enter selects a track and Escape returns focus to Playlist. A narrow screen closes the list after a selection. |
| MEDIA-07 | Pause and seek to zero or finish the final track | Return to the picker with playback paused at the beginning. |
| GAME-01 | Select any of the four games | Wait for Load Game before mounting an online frame. Closing the game removes it. |
| PC-01 | Click Scan Now repeatedly | Only one progress cycle runs. Reopening clears progress and the fixed message. This application reads no device files. |
| IMG-01 | Open an album tile and navigate | Display the selected photo and its original filename. Keep the original available for saving. Left and Right wrap within the visible order. Escape closes the active viewer. |
| IMG-02 | Search and filter favorites | Ignore case and Vietnamese diacritics. Both filters apply together. Empty results disable image commands. Show all clears both filters. |
| IMG-03 | Use photo commands | Save original as opens a separate tab. Set as wallpaper belongs to the targeted photo menu. File can restore the background. Properties shows the selected file and dimensions. |
| IMG-04 | Copy, change selection or open Properties | Clipboard fallback selects the correct filename. Late results cannot steal focus. The search field is inactive while Properties is open. |
| IMG-05 | Start a slide show | Advance every four seconds while active. Space or a tap toggles pause. Manual navigation respects pause. |
| IMG-06 | Load malformed data or encounter a missing resource | Reject incomplete entries together. Reopening retries a failed controller or list. An unavailable image cannot prevent navigating to another photo. |
| IMG-07 | Synchronize the photo folder | Leave originals intact. Retain order for existing names, regenerate changed previews, append new names once and retire deleted entries. Confirm an empty collection. Preserve previous previews if writing the catalog fails. |
| IMG-08 | Open a supported video | Show the poster until Play clip. Leaving the item releases its media. Never offer a video as wallpaper. |

## Address rules

| Input | Result |
| --- | --- |
| `http://www.google.com/` | Display the local historical home page. |
| `http://thu-khoa-ly/` | Display the alias and use [the HTTPS project](https://datit-026.github.io/thu-khoa-ly-mobile-version/) for the request and external link. |
| Eligible HTTPS page | Try an embedded preview. Keep a separate link for sites that refuse framing. |
| HTTP page or a recursive desktop address | Offer a separate tab. |
| Search words | Form an encoded Google query. Only a direct submission may open a new tab. |
| Invalid host, credentials, unsupported scheme or empty input | Keep history and the current page. Show an inline error. Escape restores the previous address. |

## Release criteria

- **PERF-01** · The untouched reference desktop requests fewer than 100,000 unique local file bytes, with no application frame, remote request, photo or audio track loaded at startup.
- **PERF-02** · Target a mean of at most 300 ms and each result below 500 ms for first usable local content on the [reference profile](performance.md). External site navigation and game downloads are measured separately.
- **PKG-01** · An extracted release opens from disk with the network disabled. Include all local application assets, the original playlist and generated playback copies. Exclude Git metadata, documentation, development tools and test output.

See [verification](verification.md) for test coverage and remaining limits.
