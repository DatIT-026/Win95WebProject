(() => {
  'use strict';
  const { setupGames, setupFrame, shortcut } = DesktopApps;

  const desktop = document.querySelector('#mainDesktop');
  const menu = desktop.querySelector('fos-menu');
  const tasks = desktop.querySelector('#tasks');
  const windows = [...desktop.querySelectorAll('fos-window')];

  const apps = [
    ['thispc', 'PC Care', 'thispc'],
    ['aboutme', 'About', 'about'],
    ['games', 'Games', 'games'],
    ['radio', 'Radio', 'radio'],
    ['art3d', 'Images', 'images'],
    ['browser', 'Browser', 'browser'],
  ];

  for (const [name, label, icon] of apps) {
    const launcher = shortcut(name, label, icon);
    desktop.append(launcher);
    const item = document.createElement('fos-menu-item');
    item.setAttribute('href', name);
    item.append(launcher.firstElementChild.cloneNode(), label);
    menu.querySelector('.menu-list').append(item);
  }
  desktop.updateIcons();

  for (const win of windows) {
    if (win.dataset.src) setupFrame(win);
  }
  setupGames(desktop);
  const album = setupAlbum(desktop);
  setupContextMenu(desktop, refreshDesktop, album);

  const buttons = new Map();
  const switcher = document.querySelector('#switcher');
  const toggle = document.querySelector('#all-tasks');
  const list = document.querySelector('#window-list');
  const options = document.querySelector('#window-options');

  function showList(visible) {
    list.hidden = !visible;
    toggle.setAttribute('aria-expanded', String(visible));
    if (!visible) return;
    menu.visible = false;
    options.replaceChildren();
    for (const [win, task] of buttons) {
      const entry = document.createElement('button');
      entry.textContent =
        (win.hasAttribute('active') ? '✓ ' : '') +
        task.title +
        (win.hasAttribute('minimized') ? ' (minimized)' : '');
      entry.onclick = () => {
        showList(false);
        win.open();
      };
      options.append(entry);
    }
  }

  function updateCount() {
    showList(false);
    switcher.hidden = buttons.size === 0;
    toggle.textContent = '▴ ' + buttons.size;
    toggle.setAttribute('aria-label', 'All windows (' + buttons.size + ')');
  }

  toggle.onclick = () => showList(list.hidden);
  switcher.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') {
      showList(false);
      toggle.focus();
    }
  });
  document.querySelector('#arrange').onclick = () => {
    showList(false);
    [...buttons.keys()].forEach((win, i) => {
      win.open();
      win.arrange(i);
    });
  };
  document.querySelector('#minimize-all').onclick = () => {
    showList(false);
    for (const win of [...desktop.stack].reverse()) win.minimize();
  };
  tasks.addEventListener(
    'wheel',
    (event) => {
      if (tasks.scrollWidth > tasks.clientWidth && event.deltaY) {
        event.preventDefault();
        tasks.scrollLeft += event.deltaY;
      }
    },
    { passive: false },
  );
  desktop.addEventListener('fos-open', ({ target: win }) => {
    const button = document.createElement('button');
    button.title = win.getAttribute('data-label') || win.caption;
    const icon = desktop.querySelector('fos-icon[href="' + win.name + '"] img');
    const taskIcon = icon || desktop.querySelector('fos-icon[href="art3d"] img');
    button.append(taskIcon.cloneNode());
    const label = document.createElement('span');
    label.textContent = button.title;
    button.append(label);
    button.dataset.window = win.name;
    button.setAttribute('aria-label', button.title);
    button.addEventListener('click', () => {
      if (win.hasAttribute('active')) win.minimize();
      else win.open();
    });
    tasks.append(button);
    buttons.set(win, button);
    updateCount();
  });
  desktop.addEventListener('fos-close', ({ target: win }) => {
    buttons.get(win)?.remove();
    buttons.delete(win);
    updateCount();
  });
  function revealActiveTask() {
    const button = tasks.querySelector('[aria-pressed="true"]');
    // Scrolling the outer layout viewport can pan the emulated screen off the taskbar.
    const options = { block: 'nearest', inline: 'nearest' };
    if (document.documentElement.hasAttribute('data-frame-fit')) options.container = 'nearest';
    button?.scrollIntoView(options);
  }
  // The active window can stay the same while rotation shrinks the task strip.
  new ResizeObserver(revealActiveTask).observe(tasks);
  desktop.addEventListener('fos-focus', ({ detail: active }) => {
    menu.visible = false;
    for (const [win, button] of buttons) {
      button.setAttribute('aria-pressed', String(win === active));
    }
    revealActiveTask();
  });

  for (const type of ['pointerdown', 'focusin']) {
    document.addEventListener(type, (event) => {
      if (menu.visible && !menu.contains(event.target)) menu.visible = false;
      if (!list.hidden && !switcher.contains(event.target)) showList(false);
    });
  }
  // Clicks inside an iframe do not bubble to the surrounding window.
  window.addEventListener('blur', () => {
    showList(false);
    menu.visible = false;
    requestAnimationFrame(() => document.activeElement?.closest('fos-window')?.bringFront());
  });

  const clock = document.querySelector('#clock');
  // Refresh only desktop surfaces. Never replace live app frames or reset custom positions.
  function refreshDesktop() {
    for (const icon of desktop.querySelectorAll(':scope > fos-icon')) {
      icon.place(icon.offsetLeft, icon.offsetTop);
    }
    for (const img of desktop.querySelectorAll(':scope > fos-icon img, fos-bar img')) {
      img.src = img.src;
    }
    for (const win of desktop.stack) win.fit();
    renderTime(new Date());
    desktop.focus({ preventScroll: true });
  }
  document.addEventListener('keydown', (event) => {
    if (event.key !== 'F5' || event.ctrlKey || event.shiftKey || event.metaKey || event.altKey)
      return;
    if (
      event.target !== document.body &&
      event.target !== desktop &&
      !event.target.matches('#mainDesktop > fos-icon')
    )
      return;
    event.preventDefault();
    refreshDesktop();
  });

  function renderTime(now) {
    clock.textContent = now.toTimeString().slice(0, 5);
    clock.dateTime = clock.textContent;
  }
  function updateClock() {
    const now = new Date();
    renderTime(now);
    setTimeout(updateClock, 60000 - now.getSeconds() * 1000 - now.getMilliseconds());
  }
  updateClock();
})();
