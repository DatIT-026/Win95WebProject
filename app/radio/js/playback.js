if (!window.radioTracks?.length) {
  window.onload = null;
  document.body.textContent = window.radioTracks ? 'No tracks in this playlist.' : 'Playlist unavailable. Reopen Radio to retry.';
}

// Compatibility for file URLs and for browsers without a working AudioContext.
// The original Radio code owns the playlist, effect selection and canvas.
window.addEventListener('load', () => {
  if (!radio) return;
  // The standalone rain shader can block a software renderer for over a
  // second. Match the embedded player's five 2D effects in that case.
  if (!window.frameElement && gl && typeof Animation07 !== 'undefined') {
    const info = gl.getExtension('WEBGL_debug_renderer_info');
    if (info && /SwiftShader|llvmpipe|softpipe|software rasterizer/i.test(
        gl.getParameter(info.UNMASKED_RENDERER_WEBGL))) {
      listAnimations = listAnimations.filter(effect => effect.anim !== Animation07);
    }
  }
  const audio = radio.player;
  const playlist = document.getElementById('playlist');
  const button = document.getElementById('btnPlay');
  let pending;
  let direct;

  document.body.append(document.getElementById('controls').content.cloneNode(true));
  const get = id => document.getElementById(id);
  const queue = get('queue');
  const toggle = get('toggle');
  const seek = get('seek');
  const songs = get('songs');
  const active = () => direct || audio;
  const stamp = seconds => Math.floor(seconds / 60) + ':' + String(Math.floor(seconds % 60)).padStart(2, '0');
  const narrow = matchMedia('(max-width: 559px)');
  let playWhenReady = false;
  let current;
  playlist.setAttribute('aria-label', 'Select track');
  for (const control of document.querySelectorAll('#transport [title]')) {
    control.setAttribute('aria-label', control.title);
  }

  function expand(open) {
    queue.hidden = !open;
    document.body.classList.toggle('expanded', open);
    get('showQueue').setAttribute('aria-expanded', String(open));
    panel.inert = open && narrow.matches;
    if (open) current.scrollIntoView({block: 'nearest'});
  }
  get('showQueue').onclick = () => expand(queue.hidden);
  get('hideQueue').onclick = () => {
    expand(false);
    get('showQueue').focus();
  };
  narrow.addEventListener('change', () => expand(!queue.hidden));

  let scrubbing = false;
  function progress() {
    const media = active();
    const duration = Number.isFinite(media.duration) ? media.duration : 0;
    seek.disabled = !duration || !media.seekable.length || media.seekable.end(media.seekable.length - 1) <= 0;
    seek.max = duration;
    if (!scrubbing) seek.value = media.currentTime;
    const elapsed = stamp(scrubbing ? seek.valueAsNumber : media.currentTime);
    seek.setAttribute('aria-valuetext', elapsed);
    get('clock').textContent = elapsed + ' / ' + stamp(duration || radio.playlist[playlist.selectedIndex].seconds);
  }

  function refresh() {
    const media = active();
    const playing = playWhenReady || !media.paused;
    const loading = pending || (playing && media.readyState < 3);
    toggle.title = playing ? 'Pause' : 'Play';
    toggle.setAttribute('aria-label', toggle.title);
    toggle.classList.toggle('playing', playing);
    button.classList.toggle('playing', !!direct && playing);
    get('state').textContent = get('message') ? 'Error' : loading ? 'Loading' :
      playing ? 'Playing' : media.currentTime ? 'Paused' : 'Ready';
    progress();
  }

  function trackChanged() {
    scrubbing = false;
    current?.removeAttribute('aria-current');
    const i = playlist.selectedIndex;
    current = songs.children[i];
    current.setAttribute('aria-current', 'true');
    if (!queue.hidden) current.scrollIntoView({block: 'nearest'});
    get('track').textContent = get('track').title = (i + 1) + '. ' + radio.playlist[i].name;
    refresh();
  }

  function choose(index) {
    const count = radio.playlist.length;
    index = (index + count) % count;
    if (index !== playlist.selectedIndex) {
      playlist.selectedIndex = index;
      playlist.dispatchEvent(new Event('change'));
    } else if (!pending) active().currentTime = 0;
    if (pending) playWhenReady = true;
    else if (active().paused) button.click();
    refresh();
  }

  get('count').textContent = '(' + radio.playlist.length + ')';
  radio.playlist.forEach((track, index) => {
    const item = document.createElement('button');
    const name = document.createElement('span');
    const length = document.createElement('small');
    name.textContent = track.name;
    length.textContent = stamp(track.seconds);
    item.append(String(index + 1) + '.', name, length);
    item.onclick = () => {
      if (narrow.matches) expand(false);
      choose(index);
    };
    songs.append(item);
  });
  get('prev').onclick = () => choose(playlist.selectedIndex - 1);
  get('forward').onclick = () => choose(playlist.selectedIndex + 1);
  get('restart').onclick = () => choose(playlist.selectedIndex);
  get('stop').onclick = () => {
    playWhenReady = false;
    active().pause();
    if (!pending) active().currentTime = 0;
    refresh();
  };
  toggle.onclick = () => {
    if (pending) playWhenReady = !playWhenReady;
    else button.click();
    refresh();
  };
  // Preview the timestamp during a drag. One committed seek avoids a chain
  // of cancelled MP3 range requests on slow connections.
  seek.oninput = () => {
    scrubbing = true;
    progress();
  };
  seek.onchange = () => {
    scrubbing = false;
    if (!seek.disabled) active().currentTime = seek.valueAsNumber;
    progress();
  };
  seek.onpointercancel = seek.onblur = () => {
    scrubbing = false;
    progress();
  };

  function observe(media) {
    media.ontimeupdate = () => { if (active() === media) progress(); };
    for (const event of ['loadedmetadata', 'playing', 'waiting', 'play', 'pause', 'error']) {
      media.addEventListener(event, () => { if (active() === media) refresh(); });
    }
    media.onended = () => {
      if (media !== active() || !media.ended) return;
      reset();
      if (playlist.selectedIndex + 1 < radio.playlist.length) choose(playlist.selectedIndex + 1);
      else refresh();
    };
  }
  observe(audio);

  function reset() {
    document.getElementById('message')?.remove();
    button.textContent = 'Play';
  }

  function playbackError(error) {
    if (error?.name === 'AbortError') return;
    active().pause();
    showPaused();
    clearBusy();
    reset();
    const message = document.createElement('span');
    message.id = 'message';
    message.setAttribute('role', 'status');
    message.style.color = 'white';
    message.textContent = 'Unable to play this file. Try another track.';
    button.before(message);
    refresh();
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
    observe(direct);
    direct.onpause = () => { if (direct?.paused) button.textContent = 'Play'; };
  }

  function prepare() {
    playWhenReady = false;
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
      if (playWhenReady) {
        playWhenReady = false;
        button.click();
      }
      refresh();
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
    showPaused();
    clearBusy();
    prepare();
    trackChanged();
    primeTrack();
  });
  prepare();
  trackChanged();
  audio.addEventListener('error', playbackError);

  button.addEventListener(
    'click',
    (event) => {
      reset();
      if (audio.error) audio.load();
      if (direct?.error) direct.load();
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
    if (event.key === 'Escape' && !queue.hidden) {
      event.stopPropagation();
      get('hideQueue').click();
      return;
    }
    if (event.target.closest('footer, aside, select') || active().paused || ![' ', 'Enter'].includes(event.key)) return;
    event.preventDefault();
    if (!event.repeat) active().pause();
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
