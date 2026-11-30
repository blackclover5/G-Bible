/* One doorway for every kind of recording G-Bible can play.
 *
 * Streaming audio points at an HTTPS manifest you trust; local audio registers
 * files that are already on this computer. Both keep their own dialog, and
 * each has a button back here, so neither source owns the other.
 */
const AudioSources = {
  open() {
    const card = (label, detail, button) =>
      '<div class="dash-card" style="margin:8px 0">'
      + '<div class="dash-h">' + esc(label) + '</div>'
      + '<div class="st-body">' + esc(detail) + '</div>'
      + button + '</div>';
    modal('Audio sources',
      '<div class="st-body">Choose where the recordings live. No audio files '
      + 'are copied into G-Bible either way.</div>'
      + card('Streaming audio',
             'Point to a JSON manifest of HTTPS audio URLs you trust, with its '
             + 'licence stated. Nothing is downloaded or hosted here.',
             '<button class="btn primary" id="as-stream" style="margin-top:8px">'
             + 'Streaming audio</button>')
      + card('Local audio',
             'Register a folder of files you already own. Cue files beside '
             + 'them give verse following.',
             '<button class="btn primary" id="as-local" style="margin-top:8px">'
             + 'Local audio</button>'),
      [{ label: 'Close', cls: 'btn' }]);
    // Modal bodies are injected after boot, so the translation pass must run
    // again for any data-i18n markup they contain.
    if (typeof I18n !== 'undefined') I18n.apply();
    $('#as-stream').onclick = () => StreamingAudio.open();
    $('#as-local').onclick = () => LocalAudio.open();
  },
};
