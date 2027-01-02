'use strict';

function createAlbumView(album, viewer, model) {
  const tiles = [];
  const gallery = album.querySelector('#art3dicons');
  const status = album.querySelector('#album-status');
  const save = album.querySelector('#download-photo');
  const help = album.querySelector('#album-info');
  const info = viewer.querySelector('#image-status');
  const actions = album.querySelectorAll('#toggle-favorite, #photo-properties, #copy-name, #select-next, #slideshow');
  const favorite = album.querySelector('#toggle-favorite');
  let propertiesImage;

  const favoriteLabel = name => model.favorites.has(name) ? 'Remove from favorites' : 'Add to favorites';

  function updateCaption() {
    const photo = gallery.querySelector('button:hover') || gallery.querySelector('button:focus');
    album.caption = photo?.title || album.dataset.label;
    describe(photo ? tiles.indexOf(photo) : model.selected);
  }

  function describe(index) {
    status.classList.toggle('feedback', index < 0);
    status.textContent = index < 0 ? 'No matching photos.' :
      model.names[index] + '  ·  ' + (model.visible.indexOf(index) + 1) + ' of ' + model.visible.length;
  }

  function selection(previous) {
    const index = model.selected;
    tiles[previous]?.setAttribute('aria-pressed', 'false');
    tiles[index]?.setAttribute('aria-pressed', 'true');
    if (index >= 0) save.href = model.original(index);
    else save.removeAttribute('href');
    for (const action of actions) action.disabled = index < 0;
    favorite.textContent = favoriteLabel(model.names[index]);
    describe(index);
  }

  function results(starred) {
    const matched = new Set(model.visible);
    tiles.forEach((tile, i) => { tile.hidden = !matched.has(i); });
    album.querySelector('#photo-count').textContent =
      (starred ? '★ ' : '') + matched.size + '/' + model.names.length;
    album.caption = album.dataset.label;
  }

  function hint(slideShow, paused) {
    if (slideShow) {
      info.textContent = paused
        ? 'Paused · Tap or press Space to resume'
        : 'Slide show · Tap or press Space to pause';
    } else {
      info.textContent = 'Press ← → to navigate | ESC to close';
    }
  }

  // Bound thumbnail work to the gallery, even on browsers that preload
  // several screens of lazy images. Stop observing each tile after first use.
  const previews = window.IntersectionObserver && new IntersectionObserver((entries, observer) => {
    for (const { target, isIntersecting } of entries) {
      if (!isIntersecting) continue;
      observer.unobserve(target);
      target.src = target.dataset.src;
      delete target.dataset.src;
    }
  }, { root: gallery, rootMargin: '160px 0px' });

  function createTile({ file: name, thumb: preview, grid }, index) {
    const tile = document.createElement('button');
    tile.title = name;
    if (model.isClip(index)) tile.dataset.clip = 'true';
    tile.classList.toggle('favorite', model.favorites.has(name));
    tile.setAttribute('aria-pressed', 'false');
    tile.setAttribute('aria-label', name);
    const thumb = new Image();
    thumb.alt = '';
    thumb.title = name;
    thumb.loading = 'lazy';
    thumb.decoding = 'async';
    const path = '3d/thumbs/' + encodeURIComponent(preview);
    thumb.onerror = () => {
      if (thumb.src.startsWith('data:')) {
        thumb.src = path;
        return;
      }
      thumb.onerror = null;
      if (model.isClip(index)) thumb.removeAttribute('src');
      else thumb.src = model.original(index);
    };
    if (index < 12 && typeof grid === 'string' && grid.startsWith('UklGR')) {
      thumb.src = 'data:image/webp;base64,' + grid;
    } else if (previews) {
      thumb.dataset.src = path;
      previews.observe(thumb);
    } else thumb.src = path;
    const label = document.createElement('span');
    label.textContent = name;
    tile.append(thumb, label);
    tiles.push(tile);
    return tile;
  }

  function properties() {
    const name = model.names[model.selected];
    const type = name.split('.').pop().toUpperCase();
    help.querySelector('#property-name').textContent = name + ' · ' + (type === 'JPG' ? 'JPEG' : type);
    const size = help.querySelector('#property-size');
    propertiesImage = null;
    const dimensions = model.dimensions(model.selected);
    if (dimensions) {
      size.textContent = dimensions.width + ' × ' + dimensions.height + ' pixels';
      return;
    }
    if (model.isClip(model.selected)) {
      size.textContent = 'Video clip';
      return;
    }
    size.textContent = 'Reading dimensions…';
    const source = new Image();
    propertiesImage = source;
    source.onload = () => {
      if (source === propertiesImage)
        size.textContent = source.naturalWidth + ' × ' + source.naturalHeight + ' pixels';
    };
    source.onerror = () => {
      if (source === propertiesImage) size.textContent = 'Image unavailable.';
    };
    source.src = model.original(model.selected);
  }

  return { tiles, createTile, selection, results, describe, updateCaption, favoriteLabel, hint, properties };
}
