(function () {
  var SEEN_KEY = 'smartcart_intro_seen';
  var overlay = document.getElementById('intro-overlay');
  var video = document.getElementById('intro-video');
  var skipBtn = document.getElementById('intro-skip');

  if (!overlay || !video || !skipBtn) return;

  function alreadySeen() {
    try { return localStorage.getItem(SEEN_KEY) === 'true'; }
    catch (e) { return false; }
  }

  function markSeen() {
    try { localStorage.setItem(SEEN_KEY, 'true'); } catch (e) {}
  }

  function dismiss() {
    markSeen();
    overlay.classList.add('fade-out');
    setTimeout(function () {
      overlay.style.display = 'none';
      video.pause();
    }, 320);
  }

  var reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  if (alreadySeen() || reducedMotion) {
    overlay.style.display = 'none';
    return;
  }

  video.addEventListener('ended', dismiss);
  skipBtn.addEventListener('click', dismiss);
  overlay.addEventListener('click', dismiss);
})();
