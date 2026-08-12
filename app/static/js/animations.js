// Premium Entrance Animations Utility for Smart Cart

document.addEventListener("DOMContentLoaded", () => {
  // If user prefers reduced motion, skip all animation triggers
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    return;
  }

  // 1. Reveal immediate (above-the-fold) elements that are not part of scroll-revealed elements/groups
  const immediateElements = document.querySelectorAll(".fade-in-ready:not(.stagger-group .fade-in-ready):not(.scroll-reveal):not(.scroll-reveal .fade-in-ready)");
  immediateElements.forEach(el => {
    el.classList.add("in-view");
  });

  // 2. Handle immediate stagger groups (e.g. sidebar navigation, top header items, above-the-fold cart blocks)
  const immediateGroups = document.querySelectorAll(".stagger-group:not(.scroll-reveal)");
  immediateGroups.forEach(group => {
    const items = group.querySelectorAll(".fade-in-ready");
    const delayIncrement = group.dataset.staggerIncrement ? parseInt(group.dataset.staggerIncrement) : 60;
    const maxStagger = group.dataset.maxStagger ? parseInt(group.dataset.maxStagger) : 600;
    
    const count = items.length;
    let actualIncrement = delayIncrement;
    if (count * delayIncrement > maxStagger) {
      actualIncrement = maxStagger / count;
    }
    
    items.forEach((item, idx) => {
      item.style.transitionDelay = `${idx * actualIncrement}ms`;
      // Force layout calculation to ensure style is painted
      item.getBoundingClientRect();
      item.classList.add("in-view");
    });
  });

  // 3. Set up IntersectionObserver for below-the-fold elements and stagger groups
  const scrollElements = document.querySelectorAll(".scroll-reveal");
  
  const observerOptions = {
    root: null,
    rootMargin: "0px 0px -50px 0px", // triggers slightly before they come into viewport
    threshold: 0.05
  };

  const observer = new IntersectionObserver((entries, obs) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const target = entry.target;
        if (target.classList.contains("stagger-group")) {
          const items = target.querySelectorAll(".fade-in-ready");
          const delayIncrement = target.dataset.staggerIncrement ? parseInt(target.dataset.staggerIncrement) : 60;
          const maxStagger = target.dataset.maxStagger ? parseInt(target.dataset.maxStagger) : 600;
          
          const count = items.length;
          let actualIncrement = delayIncrement;
          if (count * delayIncrement > maxStagger) {
            actualIncrement = maxStagger / count;
          }
          
          items.forEach((item, idx) => {
            item.style.transitionDelay = `${idx * actualIncrement}ms`;
            item.getBoundingClientRect();
            item.classList.add("in-view");
          });
        } else {
          target.classList.add("in-view");
        }
        // Stop observing once animated
        obs.unobserve(target);
      }
    });
  }, observerOptions);

  scrollElements.forEach(el => {
    observer.observe(el);
  });

  // Self-Hiding Sticky Header
  let lastScrollY = window.scrollY;
  const header = document.querySelector("header");
  window.addEventListener("scroll", () => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    if (!header) return;
    const currentScrollY = window.scrollY;
    const scrollDelta = currentScrollY - lastScrollY;
    if (currentScrollY > 80 && scrollDelta > 10) {
      header.classList.add("nav-hidden");
    } else if (scrollDelta < -10) {
      header.classList.remove("nav-hidden");
    }
    lastScrollY = currentScrollY;
  }, { passive: true });

  // Scroll Progress Bar
  const progressBar = document.getElementById("scroll-progress-bar");
  window.addEventListener("scroll", () => {
    if (!progressBar) return;
    const docHeight = document.documentElement.scrollHeight - window.innerHeight;
    const scrollPct = docHeight > 0 ? (window.scrollY / docHeight) * 100 : 0;
    progressBar.style.width = `${scrollPct}%`;
  }, { passive: true });

  // Hero Parallax (Desktop Only, Reduced Motion Respecting)
  let tickingParallax = false;
  window.addEventListener("scroll", () => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    if (!window.matchMedia("(hover: hover) and (pointer: fine)").matches) return;
    if (!tickingParallax) {
      window.requestAnimationFrame(() => {
        const heroSlides = document.querySelectorAll(".hero-slide");
        heroSlides.forEach(slide => {
          const rect = slide.getBoundingClientRect();
          if (rect.top < window.innerHeight && rect.bottom > 0) {
            const scrolled = window.scrollY;
            slide.style.backgroundPositionY = `${50 + (scrolled * 0.15)}%`;
          }
        });
        tickingParallax = false;
      });
      tickingParallax = true;
    }
  }, { passive: true });

  // Magnetic CTA Buttons Setup
  function initMagneticButtons() {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    if (!window.matchMedia("(hover: hover) and (pointer: fine)").matches) return;

    const setupMagnetic = () => {
      const btns = document.querySelectorAll(".btn-magnetic");
      btns.forEach(btn => {
        if (btn.dataset.magneticInited) return;
        btn.dataset.magneticInited = "true";

        btn.addEventListener("mousemove", (e) => {
          const rect = btn.getBoundingClientRect();
          const x = e.clientX - rect.left - rect.width / 2;
          const y = e.clientY - rect.top - rect.height / 2;
          const dx = Math.min(Math.max(x * 0.2, -8), 8);
          const dy = Math.min(Math.max(y * 0.2, -8), 8);
          btn.style.transform = `translate(${dx}px, ${dy}px)`;
        });

        btn.addEventListener("mouseleave", () => {
          btn.style.transform = "translate(0px, 0px)";
        });
      });
    };

    setupMagnetic();
    const obs = new MutationObserver(setupMagnetic);
    obs.observe(document.body, { childList: true, subtree: true });
  }
  initMagneticButtons();

  // Exit Transitions
  function initExitTransitions() {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

    document.addEventListener("click", (e) => {
      const anchor = e.target.closest("a");
      if (!anchor) return;

      const href = anchor.getAttribute("href");
      if (!href) return;

      // Skip non-navigational clicks
      if (href.startsWith("#") || href.startsWith("javascript:") || anchor.getAttribute("target") === "_blank" || anchor.hasAttribute("download")) {
        return;
      }

      // Only intercept internal links
      const isExternal = href.startsWith("http") && !href.startsWith(window.location.origin);
      if (isExternal) return;

      e.preventDefault();
      document.body.classList.add("page-exiting");

      setTimeout(() => {
        window.location.href = href;
      }, 200);
    });
  }
  initExitTransitions();
});

