# Maintaining My Album

The desktop reads [photos.js](../3d/photos.js) when Images opens. Each entry pairs one original with one small preview. Adding a photo changes this catalog and the image files. The application code stays the same.

## Add a batch

1. Make a local checkout. Copy photos into [3d](../3d/) using unique filenames. Keep the originals already listed. Supported extensions are JPG, JPEG, PNG, WebP, GIF and AVIF when the browser can decode them.
2. Open [update-album.html](../tools/update-album.html) locally in desktop Chrome or Edge. Choose the **3d** folder and allow writes to that folder. Check the filenames and any skipped items.
3. The tool retains the current order and appends new names in natural order. It writes WebP previews up to 200 pixels on the longest side. Existing originals and previews remain in place. Repeating a scan should produce no duplicates.
4. Reopen the desktop and check Images. Search for a new name, open its original, then try a slideshow. Review the photo content and embedded metadata before publishing.

```sh
git add -- 3d
git diff --cached --stat
git diff --cached -- 3d/photos.js
```

Commit the list, originals and previews together. Rebuild the [offline package](release.md) so it includes the new entries.

## Recovery

| Symptom | Action |
| --- | --- |
| The tool reports a missing original | Restore the original at the recorded path, then scan again. The tool stops before rewriting the list. |
| Writing the list is blocked | Use **Tải photos.js** and place the downloaded file at `3d/photos.js`. |
| The directory picker is unavailable | Make the preview manually in `3d/thumbs/` and append an entry like `{"file":"trip.jpg","thumb":"trip.webp"}` inside the existing array. Keep valid JSON and the surrounding assignment. |
| A photo list fails validation | Check the two filenames and the JSON syntax. Use filenames without directory components. Close and reopen My Album to retry. |

Favorites are local to the visitor’s browser and keyed by filename. Renaming a file can break that association. Visitors can view, save or favorite photos without changing the public catalog.
