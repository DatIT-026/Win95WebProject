function setupAlbum(desktop) {
  'use strict';
  const model = new AlbumModel();
  const storageKey = 'win95.album.favorites.v1';
  let loading = false;
  const album = desktop.querySelector('[name="art3d"]');
  const viewer = desktop.querySelector('[name="imgviewer"]');
  const gallery = album.querySelector('#art3dicons');
  const bar = album.querySelector('.folder-menubar');
  const status = album.querySelector('#album-status');
  const help = album.querySelector('#album-info');
  const copyField = album.querySelector('#manual-copy');
  const image = viewer.querySelector('#main-display-img');
  const search = album.querySelector('#album-search');
  const query = album.querySelector('#photo-query');
  const favorite = album.querySelector('#toggle-favorite');
  const only = album.querySelector('#favorites-only');
  const restore = album.querySelector('#restore-wallpaper');
  const slideArea = viewer.querySelector('.image-area');
  let slideShow = false;
  let paused = false;
  let slideTimer;
  let copyRequest = 0;
  let viewing = 0;
  viewer.dataset.label = viewer.caption;
  album.dataset.label = album.caption;

  const view = createAlbumView(album, viewer, model);
  const { tiles, describe, updateCaption, favoriteLabel } = view;
  const adjacent = (index, step) => model.adjacent(index, step);
  const updateHint = () => view.hint(slideShow, paused);
  const favoritesOnly = () => only.getAttribute('aria-pressed') === 'true';

  function cancelCopy() {
    copyRequest++;
    copyField.hidden = true;
  }

  function select(index) {
    const previous = model.selected;
    model.selected = index;
    view.selection(previous);
    cancelCopy();
  }

  function filter() {
    const previous = model.selected;
    model.filter(query.value, favoritesOnly());
    view.results(favoritesOnly());
    view.selection(previous);
    cancelCopy();
    if (viewer.isOpen) {
      if (!model.visible.length) viewer.close();
      else if (!model.visible.includes(viewing)) show(model.selected);
      else updateCounter();
    }
  }

  function toggleFavorite() {
    const name = model.names[model.selected];
    if (!name) return;
    model.toggleFavorite();
    try {
      localStorage.setItem(storageKey, JSON.stringify([...model.favorites]));
    } catch {
      // Private browsing can limit favorites to this session.
    }
    tiles[model.selected].classList.toggle('favorite', model.favorites.has(name));
    filter();
  }

  function findPhotos() {
    dismissMenus();
    help.hidden = true;
    gallery.hidden = false;
    cancelCopy();
    search.hidden = false;
    query.focus();
    query.select();
  }

  function clearFilters() {
    query.value = '';
    only.setAttribute('aria-pressed', 'false');
    search.hidden = true;
    filter();
    dismissHelp();
  }

  album.querySelector('#find-photos').onclick = findPhotos;
  album.querySelector('#show-all').onclick = clearFilters;
  query.oninput = filter;
  search.onsubmit = (event) => {
    event.preventDefault();
    tiles[model.selected]?.focus();
  };
  favorite.onclick = toggleFavorite;
  only.onclick = () => {
    only.setAttribute('aria-pressed', String(!favoritesOnly()));
    help.hidden = true;
    gallery.hidden = false;
    search.hidden = !favoritesOnly() && !query.value;
    filter();
  };

  function updateCounter() {
    viewer.querySelector('#img-counter').textContent = model.visible.indexOf(viewing) + 1 + '/' + model.visible.length;
  }

  // Reuse the decoded tile while the larger display image is in flight.
  const quick = new Image();
  quick.alt = '';
  quick.className = 'quick-photo';
  quick.hidden = true;
  slideArea.append(quick);
  let lastChange = -Infinity;
  let clip;
  function releaseClip() {
    if (!clip) return;
    slideArea.querySelector('.play-clip')?.remove();
    clip.onplay = clip.onplaying = clip.onerror = null;
    clip.pause();
    clip.removeAttribute('src');
    clip.load();
    clip.remove();
    clip = null;
  }

  function showClip(name, thumb) {
    image.removeAttribute('src');
    quick.hidden = true;
    clip = document.createElement('video');
    const video = clip;
    video.playsInline = true;
    video.preload = 'none';
    video.setAttribute('aria-label', name);
    video.poster = thumb.dataset.src || thumb.src;
    const status = viewer.querySelector('#image-status');
    const play = document.createElement('button');
    play.className = 'play-clip';
    play.textContent = '▶ Play clip';
    const failed = () => {
      if (clip !== video) return;
      status.textContent = 'Cannot play this clip. Open the original or try another browser.';
      play.hidden = false;
    };
    video.onerror = failed;
    video.onplaying = updateHint;
    // Even a metadata request can pull an entire MP4 on some servers.
    play.onclick = event => {
      event.stopPropagation();
      if (slideShow && !paused) toggleSlides();
      play.hidden = true;
      video.controls = true;
      video.src = model.original(viewing);
      status.textContent = 'Loading clip…';
      video.play().catch(failed);
    };
    slideArea.append(video, play);
    viewer.caption = 'Video Viewer - ' + name;
    updateHint();
  }

  let upgrade;
  function show(index) {
    select(index);
    viewing = model.selected;
    const name = model.names[viewing];
    viewer.querySelector('#image-status').textContent = 'Loading…';
    image.decoding = 'async';
    clearTimeout(upgrade);
    releaseClip();
    const thumb = tiles[viewing]?.querySelector('img');
    image.hidden = model.isClip(viewing);
    updateCounter();
    scheduleSlide();
    if (image.hidden) return showClip(name, thumb);
    quick.hidden = !thumb?.naturalWidth;
    if (!quick.hidden) quick.src = thumb.currentSrc || thumb.src;
    image.style.visibility = quick.hidden ? '' : 'hidden';
    image.fetchPriority = 'high';
    const now = performance.now();
    const load = () => {
      const small = (slideArea.clientWidth || innerWidth) <= 520 || navigator.connection?.saveData ||
        ['slow-2g', '2g', '3g'].includes(navigator.connection?.effectiveType);
      image.src = small ? model.compact(viewing) : model.display(viewing);
    };
    if (!quick.hidden && now - lastChange < 150) {
      image.removeAttribute('src');
      upgrade = setTimeout(load, 65);
    } else load();
    lastChange = now;
    image.alt = name;
    viewer.caption = 'Image Viewer - ' + name;
  }

  function openPhoto(index, asSlides = false) {
    slideShow = asSlides;
    paused = false;
    slideArea.classList.toggle('slides', slideShow);
    show(index);
    viewer.open();
  }

  function scheduleSlide() {
    clearTimeout(slideTimer);
    if (model.visible.length > 1 && slideShow && !paused && viewer.hasAttribute('active') && !document.hidden) {
      slideTimer = setTimeout(() => show(adjacent(viewing, 1)), 4000);
    }
  }

  function toggleSlides() {
    if (!slideShow) return;
    if (paused) clip?.pause();
    paused = !paused;
    scheduleSlide();
    updateHint();
  }
  slideArea.onclick = event => {
    if (event.target !== clip) toggleSlides();
  };
  desktop.addEventListener('fos-focus', () => {
    if (viewer.hasAttribute('minimized')) clip?.pause();
  });
  desktop.addEventListener('fos-focus', scheduleSlide);
  document.addEventListener('visibilitychange', scheduleSlide);

  function bindTile(entry, index) {
    const tile = view.createTile(entry, index);
    const name = entry.file;
    tile.onpointerenter = () => {
      album.caption = name;
      describe(index);
    };
    tile.onpointerleave = updateCaption;
    tile.onfocus = () => {
      select(index);
      album.caption = name;
    };
    tile.onblur = updateCaption;
    tile.onclick = () => openPhoto(index);
    tile.onkeydown = (event) => {
      const delta = { ArrowLeft: -1, ArrowUp: -1, ArrowRight: 1, ArrowDown: 1 }[event.key];
      if (!delta) return;
      event.preventDefault();
      tiles[adjacent(index, delta)].focus();
    };
    return tile;
  }

  function openCatalog() {
    album.caption = album.dataset.label;
    if (tiles.length) {
      select(model.selected);
      return;
    }
    if (loading) return;
    loading = true;
    select(-1);
    status.textContent = 'Loading photos…';
    // A separate classic script also works when index.html is opened from disk.
    const list = document.createElement('script');
    list.src = '3d/photos.js';
    list.onload = list.onerror = (listEvent) => {
      loading = false;
      list.remove();
      let saved;
      try {
        saved = JSON.parse(localStorage.getItem(storageKey));
      } catch {
        // Storage may be unavailable on disk.
      }
      const entries = window.albumPhotos;
      if (listEvent.type === 'error' || !model.load(entries, saved)) {
        status.textContent = 'Photo list unavailable. Reopen My Album to retry.';
        return;
      }
      const batch = document.createDocumentFragment();
      entries.forEach((entry, index) => {
        batch.append(bindTile(entry, index));
      });
      gallery.append(batch);
      filter();
    };
    document.head.append(list);
  }

  function dismissMenus() {
    for (const menu of bar.querySelectorAll('details[open]')) menu.open = false;
  }

  function changeView(list) {
    help.hidden = true;
    gallery.hidden = false;
    gallery.classList.toggle('list', list);
    album.querySelector('#list-mode').setAttribute('aria-pressed', String(list));
    album.querySelector('#thumb-mode').setAttribute('aria-pressed', String(!list));
    tiles[model.selected]?.focus();
  }

  function showPanel(id) {
    dismissMenus();
    cancelCopy();
    gallery.hidden = true;
    help.hidden = false;
    for (const panel of help.querySelectorAll('section')) panel.hidden = panel.id !== id;
    help.querySelector('#dismiss-help').focus();
  }

  function properties() {
    showPanel('album-properties');
    view.properties();
  }

  function dismissHelp() {
    help.hidden = true;
    gallery.hidden = false;
    tiles[model.selected]?.focus();
  }

  const menus = [...bar.querySelectorAll('details')];
  function openMenu(index) {
    dismissMenus();
    const menu = menus[(index + menus.length) % menus.length];
    menu.open = true;
    menu.querySelector('button:enabled, a[href]').focus();
  }
  bar.addEventListener('keydown', (event) => {
    if (event.altKey || event.ctrlKey || event.metaKey) return;
    const menu = event.target.closest('details');
    if (!menu) return;
    const key = event.key;
    if (key === 'ArrowLeft' || key === 'ArrowRight') {
      openMenu(menus.indexOf(menu) + (key === 'ArrowLeft' ? -1 : 1));
    } else if (key === 'ArrowUp' || key === 'ArrowDown') {
      menu.open = true;
      const items = [...menu.querySelectorAll('button:enabled, a[href]')];
      const i = items.indexOf(event.target);
      const next = key === 'ArrowUp' ? (i < 0 ? -1 : i - 1) : i + 1;
      items[(next + items.length) % items.length].focus();
    } else return;
    event.preventDefault();
  });
  // Resolve a stationary tap before Safari synthesizes hover or moves focus.
  // Let links, keyboard activation and vertical scrolling stay native.
  let tap;
  bar.addEventListener('touchstart', event => {
    const control = event.target.closest('summary, button:enabled');
    const point = event.touches[0];
    tap = control && event.touches.length === 1
      ? { control, x: point.clientX, y: point.clientY } : null;
  }, { passive: true });
  bar.addEventListener('touchcancel', () => { tap = null; });
  bar.addEventListener('touchend', event => {
    const start = tap;
    tap = null;
    if (!start || !event.cancelable || event.touches.length) return;
    const { clientX, clientY } = event.changedTouches[0];
    if (Math.hypot(clientX - start.x, clientY - start.y) > 10 ||
        !start.control.contains(document.elementFromPoint(clientX, clientY))) return;
    event.preventDefault();
    start.control.click();
  }, { passive: false });

  bar.addEventListener('click', (event) => {
    if (event.target.closest('button, a')) dismissMenus();
    else if (event.target.closest('summary')) {
      for (const menu of bar.querySelectorAll('details[open]')) {
        if (!menu.contains(event.target)) menu.open = false;
      }
    }
  });
  for (const type of ['pointerdown', 'focusin']) {
    document.addEventListener(type, (event) => {
      if (album.isOpen && !bar.contains(event.target)) dismissMenus();
    });
  }
  album.addEventListener('fos-close', () => {
    dismissMenus();
    help.hidden = true;
    gallery.hidden = false;
    cancelCopy();
  });
  album.addEventListener('keydown', (event) => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'f') {
      event.preventDefault();
      findPhotos();
      return;
    }
    if (event.ctrlKey || event.metaKey || (event.target.matches('input') && event.key !== 'Escape'))
      return;
    const key = event.key.toLowerCase();
    const index = ['f', 'e', 'v', 'h'].indexOf(key);
    if (event.altKey && index !== -1) openMenu(index);
    else if (key === 'f1') showPanel('album-guide');
    else if (key === 'escape') {
      if (!search.hidden && help.hidden && copyField.hidden && !bar.querySelector('details[open]')) {
        event.preventDefault();
        clearFilters();
        return;
      }
      dismissMenus();
      cancelCopy();
      dismissHelp();
    } else if (key === 's' && !event.altKey && gallery.contains(event.target)) {
      openPhoto(model.selected, true);
    } else return;
    event.preventDefault();
  });
  album.querySelector('#photo-properties').onclick = properties;
  let wallpaper;
  function setWallpaper(photo) {
    const index = tiles.indexOf(photo);
    if (index < 0 || model.isClip(index)) return;
    const source = model.display(index);
    const original = model.original(index);
    const selected = new Image();
    wallpaper = selected;
    const apply = path => { desktop.style.backgroundImage = 'url("' + path + '")'; };
    apply(source);
    if (source !== original) {
      selected.onerror = () => { if (wallpaper === selected) apply(original); };
      selected.src = source;
    }
    restore.disabled = false;
  }
  restore.onclick = () => {
    wallpaper = null;
    desktop.style.removeProperty('background-image');
    restore.disabled = true;
  };
  album.querySelector('#slideshow').onclick = () => openPhoto(model.selected, true);
  album.querySelector('#close-album').onclick = () => album.close();
  album.querySelector('#select-next').onclick = () => {
    dismissHelp();
    tiles[adjacent(model.selected, 1)].focus();
  };
  album.querySelector('#copy-name').onclick = async () => {
    const name = model.names[model.selected];
    const request = ++copyRequest;
    const current = () => request === copyRequest && album.hasAttribute('active');
    try {
      await navigator.clipboard.writeText(name);
      if (!current()) return;
      status.classList.add('feedback');
      status.textContent = 'Copied ' + name;
    } catch {
      if (!current()) return;
      // Some browsers disable clipboard access for local files.
      copyField.hidden = false;
      const input = copyField.querySelector('input');
      input.value = name;
      input.select();
    }
  };
  album.querySelector('#thumb-mode').onclick = () => changeView(false);
  album.querySelector('#list-mode').onclick = () => changeView(true);
  album.querySelector('#album-help').onclick = () => showPanel('album-guide');
  album.querySelector('#album-keys').onclick = () => showPanel('album-shortcuts');
  album.querySelector('#dismiss-help').onclick = dismissHelp;

  image.onload = () => {
    if (!image.complete || !image.naturalWidth || !image.hasAttribute('src')) return;
    image.style.visibility = '';
    quick.hidden = true;
    updateHint();
  };
  image.onerror = () => {
    const src = image.getAttribute('src');
    if (!src) return;
    const original = model.original(viewing);
    if (src !== original && src !== model.display(viewing)) {
      image.src = model.display(viewing);
      return;
    }
    if (src !== original) {
      image.src = original;
      return;
    }
    viewer.querySelector('#image-status').textContent = 'Image unavailable. Try another image.';
  };
  viewer.querySelector('#previous').onclick = () => show(adjacent(viewing, -1));
  viewer.querySelector('#next').onclick = () => show(adjacent(viewing, 1));
  viewer.addEventListener('fos-close', () => {
    releaseClip();
    slideShow = false;
    clearTimeout(slideTimer);
    clearTimeout(upgrade);
    lastChange = -Infinity;
    quick.hidden = true;
    quick.removeAttribute('src');
    image.removeAttribute('src');
  });
  viewer.addEventListener('keydown', (event) => {
    if (!viewer.hasAttribute('active') || event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.key !== 'Escape' && (event.target === clip || event.target.matches('.play-clip'))) return;
    if (slideShow && event.key === ' ') {
      event.preventDefault();
      if (!event.repeat) toggleSlides();
    }
    if (event.key === 'Escape') {
      viewer.close();
      if (album.hasAttribute('active') && !gallery.hidden) tiles[viewing].focus();
    }
    if (event.key === 'ArrowLeft') show(adjacent(viewing, -1));
    if (event.key === 'ArrowRight') show(adjacent(viewing, 1));
  });
  album.addEventListener('fos-open', openCatalog);
  if (album.isOpen) openCatalog();
  return { setWallpaper, favoriteLabel, toggleFavorite };
}