// Helper for dynamically rendered lists/elements (e.g. products rendered via JS)
window.triggerAnimation = (container) => {
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    return;
  }
  if (!container) return;

  const items = container.querySelectorAll(".fade-in-ready");
  if (items.length === 0) return;

  const delayIncrement = 60;
  const maxStagger = 600;
  const count = items.length;

  let actualIncrement = delayIncrement;
  if (count * delayIncrement > maxStagger) {
    actualIncrement = maxStagger / count;
  }

  items.forEach((item, idx) => {
    item.style.transitionDelay = `${idx * actualIncrement}ms`;
    // Force a small reflow to ensure the transition runs from initial state (translateY(12px), opacity: 0)
    item.getBoundingClientRect(); 
    item.classList.add("in-view");
  });
};

// Lazy registration of scroll reveal for dynamically loaded groups/containers
window.registerScrollReveal = (container) => {
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    // If reduced motion, animate instantly
    if (container) {
      const items = container.querySelectorAll(".fade-in-ready");
      items.forEach(item => item.classList.add("in-view"));
    }
    return;
  }
  if (!container) return;

  const observerOptions = {
    root: null,
    rootMargin: "0px 0px -50px 0px",
    threshold: 0.05
  };

  const observer = new IntersectionObserver((entries, obs) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        window.triggerAnimation(container);
        obs.unobserve(container);
      }
    });
  }, observerOptions);

  observer.observe(container);
};

// Global Skeletons and Button Loading helpers
window.showProductSkeletons = (container, count = 8) => {
  if (!container) return;
  let html = "";
  for (let i = 0; i < count; i++) {
    html += `
      <div class="product-card skeleton" style="height: 410px; width: 240px; pointer-events: none; opacity: 0.85; border: none; box-shadow: none;">
        <div style="width: 100%; height: 160px; background: rgba(0,0,0,0.05); border-radius: 12px; margin-bottom: 12px;"></div>
        <div style="width: 80%; height: 16px; background: rgba(0,0,0,0.05); border-radius: 4px; margin-bottom: 8px;"></div>
        <div style="width: 50%; height: 12px; background: rgba(0,0,0,0.05); border-radius: 4px; margin-bottom: 16px;"></div>
        <div style="width: 60%; height: 20px; background: rgba(0,0,0,0.05); border-radius: 4px; margin-bottom: 16px;"></div>
        <div style="width: 100%; height: 48px; background: rgba(0,0,0,0.05); border-radius: 24px;"></div>
      </div>
    `;
  }
  container.innerHTML = html;
};

window.setButtonLoading = (btn, text = "Processing...") => {
  if (!btn) return;
  btn.disabled = true;
  btn.dataset.originalText = btn.innerHTML;
  btn.innerHTML = `<span class="inline-block w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin mr-2 align-middle"></span><span>${text}</span>`;
};

window.setButtonLoaded = (btn) => {
  if (!btn || !btn.dataset.originalText) return;
  btn.innerHTML = btn.dataset.originalText;
  btn.disabled = false;
  delete btn.dataset.originalText;
};
