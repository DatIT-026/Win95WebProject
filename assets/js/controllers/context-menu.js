function setupContextMenu(desktop, refreshDesktop, album) {
  'use strict';
  const menu = document.getElementById('context-actions');
  const trigger = (id) => () => document.getElementById(id).click();
  let owner;
  let hold;
  let suppressClick = false;

  function iconActions() {
    const entries = [['Arrange icons', () => desktop.updateIcons()]];
    if (!desktop.compact) {
      const label = desktop.hasAttribute('icons-locked') ? 'Unlock icons' : 'Lock icons';
      entries.push([label, () => desktop.toggleAttribute('icons-locked')]);
    }
    return entries;
  }

  function actionsFor(target) {
    const photo = target.closest('#art3dicons button');
    if (photo) {
      return [
        ['Open ' + photo.title, () => photo.click()],
        [photo.dataset.clip ? 'Save video as…' : 'Save image as…', trigger('download-photo')],
        [album.favoriteLabel(photo.title), album.toggleFavorite],
        ['Copy file name', trigger('copy-name')],
        ...(photo.dataset.clip ? [] : [['Set as wallpaper', () => album.setWallpaper(photo)]]),
        ['Slide show', trigger('slideshow')],
        ['Properties', trigger('photo-properties')],
      ];
    }
    const shortcut = target.closest('fos-icon');
    if (shortcut) {
      return [
        ['Open ' + shortcut.getAttribute('name'), () => shortcut.open()],
        ...(shortcut.hasAttribute('fixed') ? [] : iconActions()),
      ];
    }
    const task = target.closest('#tasks button');
    const win = task
      ? desktop.querySelector('fos-window[name="' + CSS.escape(task.dataset.window) + '"]')
      : target.closest('fos-window');
    if (win) {
      const items = [];
      if (!win.hasAttribute('active')) items.push(['Switch to window', () => win.open()]);
      if (!win.hasAttribute('minimized')) {
        items.push(['Minimize', () => win.minimize()]);
        if (win.canResize) {
          items.push([
            win.hasAttribute('maximized') ? 'Restore size' : 'Maximize',
            () => {
              win.open();
              win.maximize();
            },
          ]);
        }
      }
      if (win.name === 'imgviewer' && !win.hasAttribute('minimized')) {
        items.push(['Previous image', trigger('previous')], ['Next image', trigger('next')]);
      }
      items.push(['Close window', () => win.close()]);
      return items;
    }
    const items = [
      ...iconActions(),
      ['Refresh', refreshDesktop],
      ['Open About', () => desktop.querySelector('[name="aboutme"]').open()],
    ];
    if (desktop.style.backgroundImage) {
      items.push(['Restore wallpaper', trigger('restore-wallpaper')]);
    }
    if (desktop.querySelector('fos-window[open]')) {
      items.push(
        ['Arrange windows', trigger('arrange')],
        ['Minimize all', trigger('minimize-all')],
      );
    }
    return items;
  }

  function eligible(event) {
    const target = event.target;
    if (!desktop.contains(target) || target.closest('video')) return false;
    if (target.closest('#art3dicons button, #tasks button, fos-icon')) return true;
    // Preserve native menus on text, links, form controls and embedded applications.
    if (event.composedPath()[0].closest?.('button, a, summary, input, select, textarea'))
      return false;
    return !target.closest('fos-menu, .profile, .folder-menubar, #switcher, #album-info');
  }

  function cancelHold() {
    clearTimeout(hold?.timer);
    hold = null;
  }

  function dismiss() {
    cancelHold();
    menu.hidden = true;
  }

  // Once a photo swipe is horizontal, do not let a native fling consume
  // the following tap on Close. Leave vertical motion and pinch gestures alone.
  desktop.querySelector('.image-area').addEventListener('touchmove', (event) => {
    if (!hold?.imageArea || !event.cancelable || event.touches.length !== 1) return;
    const dx = Math.abs(event.touches[0].clientX - hold.clientX);
    const dy = Math.abs(event.touches[0].clientY - hold.clientY);
    if (dx > 5 && dx > 1.5 * dy) event.preventDefault();
  }, { passive: false });

  function open(target, x, y) {
    dismiss();
    const photo = target.closest('#art3dicons button');
    photo?.focus({ preventScroll: true });
    owner = target.closest('button, fos-icon, fos-window') || desktop;
    menu.replaceChildren();
    for (const [label, action] of actionsFor(target)) {
      const item = document.createElement('button');
      item.setAttribute('role', 'menuitem');
      item.textContent = label;
      item.onclick = () => {
        dismiss();
        action();
      };
      menu.append(item);
    }
    menu.hidden = false;
    const left = Math.min(x, desktop.clientWidth - menu.offsetWidth - 4);
    const top = Math.min(y, desktop.clientHeight - menu.offsetHeight - 4);
    menu.style.left = Math.max(4, left) + 'px';
    menu.style.top = Math.max(4, top) + 'px';
    menu.firstElementChild.focus({ preventScroll: true });
  }

  document.addEventListener('contextmenu', (event) => {
    if (menu.contains(event.target)) return event.preventDefault();
    if (!eligible(event)) return;
    event.preventDefault();
    if (hold?.moved) return;
    if (hold || event.pointerType === 'touch') suppressClick = true;
    if (suppressClick && !menu.hidden) return;
    open(event.target, event.clientX, event.clientY);
  });

  document.addEventListener(
    'pointerdown',
    (event) => {
      cancelHold();
      suppressClick = false;
      if (menu.contains(event.target)) return;
      dismiss();
      if (!event.isPrimary || event.pointerType !== 'touch' || !eligible(event)) return;
      const { pointerId, clientX, clientY, target } = event;
      hold = {
        pointerId,
        clientX,
        clientY,
        imageArea: target.closest('.image-area'),
        timer: setTimeout(() => {
          suppressClick = true;
          window.dispatchEvent(new Event('desktop-hold'));
          open(target, clientX, clientY);
        }, 520),
      };
    },
    true,
  );
  document.addEventListener(
    'pointermove',
    (event) => {
      if (!hold || hold.moved || event.pointerId !== hold.pointerId) return;
      if (Math.hypot(event.clientX - hold.clientX, event.clientY - hold.clientY) <= 10) return;
      clearTimeout(hold.timer);
      hold.moved = true;
      suppressClick = true;
    },
    true,
  );
  document.addEventListener(
    'pointerup',
    (event) => {
      if (!hold || event.pointerId !== hold.pointerId) return;
      const { imageArea, clientX, clientY, moved } = hold;
      cancelHold();
      if (!moved || !imageArea?.closest('fos-window[active]')) return;
      const dx = event.clientX - clientX;
      const dy = event.clientY - clientY;
      // Change once on release. Leave vertical scrolling and pinch zoom to the browser.
      if (Math.abs(dx) >= 36 && Math.abs(dx) > Math.abs(dy) * 1.5) {
        document.getElementById(dx < 0 ? 'next' : 'previous').click();
      }
    },
    true,
  );
  document.addEventListener('pointercancel', cancelHold, true);
  // A touch release may synthesize mousedown before click and steal menu focus.
  document.addEventListener(
    'mousedown',
    (event) => {
      if (suppressClick) event.preventDefault();
    },
    true,
  );
  document.addEventListener(
    'touchend',
    (event) => {
      if (suppressClick && event.cancelable) event.preventDefault();
    },
    { capture: true, passive: false },
  );
  document.addEventListener(
    'click',
    (event) => {
      if (!suppressClick || event.detail === 0) return;
      suppressClick = false;
      event.preventDefault();
      event.stopImmediatePropagation();
    },
    true,
  );

  document.addEventListener('keydown', (event) => {
    if (event.key === 'ContextMenu' || (event.key === 'F10' && event.shiftKey)) {
      if (!eligible(event)) return;
      event.preventDefault();
      const box = event.target.getBoundingClientRect();
      open(event.target, box.left + 6, box.top + 10);
    } else if (!menu.hidden) {
      const items = [...menu.children];
      if (['Escape', 'Tab'].includes(event.key)) {
        dismiss();
        owner?.focus({ preventScroll: true });
      } else if (['ArrowUp', 'ArrowDown', 'Home', 'End'].includes(event.key)) {
        event.preventDefault();
        let next = items.indexOf(document.activeElement) + (event.key === 'ArrowDown' ? 1 : -1);
        if (event.key === 'Home') next = 0;
        if (event.key === 'End') next = items.length - 1;
        items[(next + items.length) % items.length].focus();
      }
    }
  });
  window.addEventListener('blur', dismiss);
  window.addEventListener('resize', dismiss);
  document.addEventListener('focusin', (event) => {
    if (!menu.hidden && !menu.contains(event.target)) dismiss();
  });
}
