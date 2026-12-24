/* Register a folder of audio recordings you already own.
 * The backend scans it, reads any cue files beside the recordings, and adds
 * an Audio resource that plays with verse following. Files stay where they are.
 */
const LocalAudio = {
  async open() {
    modal('Local audio', '<div class="st-loading">Loading…</div>',
      [{ label: 'All audio sources', cls: 'btn', close: false,
         fn: () => AudioSources.open() },
       { label: 'Close', cls: 'btn' }]);
    const r = await api('audio/local/list');
    const items = (r && r.items) || [];
    $('#modal-body').innerHTML = '<div class="st-body">Point G-Bible at a folder '
      + 'of audio files you already have. Nothing is copied or uploaded. A cue '
      + 'file (.vtt, .srt or .json) beside a recording gives verse following.</div>'
      + '<div style="display:grid;gap:5px;margin:8px 0">'
      + '<input id="la-folder" placeholder="/full/path/to/audio/folder">'
      + '<input id="la-name" placeholder="Name (optional)">'
      + '<input id="la-license" placeholder="Licence, or Personal copy">'
      + '<input id="la-author" placeholder="Author / source (optional)">'
      + '<div style="display:flex;gap:6px"><button class="btn" id="la-scan">Scan folder</button>'
      + '<button class="btn primary" id="la-add">Register</button></div></div>'
      + '<div id="la-note" class="tiny muted"></div>'
      + (items.length ? '<div style="margin-top:10px"><b>Registered folders:</b>'
        + items.map(x => '<div class="src-row">' + esc(x.name)
          + ' <span class="muted">' + esc(x.license) + ' · ' + esc(x.entries)
          + ' files</span> <button class="btn tiny" data-remove="' + esc(x.id)
          + '">remove</button></div>').join('') + '</div>' : '');
    const note = $('#la-note');
    const folder = () => ($('#la-folder').value || '').trim();
    $('#la-scan').onclick = async () => {
      const s = await api('audio/scan', { folder: folder() });
      if (!s || s.ok === false) { note.textContent = (s && s.error) || 'Could not scan.'; return; }
      note.textContent = (s.files || []).length + ' audio file(s) found'
        + (s.with_reference ? ' · ' + s.with_reference + ' with a reference' : '');
    };
    $('#la-add').onclick = async () => {
      const a = await api('audio/register', {
        folder: folder(), name: $('#la-name').value.trim(),
        license: $('#la-license').value.trim(), author: $('#la-author').value.trim() });
      if (!a || a.ok === false) { note.textContent = (a && a.error) || 'Could not register.'; return; }
      toast(a.name + ' registered: ' + a.files + ' files.');
      closeModal();
      await App.loadWorkspace();
    };
    $$('#modal-body button[data-remove]').forEach(b => b.onclick = async () => {
      if (!await askYes('Remove this audio resource? The files stay on disk.')) return;
      const a = await api('audio/remove', { id: b.dataset.remove });
      if (a && a.ok !== false) { toast('Removed.'); LocalAudio.open(); }
      else toast((a && a.error) || 'Could not remove.', 'err');
    });
  },
};
