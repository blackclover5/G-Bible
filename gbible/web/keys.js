/* Keyboard-first navigation: a visual selector, separate from typing focus.
 *
 * Ctrl+Arrow moves a blue selector to the nearest control or verse without
 * giving it keyboard focus, so a text box is never typed into just because
 * the selector passed over it. Ctrl+Enter activates the selected control:
 * a button is clicked, a text box receives focus and becomes typable.
 * Pressing Ctrl while typing blurs the field and selects it instead.
 * Ctrl+Alt opens a context menu navigable with arrows and Enter.
 */
const Keyboard = {
  held: false,
  selected: null,
  focusClass: 'kb-nav-focus',

  _editable(n) {
    return !!n && (/^(INPUT|TEXTAREA|SELECT)$/.test(n.tagName)
      || n.isContentEditable);
  },

  _clearHighlight() {
    if (this.selected) this.selected.classList.remove(this.focusClass);
    $$('.' + this.focusClass).forEach(n => n.classList.remove(this.focusClass));
  },

  _select(n) {
    if (!n) return;
    this._clearHighlight();
    this.selected = n;
    n.classList.add(this.focusClass);
    n.scrollIntoView({ block: 'nearest', inline: 'nearest' });
  },

  activate() {
    const n = this.selected;
    if (!n) return;
    this._clearHighlight();
    this.selected = null;
    document.body.classList.remove('kb-quiet');
    if (this._editable(n)) n.focus({ preventScroll: true });
    else if (n.classList && n.classList.contains('verse')
             && typeof n.onkeydown === 'function') {
      // Preserve the verse reference popup on a selected verse.
      n.onkeydown({ key: 'Enter', ctrlKey: true, preventDefault() {},
                    stopPropagation() {} });
    } else if (typeof n.click === 'function') n.click();
  },

  context() {
    const n = this.selected || document.activeElement || document.body;
    const r = n.getBoundingClientRect();
    const x = r.width ? r.left + 8 : innerWidth / 2;
    const y = r.height ? r.bottom : innerHeight / 2;
    // Dispatch the same event a right-click would, so the focused verse, pane
    // tab or result gets its own menu (word study, notes, copy, ...) rather
    // than a generic list.
    n.dispatchEvent(new MouseEvent('contextmenu', {
      bubbles: true, cancelable: true, clientX: x, clientY: y,
    }));
    if (document.querySelector('#ctxmenu')) return;
    if (typeof Study === 'undefined' || !Study.menu) return;
    Study.menu(x, y, [
      { label: 'Search your library', fn: () => App.show('search') },
      { label: 'Open workspace', fn: () => App.show('workspace') },
      { label: 'Notes & highlights', fn: () => App.show('notes') },
      '-',
      { label: 'Keyboard shortcuts', fn: () => Shortcuts.show() },
      { label: 'Accessibility check', fn: () => AccessibilityAudit.run() },
    ]);
  },

  /* Nearest focusable element in a direction, measured from the selector. */
  move(dir) {
    const nodes = [...document.querySelectorAll(
      'a[href], button, input:not([type=hidden]), select, textarea, '
      + '[tabindex]:not([tabindex="-1"])')].filter(n => {
      if (n.disabled || n.getAttribute('aria-hidden') === 'true') return false;
      const q = n.getBoundingClientRect();
      return q.width > 0 && q.height > 0;
    });
    if (!nodes.length) return;
    const from = this.selected && this.selected.isConnected
      ? this.selected : document.activeElement;
    if (!from || from === document.body || !nodes.includes(from)) {
      this._select(nodes[0]);
      return;
    }
    const a = from.getBoundingClientRect();
    let best = null, bestScore = Infinity;
    for (const n of nodes) {
      if (n === from) continue;
      const b = n.getBoundingClientRect();
      let primary, cross;
      if (dir === 'ArrowRight') {
        if (b.left <= a.right + 1) continue;
        primary = b.left - a.right; cross = Math.abs(b.top - a.top);
      } else if (dir === 'ArrowLeft') {
        if (b.right >= a.left - 1) continue;
        primary = a.left - b.right; cross = Math.abs(b.top - a.top);
      } else if (dir === 'ArrowDown') {
        if (b.top <= a.bottom + 1) continue;
        primary = b.top - a.bottom; cross = Math.abs(b.left - a.left);
      } else {
        if (b.bottom >= a.top - 1) continue;
        primary = a.top - b.bottom; cross = Math.abs(b.left - a.left);
      }
      const score = primary + cross * 2;
      if (score < bestScore) { bestScore = score; best = n; }
    }
    if (best) this._select(best);
  },

  onKeyDown(e) {
    if (e.defaultPrevented) return;
    if (document.body.classList.contains('kb-quiet'))
      document.body.classList.remove('kb-quiet');

    if (e.key === 'Control') {
      if (!this.held) {
        // Ctrl while typing means "select this field, stop typing in it".
        const active = document.activeElement;
        if (this._editable(active)) active.blur();
        if (!this.selected && active && active !== document.body)
          this._select(active);
        this.held = true;
      }
      return;
    }

    if (this.held && this.selected && e.key === 'Enter' && !e.altKey) {
      e.preventDefault();
      this.activate();
      return;
    }
    if (e.altKey && e.ctrlKey) {
      // A menu is already open: let its own arrow/Enter handler drive it.
      if (document.querySelector('#ctxmenu')) return;
      e.preventDefault(); this.context(); return;
    }
    if (this._editable(document.activeElement)) return;
    if (!e.ctrlKey || e.metaKey || e.altKey) return;
    if (/^Arrow(Up|Down|Left|Right)$/.test(e.key)) {
      e.preventDefault();
      this.move(e.key);
    }
  },

  onKeyUp(e) {
    if (e.key !== 'Control') return;
    this.held = false;
    // The guide belongs to the held key only. The selection itself stays, so
    // the next Ctrl+Arrow continues from where the reader left it.
    this._clearHighlight();
    this.selected = null;
    document.body.classList.add('kb-quiet');
  },

  init() {
    document.addEventListener('keydown', (e) => this.onKeyDown(e));
    document.addEventListener('keyup', (e) => this.onKeyUp(e));
    window.addEventListener('blur', () => {
      this.held = false;
      this._clearHighlight();
      this.selected = null;
      document.body.classList.add('kb-quiet');
    });
  },
};

Keyboard.init();
