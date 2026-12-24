/* Register an HTTPS audio manifest so its recordings play in the reader.
 * G-Bible bundles no audio and claims no licence over the source; the
 * manifest must state one. */
const StreamingAudio = {
  async open() {
    modal('Streaming audio', '<div class="st-loading">Loading…</div>',
      [{ label: 'All audio sources', cls: 'btn', close: false,
         fn: () => AudioSources.open() },
       { label: 'Close', cls: 'btn' }]);
    const r = await api('audio/stream/list');
    const items = (r && r.items) || [];
    const body = '<div class="st-body">Add an audio Bible by pointing to a JSON '
      + 'manifest you trust. The manifest lists references and https audio URLs '
      + 'and states its licence. Nothing is copied to this computer.</div>'
      + '<div style="display:flex;gap:6px;flex-wrap:wrap;margin:8px 0">'
      + '<input type="url" id="sa-manifest" placeholder="https://…/manifest.json" style="flex:1;min-width:260px">'
      + '<button class="btn" id="sa-preview">Check</button></div>'
      + '<div id="sa-fields" style="display:grid;gap:4px;margin:8px 0">'
      + '<input id="sa-name" placeholder="Name (optional)">'
      + '<input id="sa-license" placeholder="Licence (optional if in manifest)">'
      + '<input id="sa-author" placeholder="Author / source (optional)">'
      + '<button class="btn primary" id="sa-add">Add to library</button></div>'
      + '<div id="sa-note" class="tiny muted"></div>'
      + (items.length ? '<div style="margin-top:12px"><b>Registered:</b>'
        + items.map(x => '<div class="src-row" data-id="' + esc(x.id) + '">'
          + esc(x.name) + ' <span class="muted">' + esc(x.license)
          + ' · ' + esc(x.entries) + ' tracks</span> '
          + '<button class="btn tiny" data-remove="' + esc(x.id) + '">remove</button></div>').join('')
        + '</div>' : '');
    $('#modal-body').innerHTML = body;
    const note = $('#sa-note'), fields = $('#sa-fields');
    const manifest = $('#sa-manifest');
    const url = () => (manifest.value || '').trim();
    $('#sa-preview').onclick = async () => {
      const p = await api('audio/stream/preview', { manifest: url() });
      if (!p || p.ok === false) {
        note.textContent = messageText((p && p.error) || 'Could not read that manifest.');
        fields.style.display = 'none';
        return;
      }
      note.textContent = p.name + ' · ' + p.entries + ' tracks'
        + (p.license ? ' · ' + p.license : '') + ' · e.g. ' + (p.sample || []).join(', ');
      if (p.name) $('#sa-name').value = p.name;
      if (p.license) $('#sa-license').value = p.license;
      if (p.author) $('#sa-author').value = p.author;
      fields.style.display = 'grid';
    };
    $('#sa-add').onclick = async () => {
      const a = await api('audio/stream/register', {
        manifest: url(), name: $('#sa-name').value.trim(),
        license: $('#sa-license').value.trim(), author: $('#sa-author').value.trim() });
      if (!a || a.ok === false) { note.textContent = messageText((a && a.error) || 'Could not add.'); return; }
      toast(a.name + ' added: ' + a.entries + ' tracks.');
      closeModal();
      await App.loadWorkspace();
    };
    $$('#modal-body button[data-remove]').forEach(b => b.onclick = async () => {
      if (!await askYes('Remove this streaming audio module? No files are deleted.')) return;
      const a = await api('audio/stream/remove', { id: b.dataset.remove });
      if (a && a.ok !== false) { toast('Removed.'); StreamingAudio.open(); }
      else toast(messageText((a && a.error) || 'Could not remove.'), 'err');
    });
  },
};
