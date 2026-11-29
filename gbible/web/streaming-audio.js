/* Register an HTTPS audio manifest so its recordings play in the reader.
 * G-Bible bundles no audio and claims no licence over the source; the
 * manifest must state one. */
const StreamingAudio = {
  async open() {
    modal('Streaming audio', '<div class="st-loading">Loading…</div>',
      [{ label: 'Close', cls: 'btn' }]);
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
      + '<div style="margin-top:14px;border-top:1px solid var(--line-2);padding-top:10px">'
      + '<b>Find freely licensed recordings</b>'
      + '<div class="tiny muted">Searches Wikimedia Commons and shows only '
      + 'items whose licence it declares. A whole-book recording has no verse '
      + 'timings unless the source supplies them.</div>'
      + '<div style="display:flex;gap:6px;margin:6px 0">'
      + '<input type="search" id="sa-catalogue-q" placeholder="e.g. KJV Luke" style="flex:1">'
      + '<button class="btn" id="sa-catalogue-go">Find</button></div>'
      + '<div id="sa-catalogue-out"></div></div>'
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
    const catalogue = $('#sa-catalogue-out');
    const searchCatalogue = async () => {
      const term = ($('#sa-catalogue-q').value || '').trim();
      if (term.length < 2) { catalogue.textContent = 'Type at least two letters.'; return; }
      catalogue.innerHTML = '<div class="st-loading tiny">Searching Commons…</div>';
      const c = await api('audio/catalogue', { q: term, limit: 20 });
      if (!c || c.ok === false || !c.items || !c.items.length) {
        catalogue.textContent = messageText((c && c.error) || 'No freely licensed recordings found.');
        return;
      }
      catalogue.innerHTML = '';
      c.items.forEach(item => {
        const row = el('div', 'src-row');
        row.innerHTML = '<b>' + esc(item.title.slice(0, 90)) + '</b>'
          + '<span class="muted">' + esc(item.license)
          + (item.author ? ' · ' + esc(item.author.slice(0, 60)) : '')
          + ' · ' + esc(item.ref) + '</span>'
          + '<button class="btn tiny" data-add>Add</button>';
        row.querySelector('[data-add]').onclick = async () => {
          const a = await api('audio/stream/add', {
            url: item.url, ref: item.ref, name: item.title,
            license: item.license, author: item.author });
          if (!a || a.ok === false) { toast(messageText((a && a.error) || 'Could not add.'), 'err'); return; }
          toast(a.name + ' added. Keep its licence in view when you cite it.');
          StreamingAudio.open();
        };
        catalogue.appendChild(row);
      });
    };
    $('#sa-catalogue-go').onclick = searchCatalogue;
    $('#sa-catalogue-q').onkeydown = (e) => {
      if (e.key === 'Enter') { e.preventDefault(); searchCatalogue(); }
    };
    $$('#modal-body button[data-remove]').forEach(b => b.onclick = async () => {
      if (!confirm('Remove this streaming audio module? No files are deleted.')) return;
      const a = await api('audio/stream/remove', { id: b.dataset.remove });
      if (a && a.ok !== false) { toast('Removed.'); StreamingAudio.open(); }
      else toast(messageText((a && a.error) || 'Could not remove.'), 'err');
    });
  },
};
