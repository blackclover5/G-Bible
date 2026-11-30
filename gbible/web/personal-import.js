/* One-time migration panel inside Sync: bring notes and highlights across
 * from another Bible app via the documented JSON/CSV interchange. */
const PersonalImport = {
  panel() {
    return '<details class="sync-extra"><summary>'+'Import personal data — Bring notes and highlights across from another Bible app'+'</summary><div class="dash-card" id="personal-panel">'
      + '<div class="dash-h">Import personal data from another app</div>'
      + '<div class="st-body">Sync only moves data between G-Bible installs. '
      + 'To leave another Bible app, export its notes as the small JSON shape '
      + 'documented in the wiki, or as CSV, and paste it here. Rows whose '
      + 'reference is not installed are reported, not silently dropped. '
      + 'Download the sample to see the exact columns and an example row.</div>'
      + '<button class="btn" id="pi-sample" style="margin:8px 0">Download sample CSV</button>'
      + '<textarea id="pi-data" aria-label="Interchange JSON or CSV" placeholder="{&quot;format&quot;:&quot;gbible-personal/1&quot;,&quot;items&quot;:[…]}" '
      + 'style="width:100%;min-height:110px;margin:8px 0"></textarea>'
      + '<button class="btn primary" id="pi-run">Import</button>'
      + '<div id="pi-note" class="tiny muted" style="margin-top:6px"></div></div></details>';
  },

  wire(host) {
    const root = host || document;
    const note = root.querySelector('#pi-note');
    if (!note) return;
    const sample = root.querySelector('#pi-sample');
    if (sample) sample.onclick = () => {
      const csv = 'kind,ref,title,body,label,color,quote,note\n'
        + 'note,John 3:16,Love,"God loved the world",-study,,,\n'
        + 'highlight,John 3:16,,"",,yellow,so loved,""\n';
      const url = URL.createObjectURL(new Blob([csv], { type: 'text/csv' }));
      const a = document.createElement('a');
      a.href = url; a.download = 'gbible-import-sample.csv';
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      note.textContent = 'Sample downloaded. Fill in your own rows and paste the file contents above.';
    };
    root.querySelector('#pi-run').onclick = async () => {
      const data = (root.querySelector('#pi-data').value || '').trim();
      if (!data) { note.textContent = 'Paste data first.'; return; }
      note.textContent = 'Importing…';
      const r = await api('personal/import', { data });
      if (!r || r.ok === false) { note.textContent = (r && r.error) || 'Import failed.'; return; }
      const n = r.imported || {};
      note.textContent = 'Imported ' + (n.note || 0) + ' note(s) and '
        + (n.highlight || 0) + ' highlight(s).'
        + (r.total_skipped ? ' ' + r.total_skipped + ' row(s) skipped.' : '');
      toast('Personal study data imported.');
    };
  },
};
