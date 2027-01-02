(() => {
  'use strict';
  const { fitPosition, fitSize } = WindowGeometry;
  /**
   * Local adaptation of FOS Web Components by Victor Ribeiro.
   * Derived from js/fos.min.js at cc2c86b. See FOS-LICENSE.txt.
   * Only the components used by this desktop are included.
   */

  class Bar extends HTMLElement {
    constructor() {
      super();
      this.shadow = this.attachShadow({ mode: 'open' });
      this.shadow.innerHTML = '<slot></slot>';
    }
  }
  customElements.define('fos-bar', Bar);

  class MenuItem extends HTMLElement {
    connectedCallback() {
      this.tabIndex = 0;
      this.setAttribute('role', 'button');
      this.onclick = () => this.open();
      this.onkeydown = (e) => {
        if (!['Enter', ' '].includes(e.key)) return;
        e.preventDefault();
        e.stopPropagation();
        this.open();
      };
    }

    open() {
      const desktop = this.closest('#mainDesktop');
      const control = this.getAttribute('href');
      desktop.querySelector('fos-window[name="' + CSS.escape(control) + '"]')?.open();
    }
  }
  customElements.define('fos-menu-item', MenuItem);

  // Keep layout and snap targets on the same grid.
  const grid = { x: 96, y: 110 };
  const compact = matchMedia('(max-width:800px),(max-height:420px)');
  class Icon extends MenuItem {
    connectedCallback() {
      super.connectedCallback();
      this.setAttribute('aria-label', this.getAttribute('name'));
      this.ondblclick = () => {
        if (!this.dragged) this.open();
      };
      this.onclick = (e) => {
        if (this.touchTap || e.detail === 0) this.open();
        this.touchTap = false;
      };
      this.onpointerdown = (e) => {
        this.touchTap = e.pointerType === 'touch' || e.pointerType === 'pen';
        this.dragged = false;
        if (e.button !== 0 || this.touchTap) return;
        this.focus({ preventScroll: true });
        const desktop = this.parentElement;
        if (this.hasAttribute('fixed') || desktop.hasAttribute('icons-locked') || compact.matches)
          return;
        const x = this.offsetLeft;
        const y = this.offsetTop;
        trackPointer(
          e,
          (dx, dy) => {
            if (!this.dragged && Math.hypot(dx, dy) < 8) return;
            this.dragged = true;
            this.place(x + dx, y + dy);
          },
          (commit) => {
            if (!this.dragged) return;
            if (commit) this.snap(x, y);
            else this.place(x, y);
          },
        );
      };
    }

    place(x, y) {
      const pos = fitPosition(x, y, this.offsetWidth, this.offsetHeight, this.parentElement.area);
      this.style.left = pos.left + 'px';
      this.style.top = pos.top + 'px';
    }

    snap(oldX, oldY) {
      const { width, height } = this.parentElement.area;
      const col = Math.min(
        Math.round(this.offsetLeft / grid.x),
        Math.floor((width - this.offsetWidth) / grid.x),
      );
      const row = Math.min(
        Math.round(this.offsetTop / grid.y),
        Math.floor((height - this.offsetHeight) / grid.y),
      );
      const x = Math.max(0, col) * grid.x,
        y = Math.max(0, row) * grid.y;
      const occupied = [...this.parentElement.querySelectorAll(':scope > fos-icon')].some(
        (icon) => icon !== this && icon.offsetLeft === x && icon.offsetTop === y,
      );
      if (occupied) this.place(oldX, oldY);
      else this.place(x, y);
    }

    calcPos(index) {
      const width = this.parentElement.clientWidth;
      if (compact.matches) {
        const columns = width < 530 ? 3 : 6;
        const cell = width / columns;
        this.place(
          ((index % columns) + 0.5) * cell - this.offsetWidth / 2,
          16 + Math.floor(index / columns) * 110,
        );
        return;
      }
      const columns = Math.max(1, Math.floor(width / grid.x));
      this.place((index % columns) * grid.x, Math.floor(index / columns) * grid.y);
    }
  }
  customElements.define('fos-icon', Icon);

  class Menu extends HTMLElement {
    connectedCallback() {
      this.tabIndex = 0;
      this.setAttribute('role', 'button');
      this.setAttribute('aria-label', this.getAttribute('name'));
      this.visible = false;
      this.onclick = (e) => {
        this.visible = !e.target.closest('fos-menu-item') && !this.visible;
      };
      this.onkeydown = (e) => {
        if (e.key === 'Escape') {
          this.visible = false;
          this.focus();
        } else if (['Enter', ' ', 'ArrowDown', 'ArrowUp'].includes(e.key)) {
          e.preventDefault();
          this.visible = true;
          const items = [...this.querySelectorAll('fos-menu-item')];
          const delta = e.key === 'ArrowUp' ? -1 : 1;
          const current = items.indexOf(document.activeElement);
          // Moving up from Start enters at the bottom, even on a short screen.
          const next = current < 0 ? (delta < 0 ? -1 : 0) : (current + delta) % items.length;
          items.at(next)?.focus();
        }
      };
    }
    get visible() {
      return this.hasAttribute('visible');
    }
    set visible(value) {
      const opening = value && !this.visible;
      this.toggleAttribute('visible', value);
      if (opening) this.querySelector('.menu-list').scrollTop = 0;
      this.setAttribute('aria-expanded', String(value));
    }
  }
  customElements.define('fos-menu', Menu);

  class Window extends HTMLElement {
    constructor() {
      super();
      this.shadow = this.attachShadow({ mode: 'open' });
      // Keep the slot, controls and iframe stable during focus and title changes.
      this.shadow.innerHTML = `
      <style>
        #window { height:100%; display:flex; flex-direction:column; }
        #top { position:relative; flex:none; }
        #winTitle { white-space:nowrap; overflow:hidden; text-overflow:ellipsis;
                    text-align:center; line-height:25px; padding:0 73px; cursor:move; touch-action:none; }
        #content { min-width:0; min-height:0; flex:1; overflow:auto; position:relative; }
        /* Only embedded apps own their scroll area. Keep the title and grip outside it. */
        :host([data-src]) #content, :host(.game) #content { overflow:hidden; }
        :host(.game) #content, :host([name="browser"]) #content {
          contain:paint; isolation:isolate; background:var(--surface);
        }
        :host(.game) #content { overscroll-behavior:var(--frame-overscroll, auto); }
        ::slotted(iframe) { position:absolute; inset:0; }
        #buttons { position:absolute; inset:0 0 0 auto; display:flex; }
        button { width:24px; height:100%; padding:0; color:black; }
        #min::before, #max::before { content:''; display:block; margin:auto; width:10px; border-top:3px solid; }
        #min::before { transform:translateY(4px); }
        #max::before { border:1px solid; border-top-width:3px; height:7px; }
        :host([maximized]) #max::before { box-shadow:2px -2px silver,3px -3px black; transform:translate(-1px,1px); }
        #border { flex:none; height:10px; background:white; display:flex; justify-content:end; }
        #grip { cursor:nwse-resize; width:12px; height:10px; touch-action:none;
                background:linear-gradient(135deg, transparent 48%,gray 48% 55%,white 55% 68%,gray 68% 75%,white 75%); }
        :host([maximized]) #border, :host([fixed-size]) #grip, :host([fixed-size]) #max { display:none; }
        :host([maximized]) #winTitle { cursor:default; }
        @media(max-width:800px),(max-height:420px) {
          #grip, #max { display:none; }
          #winTitle { cursor:default; font-size:14px; padding:0 50px; }
        }
      </style>
      <div id="window">
        <div id="top" part="top">
          <div id="winTitle"></div>
          <div id="buttons">
            <button part="buttons" id="min" aria-label="Minimize" title="Minimize"></button>
            <button part="buttons" id="max" aria-label="Maximize" title="Maximize"></button>
            <button part="buttons" id="close" aria-label="Close" title="Close">x</button>
          </div>
        </div>
        <div id="content"><slot></slot></div>
        <div id="border"><div id="grip"></div></div>
      </div>`;
      this.shadow.getElementById('min').onclick = () => this.minimize();
      this.shadow.getElementById('max').onclick = () => this.maximize();
      this.shadow.getElementById('close').onclick = () => this.close();
      const title = this.shadow.getElementById('winTitle');
      title.ondblclick = () => this.maximize();
      title.onpointerdown = (e) => this.drag(e, false);
      this.shadow.getElementById('grip').onpointerdown = (e) => this.drag(e, true);
      this.addEventListener(
        'pointerdown',
        (e) => {
          if (e.button === 0) this.bringFront();
        },
        true,
      );
      this.addEventListener('focusin', () => this.bringFront());
    }

    static get observedAttributes() {
      return ['data-caption'];
    }
    attributeChangedCallback() {
      this.shadow.getElementById('winTitle').textContent = this.caption;
      this.setAttribute('aria-label', this.caption);
    }
    connectedCallback() {
      this.tabIndex = -1;
      this.setAttribute('role', 'region');
    }
    // The native title attribute would leak a tooltip onto every descendant.
    get caption() {
      return this.dataset.caption || '';
    }
    set caption(value) {
      this.dataset.caption = value;
    }
    get canResize() {
      return !this.compact && !this.hasAttribute('fixed-size');
    }
    get name() {
      return this.getAttribute('name');
    }
    get isOpen() {
      return this.hasAttribute('open');
    }
    get compact() {
      return compact.matches;
    }
    get fixed() {
      return this.hasAttribute('maximized') || this.compact;
    }

    open() {
      const first = !this.isOpen;
      this.removeAttribute('minimized');
      this.setAttribute('open', '');
      if (first) this.dispatchEvent(new CustomEvent('fos-open', { bubbles: true }));
      this.bringFront();
      this.fit();
      this.focus({ preventScroll: true });
    }

    close() {
      if (!this.isOpen) return;
      this.removeAttribute('open');
      this.removeAttribute('minimized');
      this.dispatchEvent(new CustomEvent('fos-close', { bubbles: true }));
      this.parentElement.deactivate(this);
    }

    minimize() {
      this.setAttribute('minimized', '');
      this.parentElement.deactivate(this);
    }

    bringFront() {
      if (this.isOpen && !this.hasAttribute('minimized')) this.parentElement.activate(this);
    }

    arrange(index) {
      this.removeAttribute('maximized');
      this.style.width = '';
      this.style.height = '';
      this.updateMaxButton();
      this.fit(12 + (index % 10) * 24, 12 + (index % 10) * 30);
    }

    maximize() {
      if (!this.canResize) return;
      this.toggleAttribute('maximized');
      this.updateMaxButton();
      this.fit();
    }

    updateMaxButton() {
      const maximized = this.hasAttribute('maximized');
      const button = this.shadow.getElementById('max');
      button.title = maximized ? 'Restore' : 'Maximize';
      button.setAttribute('aria-label', button.title);
    }

    fit(x = this.offsetLeft, y = this.offsetTop) {
      if (!this.isOpen || this.fixed || this.hasAttribute('minimized')) return;
      const pos = fitPosition(x, y, this.offsetWidth, this.offsetHeight, this.parentElement.area);
      this.style.left = pos.left + 'px';
      this.style.top = pos.top + 'px';
    }

    drag(event, resize) {
      if (this.fixed || (resize && !this.canResize)) return;
      const x = this.offsetLeft,
        y = this.offsetTop;
      const w = this.offsetWidth,
        h = this.offsetHeight;
      let position;
      trackPointer(event, (dx, dy) => {
        if (this.fixed || !this.isOpen) return;
        if (!resize) {
          // Move one composited surface over the game. Commit the layout
          // position only once, including on lost capture and cancellation.
          if (!position) this.fit(x, y);
          position = fitPosition(x + dx, y + dy, w, h, this.parentElement.area);
          this.style.transform = `translate3d(${position.left - x}px,${position.top - y}px,0)`;
          return;
        }
        const size = fitSize(x, y, w + dx, h + dy, this.parentElement.area);
        this.style.width = size.width + 'px';
        this.style.height = size.height + 'px';
      }, () => {
        if (!position) return;
        this.style.removeProperty('transform');
        this.fit(position.left, position.top);
      });
    }
  }
  customElements.define('fos-window', Window);

  class Desktop extends HTMLElement {
    stack = [];
    observer = new ResizeObserver(() => {
      this.updateIcons();
      for (const win of this.stack) win.fit();
    });

    connectedCallback() {
      this.observer.observe(this);
      this.ondragstart = (event) => event.preventDefault();
    }
    disconnectedCallback() {
      this.observer.disconnect();
    }
    get compact() {
      return compact.matches;
    }
    get area() {
      return { width: this.clientWidth, height: this.clientHeight };
    }
    updateIcons() {
      this.querySelectorAll(':scope > fos-icon:not([fixed])').forEach((icon, i) => icon.calcPos(i));
    }
    activate(win) {
      if (this.stack.at(-1) === win) return;
      this.stack = this.stack.filter((item) => item !== win);
      this.stack.push(win);
      this.updateStack();
    }
    deactivate(win) {
      this.stack = this.stack.filter((item) => item !== win);
      win.removeAttribute('active');
      this.updateStack();
      // Closing a background window must not interrupt the active input.
      const active = this.stack.at(-1);
      if (active && !active.contains(document.activeElement)) active.focus({ preventScroll: true });
    }
    updateStack() {
      this.stack.forEach((win, i) => {
        win.style.zIndex = String(10 + i);
        win.toggleAttribute('active', win === this.stack.at(-1));
      });
      this.dispatchEvent(new CustomEvent('fos-focus', { detail: this.stack.at(-1) }));
    }
  }
  customElements.define('fos-desktop', Desktop);
})();
