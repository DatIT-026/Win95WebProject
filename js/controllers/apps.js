const DesktopApps = (() => {
  'use strict';
  const games = [
    ['cmiyc', 'CMIYC', 'Catch Me If You Can', '13834598'],
    ['genius', 'Genius', 'Genius', '2136280?color=ffffff'],
    ['invaderz', 'InvaderZ', 'InvaderZ', '2296430?color=ffffff'],
    ['scramble', 'Scramble', 'Scramble', '2962414?color=ffffff'],
  ];

  const { shortcut } = DesktopView;

  function frameFor(win, source) {
    const frame = document.createElement('iframe');
    frame.title = win.caption;
    frame.src = source;
    frame.allowFullscreen = true;
    frame.addEventListener('focus', () => win.bringFront());
    return frame;
  }

  // Opening allocates one browsing context. Switching, minimizing and restoring reuse it.
  function setupFrame(win) {
    win.addEventListener('fos-open', () => {
      const frame = frameFor(win, win.dataset.src);
      // File URLs can have isolated origins. Activate those windows through frame focus.
      if (window.origin === location.origin) {
        frame.addEventListener('load', () => {
          frame.contentDocument?.addEventListener('pointerdown', () => win.bringFront(), true);
        });
      }
      win.append(frame);
    });
    win.addEventListener('fos-close', () => win.replaceChildren());
  }

  // Chromium 159 can lay out a cross-process iframe in host pixels instead of
  // emulated pixels. Measure an isolated local document, never the visited site.
  function measureFrameScale(done) {
    const probe = document.createElement('iframe');
    // Common host scales (100%, 125%, 150%, ...) give integer sample sizes.
    const unit = 160 * devicePixelRatio;
    probe.setAttribute('sandbox', 'allow-scripts');
    probe.setAttribute('aria-hidden', 'true');
    probe.tabIndex = -1;
    probe.style.cssText = 'position:fixed;inset:0;opacity:0;pointer-events:none';
    probe.style.width = 2 * unit + 'px';
    probe.style.height = unit + 'px';
    const html = `<!doctype html><style>html{overflow-y:scroll}</style><script>
      function report() {
        parent.postMessage([innerWidth, innerHeight, document.documentElement.clientWidth], '*');
      }
      onresize = report;
      report();
    <\/script>`;
    const url = URL.createObjectURL(new Blob([html], { type: 'text/html' }));
    probe.src = url;
    function receive(event) {
      if (event.source !== probe.contentWindow || !Array.isArray(event.data)) return;
      const [width, height, usable] = event.data;
      if (height < 1 || Math.abs(width - 2 * height) > 2) return;
      const ratio = (2 * unit) / width;
      if (ratio > 1.01 && ratio <= 5) finish(ratio, width === usable);
    }
    function finish(ratio, overlay = false) {
      clearTimeout(timer);
      window.removeEventListener('message', receive);
      probe.remove();
      URL.revokeObjectURL(url);
      done(ratio, overlay);
    }
    // A same-process frame or a blocked probe needs no correction.
    const timer = setTimeout(() => finish(1), 1500);
    window.addEventListener('message', receive);
    document.body.append(probe);
  }

  function setupFrameSizing(desktop) {
    const browser = desktop.querySelector('fos-window[name="browser"]');
    const root = document.documentElement;
    let preview = false;
    let density;
    let densityTimer;
    let ratio = 1;
    let overlay = false;
    let measuring = false;

    function update() {
      const visible = desktop.stack.some((win) =>
        win === browser ? preview : win.matches('.game') && win.querySelector('iframe'),
      );
      const dpr = devicePixelRatio;
      if (visible && density !== dpr) {
        density = dpr;
        ratio = 1;
        measuring = navigator.maxTouchPoints > 0 && dpr > 1;
        if (measuring) {
          measureFrameScale((measured, hasOverlay) => {
            if (density !== dpr) return;
            measuring = false;
            ratio = measured;
            overlay = hasOverlay;
            update();
          });
        }
      }
      // A DPR-only change in DevTools can skip both resize and media-query
      // events. Watch only after a mismatch, while an embed remains visible.
      const adjust = visible && ratio > 1;
      if (adjust && !densityTimer) densityTimer = setInterval(checkDensity, 350);
      if (!visible && densityTimer) {
        clearInterval(densityTimer);
        densityTimer = undefined;
      }
      root.toggleAttribute('data-frame-fit', adjust);
      if (adjust) root.style.setProperty('--frame-scale', String(ratio));
      else root.style.removeProperty('--frame-scale');
      if (preview) {
        const app = browser.querySelector('iframe')?.contentWindow;
        app?.postMessage({ type: 'win95-frame-scale', ratio, overlay, measuring }, '*');
      }
    }
    window.addEventListener('message', (event) => {
      if (event.data?.type !== 'win95-preview') return;
      if (event.source !== browser.querySelector('iframe')?.contentWindow) return;
      preview = event.data.active === true;
      update();
    });
    browser.addEventListener('fos-close', () => {
      preview = false;
    });
    desktop.addEventListener('fos-focus', update);
    function checkDensity() {
      if (density !== devicePixelRatio) update();
    }
    window.addEventListener('resize', checkDensity);
    return update;
  }

  function setupGames(desktop) {
    const updateFrames = setupFrameSizing(desktop);
    const icons = desktop.querySelector('#gamesIcons');
    for (const [id, label, title, upload] of games) {
      const icon = shortcut(id, label, id, true);
      icon.setAttribute('fixed', '');
      icons.append(icon);

      const win = document.createElement('fos-window');
      win.setAttribute('name', id);
      win.className = 'game';
      win.caption = title;
      const source = 'https://itch.io/embed-upload/' + upload;
      const prompt = document.createElement('div');
      prompt.className = 'game-placeholder';
      const message = document.createElement('p');
      message.textContent = 'Click to load game';
      const launch = document.createElement('button');
      launch.textContent = 'Load Game';
      prompt.append(message, launch);
      win.append(prompt);
      launch.addEventListener('click', () => {
        if (!prompt.isConnected) return;
        prompt.replaceWith(frameFor(win, source));
        updateFrames();
      });
      win.addEventListener('fos-close', () => win.querySelector('iframe')?.replaceWith(prompt));
      desktop.append(win);
    }
  }

  // A classic script works over file URLs. Reopening during a load must
  // reuse that request and must never install a second set of listeners.
  function loadAlbum(desktop) {
    const album = desktop.querySelector('[name="art3d"]');
    const bar = album.querySelector('.folder-menubar');
    const status = album.querySelector('#album-status');
    const actions = {};
    function start() {
      album.removeEventListener('fos-open', start);
      bar.inert = true;
      status.textContent = 'Loading photos…';
      const script = document.createElement('script');
      script.src = 'js/controllers/album.js';
      script.onload = () => {
        Object.assign(actions, setupAlbum(desktop));
        bar.inert = false;
        script.remove();
      };
      script.onerror = () => {
        script.remove();
        status.textContent = 'Photo list unavailable. Reopen My Album to retry.';
        album.addEventListener('fos-open', start);
      };
      document.head.append(script);
    }
    album.addEventListener('fos-open', start);
    return actions;
  }

  return { setupGames, setupFrame, loadAlbum };
})();
