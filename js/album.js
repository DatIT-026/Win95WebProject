function setupAlbum(desktop) {
  'use strict';
  const names = [];
  const searchKeys = [];
  const favorites = new Set();
  const storageKey = 'win95.album.favorites.v1';
  let visible = [];
  let loading = false;
  const album = desktop.querySelector('[name="art3d"]');
  const viewer = desktop.querySelector('[name="imgviewer"]');
  const gallery = album.querySelector('#art3dicons');
  const bar = album.querySelector('.folder-menubar');
  const status = album.querySelector('#album-status');
  const save = album.querySelector('#download-photo');
  const help = album.querySelector('#album-info');
  const copyField = album.querySelector('#manual-copy');
  const image = viewer.querySelector('#main-display-img');
  const info = viewer.querySelector('#image-status');
  const tiles = [];
  const search = album.querySelector('#album-search');
  const query = album.querySelector('#photo-query');
  const favorite = album.querySelector('#toggle-favorite');
  const only = album.querySelector('#favorites-only');
  const actions = bar.querySelectorAll('#toggle-favorite, #photo-properties, #copy-name, #select-next, #slideshow');
  const restore = album.querySelector('#restore-wallpaper');
  const slideArea = viewer.querySelector('.image-area');
  let slideShow = false;
  let paused = false;
  let slideTimer;
  let propertiesImage;
  let copyRequest = 0;
  let selected = 0;
  let viewing = 0;
  viewer.dataset.label = viewer.caption;
  album.dataset.label = album.caption;

  function updateCaption() {
    const photo = gallery.querySelector('button:hover') || gallery.querySelector('button:focus');
    album.caption = photo?.title || album.dataset.label;
    describe(photo ? tiles.indexOf(photo) : selected);
  }

  const original = (index) => '3d/' + encodeURIComponent(names[index]);
  const normalize = (name) => name.toLowerCase().normalize('NFD').replace(/\p{M}/gu, '').replace(/đ/g, 'd');
  const favoriteLabel = (name) => favorites.has(name) ? 'Remove from favorites' : 'Add to favorites';
  const favoritesOnly = () => only.getAttribute('aria-pressed') === 'true';

  function describe(index) {
    status.classList.toggle('feedback', index < 0);
    status.textContent = index < 0 ? 'No matching photos.' :
      names[index] + '  ·  ' + (visible.indexOf(index) + 1) + ' of ' + visible.length;
  }

  function select(index) {
    tiles[selected]?.setAttribute('aria-pressed', 'false');
    selected = index;
    tiles[index]?.setAttribute('aria-pressed', 'true');
    if (index >= 0) save.href = original(index);
    else save.removeAttribute('href');
    for (const action of actions) action.disabled = index < 0;
    favorite.textContent = favoriteLabel(names[index]);
    copyRequest++;
    copyField.hidden = true;
    describe(index);
  }

  function adjacent(index, step) {
    return visible[(visible.indexOf(index) + step + visible.length) % visible.length];
  }

  function filter() {
    const text = normalize(query.value.trim());
    const starred = favoritesOnly();
    visible = [];
    tiles.forEach((tile, i) => {
      tile.hidden = (starred && !favorites.has(names[i])) || !searchKeys[i].includes(text);
      if (!tile.hidden) visible.push(i);
    });
    search.querySelector('output').textContent = (starred ? '★ ' : '') + visible.length + '/' + names.length;
    album.caption = album.dataset.label;
    select(visible.includes(selected) ? selected : (visible[0] ?? -1));
    if (viewer.isOpen) {
      if (!visible.length) viewer.close();
      else if (!visible.includes(viewing)) show(selected);
      else updateCounter();
    }
  }

  function toggleFavorite() {
    const name = names[selected];
    if (!name) return;
    if (favorites.has(name)) favorites.delete(name);
    else favorites.add(name);
    try {
      localStorage.setItem(storageKey, JSON.stringify([...favorites]));
    } catch {
      // Private browsing can limit favorites to this session.
    }
    tiles[selected].classList.toggle('favorite', favorites.has(name));
    filter();
  }

  function findPhotos() {
    dismissMenus();
    help.hidden = true;
    gallery.hidden = false;
    copyRequest++;
    copyField.hidden = true;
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
    tiles[selected]?.focus();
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
    viewer.querySelector('#img-counter').textContent = visible.indexOf(viewing) + 1 + '/' + visible.length;
  }

  function show(index) {
    select(index);
    viewing = selected;
    const name = names[viewing];
    info.textContent = 'Loading…';
    image.src = original(viewing);
    image.alt = name;
    updateCounter();
    scheduleSlide();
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
    if (visible.length > 1 && slideShow && !paused && viewer.hasAttribute('active') && !document.hidden) {
      slideTimer = setTimeout(() => show(adjacent(viewing, 1)), 4000);
    }
  }

  function updateHint() {
    if (slideShow) {
      info.textContent = paused
        ? 'Paused · Tap or press Space to resume'
        : 'Slide show · Tap or press Space to pause';
    } else {
      info.textContent = 'Press ← → to navigate | ESC to close';
    }
  }

  function toggleSlides() {
    if (!slideShow) return;
    paused = !paused;
    scheduleSlide();
    updateHint();
  }
  slideArea.onclick = toggleSlides;
  desktop.addEventListener('fos-focus', scheduleSlide);
  document.addEventListener('visibilitychange', scheduleSlide);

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

  function createTile({ file: name, thumb: preview }, index) {
    names.push(name);
    searchKeys.push(normalize(name));
    const tile = document.createElement('button');
    tile.title = name;
    tile.classList.toggle('favorite', favorites.has(name));
    tile.setAttribute('aria-pressed', 'false');
    tile.setAttribute('aria-label', name);
    const thumb = new Image();
    thumb.alt = '';
    thumb.title = name;
    thumb.loading = 'lazy';
    thumb.decoding = 'async';
    thumb.onerror = () => {
      thumb.onerror = null;
      thumb.src = original(index);
    };
    const path = '3d/thumbs/' + encodeURIComponent(preview);
    if (previews) {
      thumb.dataset.src = path;
      previews.observe(thumb);
    } else thumb.src = path;
    const label = document.createElement('span');
    label.textContent = name;
    tile.append(thumb, label);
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
    tiles.push(tile);
    return tile;
  }

  album.addEventListener('fos-open', () => {
    album.caption = album.dataset.label;
    if (tiles.length) {
      select(selected);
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
      const validName = (s) => typeof s === 'string' && s.length && !/[/\\]/.test(s) && s !== '..' && s !== '.';
      const entries = window.albumPhotos;
      if (listEvent.type === 'error' || !Array.isArray(entries) ||
          !entries.every((p) => validName(p?.file) && validName(p?.thumb))) {
        status.textContent = 'Photo list unavailable. Reopen My Album to retry.';
        return;
      }
      try {
        const saved = JSON.parse(localStorage.getItem(storageKey));
        if (Array.isArray(saved)) saved.forEach((name) => favorites.add(name));
      } catch {
        // Browsers can disable storage for local files.
      }
      const batch = document.createDocumentFragment();
      entries.forEach((entry, index) => {
        batch.append(createTile(entry, index));
      });
      gallery.append(batch);
      filter();
    };
    document.head.append(list);
  });

  function dismissMenus() {
    for (const menu of bar.querySelectorAll('details[open]')) menu.open = false;
  }

  function changeView(list) {
    help.hidden = true;
    gallery.hidden = false;
    gallery.classList.toggle('list', list);
    album.querySelector('#list-mode').setAttribute('aria-pressed', String(list));
    album.querySelector('#thumb-mode').setAttribute('aria-pressed', String(!list));
    tiles[selected]?.focus();
  }

  function showPanel(id) {
    dismissMenus();
    copyRequest++;
    copyField.hidden = true;
    gallery.hidden = true;
    help.hidden = false;
    for (const panel of help.querySelectorAll('section')) panel.hidden = panel.id !== id;
    help.querySelector('#dismiss-help').focus();
  }

  function properties() {
    showPanel('album-properties');
    const name = names[selected];
    const type = name.split('.').pop().toUpperCase();
    help.querySelector('#property-name').textContent = name + ' · ' + (type === 'JPG' ? 'JPEG' : type);
    const size = help.querySelector('#property-size');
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
    source.src = original(selected);
  }

  function dismissHelp() {
    help.hidden = true;
    gallery.hidden = false;
    tiles[selected]?.focus();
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
    copyRequest++;
    copyField.hidden = true;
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
      copyRequest++;
      copyField.hidden = true;
      dismissHelp();
    } else if (key === 's' && !event.altKey && gallery.contains(event.target)) {
      openPhoto(selected, true);
    } else return;
    event.preventDefault();
  });
  album.querySelector('#photo-properties').onclick = properties;
  function setWallpaper(photo) {
    const index = tiles.indexOf(photo);
    if (index < 0) return;
    desktop.style.backgroundImage = 'url("' + original(index) + '")';
    restore.disabled = false;
  }
  restore.onclick = () => {
    desktop.style.removeProperty('background-image');
    restore.disabled = true;
  };
  album.querySelector('#slideshow').onclick = () => openPhoto(selected, true);
  album.querySelector('#close-album').onclick = () => album.close();
  album.querySelector('#select-next').onclick = () => {
    dismissHelp();
    tiles[adjacent(selected, 1)].focus();
  };
  album.querySelector('#copy-name').onclick = async () => {
    const name = names[selected];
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

  image.onload = updateHint;
  image.onerror = () => {
    info.textContent = 'Image unavailable. Try another image.';
  };
  viewer.querySelector('#previous').onclick = () => show(adjacent(viewing, -1));
  viewer.querySelector('#next').onclick = () => show(adjacent(viewing, 1));
  viewer.addEventListener('fos-close', () => {
    slideShow = false;
    clearTimeout(slideTimer);
    image.removeAttribute('src');
  });
  viewer.addEventListener('keydown', (event) => {
    if (!viewer.hasAttribute('active') || event.ctrlKey || event.metaKey || event.altKey) return;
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
  return { setWallpaper, favoriteLabel, toggleFavorite };
}
