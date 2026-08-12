// Smart Cart Logo Intro Video controller
document.addEventListener("DOMContentLoaded", () => {
  const overlay = document.getElementById("intro-overlay");
  const video = document.getElementById("intro-video");
  const skipBtn = document.getElementById("intro-skip");

  if (!overlay) return;

  // Function to dismiss overlay with transition
  function dismissIntro() {
    localStorage.setItem("smartcart_intro_seen", "true");
    overlay.classList.add("fade-out");
    
    // Pause video to free resources
    if (video) {
      try {
        video.pause();
      } catch (e) {}
    }

    // Remove from DOM after transition completes
    setTimeout(() => {
      overlay.remove();
    }, 300);
  }

  // Dismiss on video end
  if (video) {
    video.addEventListener("ended", dismissIntro);
    // Safety fallback: if video fails to load or play, allow skip/dismiss
    video.addEventListener("error", dismissIntro);
  }

  // Dismiss on skip button click
  if (skipBtn) {
    skipBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      dismissIntro();
    });
  }

  // Dismiss on clicking anywhere on the overlay
  overlay.addEventListener("click", dismissIntro);
});
