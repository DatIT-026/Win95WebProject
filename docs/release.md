# Release and maintenance guide

Run the commands from the repository root. The desktop is a static site. Python and Node are development tools only. The offline ZIP can be opened without either tool.

## 1. Review the changes

For the second 1.8.2.5 hotfix, compare against `e586141` for the latest changes or `2530eb5` for both hotfixes. The offline download contains the same runtime paths as the original 1.8.2.5 distribution.

Version 1.8.2.5 follows the playlist and clip release at `e8ded9b`. The cumulative bundle starts after `939a304`. To review just this update, use `e8ded9b` as the base in the commands below. The npm manifest uses `1.8.2+5` and records the full four-part number in `desktopRelease`.

```sh
git status --short
git log --reverse --oneline 939a304..HEAD
git diff --stat 939a304..HEAD
git diff --check 939a304..HEAD
```

After editing the originals, [synchronize the album](album.md) and [sync the playlist](radio.md) before preparing the final commit. Review the resulting catalog, previews, portrait, icons, audio and video files and third-party notices. The renderer now tracks the visible area. Check that the six original drawing files still match the previous release.

```sh
git diff --exit-code e8ded9b HEAD -- "app/radio/js/Animation*.js"
```

Review `git diff --cached --name-status` and `git ls-files -ci --exclude-standard` before publishing. Keep secrets, machine settings, private photos, editor backups, generated playback wrappers, test output and release archives outside the public commit. An ignore rule cannot remove a previously tracked file from history. The workflow, tests, license notices, catalog generator and packaging tool are maintained project files.

## 2. Verify the checkout

Use Node 22 or later and Python 3.10 or later. The reference environment is recorded in [verification](verification.md). A Python virtual environment keeps Playwright separate from application files.

```sh
python -m venv .venv
```

Activate with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` in Bash. Then run the checks.

```sh
python -m pip install -r tests/requirements.txt
python -m playwright install chromium firefox webkit
python tools/prepare_local_radio.py
npm test
python tests/test_desktop.py
python tests/test_desktop.py --layout chromium
python tests/test_desktop.py --layout firefox
python tests/test_desktop.py --layout webkit
python tests/test_desktop.py --firefox-touch
python tests/measure_startup.py
python tests/measure_controls.py
python tests/measure_burst.py
python tests/measure_radio.py --delay 0
python tests/measure_radio.py --delay 600
python tests/measure_windows.py --photos --weak --cpu 4 --strict
python tests/measure_windows.py --photos --strict
python tests/measure_windows.py --tablet --strict
python tests/measure_windows.py --idle 3700 --strict
```

The strict commands report missed time budgets with a nonzero exit status. See the [measurements](performance.md) for known misses.

The [pull request workflow](../.github/workflows/checks.yml) runs the Node and Chromium suites and tests the packaged release. Run the additional layout and Firefox checks locally. For a manual web check, serve the repository with `python -m http.server 8000 --bind 127.0.0.1`.

## 3. Build the portable release

```sh
python tools/build_release.py
python tests/test_release.py
```

Build from the same committed files that will go to GitHub Pages. The builder needs only the Python standard library. It creates `dist/Win95WebProject-1.8.2.5-Offline.zip` with a single `Win95WebProject/` root. The archive contains runtime files, photos, thumbnails, any included videos, MP3s and local playback wrappers. All three license notices remain in comments in the entry page. The builder reads the current catalog and playlist and generates wrappers directly from the MP3s. It does not depend on earlier generated files.

The package test extracts the archive to a temporary path with spaces, compares source and packaged bytes, checks playback copies and launches Chromium with the network disabled. It exercises all six shortcuts and every cataloged track. Keep the ZIP outside the tracked source tree.

### Manual acceptance

- Extract the entire archive and open `index.html` from disk. Check that the desktop, album, profile, PC Care, Browser home and game launcher work offline. Play and minimize Radio. Open the playlist, maximize Radio, restore it and close the list. Check that the sound continues and the waveform fits the space above the controls.
- On a phone and tablet, check both orientations. Scroll a long menu, swipe photos, open a context menu and switch back to Radio.
- On Windows, use Edge at 125% display scaling. Load Catch Me If You Can and leave its title screen still. Drag Games, PC Care, Browser, My Album and Radio across it in turn. Check the areas above and beside the dragged window while holding and after releasing. Repeat with the game maximized and restored. Check that the game still responds.
- In Radio, switch rapidly, open and close Playlist and let a track finish. Check for flashes of the picker and confirm that only the final selection plays.
- With connectivity, try an itch.io game, a permitted HTTPS preview, the Lucky language picker and Train Ride. Check the external link when a site refuses to embed.
- Open the deployed project path after publication. Verify relative assets, visible release number, playback and all six Start entries.

## 4. Publish after review

Use a feature branch so the existing default branch remains available during review. If the branch is named `fix/1.8.2.5-overlap`, publish that branch only when ready.

```sh
git fetch origin
git log --oneline HEAD..origin/main
git push --set-upstream origin fix/1.8.2.5-overlap
```

If the log lists new work on main, reconcile it on the review branch and rerun verification. Open a pull request against `main`, review the individual commits and check the workflow result. Choose **Create a merge commit** to preserve the existing commit history. A fast-forward also preserves it when permitted. Avoid squashing this sequence.

The site entry point is at the repository root. For a branch-based Pages deployment, select the reviewed branch and its root directory. The offline ZIP is a separate download. In GitHub Releases, select the reviewed revision, attach the verified ZIP as a release asset and check the download. A standard source archive omits the generated playback copies.

## Recovery

Keep the last verified ZIP and record the merge commit. If deployment fails, reproduce the failure on the same revision. Revert the specific change or the reviewed merge through a new branch and run the checks again. Preserve published history.
