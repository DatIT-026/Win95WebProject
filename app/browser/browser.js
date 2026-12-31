(() => {
  'use strict';
  const { HOME, Navigation, addressFor, canPreview, destination, searchFor } = BrowserNavigation;

  const byId = (id) => document.getElementById(id);
  const navigation = new Navigation();
  const address = byId('url-input');
  const preview = byId('preview');
  const external = byId('external');
  const status = byId('status');
  const error = byId('error');
  // Only these original links use native same-origin sizing on touch
  // devices when served from the author's Pages site.
  const localProjects = new Set([
    'https://datit-026.github.io/thu-khoa-ly-mobile-version/',
    'https://datit-026.github.io/fumo/',
  ]);
  let loadingTimer;
  let nativeFrame = false;
  let pendingProject;
  let projectRequest;

  // A focused control in a remote frame can scroll its oversized, hidden
  // wrapper. Only the website itself should scroll, as in the classic Browser.
  preview.addEventListener('scroll', () => {
    if (preview.scrollLeft || preview.scrollTop) preview.scrollTo(0, 0);
  });

  function sizePreview(ratio, overlay) {
    preview.toggleAttribute('data-frame-fit', ratio > 1);
    preview.toggleAttribute('data-overlay', ratio > 1 && overlay === true);
    if (ratio > 1) preview.style.setProperty('--frame-scale', String(ratio));
    else preview.style.removeProperty('--frame-scale');
  }

  window.addEventListener('message', (event) => {
    if (nativeFrame || event.source !== parent || event.data?.type !== 'win95-frame-scale') return;
    const ratio = event.data.ratio;
    if (!Number.isFinite(ratio) || ratio < 1 || ratio > 5) return;
    sizePreview(ratio, event.data.overlay);
    if (pendingProject && !event.data.measuring) {
      clearTimeout(loadingTimer);
      const url = pendingProject;
      pendingProject = undefined;
      if (ratio > 1) loadLocalProject(url);
      else loadPreview(url);
    }
  });

  // In an affected file preview the remote surface is the right size, but
  // Chromium subtracts part of the toolbar offset again on every touch.
  // Use the current public document only for the two exact project links.
  // A data document gets a unique opaque origin, separate from the desktop.
  async function loadLocalProject(url) {
    const request = new AbortController();
    projectRequest = request;
    const timeout = setTimeout(() => request.abort(), 8000);
    let source = url;
    try {
      const response = await fetch(url, {
        credentials: 'omit', redirect: 'error', referrerPolicy: 'no-referrer', signal: request.signal,
      });
      if (response.ok && response.url === url && response.headers.get('content-type')?.startsWith('text/html')) {
        const html = await response.text();
        if (/<head>/i.test(html) && !/<base\b/i.test(html)) {
          const page = html.replace(/<head>/i, '<head><base href="' + url + '">');
          source = 'data:text/html;charset=utf-8,' + encodeURIComponent(page);
        }
      }
    } catch {
      // Missing CORS headers or a slow response: keep the standard HTTPS frame.
    } finally {
      clearTimeout(timeout);
    }
    if (projectRequest !== request) return;
    projectRequest = undefined;
    if (source !== url) {
      nativeFrame = true;
      sizePreview(1);
      parent.postMessage({ type: 'win95-preview', active: false }, '*');
    }
    loadPreview(source);
  }

  function loadPreview(url) {
    const frame = document.createElement('iframe');
    frame.id = 'browser-frame';
    frame.title = 'Website preview';
    frame.referrerPolicy = 'no-referrer';
    frame.setAttribute('sandbox', 'allow-scripts');
    if (nativeFrame) frame.sandbox.add('allow-same-origin');
    // Only the Train Ride demo needs relative mouse movement after a user click.
    const target = new URL(url);
    if (
      target.origin === 'https://datit-026.github.io' &&
      /^\/Train-Ride-Online-Demo(?:\/|$)/.test(target.pathname)
    ) {
      frame.sandbox.add('allow-pointer-lock');
    }
    status.textContent = 'Requesting preview…';
    loadingTimer = setTimeout(() => {
      status.textContent = 'Still waiting. Try Reload or open in a new tab.';
    }, 8000);
    frame.addEventListener(
      'load',
      () => {
        if (!frame.isConnected) return;
        clearTimeout(loadingTimer);
        // A load event also fires on some refused embeds. Never claim success.
        status.textContent = 'Blank or blocked? Open the requested address in a new tab.';
      },
      { once: true },
    );
    frame.src = url;
    preview.append(frame);
  }

  function render() {
    clearTimeout(loadingTimer);
    pendingProject = undefined;
    projectRequest?.abort();
    projectRequest = undefined;
    preview.replaceChildren();
    error.hidden = true;
    const entry = navigation.current;
    const home = entry.kind === 'home';
    const embedded = canPreview(entry, location.origin, new URL('../../', location.href).pathname);
    address.value = addressFor(entry);
    address.title = home ? 'Local home page' : 'Requested address or search, before redirects';
    if (entry.label) address.title = entry.url;
    byId('back').disabled = !navigation.canGoBack;
    byId('forward').disabled = !navigation.canGoForward;
    byId('start').hidden = !home;
    byId('outside').hidden = home || embedded;
    preview.hidden = !embedded;
    nativeFrame =
      embedded &&
      navigator.maxTouchPoints > 0 &&
      location.origin === 'https://datit-026.github.io' &&
      localProjects.has(entry.url);
    if (nativeFrame) sizePreview(1);
    if (parent !== window) {
      parent.postMessage({ type: 'win95-preview', active: embedded && !nativeFrame }, '*');
    }
    external.hidden = home;
    document.querySelector('footer').hidden = home;
    if (home) {
      external.removeAttribute('href');
      byId('terms').value = '';
      status.textContent = 'Home';
    } else {
      external.href = entry.url;
      if (embedded) {
        const diskProject = parent !== window && location.protocol === 'file:' && localProjects.has(entry.url);
        if (diskProject && /Firefox\//.test(navigator.userAgent)) {
          // Firefox can miss both touch and mouse events on remote frames in local files,
          // even when maxTouchPoints is zero and the frame has the expected dimensions.
          loadLocalProject(entry.url);
        } else if (diskProject && navigator.maxTouchPoints > 0 && devicePixelRatio > 1) {
          // Wait for the desktop's existing size probe before making a single request.
          status.textContent = 'Requesting preview…';
          pendingProject = entry.url;
          loadingTimer = setTimeout(() => {
            pendingProject = undefined;
            loadPreview(entry.url);
          }, 2000);
        } else loadPreview(entry.url);
      } else {
        const search = entry.kind === 'search';
        byId('outside-title').textContent = search ? 'Google Search' : 'Open this page separately';
        byId('details').textContent = search
          ? 'If your browser blocked the new tab, use the link below to search for “' +
            entry.query +
            '”.'
          : 'HTTP and local pages are not embedded in this preview. Check the address before opening it.';
        status.textContent = search ? 'Search results open in a new tab.' : 'External page';
      }
    }
  }

  function visit(resolve) {
    let entry;
    try {
      entry = resolve();
    } catch (problem) {
      error.textContent = problem.message;
      error.hidden = false;
      return;
    }
    navigation.visit(entry);
    render();
    // Only a user submission may open a tab. Back, Forward and Reload never do.
    if (entry.kind === 'search') external.click();
  }

  byId('browser-toolbar').addEventListener('submit', (event) => {
    event.preventDefault();
    visit(() => destination(address.value));
  });
  byId('search').addEventListener('submit', (event) => {
    event.preventDefault();
    visit(() => searchFor(byId('terms').value));
  });
  byId('start').addEventListener('click', (event) => {
    const link = event.target.closest('a:not([target])');
    if (!link || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    visit(() => destination(link.href));
  });
  byId('back').addEventListener('click', () => {
    navigation.back();
    render();
  });
  byId('forward').addEventListener('click', () => {
    navigation.forward();
    render();
  });
  byId('reload').addEventListener('click', render);
  byId('home').addEventListener('click', () => visit(() => HOME));
  address.addEventListener('focus', () => address.select());
  address.addEventListener('input', () => {
    error.hidden = true;
    // An edited address is a draft. Never open an earlier page under a new label.
    external.hidden =
      navigation.current.kind === 'home' ||
      address.value !== addressFor(navigation.current);
  });
  address.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') {
      address.value = addressFor(navigation.current);
      error.hidden = true;
      external.hidden = navigation.current.kind === 'home';
    }
  });
  render();
})();
