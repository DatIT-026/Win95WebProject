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
      const status = document.createElement('span');
      status.className = 'frame-loading';
      status.setAttribute('role', 'status');
      status.textContent = 'Opening ' + win.caption + '…';
      const timer = setTimeout(() => {
        if (frame.parentNode === win) win.append(status);
      }, 140);
      frame.addEventListener('load', () => {
        clearTimeout(timer);
        status.remove();
      }, { once: true });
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

  // A still remote frame may not submit a new picture when a window above
  // it moves. Give the compositor fresh damage for the exposed surface.
  // Never resize, navigate or detach the game to force a paint.
  function watchCoveredFrames(desktop) {
    let surfaces = [];
    let scheduled = false;
    let dirty = false;
    let phase = false;
    const changes = new MutationObserver(invalidate);

    function invalidate() {
      dirty = true;
      if (!scheduled) {
        scheduled = true;
        requestAnimationFrame(paint);
      }
    }

    function paint() {
      if (!dirty) {
        for (const surface of surfaces) surface.style.removeProperty('filter');
        scheduled = false;
        return;
      }
      dirty = false;
      // Alternate two non-identity filters so successive moves invalidate
      // the entire layer. Both round to the original 8-bit RGB values.
      phase = !phase;
      for (const surface of surfaces) {
        surface.style.filter = phase ? 'brightness(1.001)' : 'brightness(1.0005)';
      }
      requestAnimationFrame(paint);
    }

    return (remote) => {
      changes.disconnect();
      for (const surface of surfaces) surface.style.removeProperty('filter');
      surfaces = [];
      for (const win of desktop.stack) {
        // Watch only windows above a live game or external browser preview.
        // The filter is on the content wrapper, outside the observed nodes.
        if (surfaces.length) changes.observe(win, {attributeFilter: ['style', 'maximized']});
        if (remote(win)) surfaces.push(win.shadowRoot.getElementById('content'));
      }
      if (surfaces.length) invalidate();
    };
  }

  function setupFrameSizing(desktop) {
    const browser = desktop.querySelector('fos-window[name="browser"]');
    const watchFrames = watchCoveredFrames(desktop);
    const root = document.documentElement;
    let preview = false;
    let density;
    let densityTimer;
    let ratio = 1;
    let overlay = false;
    let measuring = false;

    const remote = win => win === browser ? preview : win.matches('.game') && win.querySelector('iframe');
    function update() {
      watchFrames(remote);
      const visible = desktop.stack.some(remote);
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
      const icon = shortcut(id, label, id === 'invaderz' ? id : 'small/' + id + '.webp', true);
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

  // All three classic scripts are safe to evaluate independently, including on file URLs.
  const albumScripts = ['assets/js/models/album.js', 'assets/js/views/album.js', 'assets/js/controllers/album.js'];
  const catalogPath = '3d/photos.js';

  function loadAlbum(desktop) {
    const album = desktop.querySelector('[name="art3d"]');
    const bar = album.querySelector('.folder-menubar');
    const status = album.querySelector('#album-status');
    const actions = {};
    const requests = new Map();

    function load(path) {
      if (requests.has(path)) return requests.get(path);
      const request = new Promise((resolve, reject) => {
        const script = document.createElement('script');
        script.src = path;
        script.onload = () => { script.remove(); resolve(); };
        script.onerror = () => {
          script.remove();
          requests.delete(path);
          reject(new Error('Could not load ' + path));
        };
        document.head.append(script);
      });
      requests.set(path, request);
      return request;
    }

    async function start() {
      album.removeEventListener('fos-open', start);
      bar.inert = true;
      status.textContent = 'Loading photos…';
      // Fetch the list in parallel. The controller owns validation and retries.
      const catalog = document.createElement('link');
      catalog.rel = 'preload';
      catalog.as = 'script';
      catalog.href = catalogPath;
      if (location.protocol !== 'file:') document.head.append(catalog);
      try {
        await Promise.all(albumScripts.map(load));
      } catch {
        catalog.remove();
        status.textContent = 'Photo list unavailable. Reopen My Album to retry.';
        album.addEventListener('fos-open', start);
        return;
      }
      Object.assign(actions, setupAlbum(desktop));
      bar.inert = false;
      catalog.remove();
    }
    album.addEventListener('fos-open', start);
    return actions;
  }

  // Only cache same-site UI files. No hidden windows, music or game sessions.
  function prepareWindows(desktop) {
    if (!/^https?:$/.test(location.protocol)) return;
    const hints = document.createElement('link').relList.supports('prefetch');
    const images = selector => [...desktop.querySelectorAll(selector)].map(img => img.src);
    const files = new Map([
      ['thispc', ['AV.htm', 'styles.css', 'script.js'].map(p => 'app/loadingAV/' + p)],
      ['browser', ['index.html', 'css/style.css', 'models/navigation.js', 'views/browser.js',
        'controllers/browser.js', 'img/google-logo.jpg'].map(p => 'app/browser/' + p)],
      ['radio', ['index.html', 'css/main.css', 'radio-file/tracks.js', 'js/Radio.js', 'js/main.js', 'js/playback.js',
        ...['01', '02', '03', '05', '06'].map(n => 'js/Animation' + n + '.js')
      ].map(p => 'app/radio/' + p)],
      ['art3d', [...albumScripts, catalogPath]],
      ['aboutme', images('.profile img')],
      ['games', images('#gamesIcons img')],
    ]);
    const allowed = () => !document.hidden && navigator.onLine && !navigator.connection?.saveData &&
      !['slow-2g', '2g', '3g'].includes(navigator.connection?.effectiveType);

    function prepare(name, openingFrame = false) {
      if (!allowed() || !files.has(name)) return;
      const paths = files.get(name);
      files.delete(name);
      // An opening iframe already requested its HTML. Let the browser
      // discover the small CSS and scripts during that first round trip.
      for (const path of new Set(openingFrame ? paths.slice(1) : paths)) {
        const link = document.createElement('link');
        link.rel = 'prefetch';
        link.href = path;
        if (new URL(link.href).origin !== location.origin) continue;
        // WebKit may ignore prefetch. Use the same HTTP cache without mounting an iframe.
        if (!hints) {
          fetch(link.href, { priority: 'low' }).catch(() => {});
          continue;
        }
        link.onload = link.onerror = () => link.remove();
        document.head.append(link);
      }
    }
    // A visitor can start exploring before the idle timer fires. Warm the
    // small icon sets first, then the larger application scripts. The active
    // window owns its requests and never waits on this speculative work.
    let scheduled = false;
    function scheduleWarmup() {
      if (scheduled || !allowed()) return;
      scheduled = true;
      const warm = () => {
        prepare('thispc');
        prepare('aboutme');
        prepare('games');
        prepare('radio');
        prepare('browser');
        prepare('art3d');
      };
      if (window.requestIdleCallback) requestIdleCallback(warm);
      else setTimeout(warm, 0);
    }
    desktop.addEventListener('fos-open', event => {
      const win = event.target;
      if (win.dataset.src) prepare(win.name, true);
      files.delete(win.name);
      scheduleWarmup();
    });
    let timer, hover;
    function anticipate(event) {
      if (event.pointerType !== 'mouse' || event.buttons || !files.size) return;
      const name = event.target.closest('fos-icon, fos-menu-item')?.getAttribute('href');
      if (name === hover) return;
      hover = name;
      clearTimeout(timer);
      if (files.has(name)) timer = setTimeout(() => prepare(name), 100);
    }
    // Start the selected shell on finger contact, before the tap opens it.
    desktop.addEventListener('pointerdown', event => {
      if (!event.isPrimary || event.pointerType === 'mouse') return;
      const name = event.target.closest('fos-icon, fos-menu-item')?.getAttribute('href');
      prepare(name);
    }, { passive: true });
    // A stationary cursor over the first icon can fire pointerover during navigation.
    desktop.addEventListener('pointermove', anticipate, { passive: true });
    window.addEventListener('load', () => setTimeout(scheduleWarmup, 900), { once: true });
  }

  return { setupGames, setupFrame, loadAlbum, prepareWindows };
})();
