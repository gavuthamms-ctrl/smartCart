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
