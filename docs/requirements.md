# Functional specification · Win95 Desktop 1.8

This is a retrospective specification of a personal frontend project. The rules below describe the revised desktop. They are written for a portfolio visitor, developer and reviewer.

## Goal and scope

Visitors should be able to explore the portfolio, listen to a track and switch activities without losing their place. The desktop owns window state and launches content. An external provider controls its own pages, gameplay, saved progress and embedding permissions.

There is no account, database, file manager or persistent browser history. Reloading the enclosing web page starts a new visit. The desktop Refresh command keeps the current visit. Favorites stay in the visitor's browser if storage is available. Images > File opens a separate tab for saving the project copy. Visitors never change the project files.

## Window states

```mermaid
stateDiagram-v2
    [*] --> Closed
    Closed --> Active: Open
    Active --> Background: Focus another
    Background --> Active: Select task
    Active --> Minimized: Minimize
    Background --> Minimized: Minimize all
    Minimized --> Active: Restore
    Active --> Closed: Close
    Background --> Closed: Close
```

Maximized is a size setting. A maximized window can be active, behind another window or minimized. Restoring from the taskbar retains the size setting. Arrange windows explicitly resets sizes and restores all tasks.

| Event | Radio | Game | Browser |
|---|---|---|---|
| First open | Wait for Play | Wait for Load Game | Local Home |
| Switch, minimize, restore or resize | Keep track and playback state | Retain the same frame | Keep current request and history |
| Close | Release player and frame | Discard embedded frame | Discard preview and local history |
| Reopen after close | First track, paused | Fresh launch prompt | Home, empty Back stack |

## Stories and acceptance criteria

### US-01 · Keep every window reachable

As a visitor with several activities open, I want to recover any window and still use Start.

- **BR-01 / AC-01** Given an existing task, when the same shortcut or Start item is invoked again, bring its single instance forward. Exactly one visible window is active when any are visible.
- **BR-02 / AC-02** When dragging, resizing, restoring or changing the viewport, keep the whole window in the work area. Ending the pointer gesture, losing capture or leaving the tab stops dragging. Maximizing uses the width of the desktop and its height above the taskbar.
- **BR-03 / AC-03** Given 11 open windows, the numbered list exposes all 11. A task button minimizes its active window or restores an inactive one. Closing removes its task. Minimize all preserves sessions. Arrange windows restores them.
- **BR-04 / AC-04** At widths up to 800 CSS pixels or heights up to 420, windows fill the work area. The taskbar and close controls stay available. Games fill the window content area. A Browser preview fills the space between its toolbar and status line. After rotation or restore, the bottom right remains interactive.

### US-02 · Preview an address without losing the portfolio

As a visitor, I want Back to stay inside the in-app Browser and an alternative when preview fails.

| Input or event | Expected action |
|---|---|
| Domain, full HTTPS URL or protocol-relative URL | Canonicalize with the URL parser. Submit one request by Enter or Go. |
| HTTPS page inside this project | Offer the requested URL in a new tab to prevent recursive desktops. A sibling project on the same host may be previewed. |
| `http://www.google.com/` | Show the local retro Home page and its historic address. No external request. |
| `http://thu-khoa-ly/` | Display the classic Lucky alias. Load and open only `https://datit-026.github.io/thu-khoa-ly-mobile-version/`. |
| Other explicit HTTP address | Offer the address in a new tab without embedding it. |
| Plain search phrase | Open a Google search in a new tab with an encoded query. Retain a link if the popup is blocked. |
| Missing address, malformed URL, credentials or unsupported scheme | Show an inline message. Leave the current page and history unchanged. Esc restores the last request. |
| Remote site is slow or blocks embedding | Keep an external link to the requested page available. A load event does not prove that the document rendered. |

