function setupAlbum(desktop) {
  'use strict';
  const names = ['1.jpg', '2.jpg', '3.jpg', '4.jpg', 'new-me.jpg', 'comic.jpg'];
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
  const rotations = names.map(() => 0);
  const reset = album.querySelector('#reset-rotation');
  const restore = album.querySelector('#restore-wallpaper');
  const slideArea = viewer.querySelector('.image-area');
  let slideShow = false;
  let paused = false;
  let slideTimer;
  let propertiesImage;
  let selected = 0;
  let viewing = 0;
  viewer.dataset.label = viewer.caption;
  album.dataset.label = album.caption;

  function updateCaption() {
    const photo = gallery.querySelector('button:hover') || gallery.querySelector('button:focus');
    album.caption = photo?.title || album.dataset.label;
    describe(photo ? tiles.indexOf(photo) : selected);
  }

  function describe(index) {
    status.classList.remove('feedback');
    status.textContent = names[index] + '  ·  ' + (index + 1) + ' of ' + names.length;
  }

  function select(index) {
    selected = (index + names.length) % names.length;
    save.href = '3d/' + names[selected];
    save.download = names[selected];
    reset.disabled = rotations[selected] === 0;
    copyField.hidden = true;
    tiles.forEach((tile, i) => tile.setAttribute('aria-pressed', String(i === selected)));
    describe(selected);
  }

  function show(index) {
    select(index);
    viewing = selected;
    const name = names[viewing];
    info.textContent = 'Loading…';
    image.src = '3d/' + name;
    image.alt = name;
    applyRotation();
    scheduleSlide();
    viewer.caption = 'Image Viewer - ' + name;
    viewer.querySelector('#img-counter').textContent = viewing + 1 + '/' + names.length;
  }

  function openPhoto(index, asSlides = false) {
    slideShow = asSlides;
    paused = false;
    slideArea.classList.toggle('slides', slideShow);
    show(index);
    viewer.open();
  }

  function applyRotation() {
    image.style.rotate = rotations[viewing] + 'deg';
    image.classList.toggle('sideways', rotations[viewing] % 180 !== 0);
  }

  // The rotation is a viewing preference. Keep the download and wallpaper unmodified.
  function rotate(index, degrees) {
    rotations[index] = (rotations[index] + degrees + 360) % 360;
    tiles[index].querySelector('img').style.rotate = rotations[index] + 'deg';
    reset.disabled = rotations[selected] === 0;
    if (viewer.isOpen && viewing === index) applyRotation();
  }

  function scheduleSlide() {
    clearTimeout(slideTimer);
    if (slideShow && !paused && viewer.hasAttribute('active') && !document.hidden) {
      slideTimer = setTimeout(() => show(viewing + 1), 4000);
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

  function createTile(name, index) {
    const tile = document.createElement('button');
    tile.title = name;
    tile.setAttribute('aria-label', name);
    const thumb = new Image();
    thumb.alt = '';
    thumb.title = name;
    thumb.src = '3d/thumbs/' + name.replace(/\.jpg$/, '.webp');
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
      tiles[(index + delta + names.length) % names.length].focus();
    };
    tiles.push(tile);
    gallery.append(tile);
  }

  album.addEventListener('fos-open', () => {
    album.caption = album.dataset.label;
    if (!tiles.length) names.forEach(createTile);
    select(selected);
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
    tiles[selected].focus();
  }

  function showPanel(id) {
    dismissMenus();
    copyField.hidden = true;
    gallery.hidden = true;
    help.hidden = false;
    for (const panel of help.querySelectorAll('section')) panel.hidden = panel.id !== id;
    help.querySelector('#dismiss-help').focus();
  }

  function properties() {
    showPanel('album-properties');
    const name = names[selected];
    help.querySelector('#property-name').textContent = name + ' · JPEG';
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
    source.src = '3d/' + name;
  }

  function dismissHelp() {
    help.hidden = true;
    gallery.hidden = false;
    tiles[selected].focus();
  }

  const menus = [...bar.querySelectorAll('details')];
  function openMenu(index) {
    dismissMenus();
    const menu = menus[(index + menus.length) % menus.length];
    menu.open = true;
    menu.querySelector('button:enabled, a').focus();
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
      const items = [...menu.querySelectorAll('button:enabled, a')];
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
    copyField.hidden = true;
  });
  album.addEventListener('keydown', (event) => {
    if (event.ctrlKey || event.metaKey || (event.target.matches('input') && event.key !== 'Escape'))
      return;
    const key = event.key.toLowerCase();
    const index = ['f', 'e', 'v', 'h'].indexOf(key);
    if (event.altKey && index !== -1) openMenu(index);
    else if (key === 'f1') showPanel('album-guide');
    else if (key === 'escape') {
      dismissMenus();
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
    desktop.style.backgroundImage = 'url("3d/' + names[index] + '")';
    restore.disabled = false;
  }
  restore.onclick = () => {
    desktop.style.removeProperty('background-image');
    restore.disabled = true;
  };
  album.querySelector('#rotate-left').onclick = () => rotate(selected, -90);
  album.querySelector('#rotate-right').onclick = () => rotate(selected, 90);
  reset.onclick = () => rotate(selected, -rotations[selected]);
  album.querySelector('#slideshow').onclick = () => openPhoto(selected, true);
  album.querySelector('#close-album').onclick = () => album.close();
  album.querySelector('#select-next').onclick = () => {
    dismissHelp();
    tiles[(selected + 1) % tiles.length].focus();
  };
  album.querySelector('#copy-name').onclick = async () => {
    const name = names[selected];
    try {
      await navigator.clipboard.writeText(name);
      status.classList.add('feedback');
      status.textContent = 'Copied ' + name;
    } catch {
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
  viewer.querySelector('#previous').onclick = () => show(viewing - 1);
  viewer.querySelector('#next').onclick = () => show(viewing + 1);
  viewer.addEventListener('fos-close', () => {
    slideShow = false;
    clearTimeout(slideTimer);
    image.removeAttribute('src');
  });
  viewer.addEventListener('keydown', (event) => {
    if (!viewer.hasAttribute('active') || event.ctrlKey || event.metaKey || event.altKey) return;
    if (event.key.toLowerCase() === 'r') rotate(viewing, event.shiftKey ? -90 : 90);
    if (slideShow && event.key === ' ') {
      event.preventDefault();
      if (!event.repeat) toggleSlides();
    }
    if (event.key === 'Escape') {
      viewer.close();
      if (album.hasAttribute('active') && !gallery.hidden) tiles[viewing].focus();
    }
    if (event.key === 'ArrowLeft') show(viewing - 1);
    if (event.key === 'ArrowRight') show(viewing + 1);
  });
  return { setWallpaper };
}
