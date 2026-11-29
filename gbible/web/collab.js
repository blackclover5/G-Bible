/* Shared-folder collaboration panel, shown inside the Sync screen.
 * It uses exactly the same sync engine; this is a second target polled every
 * ten seconds for two installs that share a folder. Deletes are never applied.
 */
const SharedFolder = {
  timer: null,
  _visibilityWired: false,

  panel() {
    return '<details class="sync-extra"><summary>'+'Shared study folder — Live sync through a folder both installs can see'+'</summary><div class="dash-card" id="collab-panel">'
      + '<div class="dash-h">Shared study folder</div>'
      + '<div class="st-body">Two installs can use the same folder. Each one '
      + 'merges the other’s notes, highlights, plans and layouts into its own '
      + 'library within about ten seconds. Deletions are never applied.</div>'
      + '<div id="collab-fields" style="display:flex;gap:6px;flex-wrap:wrap;margin:8px 0">'
      + '<input id="cf-folder" placeholder="/full/path/to/shared/folder" style="flex:1;min-width:260px">'
      + '<button class="btn primary" id="cf-enable">Enable</button>'
      + '<button class="btn" id="cf-disable">Disable</button>'
      + '<button class="btn" id="cf-sync">Sync now</button></div>'
      + '<div id="cf-note" class="tiny muted"></div></div></details>';
  },

  async wire(host) {
    const root = host || document;
    const note = root.querySelector('#cf-note');
    if (!note) return;
    const s = await api('collab/status');
    const on = !!(s && s.enabled);
    root.querySelector('#cf-folder').value = (s && s.folder) || '';
    root.querySelector('#cf-disable').disabled = !on;
    root.querySelector('#cf-sync').disabled = !on;
    note.textContent = on
      ? 'Enabled · last sync ' + new Date((s.last_sync || 0) * 1000).toLocaleString()
        + ' · device ' + (s.device || '')
      : 'Off — choose a folder, then Enable.';
    root.querySelector('#cf-enable').onclick = async () => {
      const r = await api('collab/configure', {
        folder: root.querySelector('#cf-folder').value.trim(), enabled: 1 });
      if (!r || r.ok === false) { note.textContent = (r && r.error) || 'Could not enable.'; return; }
      toast('Shared folder set.');
      await this.start();
      Sync.load();
    };
    root.querySelector('#cf-disable').onclick = async () => {
      const r = await api('collab/configure', { enabled: 0 });
      if (r && r.ok !== false) { this.stop(); toast('Collaboration off.'); Sync.load(); }
    };
    root.querySelector('#cf-sync').onclick = async () => {
      note.textContent = 'Merging…';
      const r = await api('collab/sync');
      if (!r || r.ok === false) { note.textContent = (r && r.error) || 'Could not merge.'; return; }
      note.textContent = 'Merged ' + (r.merged || 0) + ' records, applied '
        + (r.applied || 0) + ', conflicts ' + (r.conflict || 0) + '.';
      if (typeof App !== 'undefined') await App.loadLibrary();
    };
  },

  async poll() {
    const r = await api('collab/sync');
    if (r && r.ok && (r.applied || r.merged)) {
      toast('Shared study: ' + ((r.merged || 0) + (r.applied || 0)) + ' records updated.');
      if (typeof App !== 'undefined') await App.loadLibrary();
    }
  },

  async start() {
    const s = await api('collab/status');
    if (!s || !s.enabled) { this.stop(); return; }
    if (this.timer) return;
    this.timer = setInterval(() => this.poll(), 10000);
    setTimeout(() => this.poll(), 2000);
    if (!this._visibilityWired) {
      document.addEventListener('visibilitychange', () => {
        if (!document.hidden) this.poll();
      });
      this._visibilityWired = true;
    }
  },

  stop() {
    if (this.timer) { clearInterval(this.timer); this.timer = null; }
  },
};
