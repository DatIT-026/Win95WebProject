# Radio · Manage the playlist

## Listening

Select a song and press **Play**, or open **Playlist** and click a title to start it. While the list is open it hides the centered disc, drop-down menu and Play button. The toolbar stays available. On a phone the list closes when you choose a song. On a wide screen you can leave it open on the right. The status strip shows the selected track, playback state and elapsed time. The list shows individual durations and the total playing time.

With the list open, use **↑** or **↓** to move between tracks. **Home** and **End** jump to the first and last tracks. **Enter** plays the focused track. Close the list with **Esc**, **×** or the **Playlist** button.

| Control | Result |
| --- | --- |
| Previous and Next | Start the neighboring track. These buttons wrap at the ends of the list. |
| Play and Pause | Tap the visualization or the toolbar button to pause. The picture freezes. Tap again to resume at the same position. |
| Restart | Play the current song from the beginning. |
| Seek | Drag to change the playback position. To return to the song picker without starting playback, pause and drag the slider to the beginning. This requires a seekable source. |

When you switch tracks, the last frame stays visible until the next track starts. The status strip shows **Loading** while the player waits. Press **Pause** on the toolbar to cancel a pending start. At the end of a song the player continues to the next one. The last track ends the session. Minimizing keeps the music playing. Closing Radio releases the player.

## Change songs without editing code

Use a source checkout on your computer. The offline download is for listening and browsing.

1. In `app/radio/radio-file/`, add MP3s, remove unwanted tracks, or replace an MP3 with another one using exactly the same filename. Keep `tracks.js`. Put private files and backups elsewhere.
2. Open [tools/update-radio.html](../tools/update-radio.html) locally in desktop Chrome or Edge. Click **Sync Music**, choose the **radio-file** folder and allow writes. Subsequent clicks in the same tab reuse that folder.
3. Check the counts. Existing titles and positions are preserved. New tracks use their filenames as titles and appear after the existing songs in natural filename order. Renaming a file counts as removing the old track and adding a new one. The tool asks before clearing the last track.
4. Reload the desktop and reopen Radio. Try the list, the seek bar and the transport controls. If a track fails, check that it is a playable MP3 and run sync again.

The tool reads the local files in sequence. It records a content fingerprint for cache invalidation, updates `tracks.js` and prepares local playback copies in the ignored `offline/` directory. These copies support the waveform when the desktop runs from disk. Sync never rewrites the source MP3s. The release builder generates its own copies.

## Publish

Review the file list and your rights to distribute each song. Deleted tracks can remain in Git history and previous downloads.

```sh
git add -A -- app/radio/radio-file
git diff --cached --stat
git diff --cached -- app/radio/radio-file/tracks.js
```

Commit the MP3 changes and catalog together. Follow the [release guide](release.md) to rebuild the offline download whenever the playlist changes.