- **BR-05 / AC-05** Back and Forward traverse only this window's last 100 explicit requests. Reload preserves the cursor. A different visit after Back drops the forward branch. Home shows the local start page. Forward appears only when there is a later entry. Navigation stays separate from the surrounding tab.
- **BR-06 / AC-06** A draft address must not expose a link to the previous destination. A late response must not replace a newer request. A history action must never open another search tab.
- **BR-07 / AC-07** The toolbar displays the requested destination except for Home and the exact Lucky alias above. Links followed within another origin, redirects and the site's internal history cannot reliably be read back. The preview is sandboxed. Use a normal tab for full interaction.

### US-03 · Preserve music, reset games

As a visitor, I want ongoing activities to survive a switch and finish when I explicitly close them.

- **BR-08 / AC-08** On HTTP and HTTPS, fetch no MP3 before Play. From disk, prepare the selected track only. While a song is playing, switch to another window and minimize Radio. Its media clock must advance. Closing releases the frame. Reopening must be silent. A missing track must leave another track playable.
- **BR-09 / AC-09** Apply the same launch rule to CMIYC, Genius, InvaderZ and Scramble. The original centered launch prompt has one Load Game button. Only that button mounts the frame. Closing a game removes its frame. Reopening and launching allocates a new one. Persistent saves controlled by the provider are outside this reset.
- **BR-10 / AC-10** PC Care runs one progress cycle at a time. It displays the original fixed text `0 viruses found`. Reopening clears the message and resets progress. The app has no access to device files.

### US-04 · Browse photos without accidental shortcuts

As a visitor, I want to identify a photo, open it and return to the same selection.

- **BR-11 / AC-11** Hover and keyboard focus expose the original filename. The thumbnail starts tilted by −2° and rises to 105% on hover over 0.2 seconds. Click or Enter opens it. Only the active viewer handles Left, Right and Escape. Navigation wraps in both directions.
- **BR-12 / AC-12** Click, tap or press Enter on the photo to open it. File opens the original in a new tab, shows properties, restores the background or closes the album. The album keeps its selected photo. Edit finds photos, marks and filters favorites, copies the filename or selects the next image. View toggles thumbnails and list. Help opens usage instructions. If the clipboard is unavailable, show selectable text. An unavailable photo must not prevent moving to another.
- **BR-13 / AC-13** Image Viewer follows the same work area and taskbar rules as every other window. The taskbar must remain clickable even at the bottom-right corner.

### US-05 · Find the same actions with a mouse or a finger

As a visitor, I want relevant actions near the object I selected, even when space is limited.

- **BR-14 / AC-14** Right-click or use Shift+F10 on an eligible target. Offer actions for that shortcut, task, window or photo. Keep the menu inside the work area. Close on outside interaction, resize or Escape. Arrow keys change the focused action.
- **BR-15 / AC-15** A short tap opens a shortcut. A 520 ms hold opens the actions menu and consumes the follow-up synthetic click. Movement beyond 10 CSS pixels before activation or a cancelled gesture dismisses the pending hold. Swipe left or right in the viewer to advance or go back by one photo. A swipe must preserve a paused slide show. Leave native link menus, editable fields and embedded sites alone.
- **BR-16 / AC-16** On a phone, keep the task list, close button and Browser's Go button within reach in either orientation. The narrow taskbar uses application icons with accessible names and a horizontally scrollable strip. The numbered list shows full names. After a resize the active task is in view. Scrolling the strip by touch must leave the active window unchanged.

### US-06 · Avoid accidental changes

As a desktop user, I want a reliable click target and compact utility windows.

- **BR-17 / AC-17** All 11 window captions are separate from native tooltips. The About links must not inherit the window's title. A focused photo retains its filename hint.
- **BR-18 / AC-18** On desktop, PC Care is 379 × 279 CSS pixels and About Me is 409 × 379. Both remain movable and can be minimized or closed. Neither offers a maximize command or resize handle. Dragging across the profile must leave the text unselected and the links usable. On compact screens the normal work-area rule applies.
- **BR-19 / AC-19** Mouse users can click the icon or the label. Positions are locked by default. Unlocking enables drag with an 8-pixel threshold, grid snapping and rejection of occupied cells. Icon positions are temporary and realign on viewport resize. A fresh page load restores the lock.

