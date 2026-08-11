// Homepage DOM Controller for Smart Cart

document.addEventListener("DOMContentLoaded", async () => {
  // Initialize components
  await loadHeroSlides();
  await loadCategoriesRail();
  await loadDeals();
  await loadTrending();
  await loadFeatureBanner();
  await loadPersonalizedRecommendations();
  await loadTopPicks();
  await loadTrustReviews();
  
  // Initialize animations
  initScrollReveal();
});

// ==========================================
// RENDER PRODUCT CARD COMPONENT (Shared)
// ==========================================
function renderProductCard(p, index = 0) {
  const isOutOfStock = !p.is_in_stock;
  const stockBadge = isOutOfStock 
    ? `<span class="discount-badge" style="background: var(--text-secondary);">Out of Stock</span>` 
    : (p.discount_percent > 0 ? `<span class="discount-badge">${p.discount_percent}% OFF</span>` : "");
  
  const socialBadge = p.social_proof_label 
    ? `<div style="font-size: 0.75rem; font-weight: bold; color: var(--accent-secondary); margin-bottom: 2px;">🔥 ${p.social_proof_label}</div>` 
    : "";

  const buyButton = isOutOfStock
    ? `<button class="btn-cta" style="background: var(--text-secondary); cursor: not-allowed;" disabled>Sold Out</button>`
    : `<button class="btn-cta" onclick="event.preventDefault(); addToCartStub(${p.id})">Add to Cart</button>`;

  const starsCount = Math.max(0, Math.min(5, Math.round(p.rating_avg || 0)));
  const stars = "★".repeat(starsCount) + "☆".repeat(5 - starsCount);

  return `
    <div class="product-card" style="transition-delay: ${index * 50}ms;" data-id="${p.id}">
      <button class="wishlist-icon" onclick="event.preventDefault(); toggleWishlistStub(${p.id})">❤️</button>
      <a href="/products/${p.slug}" style="text-decoration: none; color: inherit; display: flex; flex-direction: column; height: 100%; gap: 8px;">
        <div class="product-card-img-wrapper">
          <img src="${p.image}" alt="${p.title}">
        </div>
        ${socialBadge}
        <h4 style="margin: 0; font-size: 0.95rem; font-family: var(--font-body); font-weight: 600; line-height: 1.3; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;">
          ${p.title}
        </h4>
        <div class="rating">
          <span>${stars}</span>
          <span style="font-size: 0.75rem; color: var(--text-secondary); font-weight: normal;">(${p.rating_count})</span>
        </div>
        <div class="price-row">
          <span class="price-selling">₹${p.selling_price}</span>
          ${p.mrp > p.selling_price ? `<span class="price-mrp">₹${p.mrp}</span>` : ""}
          ${stockBadge}
        </div>
        ${buyButton}
      </a>
    </div>
  `;
}

// ==========================================
// SCROLL-REVEAL & ACCESSIBILITY HANDLER
// ==========================================
function initScrollReveal() {
  const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const sections = document.querySelectorAll(".reveal-section");

  if (prefersReduced) {
    sections.forEach(s => s.classList.add("is-visible"));
    return;
  }

  const observer = new IntersectionObserver((entries) => {
    entries.forEach(e => {
      if (e.isIntersecting) {
        e.target.classList.add("is-visible");
        observer.unobserve(e.target);
      }
    });
  }, { threshold: 0.1 });

  sections.forEach(s => observer.observe(s));
}

