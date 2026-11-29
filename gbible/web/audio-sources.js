/* One doorway for every kind of recording G-Bible can play.
 *
 * Streaming audio points at an HTTPS manifest you trust; local audio registers
 * files that are already on this computer. Both keep their own dialog, and
 * each has a button back here, so neither source owns the other.
 */
const AudioSources = {
  open() {
    const card = (id, title, detail) =>
      '<div class="dash-card" style="margin:8px 0">'
      + '<div class="dash-h">' + esc(title) + '</div>'
      + '<div class="st-body">' + esc(detail) + '</div>'
      + '<button class="btn primary" id="' + id + '" style="margin-top:8px">'
      + esc(title) + '</button></div>';
    modal('Audio sources',
      '<div class="st-body">Choose where the recordings live. Nothing is '
      + 'copied into G-Bible either way.</div>'
      + card('as-stream', 'Streaming audio',
             'Point to a JSON manifest of HTTPS audio URLs you trust, with its '
             + 'licence stated. Nothing is downloaded or hosted here.')
      + card('as-local', 'Local audio',
             'Register a folder of files you already own. Cue files beside '
             + 'them give verse following.'),
      [{ label: 'Close', cls: 'btn' }]);
    $('#as-stream').onclick = () => StreamingAudio.open();
    $('#as-local').onclick = () => LocalAudio.open();
  },
};
