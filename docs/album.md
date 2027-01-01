# Synchronizing My Album

Use one copy of the source checkout for GitHub Pages and the portable release. The source of truth is the set of image files directly inside [3d](../3d/). Keep the catalog `3d/photos.js` and the generated preview folder `3d/thumbs/` there. The [sync tool](../tools/update-album.html) runs locally without a server and stays outside the offline release.

## Edit the originals

| Change | Action inside `3d` | Result after synchronization |
| --- | --- | --- |
| Add | Copy one or more photos with new filenames. | New photos appear after existing items in natural filename order. |
| Replace | Overwrite the original using the same name, extension and capitalization. | The photo keeps its position. Its updated preview has a different URL. Favorites remain associated with that filename. |
| Remove | Move the original outside the checkout or delete it. | Its entry and managed preview are removed. Other photos keep their order. |
| Rename | Change the filename or extension. | The old name leaves the list. The new name is appended. |
| Empty | Remove all the originals. | The tool asks before it clears the catalog. Cancelling leaves the existing catalog and previews in place. |

The tool reads JPG, JPEG, PNG, WebP, GIF and AVIF images that the browser can decode. Subdirectories are excluded. Keep backups outside the repository. Take care with filenames that differ only by case across operating systems.

## Sync once per batch

1. Finish copying the files. Open `tools/update-album.html` from the checkout in desktop Edge or Chrome.
2. Click **Sync Photos**. Select the project’s `3d` directory and allow writes. The tool remembers the directory until you close or reload the tab. Use **Change Folder** to choose another.
3. Read the summary. Fix unreadable files or any reported errors before publishing. Run the tool again after further edits. A repeat with the same files should report **No changes**.
4. Reload `index.html` and open Images. Check new entries, same-name replacements and removed names. Review original content and embedded metadata before publishing.

The first sync migrates older previews to content-based filenames and reports them under **Refreshed**. Subsequent syncs detect replacements by file contents even when the byte count and modification date are unchanged. A damaged or missing generated preview is rebuilt. The tool writes new WebP previews, verifies the catalog and only then removes obsolete managed previews. The grid uses thumbnails up to 200 pixels on the longer side. Files outside the managed set are left alone.

## What goes into the viewer

For large JPEGs and still PNGs, the same **Sync Photos** click also creates a smaller `view-*.webp` in `3d/thumbs/` when it saves at least 15% of the original bytes. The tool tries a maximum long edge of 1,600 pixels, stepping down to 1,280, 1,024 and 840 if the encoded copy exceeds 245,000 bytes. Small files and animated formats can use the original directly. The size target is a guideline for encoding.

For smaller screens, Sync Photos also writes a `compact-*.webp` for eligible JPEG and still PNG files of at least 40,000 bytes. The mobile copy targets 12,500 bytes with a long edge between 352 and 640 pixels, without upscaling. Detailed scenes can exceed that target. The current ten mobile copies total 132,164 bytes. The viewer uses them for widths up to 520 CSS pixels and for reported slow connections or Data Saver. A decoded tile can appear first during rapid navigation. The viewer retries the larger display copy if the mobile copy fails.

The viewer and wallpaper can use a display copy. **Properties** reads original dimensions from the catalog when available. **Save original as…** always opens the original. A missing display copy falls back to the original. Running sync repairs the missing copy.

Keep private originals, draft photos and backups outside the checkout. Only put files intended for public download in `3d/`. The local sync tool preserves the original bytes, including any embedded location or camera metadata.

## Recovery

- If your browser blocks writes to `photos.js`, use **Download photos.js**. Replace `3d/photos.js` with that download, then click **Sync Photos** again in the same tab to finish cleanup.
- If a new photo cannot be decoded, it is skipped. If an existing photo is replaced with invalid data, synchronization stops. Restore or replace that original and retry.
- If the selected folder has no valid catalog, select the correct folder or restore `photos.js` from a known good checkout. Only the generated `thumbs` directory can be recreated automatically.
- If files change mid-scan, finish copying and run again. Avoid editing the same folder from another tab during synchronization.

## Publish the same collection twice

Stage the originals, removals, catalog and previews together. Review the changes, then commit the final selection. A deletion changes future checkouts. It does not erase older Git commits or previous release downloads.

```sh
git add -A -- 3d
git diff --cached --stat
git diff --cached -- 3d/photos.js
```

Use the [release guide](release.md) to build the ZIP from this checkout. If the photos change again, sync, review, commit and rebuild before uploading.