// ==========================================
// API DYNAMIC DATA LOADERS
// ==========================================
async function loadHeroSlides() {
  const container = document.getElementById("hero-slides-container");
  if (!container) return;
  try {
    const slides = await window.API.getJSON("/api/homepage/hero");
    if (!slides || slides.length === 0) {
      container.innerHTML = `
        <div style="text-align: center; padding: 100px 20px; color: var(--text-secondary); width: 100%;">
          <h3>No flagship deals available right now</h3>
          <p style="font-size: 0.9rem;">Check back soon for our latest drops!</p>
        </div>
      `;
      return;
    }
    
    container.innerHTML = slides.map((s, idx) => `
      <div class="hero-slide" style="background-image: url('${s.image_url}');">
        <div class="hero-slide-overlay">
          ${s.discount_label ? `<span class="chip" style="background: var(--accent-primary); color: white; font-weight: bold; margin-bottom: 15px; align-self: flex-start;">${s.discount_label}</span>` : ""}
          <h1>${s.headline}</h1>
          <p>${s.subheadline || ""}</p>
          <a href="${s.link_target}" class="btn-cta" style="align-self: flex-start;">Shop Now</a>
        </div>
      </div>
    `).join("");
  } catch (err) {
    console.error("Failed to load hero slides:", err);
    container.innerHTML = `
      <div style="text-align: center; padding: 100px 20px; color: var(--text-secondary); width: 100%;">
        <h3>Failed to load flagship deals</h3>
        <p style="font-size: 0.9rem;">Please refresh or try again later.</p>
      </div>
    `;
  }
}

// Global variable for current hero slide index
let currentHeroIndex = 0;
window.scrollHero = (dir) => {
  const container = document.getElementById("hero-slides-container");
  const slides = container.querySelectorAll(".hero-slide");
  if (slides.length === 0) return;
  
  currentHeroIndex = (currentHeroIndex + dir + slides.length) % slides.length;
  container.scrollTo({
    left: slides[currentHeroIndex].offsetLeft,
    behavior: "smooth"
  });
};

async function loadCategoriesRail() {
  const container = document.getElementById("category-chips-container");
  if (!container) return;
  try {
    const categories = await window.API.getJSON("/api/categories");
    const categoryImages = {
      "earbuds": "https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=400&auto=format&fit=crop&q=80",
      "neckbands": "https://images.unsplash.com/photo-1613040809024-b4ef7ba99bc3?w=400&auto=format&fit=crop&q=80",
      "smartwatches": "https://images.unsplash.com/photo-1542496658-e33a6d0d50f6?w=400&auto=format&fit=crop&q=80",
      "accessories": "https://images.unsplash.com/photo-1601524909162-be87252be298?w=400&auto=format&fit=crop&q=80"
    };
    container.innerHTML = categories.map(c => {
      const imgUrl = categoryImages[c.slug] || "https://images.unsplash.com/photo-1498049794561-7780e7231661?w=400&auto=format&fit=crop&q=80";
      return `
        <a href="/products?category=${c.slug}" class="relative rounded-canvas overflow-hidden h-28 block group border border-gray-100 shadow-sm fade-in-ready" style="text-decoration: none;">
          <div class="absolute inset-0 bg-cover bg-center transition-transform duration-500 group-hover:scale-105" style="background-image: url('${imgUrl}');"></div>
          <div class="absolute inset-0 bg-gradient-to-t from-black/80 via-black/30 to-black/10 flex flex-col justify-end p-3">
            <span class="text-white font-bold text-sm tracking-tight">${c.name}</span>
            <span class="text-white/70 text-[10px] font-semibold flex items-center gap-0.5 mt-0.5">
              <span>Shop Collection</span>
              <span class="material-symbols-outlined text-[10px] transition-transform group-hover:translate-x-1">arrow_forward</span>
            </span>
          </div>
        </a>
      `;
    }).join("");
    window.registerScrollReveal(container);
  } catch (err) {
    console.error("Failed to load categories:", err);
  }
}

async function loadDeals() {
  const container = document.getElementById("deal-cards");
  if (!container) return;
  try {
    const deals = await window.API.getJSON("/api/homepage/deal-of-the-day");
    if (!deals || deals.length === 0) {
      container.innerHTML = `
        <div style="text-align: center; padding: 40px; color: var(--text-secondary); width: 100%;">
          <span style="font-size: 2rem;">⚡</span>
          <p style="margin-top: 10px; font-weight: 500;">No active deals right now. Check back soon!</p>
        </div>
      `;
      const countdownBadge = document.getElementById("deal-countdown-badge");
      if (countdownBadge) countdownBadge.style.display = "none";
      return;
    }

    container.innerHTML = deals.map((d, idx) => renderProductCard(d, idx)).join("");
    window.registerScrollReveal(container);
    
    // Set up ticking countdown based on first deal's seconds remaining
    const firstDeal = deals.find(d => d.seconds_remaining > 0);
    if (firstDeal) {
      startCountdown(firstDeal.seconds_remaining);
    }
  } catch (err) {
    console.error("Failed to load deals:", err);
    container.innerHTML = `
      <div style="text-align: center; padding: 40px; color: var(--text-secondary); width: 100%;">
        <p>Failed to load deals.</p>
      </div>
    `;
  }
}

