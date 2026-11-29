/* Type 'agape' or 'shlvm', pick the original word.

The suggestions come from the reader's own library through `original/suggest`;
nothing is downloaded and no keyboard layout is required.
*/
const OriginalWords = {
  open() {
    modal('Original word', '<div class="st-body">Type the word as it sounds in '
      + 'Latin letters. Suggestions are the Greek and Hebrew spellings actually '
      + 'present in your library.</div>'
      + '<div style="display:flex;gap:6px;margin:8px 0">'
      + '<input type="search" id="ow-q" placeholder="agape, logos, shlvm…" style="flex:1">'
      + '</div><div id="ow-out" class="tiny muted">Type at least two letters.</div>',
      [{ label: 'Close', cls: 'btn' }]);
    const box = document.querySelector('#ow-q');
    if (!box) return;
    let timer = 0;
    const run = async () => {
      const q = (box.value || '').trim();
      const out = document.querySelector('#ow-out');
      if (!out) return;
      if (q.length < 2) { out.innerHTML = 'Type at least two letters.'; return; }
      out.innerHTML = '<div class="st-loading tiny">looking…</div>';
      const r = await api('original/suggest', { q, limit: 20 });
      if (!r || r.ok === false || !r.matches || !r.matches.length) {
        out.innerHTML = 'No matching original word in this library.';
        return;
      }
      out.innerHTML = '';
      r.matches.forEach(m => {
        const row = el('div', 'src-row');
        row.innerHTML = '<b style="font-size:16px">' + esc(m.word) + '</b>'
          + '<span class="muted">' + esc(m.transliteration)
          + (m.script ? ' · ' + esc(m.script) : '') + '</span>';
        row.onclick = () => {
          const sq = document.querySelector('#sq');
          if (sq) {
            sq.value = (sq.value || '').trim() ? sq.value.trim() + ' ' + m.word : m.word;
            sq.focus();
          }
          closeModal();
          App.show('search');
          Search.go();
        };
        out.appendChild(row);
      });
    };
    box.oninput = () => { clearTimeout(timer); timer = setTimeout(run, 220); };
    box.onkeydown = (e) => { if (e.key === 'Enter') { clearTimeout(timer); run(); } };
    setTimeout(() => box.focus(), 40);
  },
};
