if (!window.radioTracks?.length) {
  window.onload = null;
  document.body.textContent = window.radioTracks ? 'No tracks in this playlist.' : 'Playlist unavailable. Reopen Radio to retry.';
}

// Compatibility for file URLs and for browsers without a working AudioContext.
// The original Radio code owns the playlist, effect selection and canvas.
window.addEventListener('load', () => {
  if (!radio) return;
  const audio = radio.player;
  const playlist = document.getElementById('playlist');
  const button = document.getElementById('btnPlay');
  let pending;
  let direct;

  function reset() {
    document.getElementById('message')?.remove();
    button.textContent = 'Play';
  }

  function playbackError(error) {
    if (error?.name === 'AbortError') return;
    audio.pause();
    clearBusy();
    reset();
    const message = document.createElement('span');
    message.id = 'message';
    message.setAttribute('role', 'status');
    message.style.color = 'white';
    message.textContent = 'Unable to play this file. Try another track.';
    button.before(message);
  }

  function stopDirect() {
    if (!direct) return;
    direct.pause();
    direct.removeAttribute('src');
    direct.load();
    direct = null;
  }

  // An element already routed through Web Audio cannot switch back to plain
  // file playback without risking silence. Use a separate player in this case.
  function useDirectPlayback() {
    direct = new Audio();
    direct.preload = 'none';
    direct.src = audio.src;
    direct.onended = reset;
  }

  function prepare() {
    stopDirect();
    reset();
    if (location.protocol !== 'file:') return;
    // Resolve just the selected MP3 from its local copy. A late response for
    // an earlier selection must never replace the current song.
    pending?.remove();
    const script = document.createElement('script');
    const file = radio.playlist[playlist.selectedIndex].src.split('/').pop();
    script.src = 'radio-file/offline/' + file.replace(/\.mp3$/i, '.js');
    pending = script;
    button.disabled = true;
    script.onload = script.onerror = () => {
      script.remove();
      if (pending !== script) return;
      pending = null;
      if (script.audio) audio.src = script.audio;
      else useDirectPlayback();
      button.disabled = false;
    };
    document.head.append(script);
  }

  // Keep the controls visible until the media clock actually starts.
  const panel = document.getElementById('pause');
  function buffering() {
    if (audio.paused || audio.readyState >= HTMLMediaElement.HAVE_FUTURE_DATA) return;
    panel.style.display = 'flex';
    button.textContent = 'Cancel';
    button.setAttribute('aria-busy', 'true');
  }
  function clearBusy() {
    button.removeAttribute('aria-busy');
    button.textContent = 'Play';
    if (!audio.paused && !direct) panel.style.display = 'none';
  }
  audio.addEventListener('play', buffering);
  audio.addEventListener('waiting', buffering);
  audio.addEventListener('playing', clearBusy);
  audio.addEventListener('pause', clearBusy);
  function primeTrack() {
    if (location.protocol !== 'file:' && !document.hidden && !navigator.connection?.saveData &&
        audio.paused && !audio.error && !audio.readyState) audio.preload = 'metadata';
  }
  // Do not fetch a track for frames closed immediately after opening.
  const warmup = setTimeout(primeTrack, 100);
  playlist.addEventListener('change', () => {
    clearTimeout(warmup);
    primeTrack();
    clearBusy();
    prepare();
  });
  prepare();
  audio.addEventListener('error', playbackError);

  button.addEventListener(
    'click',
    (event) => {
      reset();
      if (audio.error) audio.load();
      if (!direct && !radio.canPlay) {
        try {
          radio.init();
          radio.canPlay = true;
        } catch {
          radio.audioContext?.close();
          useDirectPlayback();
        }
      }
      if (!direct && button.hasAttribute('aria-busy')) {
        event.stopImmediatePropagation();
        audio.pause();
        clearBusy();
        return;
      }
      if (!direct) return; // Continue into the original Play handler.
      event.stopImmediatePropagation();
      if (!direct.paused) return direct.pause();
      const track = direct;
      track.play().then(
        () => {
          if (direct === track && !track.paused) button.textContent = 'Pause';
        },
        (error) => {
          if (direct === track) playbackError(error);
        },
      );
    },
    true,
  );

  document.addEventListener('keydown', (event) => {
    if (audio.paused || ![' ', 'Enter'].includes(event.key)) return;
    event.preventDefault();
    if (!event.repeat) audio.pause();
  });
  window.addEventListener('pagehide', (event) => {
    if (event.persisted) return;
    clearTimeout(warmup);
    pending?.remove();
    pending = null;
    stopDirect();
    audio.removeEventListener('error', playbackError);
    audio.pause();
    audio.removeAttribute('src');
    audio.load();
    if (radio.audioContext?.state !== 'closed') radio.audioContext?.close();
  });
});