function startCountdown(seconds) {
  const timerSpan = document.getElementById("global-deal-timer");
  if (!timerSpan) return;
  let timeLeft = seconds;

  const interval = setInterval(() => {
    if (timeLeft <= 0) {
      clearInterval(interval);
      timerSpan.textContent = "Deal Ended";
      return;
    }
    timeLeft--;
    
    const h = Math.floor(timeLeft / 3600).toString().padStart(2, "0");
    const m = Math.floor((timeLeft % 3600) / 60).toString().padStart(2, "0");
    const s = Math.floor(timeLeft % 60).toString().padStart(2, "0");
    
    timerSpan.textContent = `${h}:${m}:${s}`;
  }, 1000);
}

async function loadTrending() {
  const container = document.getElementById("trending-cards");
  if (!container) return;
  try {
    const trending = await window.API.getJSON("/api/homepage/trending");
    if (!trending || trending.length === 0) {
      container.innerHTML = `
        <div style="text-align: center; padding: 40px; color: var(--text-secondary); width: 100%;">
          <span style="font-size: 2rem;">🔥</span>
          <p style="margin-top: 10px; font-weight: 500;">No trending products right now.</p>
        </div>
      `;
      return;
    }
    container.innerHTML = trending.map((t, idx) => renderProductCard(t, idx)).join("");
    window.registerScrollReveal(container);
  } catch (err) {
    console.error("Failed to load trending:", err);
    container.innerHTML = `
      <div style="text-align: center; padding: 40px; color: var(--text-secondary); width: 100%;">
        <p>Failed to load trending products.</p>
      </div>
    `;
  }
}

async function loadFeatureBanner() {
  const banner = document.getElementById("feature-banner");
  if (!banner) return;
  try {
    const feature = await window.API.getJSON("/api/homepage/feature");
    if (!feature) {
      banner.innerHTML = `
        <div style="text-align: center; padding: 40px; color: var(--text-secondary); width: 100%; border: 1px dashed var(--glass-border); border-radius: 12px;">
          <p>No featured collection right now. Check back later!</p>
        </div>
      `;
      return;
    }
    
    banner.innerHTML = `
      <div class="feature-banner-card" style="background-image: url('${feature.image_url}');">
        <div class="feature-banner-overlay">
          ${feature.discount_label ? `<span class="chip" style="background: var(--accent-secondary); color: white; font-weight: bold; margin-bottom: 12px;">${feature.discount_label}</span>` : ""}
          <h2>${feature.headline}</h2>
          <p style="max-width: 500px; margin: 0 0 20px 0; font-size: 1rem; color: rgba(255,255,255,0.9);">${feature.subheadline || ""}</p>
          <a href="${feature.link_target}" class="btn-cta">Explore Launch</a>
        </div>
      </div>
    `;
  } catch (err) {
    console.error("Failed to load feature banner:", err);
    banner.innerHTML = `
      <div style="text-align: center; padding: 40px; color: var(--text-secondary); width: 100%;">
        <p>Failed to load featured banner.</p>
      </div>
    `;
  }
}

