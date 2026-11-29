/* One preferences screen. Appearance remains in its own dialog because its
 * values are applied instantly from localStorage; everything else is a setting
 * row so it travels with backups and survives a browser change. */
const Preferences = {
  values: {},

  async show() {
    const r = await api('preferences/get');
    if (!r || r.ok === false) { toast('Could not load preferences.', 'err'); return; }
    this.values = r.values || {};
    const opts = (list, current) => list.map(([v, label]) =>
      '<option value="' + esc(v) + '"' + (v === current ? ' selected' : '') + '>'
      + esc(label) + '</option>').join('');
    const views = [
      ['today', 'Home'], ['workspace', 'Workspace'], ['search', 'Search'],
      ['guides', 'Guides'], ['library', 'Library']
    ];
    const bibles = (r.bibles || []).map(b => [b.id, b.name]);
    const body = '<div class="st-body">Defaults for this install. They stay on '
      + 'this device and travel in a G-Bible backup.</div>'
      + '<div style="display:grid;gap:8px;margin-top:10px">'
      + '<label class="st-lbl">Start view<select id="pf-start">'
      + opts(views, this.values.start_view) + '</select></label>'
      + '<label class="st-lbl">Default Bible<select id="pf-bible">'
      + '<option value="">Ask each time</option>'
      + opts(bibles, this.values.default_bible) + '</select></label>'
      + '<label class="st-lbl">Original-language font<select id="pf-font">'
      + opts([['serif', 'Serif'], ['sans', 'Sans'], ['mono', 'Monospace']],
             this.values.original_font) + '</select></label>'
      + '<label class="st-lbl" style="display:flex;gap:6px">'
      + '<input type="checkbox" id="pf-verses"' + (this.values.verse_numbers ? ' checked' : '')
      + '> Show verse numbers</label>'
      + '<label class="st-lbl" style="display:flex;gap:6px">'
      + '<input type="checkbox" id="pf-scroll"' + (this.values.sync_scroll ? ' checked' : '')
      + '> Synchronise scrolling in linked panes</label>'
      + '<label class="st-lbl" style="display:flex;gap:6px">'
      + '<input type="checkbox" id="pf-reminders"' + (this.values.daily_reminders ? ' checked' : '')
      + '> Daily reminders (uses Appearance to ask permission)</label>'
      + '</div>';
    modal('Preferences', body, [
      { label: 'Cancel', cls: 'btn' },
      { label: 'Save', cls: 'btn primary', fn: () => this.save() }
    ]);
  },

  async save() {
    const values = {
      start_view: $('#pf-start').value,
      default_bible: $('#pf-bible').value,
      original_font: $('#pf-font').value,
      verse_numbers: !!$('#pf-verses').checked,
      sync_scroll: !!$('#pf-scroll').checked,
      daily_reminders: !!$('#pf-reminders').checked
    };
    const r = await api('preferences/set', { values: JSON.stringify(values) });
    if (!r || r.ok === false) { toast('Could not save preferences.', 'err'); return; }
    this.values = r.values || values;
    document.documentElement.setAttribute('data-original-font', values.original_font);
    try {
      localStorage.setItem('gbible:sync-scroll', values.sync_scroll ? '1' : '0');
    } catch (e) {}
    if (typeof Notifications !== 'undefined') {
      Notifications.setEnabled(!!values.daily_reminders);
    }
    closeModal();
    toast('Preferences saved.');
  },

  async init() {
    const r = await api('preferences/get');
    if (!r || r.ok === false) return;
    this.values = r.values || {};
    document.documentElement.setAttribute('data-original-font',
      this.values.original_font || 'serif');
    document.documentElement.setAttribute('data-verse-numbers',
      this.values.verse_numbers === false ? 'false' : 'true');
    try {
      localStorage.setItem('gbible:sync-scroll',
        this.values.sync_scroll ? '1' : '0');
    } catch (e) {}
    if (this.values.daily_reminders && typeof Notifications !== 'undefined'
        && typeof Notification !== 'undefined'
        && Notification.permission === 'granted') {
      // Only resume when permission was already granted. A fresh permission
      // prompt must come from a click in Appearance, not from page load.
      Notifications.setEnabled(true);
    }
  },
};
