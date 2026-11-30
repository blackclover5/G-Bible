/* Desktop reminders.

The app already knows what is due (reading plan, SRS cards, prayer).  This
module asks the browser to surface it when the app is in the background.  It
is opt-in, local, and silent: no text of scripture or notes ever goes into a
notification, and each item is shown at most once per day.
*/
const Notifications = {
  key: 'gbible:notify-enabled',
  sentKey: 'gbible:notify-sent',
  interval: 30 * 60 * 1000,

  /* A packaged native shell embeds WebKitGTK, which may not expose the web
   * Notification API.  It registers a native message handler instead, so we
   * raise the same reminders through GApplication via a script message. */
  native() {
    return !!(window.webkit && window.webkit.messageHandlers
      && window.webkit.messageHandlers.gbibleNative
      && typeof window.webkit.messageHandlers.gbibleNative.postMessage === 'function');
  },

  enabled() {
    try { return localStorage.getItem(this.key) === '1'; } catch (e) { return false; }
  },

  async setEnabled(on) {
    if (on && !this.native() && typeof Notification !== 'undefined'
        && Notification.permission !== 'granted') {
      const ask = await Notification.requestPermission();
      if (ask !== 'granted') {
        toast('The browser did not allow notifications.', 'warn');
        on = false;
      }
    }
    try { localStorage.setItem(this.key, on ? '1' : '0'); } catch (e) {}
    if (on) this.check();
    return on;
  },

  sent() {
    try { return JSON.parse(localStorage.getItem(this.sentKey) || '{}'); } catch (e) { return {}; }
  },

  async check() {
    if (!this.enabled()) return;
    const native = this.native();
    if (!native && (typeof Notification === 'undefined'
        || Notification.permission !== 'granted')) return;
    let r;
    try { r = await api('reminders/due'); } catch (e) { return; }
    if (!r || r.ok === false || !r.items) return;
    const seen = this.sent();
    const fresh = r.items.filter(x => seen[x.kind + ':' + r.date] !== r.date);
    if (!fresh.length) return;
    fresh.forEach(x => {
      try {
        if (native) {
          window.webkit.messageHandlers.gbibleNative.postMessage({
            type: 'notify', title: x.title, body: x.body,
            tag: 'gbible-' + x.kind, view: x.view || ''
          });
        } else {
          const n = new Notification(x.title, {
            body: x.body, tag: 'gbible-' + x.kind, silent: true,
          });
          n.onclick = () => {
            window.focus();
            if (x.view && typeof App !== 'undefined') App.show(x.view);
            n.close();
          };
        }
        seen[x.kind + ':' + r.date] = r.date;
      } catch (e) { /* a blocked notification is never worth breaking search */ }
    });
    try { localStorage.setItem(this.sentKey, JSON.stringify(seen)); } catch (e) {}
  },

  init() {
    if (!this.enabled()) return;
    setTimeout(() => this.check(), 8000);
    setInterval(() => this.check(), this.interval);
    document.addEventListener('visibilitychange', () => {
      if (!document.hidden) this.check();
    });
  },

  /* A checkbox for the Appearance dialog. */
  control() {
    const on = this.enabled();
    return '<label class="st-lbl" style="display:flex;align-items:center;gap:6px">'
      + '<input type="checkbox" id="app-notify"' + (on ? ' checked' : '') + '> '
      + 'Desktop reminders (reading plan, verses due, prayer)</label>'
      + '<div class="tiny muted">'
      + (this.native()
        ? 'Uses desktop notifications through the app window.'
        : 'Asks the browser once; nothing is sent anywhere.')
      + ' Shown at most once a day per item.</div>';
  },

  wire() {
    const box = document.querySelector('#app-notify');
    if (box) box.onchange = async () => {
      const ok = await this.setEnabled(!!box.checked);
      box.checked = ok;
    };
  },
};
