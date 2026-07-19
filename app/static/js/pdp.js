// Product Detail Page DOM Controller for Smart Cart

let currentProduct = null;
let currentVariant = null;
let activeTab = "description";

document.addEventListener("DOMContentLoaded", async () => {
  const pathParts = window.location.pathname.split("/");
  const slug = pathParts[pathParts.length - 1];
  
  if (slug && slug !== "products") {
    await loadProductDetails(slug);
  }
});

// ==========================================
// API FETCH & RENDER DETAILED PAYLOAD
// ==========================================
async function loadProductDetails(slug) {
  try {
    const data = await window.API.getJSON(`/api/products/${slug}`);
    currentProduct = data;
    
    // Choose first variant as default active
    if (data.variants && data.variants.length > 0) {
      currentVariant = data.variants[0];
    }

    // Display components
    document.getElementById("pdp-container").style.display = "grid";
    
    // Update Title, Brand, Short Desc
    document.getElementById("pdp-brand").textContent = data.brand;
    document.getElementById("pdp-title").textContent = data.title;
    document.getElementById("pdp-short-desc").textContent = data.description.substring(0, 180) + "...";
    
    // Ratings
    document.getElementById("pdp-stars").textContent = "★".repeat(Math.round(data.rating_avg)) + "☆".repeat(5 - Math.round(data.rating_avg));
    document.getElementById("pdp-reviews-count").textContent = `(${data.rating_count} Reviews)`;

    // Render components
    renderVariantSelectors();
    updateVariantView();
    renderTabs();
    
    // Check initial wishlist state
    checkPdpWishlistState();

    // Related Products Rail
    renderRelatedProducts(data.related_products);

  } catch (err) {
    console.error("Failed to load PDP detail:", err);
    document.getElementById("pdp-container").innerHTML = `
      <div class="glass-panel" style="padding: 40px; text-align: center; width: 100%;">
        <h3>Product Not Found</h3>
        <p style="color: var(--text-secondary); margin-bottom: 20px;">We couldn't retrieve the details for this item.</p>
        <a href="/products" class="btn-cta" style="text-decoration: none;">Back to shop</a>
      </div>
    `;
    document.getElementById("pdp-container").style.display = "block";
  }
}

// ==========================================
// VARIANT SELECTOR SWATCHES & VIEW
// ==========================================
function renderVariantSelectors() {
  const container = document.getElementById("pdp-swatches");
  if (!container || !currentProduct.variants) return;

  container.innerHTML = currentProduct.variants.map(v => {
    // Map standard css colors or default to a subtle theme color
    const styleColor = getCssColor(v.color);
    const isActive = v.id === currentVariant.id;
    return `
      <button class="color-swatch ${isActive ? 'active' : ''}" 
              style="background-color: ${styleColor};" 
              title="${v.color}" 
              onclick="selectVariant(${v.id})">
      </button>
    `;
  }).join("");
}

function getCssColor(name) {
  const map = {
    "carbon black": "#1a1a1a",
    "frost white": "#f0f2f5",
    "navy blue": "#0a1931",
    "active black": "#111111",
    "shadow gray": "#4a4a4a",
    "cherry red": "#b91c1c",
    "premium silver": "#d1d5db",
    "phantom black": "#0d0d0d",
    "neon blue": "#00d2ff"
  };
  return map[name.toLowerCase()] || "#cccccc";
}

window.selectVariant = (variantId) => {
  const v = currentProduct.variants.find(item => item.id === variantId);
  if (v) {
    currentVariant = v;
    renderVariantSelectors();
    updateVariantView();
  }
};

