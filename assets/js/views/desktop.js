const DesktopView = (() => {
  'use strict';

  function shortcut(name, label, icon, lazy = false) {
    const item = document.createElement('fos-icon');
    item.setAttribute('href', name);
    item.setAttribute('name', label);
    const image = new Image();
    image.alt = '';
    image.src = 'assets/img/' + icon + '.png';
    if (lazy) image.loading = 'lazy';
    item.append(image, document.createTextNode(label));
    return item;
  }

  function taskButton(desktop, win) {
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
    return button;
  }

  return { shortcut, taskButton };
})();