async function loadTopPicks() {
  const container = document.getElementById("picks-grid-container");
  if (!container) return;
  try {
    const picks = await window.API.getJSON("/api/homepage/top-picks");
    if (!picks || picks.length === 0) {
      container.innerHTML = `
        <div style="text-align: center; padding: 40px; color: var(--text-secondary); width: 100%;">
          <span style="font-size: 2rem;">🎯</span>
          <p style="margin-top: 10px; font-weight: 500;">No top picks available right now.</p>
        </div>
      `;
      return;
    }
    container.innerHTML = picks.map((p, idx) => renderProductCard(p, idx)).join("");
    window.registerScrollReveal(container);
  } catch (err) {
    console.error("Failed to load top picks:", err);
    container.innerHTML = `
      <div style="text-align: center; padding: 40px; color: var(--text-secondary); width: 100%;">
        <p>Failed to load top picks.</p>
      </div>
    `;
  }
}

async function loadTrustReviews() {
  const container = document.getElementById("reviews-cards");
  if (!container) return;
  try {
    const reviews = await window.API.getJSON("/api/homepage/trust-reviews");
    if (!reviews || reviews.length === 0) {
      container.innerHTML = `
        <div style="text-align: center; padding: 40px; color: var(--text-secondary); width: 100%;">
          <span style="font-size: 2rem;">💬</span>
          <p style="margin-top: 10px; font-weight: 500;">No customer reviews yet.</p>
        </div>
      `;
      return;
    }
    container.innerHTML = reviews.map(r => {
      const starsCount = Math.max(0, Math.min(5, Math.round(r.rating || 0)));
      const stars = "★".repeat(starsCount) + "☆".repeat(5 - starsCount);
      return `
        <div class="review-card">
          <div class="review-card-header">
            <img src="${r.photo_url || '/static/images/placeholder.jpg'}" alt="${r.reviewer_name}">
            <div>
              <h5 style="margin: 0; font-family: var(--font-body); font-weight: bold;">${r.reviewer_name}</h5>
              <div style="color: var(--rating-gold); font-size: 0.8rem;">${stars}</div>
            </div>
          </div>
          <p style="margin: 0; font-size: 0.85rem; color: var(--text-secondary); line-height: 1.4; display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden;">
            "${r.text}"
          </p>
          <div style="font-size: 0.75rem; color: var(--text-primary); font-weight: bold; margin-top: auto; border-top: 1px solid rgba(0,0,0,0.05); padding-top: 8px;">
            Reviewed: ${r.product_title}
            ${r.verified_purchase ? `<span style="color: var(--accent-secondary); margin-left: 5px;">✓ Verified Purchase</span>` : ""}
          </div>
        </div>
      `;
    }).join("");
  } catch (err) {
    console.error("Failed to load reviews:", err);
    container.innerHTML = `
      <div style="text-align: center; padding: 40px; color: var(--text-secondary); width: 100%;">
        <p>Failed to load customer reviews.</p>
      </div>
    `;
  }
}

// ==========================================
// SCROLL RAIL CONTROLLER (Left/Right)
// ==========================================
window.scrollRail = (id, direction) => {
  const container = document.getElementById(id);
  if (!container) return;
  const scrollAmount = 260 * 2; // scroll roughly 2 cards
  container.scrollBy({
    left: direction * scrollAmount,
    behavior: "smooth"
  });
};

// ==========================================
// NEWSLETTER NEWS SIGNUP
// ==========================================
window.handleSubscribe = async (e) => {
  e.preventDefault();
  const emailInput = document.getElementById("subscriber-email");
  const statusPara = document.getElementById("subscription-status");
  const email = emailInput.value;

  statusPara.style.color = "var(--text-primary)";
  statusPara.textContent = "Joining list...";

  try {
    const res = await window.API.postJSON("/api/homepage/newsletter", { email });
    statusPara.style.color = "var(--accent-secondary)";
    statusPara.textContent = res.message;
    emailInput.value = "";
  } catch (err) {
    statusPara.style.color = "var(--accent-primary)";
    statusPara.textContent = err.message || "Failed to subscribe. Please try again.";
  }
};

// ==========================================
// INTERACTIVE STUBS (Add to Cart / Wishlist)
// ==========================================
window.addToCartStub = (id) => {
  console.log(`Add to Cart Clicked for Product ID: ${id}. Real logic wired in Module 4.`);
};

window.toggleWishlistStub = (id) => {
  console.log(`Wishlist Toggle Clicked for Product ID: ${id}. Real logic wired in Module 4.`);
};

