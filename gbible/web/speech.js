const Speech = {
  on: false,
  rate: 1.0,
  voice: '',
  _watch: null,
  _mode: null,         // null until asked: 'server' or 'browser'
  _audio: null,        // fallback <audio> when Web Audio is not available
  _blob: null,         // its object URL, revoked once the verse is done
  _ctx: null,          // Web Audio context, unlocked by the click that started reading
  _sources: new Set(), // live buffer sources, stopped by stop()
  _playing: null,      // resolves the current _play() when stop() cuts in
  _abort: null,
  _seq: 0,             // bumped by stop(), so late replies are thrown away
  _pane: null,         // the pane currently being read aloud
  _lines: [],          // same items, trimmed, used so verse highlighting matches spoken text

  settingsKey: 'gbible:read-aloud-settings',
  _loadedSettings: false,
  _settings: null,
  _engine: 'auto',
  _localVoice: '',
  _browserVoice: '',

  defaults() {
    /* Auto is the default: use the installed voice when there is one, fall
     * back to the browser's own voice if it fails. Browser/local choice is here
     * because an app should not ask the user which one they want before the
     * content loads at all. */
    return { engine: 'auto', speed: this.rate, localVoice: '', browserVoice: '' };
  },

  loadSettings() {
    if (this._loadedSettings) return this._settings;
    let s = this.defaults();
    try {
      const raw = localStorage.getItem(this.settingsKey);
      if (raw) {
        const parsed = JSON.parse(raw);
        if (parsed && typeof parsed === 'object') {
          s = Object.assign(s, parsed);
        }
      }
    } catch (e) {}
    this._settings = s;
    this._loadedSettings = true;
    return s;
  },

  applySettings(s) {
    this._settings = s;
    this._loadedSettings = true;
    this.rate = Number(s.speed || 1);
    this._engine = s.engine || 'auto';
    this._localVoice = s.localVoice || '';
    this._browserVoice = s.browserVoice || '';
    try { localStorage.setItem(this.settingsKey, JSON.stringify(s)); } catch (e) {}
    /* The current mode should follow the selected engine -- auto/server/browser
     * -- instead of a stale choice from before the settings were saved. */
    if (this._engine === 'server') this._mode = 'server';
    else if (this._engine === 'browser') this._mode = 'browser';
    else this._mode = null;
  },

  async showSettings() {
    /* Fetch the voice choices before opening the dialog.  tts/status reports
     * available installed voices, and browser voices come from the browser. */
    let serverVoices = [];
    let serverVoice = '';
    let voiceAvailable = false;
    let voiceReason = '';
    try {
      const st = await api('tts/status');
      if (!st || st.ok === false) {
        voiceReason = (st && st.error) || 'Could not check the installed voice.';
      } else {
      serverVoices = st.voices || [];
      serverVoice = st.voice || '';
      voiceAvailable = !!(st && st.available);
      voiceReason = (st && st.reason) || '';
      }
    } catch (e) { voiceReason = 'Could not check the installed voice.'; }

    let browserVoices = [];
    try {
      if ('speechSynthesis' in window) {
        browserVoices = await new Promise(resolve => {
          const seen = () => resolve(speechSynthesis.getVoices() || []);
          const direct = speechSynthesis.getVoices() || [];
          if (direct.length) return resolve(direct);
          let tries = 0;
          const iv = setInterval(() => {
            tries += 1;
            const v = speechSynthesis.getVoices() || [];
            if (v.length || tries > 4) { clearInterval(iv); resolve(v); }
          }, 400);
        });
      }
    } catch (e) {}

    const s = this.loadSettings();
    const engOpts = [
      ['auto', 'Auto (installed voice first, browser if it fails)'],
      ['server', 'Installed local voice (recommended)'],
      ['browser', 'Computer / browser voice'],
    ];
    const localOpts = serverVoices.length
      ? serverVoices.map(v => [v, v])
      : [[serverVoice || '', serverVoice || 'Default']];
    const browserOpts = [''].concat(browserVoices.map(v => v.name));

    modal('Read aloud settings', '' +
      '<div class="st-body" style="margin-bottom:6px">Choose how the app reads aloud and how fast it speaks.</div>'
      + '<label class="st-lbl">Engine</label>'
      + '<select id="rs-engine">' + engOpts.map(o =>
          '<option value="' + esc(o[0]) + '"' + (o[0] === (s.engine || 'auto') ? ' selected' : '') + '>' + esc(o[1]) + '</option>'
        ).join('') + '</select>'

      + '<label class="st-lbl">Installed voice</label>'
      + '<select id="rs-local">' + localOpts.map(o =>
          '<option value="' + esc(o[0]) + '"' + (o[0] === (s.localVoice || localOpts[0][0]) ? ' selected' : '') + '>' + esc(o[1] || 'Default voice') + '</option>'
        ).join('') + '</select>'

      + '<label class="st-lbl">Computer / browser voice</label>'
      + '<select id="rs-browser">' + browserOpts.map(v =>
          '<option value="' + esc(v) + '"' + ((v || '') === (s.browserVoice || '') ? ' selected' : '') + '>' + esc(v || 'System default') + '</option>'
        ).join('') + '</select>'

      + '<label class="st-lbl">Speed: <span id="rs-val">' + (s.speed || 1) + 'x</span></label>'
      + '<input id="rs-speed" type="range" min="0.5" max="2" step="0.25" value="' + (s.speed || 1) + '">'
      + '<div class="tiny muted">Takes effect next read. 0.5x is half speed, 2x is double.</div>'
      + '<div style="margin-top:12px;padding-top:10px;border-top:1px solid var(--line)">'
      + '<button id="rs-install-voice" class="btn" ' + (voiceAvailable ? 'disabled' : '') + '>Install voice model</button>'
      + ' <span id="rs-install-status" class="tiny muted">' + (voiceAvailable ? 'Voice is installed.' : (voiceReason || 'Voice not installed.')) + '</span>'
      + '<div class="tiny muted" style="margin-top:4px">Needs an internet connection: installs Python packages and a ~300 MB voice model. Takes a few minutes.</div>'
      + '</div>',
      [{ label: 'Save', cls: 'primary', fn: () => {
        const settings = {
          engine: ($('#rs-engine')||{}).value || 'auto',
          speed: parseFloat(($('#rs-speed')||{}).value || '1'),
          localVoice: ($('#rs-local')||{}).value || '',
          browserVoice: ($('#rs-browser')||{}).value || '',
        };
        this.applySettings(settings);
        this.stop();
        closeModal();
      } },
      { label: 'Cancel', fn: () => {}, hidePrint: true }]);

    $('#rs-speed').oninput = () => $('#rs-val').textContent = $('#rs-speed').value + 'x';

    const installBtn = $('#rs-install-voice');
    if (installBtn && !voiceAvailable) {
      installBtn.onclick = async () => {
        installBtn.disabled = true;
        const statusEl = $('#rs-install-status');
        if (statusEl) statusEl.textContent = 'Starting install…';
        const r = await api('tts/install');
        if (!r || !r.ok || !r.job) {
          if (statusEl) statusEl.textContent = (r && r.error) || 'Could not start install.';
          installBtn.disabled = false;
          return;
        }
        const jid = r.job;
        let tries = 0;
        const poll = async () => {
          if (!statusEl || !statusEl.isConnected) return;   // dialog closed
          if (++tries > 300) {
            if (statusEl) statusEl.textContent = 'Install is taking too long. Check Transfers.';
            installBtn.disabled = false;
            return;
          }
          const j = await api('store/job', { job: jid });
          if (!j || j.ok === false) {
            if (statusEl) statusEl.textContent = (j && j.error) || 'Could not read the install job.';
            installBtn.disabled = false;
            return;
          }
          const job = j.job || {};
          if (statusEl) statusEl.textContent = job.message || 'Installing…';
          if (job.state === 'done') {
            if (statusEl) {
              statusEl.textContent = 'Voice installed successfully. Please close and reopen G-Bible for the new voice to take effect.';
            }
            installBtn.disabled = true;
            return;
          }
          if (job.state === 'error' || job.state === 'cancelled') {
            if (statusEl) statusEl.textContent = job.message || 'Install failed.';
            installBtn.disabled = false;
            return;
          }
          setTimeout(poll, 2000);
        };
        poll();
      };
    }
  },

  supported() {
    if ('speechSynthesis' in window || this._mode === 'server') return true;
    // The engine is read from storage before the settings dialog has been
    // opened.  A saved server voice must not be refused on this first click.
    try {
      const s = JSON.parse(localStorage.getItem(this.settingsKey) || '{}');
      if (s.engine === 'server') return true;
    } catch (e) { /* no saved settings */ }
    return false;
  },

  /* Ask once which voice to read with.  On a machine with nothing installed
   * this is the difference between offering a voice and promising one. */
  async _ask() {
    if (this._mode) return this._mode;
    try {
      const r = await api('tts/status');
      this._mode = (r && r.available) ? 'server' : 'browser';
    } catch (e) {
      this._mode = 'browser';
    }
    return this._mode;
  },

  _off() {
    this.on = false;
    $$('.pane-tools button.speaking').forEach(b => {
      b.classList.remove('speaking');
      b.textContent = '\u25B6\uFE0E';
    });
    this._clearMarks();
  },

  _clearMarks() {
    $$('.verse.speaking').forEach(el => el.classList.remove('speaking'));
    $$('.word.speaking').forEach(el => el.classList.remove('speaking'));
    $$('.pane.reading').forEach(el => el.classList.remove('reading'));
  },

  /* Mark the verse that is about to be spoken.  This is intentionally verse-level:
   * the model gives no word timestamps, so a finer highlight would be fake. The
   * verse number is the useful unit for a Bible reader anyway. */
  _markVerse(i) {
    this._clearMarks();
    const item = this._lines[i];
    if (!item || !this._paneEl) return;
    const spans = this._paneEl.querySelectorAll('.verse[data-k]');
    const el = Array.from(spans).find(v => v.dataset.k === item.key)
            || Array.from(spans).find(v => v.dataset.label === item.label);
    if (el) {
      el.classList.add('speaking');
      try { el.scrollIntoView({behavior: 'smooth', block: 'nearest'}); } catch (e) {}
    }
    $$('.pane.reading').forEach(el => el.classList.remove('reading'));
    if (this._paneEl) this._paneEl.classList.add('reading');
  },

  stop() {
    if ('speechSynthesis' in window) speechSynthesis.cancel();
    if (this._watch) { clearInterval(this._watch); this._watch = null; }
    // Anything still in flight is about a verse nobody will hear: bump the
    // sequence so its handler sees a stale run and drops it, abort the fetch,
    // and let a waiting _play() go rather than hang on an <audio> that is
    // about to have its source cleared.
    this._seq++;
    if (this._abort) { try { this._abort.abort(); } catch (e) {} this._abort = null; }
    // Cut off anything already sounding.  The finish handler ignores the
    // onended these stops produce, so _playing still resolves exactly once.
    this._sources.forEach(s => { try { s.onended = null; s.stop(); } catch (e) {} });
    this._sources.clear();
    if (this._playing) { const done = this._playing; this._playing = null; done(); }
    if (this._audio) { this._audio.pause(); this._audio.removeAttribute('src'); this._audio = null; }
    if (this._blob) { URL.revokeObjectURL(this._blob); this._blob = null; }
    this._off();
  },

  /* Speak the pane's own text.  The rendered HTML is not what gets read:
   * it would say "superscript one" and read Strong's numbers aloud. */
  async speak(pane, btn) {
    if (!this.supported()) { toast('This browser cannot read aloud.', 'warn'); return; }
    if (this.on) { this.stop(); return; }
    const c = pane._content;
    if (!c || !c.items || !c.items.length) { toast('Still loading.', 'warn'); return; }
    const units = c.items
      .map(it => ({ key: it.key, label: it.label, text: (it.text || '').trim() }))
      .filter(it => it.text);
    /* If the user clicked a verse to select it, start reading from there.
     * Otherwise start from the beginning of the chapter. */
    let startIdx = 0;
    if (pane.selectedVerse) {
      const found = units.findIndex(u => u.key === pane.selectedVerse.key);
      if (found >= 0) startIdx = found;
    }
    const parts = units.map(it => it.text);
    const st = this.loadSettings();
    this.rate = Number(st.speed || 1);
    this._engine = st.engine || 'auto';
    this._localVoice = st.localVoice || '';
    this._browserVoice = st.browserVoice || '';
    if (this._engine === 'server') this._mode = 'server';
    else if (this._engine === 'browser') this._mode = 'browser';
    else this._mode = null;
    if (!parts.length) { toast('Nothing to read here.', 'warn'); return; }
    this._pane = pane;
    // The speak entry point is handed the Workspace pane object, not a DOM element,
    // so this._pane cannot be searched as though it were an element.
    this._paneEl = (pane && pane.id) ? $('.pane[data-pane="' + pane.id + '"]') : null;
    this._lines = units;
    // Unlock Web Audio inside the click, before any await.  WebKitGTK refuses
    // a media element's play() once the click has been spent on an async fetch;
    // a context resumed here keeps the permission.
    if (this._engine !== 'browser') this._unlockAudio();
    if (await this._ask() === 'server') return this._playServer(parts.slice(startIdx), btn, startIdx);
    return this._playBrowser(parts.slice(startIdx), btn, startIdx);
  },

  /* ---------------------------------------------------------------- server
   *
   * One verse per request, with the next one asked for while this one plays.
   * The model is quicker than speech is -- a verse costs about a second of CPU
   * for two seconds of audio -- so overlapping the two is the difference
   * between a chapter reading straight through and a chapter interrupted by a
   * gap at every single verse.  `ahead` holds the promise, not the bytes, so
   * nothing is decoded until it is its turn.
   */
  async _playServer(parts, btn, startIdx = 0) {
    const seq = ++this._seq;
    const ctrl = new AbortController();
    this._abort = ctrl;
    this.on = true;
    if (btn) { btn.classList.add('speaking'); btn.textContent = '\u25A0'; }

    // A local-voice failure at any point hands the remaining text to the
    // browser voice, so the reader is never left in silence.
    let ahead;
    try {
      ahead = await this._fetch(parts[0], ctrl.signal);
    } catch (e) {
      if (seq !== this._seq) return;                    // stopped while loading
      this._browserFallback(parts, btn, startIdx, (e && e.message) || e);
      return;
    }

    let i = 0;
    let fallback = false;
    try {
      while (this.on && seq === this._seq && i < parts.length) {
        const at = i;
        let blob = ahead ? await ahead : await this._fetch(parts[at], ctrl.signal);
        ahead = null;
        // A failed prefetch resolves to null; re-read this verse locally rather
        // than handing null to the audio player.
        if (!blob) blob = await this._fetch(parts[at], ctrl.signal);
        this._markVerse(at + startIdx);
        if (at + 1 < parts.length) {
          ahead = this._fetch(parts[at + 1], ctrl.signal).catch(() => null);
        }
        await this._play(blob);
        i = at + 1;
      }
    } catch (e) {
      if (seq !== this._seq) return;
      // A failure mid-chapter must not leave the reader in silence. Everything
      // still unread goes to the browser voice, not just a failure on verse 1.
      if (this.on && e && e.name !== 'AbortError' && i < parts.length) {
        fallback = true;
        this._browserFallback(parts.slice(i), btn, startIdx + i,
                              (e && e.message) || e);
        return;
      }
      toast('Read aloud stopped: ' + (e.message || e), 'warn');
    } finally {
      if (seq === this._seq && !fallback) this._off();
    }
  },

  /* One verse, as a WAV. The chosen local voice is sent when one is set. */
  async _fetch(text, signal) {
    const r = await fetch('/tts', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-GBible-CSRF-Token': CSRF_TOKEN,
      },
      body: JSON.stringify({ text, speed: this.rate, voice: this._localVoice }),
      signal: signal,
    });
    if (!r.ok) {
      let why = 'HTTP ' + r.status;
      try { const j = await r.json(); if (j && j.error) why = j.error; } catch (e) {}
      throw new Error(why);
    }
    return await r.blob();
  },

  /* WebKitGTK refuses an <audio>.play() once the user gesture has been spent
   * waiting for the WAV fetch.  The click still armed the button, so it looked
   * as if the voice had simply gone silent.  Web Audio is not gated that way:
   * a context resumed inside the click can decode and play the WAV afterwards. */
  _unlockAudio() {
    if (this._ctx) {
      if (this._ctx.state === 'suspended') this._ctx.resume().catch(() => {});
      return this._ctx;
    }
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return null;
    try {
      this._ctx = new AC();
      if (this._ctx.state === 'suspended') this._ctx.resume().catch(() => {});
    } catch (e) { this._ctx = null; }
    return this._ctx;
  },

  /* Play one WAV, resolving when it ends.  stop() resolves it early by calling
   * the finish handler and stopping the source, so no verse waits for an
   * `ended` that will never arrive. */
  async _play(blob) {
    const seq = this._seq;
    const ctx = this._ctx;
    if (ctx) {
      try {
        if (ctx.state === 'suspended') await ctx.resume();
        const data = await blob.arrayBuffer();
        if (seq !== this._seq || !this.on) return;   // stopped while fetching
        const buffer = await ctx.decodeAudioData(data);
        if (seq !== this._seq || !this.on) return;   // stopped while decoding
        return await new Promise((resolve, reject) => {
          const src = ctx.createBufferSource();
          src.buffer = buffer;
          src.connect(ctx.destination);
          let ended = false;
          const finish = (err) => {
            if (ended) return;
            ended = true;
            this._sources.delete(src);
            if (this._playing === finish) this._playing = null;
            if (err) reject(err); else resolve();
          };
          // stop() calls this with no argument: a verse cut short ends here.
          this._playing = finish;
          src.onended = () => finish();
          this._sources.add(src);
          try { src.start(); } catch (e) { finish(e); }
        });
      } catch (e) {
        if (seq !== this._seq || !this.on) return;
        // A WAV always decodes; if this engine cannot, use the old path rather
        // than losing the voice completely.
      }
    }
    return this._playElement(blob);
  },

  _playElement(blob) {
    return new Promise((resolve, reject) => {
      const a = this._audio || (this._audio = new Audio());
      let ended = false;
      const finish = (err) => {
        if (ended) return;
        ended = true;
        if (this._playing === finish) this._playing = null;
        if (err) reject(err); else resolve();
      };
      this._playing = finish;
      if (this._blob) URL.revokeObjectURL(this._blob);
      this._blob = URL.createObjectURL(blob);
      a.onended = () => finish();
      a.onerror = () => finish(new Error('the audio would not play'));
      a.src = this._blob;
      a.play().catch(e => finish(e));
    });
  },

  /* Hand the remaining text to the browser voice, but only when it can
   * actually speak. An early return here must still reset the UI state —
   * otherwise the pane stays marked as reading with a stop button. */
  _browserFallback(parts, btn, startIdx, reason) {
    if (!('speechSynthesis' in window)) {
      this._off();
      toast('The browser cannot read aloud here. '
            + 'Install the read-aloud voice in Settings.', 'warn');
      return;
    }
    const voices = speechSynthesis.getVoices ? speechSynthesis.getVoices() : [];
    if (!voices.length) {
      this._off();
      toast('No browser voice is available. '
            + 'Install the read-aloud voice in Settings.', 'warn');
      return;
    }
    this._mode = 'browser';
    toast('Falling back to the browser voice: ' + (reason || 'local voice failed'),
          'warn');
    this._playBrowser(parts, btn, startIdx);
  },

  /* --------------------------------------------------------------- browser
   *
   * The browser's own engine, used when the voice is not installed.  One
   * utterance per item: a whole chapter in one utterance is cut off by the
   * engine, and this way stopping takes effect between verses.
   */
  _playBrowser(parts, btn, startIdx = 0) {
    if (!('speechSynthesis' in window)) {
      toast('This browser cannot read aloud.', 'warn');
      return;
    }
    /* Without any voices this used to fail silently: the utterance errored on
     * the first word, the pane just sat there, and the button looked armed
     * with no reason given. Say so instead. */
    const voices = speechSynthesis.getVoices ? speechSynthesis.getVoices() : [];
    if (!voices.length) {
      this._off();
      toast('No speech voices are available on this computer. '
            + 'Install the read-aloud voice in Settings, or a system voice.',
            'warn');
      return;
    }
    this.on = true;
    if (btn) { btn.classList.add('speaking'); btn.textContent = '\u25A0'; }
    speechSynthesis.cancel();
    const seq = this._seq;
    let i = 0;
    let busy = false;   // an utterance is starting or still playing
    const next = () => {
      if (busy || seq !== this._seq || !this.on || i >= parts.length) {
        if (!busy && (seq !== this._seq || !this.on || i >= parts.length)) this.stop();
        return;
      }
      this._markVerse(i + startIdx);
      const u = new SpeechSynthesisUtterance(parts[i++]);
      u.rate = this.rate;
      if (this._browserVoice) {
        const voices = speechSynthesis && speechSynthesis.getVoices ? speechSynthesis.getVoices() : [];
        const v = voices.find(x => x.name === this._browserVoice);
        if (v) u.voice = v;
      }
      busy = true;
      // Keep `busy` set through the 120 ms pause: the watchdog would
      // otherwise advance once in the gap and the timer would advance again.
      u.onend = () => { setTimeout(() => { busy = false; next(); }, 120); };
      u.onerror = () => { busy = false; this.stop(); };
      speechSynthesis.speak(u);
    };
    next();
    this._watch = setInterval(() => {
      if (!busy && !speechSynthesis.speaking && !speechSynthesis.pending) next();
    }, 1000);
  },
};
