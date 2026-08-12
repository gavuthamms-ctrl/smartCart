(function () {
  var overlay = document.getElementById('intro-overlay');
  var video = document.getElementById('intro-video');
  var skipBtn = document.getElementById('intro-skip');

  if (!overlay || !video || !skipBtn) return;

  var reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reducedMotion) {
    overlay.style.display = 'none';
    return;
  }

  function dismiss() {
    overlay.classList.add('fade-out');
    setTimeout(function () {
      overlay.style.display = 'none';
      video.pause();
    }, 320);
  }

  video.addEventListener('ended', dismiss);
  skipBtn.addEventListener('click', dismiss);
  overlay.addEventListener('click', dismiss);
})();
