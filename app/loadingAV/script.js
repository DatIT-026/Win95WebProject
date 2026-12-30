const bar = document.querySelector('#progress-bar');
const button = document.querySelector('button');
const result = document.querySelector('#alert-box');
let timer;
let hideTimer;

function setProgress(value) {
  bar.style.width = value + '%';
  bar.parentElement.setAttribute('aria-valuenow', value);
}

button.addEventListener('click', () => {
  if (button.disabled) return;
  clearTimeout(hideTimer);
  result.hidden = true;
  button.disabled = true;
  let percent = 0;
  timer = setInterval(() => {
    percent += 5;
    setProgress(percent);
    if (percent < 100) return;
    clearInterval(timer);
    setProgress(0);
    button.disabled = false;
    result.textContent = '0 viruses found';
    result.hidden = false;
    hideTimer = setTimeout(() => {
      result.hidden = true;
    }, 10000);
  }, 120);
});
window.addEventListener('pagehide', (event) => {
  if (event.persisted) return;
  clearInterval(timer);
  clearTimeout(hideTimer);
});
