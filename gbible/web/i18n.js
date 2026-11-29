/* UI language.

Only chrome marked with data-i18n is translated.  A missing key keeps the
English text, so this can grow one string at a time without ever half-breaking
a screen.  Scripture and resource content are never touched.
*/
const I18n = {
  key: 'gbible:lang',
  lang: 'en',
  table: {},

  async set(lang) {
    this.lang = lang || 'en';
    try { localStorage.setItem(this.key, this.lang); } catch (e) {}
    await this.load();
    this.apply();
    return this.lang;
  },

  async load() {
    try {
      const r = await api('i18n/strings', { lang: this.lang });
      if (r && r.ok) {
        this.table = r.strings || {};
        this.lang = r.lang || 'en';
        this.available = r.available || {};
      }
    } catch (e) {
      // An English UI declared as German or Portuguese is pronounced wrongly
      // by a screen reader. Fall back to English in both the table and lang.
      this.table = {};
      this.lang = 'en';
      this.available = { en: 'English' };
    }
  },

  text(key) {
    if (!key) return '';
    // data-i18n values written in HTML may carry entities.
    const box = document.createElement('textarea');
    box.innerHTML = key;
    const plain = box.value;
    return this.table[plain] || this.table[key] || plain;
  },

  apply() {
    $$('[data-i18n]').forEach(el => {
      const key = el.getAttribute('data-i18n');
      const value = this.text(key);
      if (value && el.textContent.trim() !== value) el.textContent = value;
      // Visible text is not the only user-facing string. Translate accessible
      // names, tooltips and placeholders when they match a known English key.
      ['aria-label', 'title', 'placeholder'].forEach(attr => {
        const raw = el.getAttribute(attr);
        if (raw && this.table[raw] && el.getAttribute(attr) !== this.table[raw])
          el.setAttribute(attr, this.table[raw]);
      });
    });
    document.documentElement.lang = this.lang;
  },

  async init() {
    try { this.lang = localStorage.getItem(this.key) || 'en'; } catch (e) {}
    if (this.lang === 'en') { this.available = { en: 'English' }; return; }
    await this.load();
    this.apply();
  },

  control() {
    const opts = this.available || { en: 'English', es: 'Español', fr: 'Français' };
    return '<label class="st-lbl">Language</label><select id="app-lang">'
      + Object.keys(opts).map(k => '<option value="' + esc(k) + '"'
        + (k === this.lang ? ' selected' : '') + '>' + esc(opts[k])
        + '</option>').join('') + '</select>'
      + '<div class="tiny muted">Applies to the app interface; Bibles and books '
      + 'stay in their own language. Untranslated labels remain in English.</div>';
  },
};