async function loadPersonalizedRecommendations() {
  const section = document.getElementById("personalized-recs");
  const recentlyViewedContainer = document.getElementById("recently-viewed-cards");
  const recommendedContainer = document.getElementById("recommended-cards");
  if (!section || !recentlyViewedContainer || !recommendedContainer) return;

  try {
    const data = await window.API.getJSON("/api/recommendations/homepage");
    if (!data) return;

    let hasViewed = data.recently_viewed && data.recently_viewed.length > 0;
    let hasRecs = data.recommended && data.recommended.length > 0;

    if (hasViewed || hasRecs) {
      section.style.display = "block";
    } else {
      section.style.display = "none";
    }

    if (hasViewed) {
      recentlyViewedContainer.parentElement.style.display = "block";
      recentlyViewedContainer.innerHTML = data.recently_viewed.map((p, idx) => `
        <div class="product-card fade-in-ready" style="flex: 0 0 240px; transition-delay: ${idx * 50}ms;">
          <a href="/products/${p.slug}" style="text-decoration: none; color: inherit; display: flex; flex-direction: column; height: 100%; gap: 8px;">
            <div class="product-card-img-wrapper" style="height: 180px; display: flex; align-items: center; justify-content: center; background: var(--glass-surface-alt); border-radius: var(--radius-card); overflow: hidden;">
              <img src="${p.image_url}" alt="${p.title}" style="max-height: 100%; max-width: 100%; object-fit: contain;">
            </div>
            <h4 style="margin: 5px 0 0 0; font-size: 0.9rem; font-weight: 600; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;">${p.title}</h4>
            <div class="price-row" style="margin-top: auto; display: flex; align-items: center; gap: 8px;">
              <span class="price-selling" style="font-weight: bold; color: var(--text-primary);">₹${p.selling_price}</span>
              ${p.discount_percent > 0 ? `<span class="discount-badge" style="font-size: 0.75rem; background: var(--accent-secondary); color: var(--text-primary); padding: 2px 6px; border-radius: 4px;">${p.discount_percent}% OFF</span>` : ""}
            </div>
          </a>
        </div>
      `).join("");
    } else {
      recentlyViewedContainer.parentElement.style.display = "none";
    }
    if (hasViewed) {
      window.registerScrollReveal(recentlyViewedContainer);
    }

    if (hasRecs) {
      recommendedContainer.parentElement.style.display = "block";
      recommendedContainer.innerHTML = data.recommended.map((p, idx) => `
        <div class="product-card fade-in-ready" style="flex: 0 0 240px; transition-delay: ${idx * 50}ms;">
          <a href="/products/${p.slug}" style="text-decoration: none; color: inherit; display: flex; flex-direction: column; height: 100%; gap: 8px;">
            <div class="product-card-img-wrapper" style="height: 180px; display: flex; align-items: center; justify-content: center; background: var(--glass-surface-alt); border-radius: var(--radius-card); overflow: hidden;">
              <img src="${p.image_url}" alt="${p.title}" style="max-height: 100%; max-width: 100%; object-fit: contain;">
            </div>
            <h4 style="margin: 5px 0 0 0; font-size: 0.9rem; font-weight: 600; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;">${p.title}</h4>
            <div class="price-row" style="margin-top: auto; display: flex; align-items: center; gap: 8px;">
              <span class="price-selling" style="font-weight: bold; color: var(--text-primary);">₹${p.selling_price}</span>
              ${p.discount_percent > 0 ? `<span class="discount-badge" style="font-size: 0.75rem; background: var(--accent-secondary); color: var(--text-primary); padding: 2px 6px; border-radius: 4px;">${p.discount_percent}% OFF</span>` : ""}
            </div>
          </a>
        </div>
      `).join("");
    } else {
      recommendedContainer.parentElement.style.display = "none";
    }
    if (hasRecs) {
      window.registerScrollReveal(recommendedContainer);
    }

  } catch (err) {
    console.error("Failed to load personalized recommendations:", err);
  }
}
