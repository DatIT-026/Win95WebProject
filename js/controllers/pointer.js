'use strict';

// Capture keeps the interaction on its handle across iframes and outside the title bar.
function trackPointer(event, move, finish) {
  const handle = event.currentTarget;
  const { pointerId, clientX, clientY } = event;
  if (event.button !== 0 || !event.isPrimary) return;
  event.preventDefault();
  handle.setPointerCapture(pointerId);
  const controller = new AbortController();
  const options = { signal: controller.signal };
  function end(e) {
    if (e.pointerId != null && e.pointerId !== pointerId) return;
    controller.abort();
    finish?.(e.type === 'pointerup');
    if (handle.hasPointerCapture(pointerId)) handle.releasePointerCapture(pointerId);
  }
  handle.addEventListener(
    'pointermove',
    (e) => {
      if (e.pointerId !== pointerId) return;
      if (!(e.buttons & 1)) return end(e);
      move(e.clientX - clientX, e.clientY - clientY);
    },
    options,
  );
  for (const name of ['pointerup', 'pointercancel', 'lostpointercapture']) {
    handle.addEventListener(name, end, options);
  }
  window.addEventListener('blur', end, options);
  window.addEventListener('desktop-hold', end, options);
}