function updateVariantView() {
  if (!currentVariant) return;

  // Swap Prices & Discount badge
  const sellPrice = currentProduct.selling_price;
  const mrp = currentProduct.mrp;
  
  document.getElementById("pdp-selling-price").textContent = `₹${sellPrice}`;
  if (mrp > sellPrice) {
    document.getElementById("pdp-mrp").textContent = `₹${mrp}`;
    document.getElementById("pdp-mrp").style.display = "inline";
    document.getElementById("pdp-discount").textContent = `${currentProduct.discount_percent}% OFF`;
    document.getElementById("pdp-discount").style.display = "inline-block";
  } else {
    document.getElementById("pdp-mrp").style.display = "none";
    document.getElementById("pdp-discount").style.display = "none";
  }

  // Gallery view swap
  const mainImg = document.getElementById("pdp-main-img");
  const thumbsList = document.getElementById("pdp-thumbnails");
  
  const imgs = currentVariant.image_urls.length > 0 ? currentVariant.image_urls : [currentProduct.image];
  mainImg.src = imgs[0];
  mainImg.alt = currentProduct.title;

  thumbsList.innerHTML = imgs.map((img, idx) => `
    <div class="thumb-item ${idx === 0 ? 'active' : ''}" onclick="swapGalleryImage('${img}', this)">
      <img src="${img}" alt="thumbnail">
    </div>
  `).join("");

  // Stock status updates
  const statusEl = document.getElementById("pdp-stock-status");
  const actButtons = document.getElementById("pdp-action-buttons");
  const notifyBox = document.getElementById("pdp-notify-me-box");

  if (currentVariant.stock_qty <= 0) {
    statusEl.innerHTML = `<span style="color: var(--accent-primary);">Out of Stock</span>`;
    actButtons.style.display = "none";
    notifyBox.style.display = "block";
  } else {
    notifyBox.style.display = "none";
    actButtons.style.display = "flex";
    if (currentVariant.stock_qty < 5) {
      statusEl.innerHTML = `<span style="color: var(--accent-secondary);">Only ${currentVariant.stock_qty} left in stock - order soon!</span>`;
    } else {
      statusEl.innerHTML = `<span style="color: var(--text-secondary);">In Stock (${currentVariant.stock_qty} available)</span>`;
    }
  }
}

window.swapGalleryImage = (src, thumbEl) => {
  document.getElementById("pdp-main-img").src = src;
  const thumbs = document.querySelectorAll(".thumb-item");
  thumbs.forEach(t => t.classList.remove("active"));
  thumbEl.classList.add("active");
};

// ==========================================
// TABS CONTAINER NAVIGATION (Client side)
// ==========================================
window.switchTab = (tabName) => {
  activeTab = tabName;
  const navBtns = document.querySelectorAll(".tab-nav-btn");
  navBtns.forEach(btn => {
    btn.classList.remove("active");
    if (btn.getAttribute("onclick").includes(tabName)) {
      btn.classList.add("active");
    }
  });
  renderTabs();
};

function renderTabs() {
  const content = document.getElementById("tab-content-area");
  if (activeTab === "description") {
    content.innerHTML = `
      <div class="tab-desc">
        <p>${currentProduct.description}</p>
      </div>
    `;
  } else if (activeTab === "specs") {
    if (currentProduct.specs.length === 0) {
      content.innerHTML = `<p style="color: var(--text-secondary);">No technical specifications listed for this product.</p>`;
    } else {
      content.innerHTML = `
        <table class="specs-table">
          <tbody>
            ${currentProduct.specs.map(s => `
              <tr>
                <td>${s.key}</td>
                <td>${s.value}</td>
              </tr>
            `).join("")}
          </tbody>
        </table>
      `;
    }
  } else if (activeTab === "reviews") {
    if (currentProduct.reviews.length === 0) {
      content.innerHTML = `<p style="color: var(--text-secondary);">No reviews yet. Be the first to purchase and review!</p>`;
    } else {
      content.innerHTML = `
        <div class="reviews-tab-list">
          ${currentProduct.reviews.map(r => {
            const stars = "★".repeat(r.rating) + "☆".repeat(5 - r.rating);
            return `
              <div class="pdp-review-row">
                <div class="review-meta">
                  <span style="font-weight: bold; color: var(--text-primary);">${r.reviewer_name}</span>
                  <span>${r.created_at}</span>
                </div>
                <div style="color: var(--rating-gold); font-size: 0.85rem;">${stars}</div>
                <p style="margin: 5px 0 0 0; font-size: 0.9rem; color: var(--text-secondary); line-height: 1.4;">${r.text}</p>
                ${r.photo_url ? `<img src="${r.photo_url}" style="width: 80px; height: 80px; object-fit: cover; border-radius: 8px; margin-top: 8px;">` : ""}
                ${r.verified_purchase ? `<span style="font-size: 0.75rem; color: var(--accent-secondary); font-weight: bold;">✓ Verified Purchase</span>` : ""}
              </div>
            `;
          }).join("")}
        </div>
      `;
    }
  }
}