### US-07 · Preserve the original desktop

As the creator, I want the usability changes to keep the original desktop recognizable.

- **BR-20 / AC-20** Tile the original 3 × 1 RGB mask across the desktop without intercepting clicks. About keeps its portrait, education, icons and four contact buttons. Keep the 25 px desktop title strip and 11 px album menu labels. Retain the revised title-bar controls. Portfolio analysis belongs in the documentation.
- **BR-21 / AC-21** PC Care shows Antivirus, the rectangular progress indicator and Scan Now. Browser keeps its historic Google homepage, three link groups and toolbar. Activating local links must preserve Back navigation.
- **BR-22 / AC-22** Radio shows a black background with its original playlist and Play control. During playback, show the visualizer across the content area without scrollbars, including at fractional display scales and after a resize. Clicking the visualizer returns to the playlist and pauses the media clock. Choose from all five original embedded effects on first Play and again every 7–14 seconds. Keep the effect on resize. Changing tracks preserves the current effect and its timer. The original render loop follows the browser frame schedule. This applies to both local file and web playback.

### US-08 · Recover a desktop without interrupting the session

As a visitor, I want to retry a missing icon while my media and games keep running.

- **BR-23 / AC-23** Right-click or hold an empty desktop area and choose Refresh. F5 on the desktop or its shortcuts triggers the same command. A failed icon loads once the resource becomes available. An unlocked icon keeps its valid position. Music advances, the game keeps its existing frame and the task count stays the same.
- **BR-24 / AC-24** Request the Train Ride demo in Browser. A user click can capture the pointer. Esc releases it. Requests to a similarly named host or neighboring path get the standard sandbox.
- **BR-25 / AC-25** Desktop icons have a blue hover and focus indicator, with a 96 × 110 CSS pixel placement grid on PC. Keep 25 px title bars and 24 px wide caption buttons on phones and tablets. Start and the clock are 32 px high and inset by 10 px on their respective sides. Allow 40 px for the bar on desktop and 42 px in compact mode, plus any bottom safe area. With the default 16 px menu font at 100% scale, Start has a 196 px outer menu and a 166 px title band. Keep all six entries reachable on short displays. Up opens at the last entry, Down at the first. Reopening with a tap shows the top of the menu.
- **BR-26 / AC-26** Set as wallpaper is available only in the menu of the targeted photo. Right-click, hold or press Shift + F10 to open that menu. File reports the selected photo's dimensions or restores the default wallpaper. Both save commands open the full image in a new tab with no opener. View can advance through photos every four seconds while Image Viewer is active. Tap or Space pauses and resumes. Minimize stops advancement until restored. Esc closes the viewer. Help documents these controls and keyboard access.

### US-09 · Grow My Album

As the owner, I want to add a batch of photos without editing application code. As a visitor, I want to find one photo quickly and save my favorites on my device.

- **BR-27 / AC-27** Search filenames without case or Vietnamese diacritics. Filter by favorites and name together. The viewer, counter, slideshow and arrow keys follow the visible order. Show all clears both filters. If no photo matches, show a message and disable commands that require a photo. The favorite list survives reload when storage is available.
- **BR-28 / AC-28** A desktop helper scans the chosen local album folder, keeps existing names and order, and appends valid new photos with WebP previews. Repeating the scan adds no duplicates. Report invalid files. Leave originals unchanged. Stop before updating the list if a previous original is missing. Keep photo data out of desktop startup.

### NFR-01 · Load only what the visitor requests

The project-specific regression budget is 100,000 unique local file bytes for an untouched desktop in the reference Chromium environment. No app iframe, album image, MP3, third-party request or missing local resource is expected at startup. This threshold is an engineering choice for this revision.

See the [test mapping](verification.md) and [implementation notes](architecture.md).
