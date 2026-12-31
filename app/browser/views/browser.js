'use strict';

function createBrowserView() {
  const { addressFor } = BrowserNavigation;
  const byId = (id) => document.getElementById(id);
  const address = byId('url-input');
  const preview = byId('preview');
  const external = byId('external');
  const status = byId('status');
  const error = byId('error');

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

  function render(navigation, embedded) {
    preview.replaceChildren();
    error.hidden = true;
    const entry = navigation.current;
    const home = entry.kind === 'home';
    address.value = addressFor(entry);
    address.title = home ? 'Local home page' : 'Requested address or search, before redirects';
    if (entry.label) address.title = entry.url;
    byId('back').disabled = !navigation.canGoBack;
    byId('forward').disabled = !navigation.canGoForward;
    byId('start').hidden = !home;
    byId('outside').hidden = home || embedded;
    preview.hidden = !embedded;
    external.hidden = home;
    document.querySelector('footer').hidden = home;
    if (home) {
      external.removeAttribute('href');
      byId('terms').value = '';
      status.textContent = 'Home';
    } else {
      external.href = entry.url;
      if (embedded) return;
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

  return { byId, address, preview, external, status, error, sizePreview, render };
}