// ==========================================
// IMAGE HOVER ZOOM EFFECT (Desktop tracker)
// ==========================================
window.zoomMainImage = (e) => {
  const container = document.getElementById("pdp-main-img-wrapper");
  const img = document.getElementById("pdp-main-img");
  
  const rect = container.getBoundingClientRect();
  const x = e.clientX - rect.left;
  const y = e.clientY - rect.top;
  
  const xPercent = (x / rect.width) * 100;
  const yPercent = (y / rect.height) * 100;
  
  img.style.transformOrigin = `${xPercent}% ${yPercent}%`;
  img.style.transform = "scale(1.5)";
};

window.resetZoomImage = () => {
  const img = document.getElementById("pdp-main-img");
  img.style.transform = "scale(1)";
  img.style.transformOrigin = "center center";
};

// ==========================================
// PINCODE DELIVERY ESTIMATOR CHECK
// ==========================================
window.checkDeliveryEstimate = async () => {
  const pin = document.getElementById("pdp-pincode-input").value.trim();
  const resultDiv = document.getElementById("pdp-delivery-estimate-result");

  if (!pin || pin.length !== 6 || isNaN(pin)) {
    resultDiv.style.color = "red";
    resultDiv.textContent = "Please enter a valid 6-digit numeric pincode.";
    return;
  }

  resultDiv.style.color = "var(--text-primary)";
  resultDiv.textContent = "Checking estimated delivery...";

  try {
    const res = await window.API.getJSON(`/api/products/${currentProduct.slug}?pincode=${pin}`);
    if (res.delivery_estimate === "Invalid pincode") {
      resultDiv.style.color = "red";
      resultDiv.textContent = "Delivery unserviceable for this pincode.";
    } else {
      resultDiv.style.color = "var(--accent-secondary)";
      resultDiv.textContent = `Estimated delivery: ${res.delivery_estimate}`;
    }
  } catch (err) {
    resultDiv.style.color = "red";
    resultDiv.textContent = "Failed to calculate delivery estimate.";
  }
};

// ==========================================
// ACTION AND CTA BUTTON BINDINGS
// ==========================================
window.handleAddToCartClick = async () => {
  if (window.Cart && currentProduct && currentVariant) {
    await window.Cart.addToCart(currentProduct.id, currentVariant.id, 1, false);
  }
};

window.handleBuyNowClick = async () => {
  if (window.Cart && currentProduct && currentVariant) {
    await window.Cart.addToCart(currentProduct.id, currentVariant.id, 1, true);
    window.location.href = "/checkout";
  }
};

// ==========================================
// WISHLIST HEART TOGGLES (Auth dependent)
// ==========================================
let pdpWishlisted = false;

async function checkPdpWishlistState() {
  try {
    const list = await window.API.getJSON("/api/wishlist");
    pdpWishlisted = list.some(item => item.id === currentProduct.id);
    updateWishlistUi();
  } catch (err) {
    // If not logged in, ignore
  }
}

