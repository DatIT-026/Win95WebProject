const BrowserNavigation = (() => {
  'use strict';
  // Only explicit toolbar actions and local links are part of this history.
  // Navigation inside a third-party document is private to that document.
  // The period address in the toolbar names the local Google replica.
  const HOME = Object.freeze({ kind: 'home', url: 'http://www.google.com/' });
  // The 1.7.2.0 toolbar used this label for the Lucky link. Only the
  // canonical HTTPS destination is ever requested or opened externally.
  const LUCKY = Object.freeze({
    kind: 'website',
    url: 'https://datit-026.github.io/thu-khoa-ly-mobile-version/',
    label: 'http://thu-khoa-ly/',
  });

  function addressFor(entry) {
    return entry.query ?? entry.label ?? entry.url;
  }

  function searchFor(query) {
    const text = query.trim();
    if (!text) throw new Error('Enter a search term.');
    const url = new URL('https://www.google.com/search');
    url.searchParams.set('q', text);
    return { kind: 'search', url: url.href, query: text };
  }

  function destination(input) {
    const text = input.trim();
    if (!text) throw new Error('Enter a website or a search term.');
    if (/[\x00-\x1f\x7f\\]/.test(text))
      throw new Error('Check the address for invalid characters.');

    const explicit = /^https?:\/\//i.test(text);
    const hasPort = /^(?:localhost|[^\s/:]+\.[^\s/:]+):\d+(?:[/?#]|$)/i.test(text);
    if (/^[a-z][a-z0-9+.-]*:/i.test(text) && !explicit && !hasPort) {
      throw new Error('Use a complete http:// or https:// address.');
    }
    const host = text.split(/[/?#]/, 1)[0];
    const hasScheme = text.startsWith(host + '//') && host.endsWith(':');
    const looksLikeHost =
      /^localhost$/i.test(host) ||
      /^[\[:/.]/.test(text) ||
      host.includes('@') ||
      /[.:]/.test(host.split(/\s/)[0]);
    if (!explicit && !hasPort && !looksLikeHost && !hasScheme) {
      if (text.includes('/') && !/\s/.test(text)) throw new Error('Use a full website address.');
      return searchFor(text);
    }
    if (!explicit && hasScheme) throw new Error('Use a valid HTTP or HTTPS address.');
    const address = explicit ? text : text.startsWith('//') ? 'https:' + text : 'https://' + text;
    const authority = address.slice(address.indexOf('://') + 3).split(/[/?#]/)[0];
    if (!authority || /[\s@]/.test(authority))
      throw new Error('Check the host name. Do not include credentials.');
    let parsed;
    try {
      parsed = new URL(address);
    } catch {
      throw new Error('Check the website address and port.');
    }
    if (!parsed.hostname || parsed.hostname.startsWith('.') || parsed.hostname.includes('..')) {
      throw new Error('Check the host name.');
    }
    if (parsed.href === HOME.url) return HOME;
    if (parsed.href === LUCKY.label || parsed.href === LUCKY.url) return LUCKY;
    return { kind: 'website', url: parsed.href };
  }

  function canPreview(entry, currentOrigin, appPath = '/') {
    if (entry.kind !== 'website') return false;
    const url = new URL(entry.url);
    // No mixed content, and no recursive copies of the desktop.
    const insideProject =
      url.origin === currentOrigin &&
      (url.pathname.startsWith(appPath) || url.pathname === appPath.replace(/\/$/, ''));
    return url.protocol === 'https:' && !insideProject;
  }

  class Navigation {
    #entries = [HOME];
    #cursor = 0;

    get current() {
      return this.#entries[this.#cursor];
    }
    get canGoBack() {
      return this.#cursor > 0;
    }
    get canGoForward() {
      return this.#cursor < this.#entries.length - 1;
    }

    visit(entry) {
      if (entry.url === this.current.url && entry.kind === this.current.kind) return;
      this.#entries.splice(this.#cursor + 1, Infinity, entry);
      if (this.#entries.length > 100) this.#entries.shift();
      this.#cursor = this.#entries.length - 1;
    }

    back() {
      if (this.canGoBack) this.#cursor--;
    }
    forward() {
      if (this.canGoForward) this.#cursor++;
    }
  }

  return { HOME, Navigation, destination, searchFor, canPreview, addressFor };
})();
if (typeof module !== 'undefined') module.exports = BrowserNavigation;
