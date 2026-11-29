/* Accessibility check — a mechanical audit that runs on the device.
 * It cannot replace a screen reader. It can catch the regressions that are
 * mechanical: names, ids, keyboard paths, ARIA references, contrast, focus
 * rings, document structure, live regions and touch targets.
 *
 * `run()` checks the visible page. `runAll()` walks every view and the main
 * dialogs, so a clean result is not just "the one screen that was open".
 */
const AccessibilityAudit = {
  lastReport: '',
  lastProblems: [],
  lastWalk: null,

  _problem(kind, target, severity, detail) {
    return { kind, target: String(target || ''), severity: severity || 'error',
             detail: detail || '' };
  },

  _nameOf(n) {
    return n.getAttribute('aria-label')
      || n.getAttribute('aria-labelledby')
      || (n.labels && n.labels.length && n.labels[0].textContent.trim())
      || (n.closest && n.closest('label') && n.closest('label').textContent.trim())
      || (n.textContent || '').trim()
      || n.getAttribute('title');
  },

  _visible(n) {
    const r = n.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && getComputedStyle(n).visibility !== 'hidden';
  },

  _rgb(s) {
    const m = /rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*(?:,\s*([\d.]+))?\)/.exec(s || '');
    return m ? [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]] : null;
  },

  _bgOf(n) {
    let el = n;
    while (el) {
      const c = this._rgb(getComputedStyle(el).backgroundColor);
      if (c && c[3] > 0.5) return c;
      el = el.parentElement;
    }
    return [11, 13, 18, 1];
  },

  _lum(c) {
    const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92
      : Math.pow((v + 0.055) / 1.055, 2.4); };
    return 0.2126 * f(c[0]) + 0.7152 * f(c[1]) + 0.0722 * f(c[2]);
  },

  _contrast(fg, bg) {
    const a = this._lum(fg), b = this._lum(bg);
    return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
  },

  _focusRulePresent() {
    for (const sheet of document.styleSheets) {
      let rules;
      try { rules = sheet.cssRules; } catch (e) { continue; }
      for (const rule of rules || []) {
        const sel = rule.selectorText || '';
        if (sel.includes(':focus-visible') && /outline/.test(rule.cssText || '')) return true;
      }
    }
    return false;
  },

  collect(root) {
    const doc = root && root.ownerDocument || document;
    const problems = [];
    const add = (kind, target, severity, detail) =>
      problems.push(this._problem(kind, target, severity, detail));
    const scope = doc === document ? document : root;
    const q = sel => [...(scope.querySelectorAll ? scope.querySelectorAll(sel) : [])];

    // 1. Accessible names.
    q('button, input:not([type=hidden]), select, textarea, a[href]').forEach(n => {
      if (!this._nameOf(n))
        add('unnamed', n.tagName.toLowerCase() + (n.id ? '#' + n.id : ''), 'error');
    });

    // 2. Images need alt text (unless explicitly decorative).
    q('img').forEach(img => {
      if (!img.hasAttribute('alt') && img.getAttribute('role') !== 'presentation'
          && img.getAttribute('aria-hidden') !== 'true')
        add('image-alt', img.getAttribute('src') || 'img', 'error');
    });

    // 3. Duplicate ids, across the whole document (they collide globally).
    const ids = q('[id]').map(n => n.id);
    ids.filter((id, i) => ids.indexOf(id) !== i).forEach(id =>
      add('duplicate-id', id, 'error'));

    // 4. Click-only controls with no keyboard path.
    q('[onclick], .st-h, .hit, .src-row').forEach(n => {
      // A row that merely looks like a row is not a control. Only flag it if
      // it actually carries a click handler and has no keyboard path.
      const clickable = typeof n.onclick === 'function' || n.hasAttribute('onclick');
      if (!clickable) return;
      if (n.tagName === 'BUTTON' || n.tagName === 'A' || n.tabIndex >= 0) return;
      add('no-keyboard', n.className || n.tagName, 'error');
    });

    // 5. ARIA references must point at real elements.
    q('[aria-labelledby], [aria-controls], [aria-describedby]').forEach(n => {
      for (const attr of ['aria-labelledby', 'aria-controls', 'aria-describedby']) {
        const refs = (n.getAttribute(attr) || '').split(/\s+/).filter(Boolean);
        refs.forEach(id => { if (!document.getElementById(id))
          add('aria-reference', n.tagName.toLowerCase() + ' ' + attr + '=' + id, 'error'); });
      }
    });

    // 6. ARIA state that disagrees with the DOM.
    q('[aria-expanded="true"]').forEach(n => {
      const id = n.getAttribute('aria-controls');
      const panel = id && document.getElementById(id);
      if (panel && (getComputedStyle(panel).display === 'none'
                    || (panel.classList && !panel.classList.contains('open')
                        && !panel.classList.contains('on'))))
        add('aria-state', (n.id || n.tagName) + ' aria-expanded=true but target hidden', 'warn');
    });
    q('[aria-selected]').forEach(n => {
      if (!['option', 'tab', 'treeitem', 'row', 'gridcell'].includes(
          (n.getAttribute('role') || n.tagName).toLowerCase()))
        add('aria-state', (n.id || n.tagName) + ' aria-selected without a selection role', 'warn');
    });

    // 7. Document structure: language, one main landmark, heading order.
    if (!document.documentElement.getAttribute('lang'))
      add('structure', 'html has no lang attribute', 'warn');
    if (document.querySelectorAll('main').length !== 1)
      add('structure', 'expected exactly one <main> landmark', 'warn');
    let prev = 0;
    q('h1,h2,h3,h4,h5,h6').filter(h => this._visible(h)).forEach(h => {
      const level = +h.tagName[1];
      // h4+ are used as section labels throughout the app, not as document
      // headings; a jump to one is not a broken outline.
      if (prev && level <= 3 && level > prev + 1)
        add('structure', 'heading jumps h' + prev + ' → h' + level, 'warn');
      if (!(h.textContent || '').trim())
        add('structure', 'empty ' + h.tagName, 'warn');
      if (level <= 3) prev = level;
    });

    // 8. Live regions for the nodes that carry async status.
    // The dialog title is already announced by the dialog's accessible name;
    // making it live as well caused a duplicate announcement. #ws-status was
    // never written to, so it is no longer a fake live region.
    ['status', 'search-hint', 'ai-note', 'mp-count', 'md-count'].forEach(id => {
      const n = document.getElementById(id);
      if (n && !n.hasAttribute('aria-live') && !/^(status|alert)$/.test(n.getAttribute('role') || ''))
        add('live-region', '#' + id + ' has no live region', 'warn');
    });

    // 9. Visible focus styling (check the stylesheet, not a transient focus).
    if (!this._focusRulePresent())
      add('focus', 'no :focus-visible outline rule found', 'error');

    // 10. Touch targets on the controls people actually tap.
    q('button, input:not([type=hidden]), select, a.btn').forEach(n => {
      if (!this._visible(n)) return;
      const box = /^(checkbox|radio)$/.test(n.type || '') && n.closest('label')
        ? n.closest('label') : n;
      const r = box.getBoundingClientRect();
      if (r.width < 18 || r.height < 18)
        add('target-size', (n.id || n.className || n.tagName)
          + ' ' + Math.round(r.width) + '×' + Math.round(r.height), 'warn');
    });

    // 11. Text contrast, sampled so the check stays fast.
    let sampled = 0;
    q('button, a, label, .tiny, .muted, td, h1,h2,h3,h4, p, span').forEach(n => {
      if (sampled >= 180 || !this._visible(n)) return;
      const text = (n.textContent || '').trim();
      if (!text || n.children.length > 2) return;
      sampled++;
      const fg = this._rgb(getComputedStyle(n).color);
      if (!fg) return;
      const ratio = this._contrast(fg, this._bgOf(n));
      const size = parseFloat(getComputedStyle(n).fontSize) || 14;
      const needed = size >= 18 || (size >= 14 && parseInt(getComputedStyle(n).fontWeight) >= 700)
        ? 3 : 4.5;
      if (ratio < needed)
        add('contrast', (n.id || n.className || n.tagName)
          + ' ' + ratio.toFixed(1) + ':1 (needs ' + needed + ')', 'warn');
    });

    return problems;
  },

  _unique(problems) {
    const seen = new Set();
    return problems.filter(p => {
      const key = p.severity + '|' + p.kind + '|' + p.target;
      if (seen.has(key)) return false;
      seen.add(key);
      return true;
    }).sort((a, b) => {
      const order = { error: 0, warn: 1, info: 2 };
      return (order[a.severity] - order[b.severity])
        || a.kind.localeCompare(b.kind) || a.target.localeCompare(b.target);
    });
  },

  showReport(problems) {
    this.lastProblems = this._unique(problems);
    const counts = { error: 0, warn: 0, info: 0 };
    this.lastProblems.forEach(p => { counts[p.severity]++; });
    this.lastReport = this.lastProblems.map(p =>
      p.severity.toUpperCase() + ' ' + p.kind + ': ' + p.target
      + (p.detail ? ' — ' + p.detail : '')).join('\n')
      || 'No mechanical accessibility problems found.';
    const body = '<div class="st-body">'
      + '<b>' + counts.error + ' errors · ' + counts.warn + ' warnings</b>'
      + '<div class="tiny muted" style="margin:4px 0 10px">Mechanical checks across '
      + 'the interface. Use <b>Keyboard walkthrough</b> to inspect the tab order and '
      + 'what a screen reader announces at each stop. A physical NVDA/VoiceOver '
      + 'session remains the final confirmation.</div>'
      + (this.lastProblems.length ? this.lastProblems.slice(0, 80).map(p =>
          '<div class="tiny" style="padding:2px 0">'
          + (p.severity === 'error' ? '✕ ' : '! ') + esc(p.kind) + ': '
          + esc(p.target) + '</div>').join('') : 'No mechanical problems found.')
      + '</div>';
    modal('Accessibility check', body, [
      { label: 'Check all views', cls: 'btn', fn: () => this.runAll() },
      { label: 'Copy report', cls: 'btn', close: false, fn: () => this.copy() },
      { label: 'Close', cls: 'btn primary' },
    ]);
    return this.lastProblems;
  },

  run() {
    return this.showReport(this.collect(document));
  },

  async runAll() {
    const problems = [];
    const seenViews = new Set();
    const buttons = [...document.querySelectorAll(
      '#nav button[data-view], #nav .menu-pop button[data-view]')];
    for (const b of buttons) {
      const v = b.dataset.view;
      if (!v || seenViews.has(v)) continue;
      seenViews.add(v);
      try {
        App.show(v);
        await new Promise(r => setTimeout(r, 80));
        problems.push(...this.collect(document));
      } catch (e) { problems.push(this._problem('structure', v + ': ' + e, 'warn')); }
    }
    // Dialogs most readers use. Panel-based ones are cheap to render directly.
    const dialogs = [
      ['Preferences', async () => { await Preferences.show(); }],
      ['Local audio', async () => { await LocalAudio.open(); }],
      ['Streaming audio', async () => { await StreamingAudio.open(); }],
      ['Keyboard shortcuts', async () => { Shortcuts.show(); }],
    ];
    for (const [name, open] of dialogs) {
      try {
        await open();
        await new Promise(r => setTimeout(r, 120));
        problems.push(...this.collect(document));
      } catch (e) { problems.push(this._problem('structure', name + ': ' + e, 'warn')); }
      finally { try { closeModal(); } catch (e) {} }
    }
    return this.showReport(problems);
  },

  async copy() {
    const note = document.querySelector('#modal-foot .tiny') || document.querySelector('#modal-body');
    try {
      await navigator.clipboard.writeText(this.lastReport);
      if (note) note.textContent = 'Report copied.';
      else toast('Report copied.');
    } catch (e) {
      toast('Clipboard unavailable; the report stays in this dialog.', 'warn');
    }
  },
};

window.AccessibilityAudit = AccessibilityAudit;
