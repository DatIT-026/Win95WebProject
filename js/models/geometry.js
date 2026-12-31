const WindowGeometry = (() => {
  'use strict';
  // Coordinates are relative to the desktop work area, excluding the taskbar.
  const clamp = (value, max) => Math.max(0, Math.min(value, max));

  function fitPosition(x, y, width, height, area) {
    return {
      left: clamp(Math.round(x), area.width - width),
      top: clamp(Math.round(y), area.height - height),
    };
  }

  function fitSize(x, y, width, height, area) {
    return {
      width: Math.min(Math.max(300, Math.round(width)), area.width - x),
      height: Math.min(Math.max(210, Math.round(height)), area.height - y),
    };
  }

  return { fitSize, fitPosition };
})();
if (typeof module !== 'undefined') module.exports = WindowGeometry;