function updateWishlistUi() {
  const heart = document.getElementById("pdp-wishlist-heart");
  const btn = document.getElementById("pdp-wishlist-btn");
  if (pdpWishlisted) {
    heart.textContent = "♥";
    heart.style.color = "red";
    btn.style.borderColor = "red";
  } else {
    heart.textContent = "♡";
    heart.style.color = "var(--text-primary)";
    btn.style.borderColor = "var(--glass-border)";
  }
}

window.handlePdpWishlistClick = async () => {
  try {
    const me = await window.API.getJSON("/api/auth/me");
    if (!me) {
      alert("Please log in to add items to your wishlist.");
      window.location.href = "/account";
      return;
    }

    if (pdpWishlisted) {
      await window.API.deleteJSON(`/api/wishlist/${currentProduct.id}`);
      pdpWishlisted = false;
    } else {
      await window.API.postJSON("/api/wishlist", { product_id: currentProduct.id });
      pdpWishlisted = true;
    }
    updateWishlistUi();
  } catch (err) {
    console.error("Wishlist action error:", err);
  }
};

// ==========================================
// NOTIFY ME ACTIONS
// ==========================================
window.submitNotifyMe = async () => {
  const emailInput = document.getElementById("pdp-notify-email");
  const statusDiv = document.getElementById("pdp-notify-status");
  const email = emailInput.value.trim();

  if (!email) {
    statusDiv.style.color = "red";
    statusDiv.textContent = "Please enter a valid email address.";
    return;
  }

  statusDiv.style.color = "var(--text-primary)";
  statusDiv.textContent = "Subscribing...";

  try {
    const res = await window.API.postJSON(`/api/products/${currentProduct.id}/notify-me`, {
      email: email,
      variant_id: currentVariant.id
    });
    statusDiv.style.color = "var(--accent-secondary)";
    statusDiv.textContent = res.message;
    emailInput.value = "";
  } catch (err) {
    statusDiv.style.color = "red";
    statusDiv.textContent = err.message || "Failed to submit subscription.";
  }
};

// ==========================================
// RELATED PRODUCTS CARDS RAIL RENDERER
// ==========================================
function renderRelatedProducts(products) {
  const rail = document.getElementById("pdp-related-rail");
  const section = document.getElementById("pdp-related-section");

  if (!products || products.length === 0) {
    section.style.display = "none";
    return;
  }

  section.style.display = "block";
  
  // Re-use renderProductCard from PLP logic or construct locally
  rail.innerHTML = products.map((p, idx) => {
    const stars = "★".repeat(Math.round(p.rating_avg)) + "☆".repeat(5 - Math.round(p.rating_avg));
    return `
      <div class="product-card" style="scroll-snap-align: start; flex-shrink: 0; opacity: 1; transform: translateY(0);">
        <button class="wishlist-icon" onclick="event.preventDefault(); window.location.href='/products/${p.slug}'">❤️</button>
        <a href="/products/${p.slug}" style="text-decoration: none; color: inherit; display: flex; flex-direction: column; height: 100%; gap: 8px;">
          <div class="product-card-img-wrapper" style="height: 180px;">
            <img src="${p.image}" alt="${p.title}" style="max-height: 100%; object-fit: contain;">
          </div>
          <h4 style="margin: 0; font-size: 0.9rem; font-weight: bold; overflow: hidden; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical;">
            ${p.title}
          </h4>
          <div style="color: var(--rating-gold); font-size: 0.75rem;">${stars}</div>
          <div class="price-row" style="margin-top: auto;">
            <span class="price-selling" style="font-weight: bold;">₹${p.selling_price}</span>
            ${p.mrp > p.selling_price ? `<span class="price-mrp" style="text-decoration: line-through; font-size: 0.75rem; color: var(--text-secondary); margin-left: 5px;">₹${p.mrp}</span>` : ""}
          </div>
        </a>
      </div>
    `;
  }).join("");
}

// Rail controls helper
window.scrollRail = (id, direction) => {
  const rail = document.getElementById(id);
  const scrollAmount = 260 * 2;
  rail.scrollBy({
    left: direction * scrollAmount,
    behavior: "smooth"
  });
};
