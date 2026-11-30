/* Study pack panel inside Sync: a selective, portable handoff to another
 * install. Import gives fresh ids so nothing is overwritten. */
const CommunityPacks = {
  panel() {
    return '<details class="sync-extra"><summary>'+'Study pack — Share a selection of notes with another install'+'</summary><div class="dash-card" id="pack-panel">'
      + '<div class="dash-h">Study pack — share a selection</div>'
      + '<div class="st-body">Export chosen notes with their passage lists, '
      + 'prayer templates, canvases and clippings as a JSON file. Importing a '
      + 'pack creates fresh copies; it never overwrites what you have.</div>'
      + '<div id="pack-notes" style="margin:8px 0;max-height:160px;overflow:auto"></div>'
      + '<div style="display:flex;gap:6px;flex-wrap:wrap">'
      + '<input id="cp-name" aria-label="Study pack name" placeholder="Pack name (optional)">'
      + '<button class="btn primary" id="cp-export">Export pack</button></div>'
      + '<div style="margin-top:10px"><b>Import</b>'
      + '<textarea id="cp-json" aria-label="Study pack JSON" placeholder="Paste pack JSON here" style="width:100%;min-height:80px"></textarea>'
      + '<button class="btn" id="cp-import" style="margin-top:6px">Import pack</button></div>'
      + '<div id="cp-note" class="tiny muted"></div></div></details>';
  },

  async wire(host) {
    const root = host || document;
    const note = root.querySelector('#cp-note');
    if (!note) return;
    const r = await api('notes/list', { limit: 12 });
    const notes = (r && r.notes) || [];
    const list = root.querySelector('#pack-notes');
    list.innerHTML = notes.length ? notes.map(n =>
      '<label class="st-lbl" style="display:flex;gap:6px">'
      + '<input type="checkbox" class="cp-note" value="' + esc(n.id) + '"> '
      + esc(n.title || n.body || n.id) + '</label>').join('')
      : '<span class="tiny muted">No notes to export yet.</span>';
    root.querySelector('#cp-export').onclick = async () => {
      const ids = [...list.querySelectorAll('.cp-note:checked')]
        .map(x => x.value).join(',');
      const p = await api('community/pack', {
        action: 'export', ids, name: root.querySelector('#cp-name').value.trim() });
      if (!p || p.ok === false) { note.textContent = (p && p.error) || 'Could not export.'; return; }
      const blob = new Blob([p.text], { type: 'application/json' });
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob); a.download = p.filename;
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
      note.textContent = 'Exported ' + JSON.stringify(p.counts || {});
    };
    root.querySelector('#cp-import').onclick = async () => {
      const text = (root.querySelector('#cp-json').value || '').trim();
      if (!text) { note.textContent = 'Paste a pack first.'; return; }
      const p = await api('community/pack', { action: 'import', pack: text });
      if (!p || p.ok === false) { note.textContent = (p && p.error) || 'Could not import.'; return; }
      const report = {};
      for (const k of ['notes', 'passage_lists', 'prayer_templates',
                       'canvases', 'clippings', 'conflicts']) {
        if (p[k]) report[k] = p[k];
      }
      note.textContent = 'Imported ' + JSON.stringify(report);
      toast('Study pack imported.');
    };
  },
};
