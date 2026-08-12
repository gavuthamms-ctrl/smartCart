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
    const skeleton = document.getElementById("pdp-skeleton");
    if (skeleton) skeleton.style.display = "none";
    document.getElementById("pdp-container").style.display = "grid";
    
    // Render breadcrumbs
    const bcCat = document.getElementById("pdp-breadcrumb-category");
    const bcTitle = document.getElementById("pdp-breadcrumb-title");
    if (bcCat && bcTitle && data.category) {
      bcCat.innerHTML = `<a href="/products?category=${data.category.slug}" class="hover:text-primary transition-all" style="text-decoration: none; color: inherit;">${data.category.name}</a>`;
      bcTitle.textContent = data.title;
    }
    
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

    // Module 2 additions: Record view, load bundle & Q&A
    window.API.postJSON(`/api/recommendations/view?product_id=${data.id}`, {}).catch(() => {});
    loadBundleRecommendations(data.id);
    loadProductQA(data.id);

    // Module 3 additions: EMI & Flash Sale Check
    window.renderEMIInfo(data.selling_price);
    window.checkPdpFlashSale(data.id);

    // Trigger animations for the main PDP columns
    window.triggerAnimation(document.getElementById("pdp-container"));

  } catch (err) {
    console.error("Failed to load PDP detail:", err);
    const skeleton = document.getElementById("pdp-skeleton");
    if (skeleton) skeleton.style.display = "none";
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

  // Swap Prices & Discount badge with Roll transition
  const sellPrice = currentProduct.selling_price;
  const mrp = currentProduct.mrp;
  
  const sellPriceEl = document.getElementById("pdp-selling-price");
  if (sellPriceEl) {
    if (window.rollTransition) {
      window.rollTransition(sellPriceEl, `₹${sellPrice}`);
    } else {
      sellPriceEl.textContent = `₹${sellPrice}`;
    }
  }

  const mrpEl = document.getElementById("pdp-mrp");
  if (mrpEl) {
    if (mrp > sellPrice) {
      if (window.rollTransition) {
        window.rollTransition(mrpEl, `₹${mrp}`);
      } else {
        mrpEl.textContent = `₹${mrp}`;
      }
      mrpEl.style.display = "inline";
      const discEl = document.getElementById("pdp-discount");
      if (discEl) {
        discEl.textContent = `${currentProduct.discount_percent}% OFF`;
        discEl.style.display = "inline-block";
      }
    } else {
      mrpEl.style.display = "none";
      const discEl = document.getElementById("pdp-discount");
      if (discEl) discEl.style.display = "none";
    }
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
  const mainImg = document.getElementById("pdp-main-img");
  if (!mainImg) return;
  
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    mainImg.src = src;
  } else {
    mainImg.classList.add("fade-out");
    setTimeout(() => {
      mainImg.src = src;
      mainImg.classList.remove("fade-out");
    }, 200);
  }

  const thumbs = document.querySelectorAll(".thumb-item");
  thumbs.forEach(t => t.classList.remove("active"));
  if (thumbEl) thumbEl.classList.add("active");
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
window.handleAddToCartClick = async (e) => {
  if (window.Cart && currentProduct && currentVariant) {
    const btn = e ? e.currentTarget : document.querySelector('#pdp-action-buttons button');
    await window.Cart.addToCart(currentProduct.id, currentVariant.id, 1, false, btn);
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
    const isOutOfStock = !p.is_in_stock;
    const stockBadge = isOutOfStock 
      ? `<span class="discount-badge" style="background: var(--text-secondary); color: white; border-color: var(--text-secondary);">Out of Stock</span>` 
      : (p.discount_percent > 0 ? `<span class="discount-badge">${p.discount_percent}% OFF</span>` : "");
    
    const socialBadge = p.social_proof_label 
      ? `<div class="social-proof-badge">🔥 ${p.social_proof_label}</div>` 
      : "";

    const buyButton = isOutOfStock
      ? `<button class="btn-cta" style="background: var(--text-secondary); cursor: not-allowed;" disabled>Sold Out</button>`
      : `<button class="btn-cta" onclick="event.preventDefault(); window.location.href='/products/${p.slug}'">Add to Cart</button>`;

    const starsCount = Math.max(0, Math.min(5, Math.round(p.rating_avg || 0)));
    const stars = "★".repeat(starsCount) + "☆".repeat(5 - starsCount);

    return `
      <div class="product-card fade-in-ready" style="scroll-snap-align: start; flex-shrink: 0;" data-id="${p.id}">
        <a href="/products/${p.slug}" style="text-decoration: none; color: inherit; display: flex; flex-direction: column; height: 100%; gap: 8px;">
          <div class="product-card-img-wrapper">
            <img src="${p.image}" alt="${p.title}" onerror="this.onerror=null; this.src='/static/images/placeholder.jpg';">
            ${socialBadge}
            <button class="wishlist-icon" onclick="event.preventDefault(); event.stopPropagation(); window.location.href='/products/${p.slug}'">❤️</button>
          </div>
          <h4 class="product-title">
            ${p.title}
          </h4>
          <div class="rating-row">
            <span>${stars}</span>
            <span class="rating-count">(${p.rating_count || 0})</span>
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
  }).join("");
  
  window.registerScrollReveal(rail);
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

// ==========================================
// MODULE 2: PERSONALIZATION & Q&A CONTROLLER
// ==========================================
async function loadBundleRecommendations(pid) {
  const section = document.getElementById("pdp-bundle-section");
  const container = document.getElementById("pdp-bundle-container");
  if (!section || !container) return;

  try {
    const data = await window.API.getJSON(`/api/recommendations/frequently-bought?product_id=${pid}`);
    if (data && data.length > 0) {
      section.style.display = "block";
      
      let html = `
        <div style="display: flex; align-items: center; gap: 15px; flex-wrap: wrap;">
          <div style="text-align: center; width: 100px;">
            <img src="${currentVariant.image_url || '/static/images/placeholder.jpg'}" style="width: 80px; height: 80px; object-fit: contain; border-radius: 8px;">
            <div style="font-size: 0.75rem; font-weight: bold; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">This Item</div>
            <div style="font-weight: bold; color: var(--accent-primary);">₹${currentVariant.price}</div>
          </div>
      `;

      data.forEach((p, idx) => {
        html += `
          <div style="font-size: 1.5rem; font-weight: bold; color: var(--text-muted);">+</div>
          <div style="text-align: center; width: 100px;">
            <img src="${p.image_url}" style="width: 80px; height: 80px; object-fit: contain; border-radius: 8px;">
            <div style="font-size: 0.75rem; font-weight: bold; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">${p.title}</div>
            <div style="font-weight: bold; color: var(--accent-primary);">₹${p.selling_price}</div>
          </div>
        `;
      });

      const totalBundlePrice = currentVariant.price + data.reduce((acc, p) => acc + p.selling_price, 0);

      html += `
          <div style="margin-left: 20px; display: flex; flex-direction: column; gap: 6px;" class="fade-in-ready">
            <div style="font-size: 0.9rem; font-weight: 500;">Total Price: <span style="font-size: 1.1rem; font-weight: bold; color: var(--accent-primary);">₹${totalBundlePrice}</span></div>
            <button class="btn-cta" onclick="addBundleToCart(${pid}, ${JSON.stringify(data.map(p => p.id)).replace(/"/g, '&quot;')})" style="min-height: 36px; padding: 6px 16px; font-size: 0.85rem;">Add Bundle to Cart</button>
          </div>
        </div>
      `;
      container.innerHTML = html;
      window.registerScrollReveal(container);
    }
  } catch (err) {
    console.error("Failed to load bundle recommendations:", err);
  }
}

window.addBundleToCart = async (mainId, extraIds) => {
  try {
    // Add main variant to cart
    await window.API.postJSON("/api/cart", { product_id: mainId, variant_id: currentVariant.id, quantity: 1 });
    // Add other items in bundle (will pick their default variants)
    for (const extraId of extraIds) {
      const extraProd = await window.API.getJSON(`/api/products/${extraId}`);
      if (extraProd && extraProd.variants && extraProd.variants.length > 0) {
        await window.API.postJSON("/api/cart", { product_id: extraId, variant_id: extraProd.variants[0].id, quantity: 1 });
      }
    }
    // Refresh cart drawer
    if (window.loadCartItems) window.loadCartItems();
    if (window.toggleCartDrawer) window.toggleCartDrawer();
  } catch (err) {
    console.error("Bundle add to cart failed:", err);
    alert("Could not add all bundle items to cart: " + err.message);
  }
};

async function loadProductQA(pid) {
  const container = document.getElementById("pdp-qa-list");
  if (!container) return;

  try {
    const data = await window.API.getJSON(`/api/qa/product/${pid}`);
    if (!data || data.length === 0) {
      container.innerHTML = `<div style="text-align: center; color: var(--text-secondary); padding: 20px;">No questions asked yet. Be the first to ask!</div>`;
      return;
    }

    container.innerHTML = data.map(q => {
      const answersHtml = q.answers.map(a => `
        <div style="margin-top: 10px; padding: 12px; background: var(--glass-surface); border-radius: 8px; border-left: 3px solid ${a.is_seller_answer ? 'var(--accent-secondary)' : 'var(--glass-border)'};">
          <div style="display: flex; justify-content: space-between; align-items: flex-start;">
            <div>
              ${a.is_seller_answer ? '<span class="chip" style="background: rgba(244, 196, 48, 0.1); color: var(--text-primary); font-size: 0.7rem; font-weight: bold; margin-bottom: 4px; display: inline-block; text-transform: uppercase;">Seller Answer</span>' : ''}
              <p style="margin: 0; font-size: 0.9rem; line-height: 1.4;">${a.answer_text}</p>
            </div>
            <div style="display: flex; gap: 8px; align-items: center; font-size: 0.8rem; color: var(--text-muted);">
              <span>by ${a.author_name}</span>
              <span>•</span>
              <button onclick="upvoteAnswer(${a.id}, this)" style="background: transparent; border: none; cursor: pointer; color: var(--accent-primary); display: flex; align-items: center; gap: 2px;">
                👍 <span class="vote-count">${a.upvotes}</span>
              </button>
              <span>•</span>
              <button onclick="flagQaItem('answer', ${a.id}, this)" style="background: transparent; border: none; cursor: pointer; color: var(--error);">Flag</button>
            </div>
          </div>
        </div>
      `).join("");

      return `
        <div style="padding: 20px; background: var(--glass-surface-alt); border-radius: var(--radius-card); border: 1px solid var(--glass-border);" class="fade-in-ready">
          <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 10px;">
            <div>
              <h4 style="margin: 0; font-size: 1rem; font-family: var(--font-heading);">Q: ${q.question_text}</h4>
              <span style="font-size: 0.75rem; color: var(--text-muted);">Asked by ${q.author_name} on ${q.created_at}</span>
            </div>
            <div style="display: flex; gap: 10px;">
              <button class="btn-cta" onclick="openAnswerBox(${q.id})" style="min-height: 30px; padding: 4px 10px; font-size: 0.75rem;">Answer</button>
              <button class="btn-cta" onclick="flagQaItem('question', ${q.id}, this)" style="background: transparent; border: 1px solid var(--error); color: var(--error); min-height: 30px; padding: 4px 10px; font-size: 0.75rem;">Flag</button>
            </div>
          </div>
          
          <!-- Answer inputs -->
          <div id="pdp-answer-box-${q.id}" style="display: none; margin: 15px 0; padding: 15px; background: var(--glass-surface); border-radius: 8px; border: 1px solid var(--glass-border);">
            <textarea id="pdp-answer-text-${q.id}" placeholder="Type your answer here..." rows="2" style="width: 100%; background: var(--glass-surface-alt); border: 1px solid var(--glass-border); color: var(--text-primary); border-radius: 8px; padding: 8px; font-family: var(--font-body); font-size: 0.85rem; outline: none; box-sizing: border-box;"></textarea>
            <div style="display: flex; gap: 8px; margin-top: 8px; justify-content: flex-end;">
              <button class="btn-cta" style="background: var(--text-muted); min-height: 30px; padding: 4px 10px; font-size: 0.75rem;" onclick="toggleAnswerBox(${q.id}, false)">Cancel</button>
              <button class="btn-cta" style="min-height: 30px; padding: 4px 10px; font-size: 0.75rem;" onclick="submitAnswer(${q.id})">Post Answer</button>
            </div>
          </div>

          <div style="display: flex; flex-direction: column; gap: 10px; margin-top: 10px;">
            ${answersHtml || '<div style="font-size: 0.85rem; color: var(--text-muted); font-style: italic;">No answers yet.</div>'}
          </div>
        </div>
      `;
    }).join("");

    window.registerScrollReveal(container);

  } catch (err) {
    console.error("Failed to load Q&A list:", err);
  }
}

window.toggleAskBox = (visible) => {
  const box = document.getElementById("pdp-ask-box");
  if (box) box.style.display = visible ? "block" : "none";
};

window.openAskQuestionModal = () => {
  window.toggleAskBox(true);
  const text = document.getElementById("pdp-question-text");
  if (text) {
    text.value = "";
    text.focus();
  }
};

window.submitQuestion = async () => {
  const text = document.getElementById("pdp-question-text");
  if (!text || !text.value.trim()) return;

  try {
    await window.API.postJSON(`/api/qa/product/${currentProduct.id}/question`, { question_text: text.value });
    window.toggleAskBox(false);
    loadProductQA(currentProduct.id);
  } catch (err) {
    alert(err.message || "Failed to ask question. Ensure you are logged in.");
  }
};

window.openAnswerBox = (qid) => {
  const box = document.getElementById(`pdp-answer-box-${qid}`);
  if (box) {
    box.style.display = "block";
    const text = document.getElementById(`pdp-answer-text-${qid}`);
    if (text) {
      text.value = "";
      text.focus();
    }
  }
};

window.toggleAnswerBox = (qid, visible) => {
  const box = document.getElementById(`pdp-answer-box-${qid}`);
  if (box) box.style.display = visible ? "block" : "none";
};

window.submitAnswer = async (qid) => {
  const text = document.getElementById(`pdp-answer-text-${qid}`);
  if (!text || !text.value.trim()) return;

  try {
    await window.API.postJSON(`/api/qa/question/${qid}/answer`, { answer_text: text.value });
    window.toggleAnswerBox(qid, false);
    loadProductQA(currentProduct.id);
  } catch (err) {
    alert(err.message || "Failed to post answer. Ensure you are logged in.");
  }
};

window.upvoteAnswer = async (aid, btn) => {
  try {
    const data = await window.API.postJSON(`/api/qa/answer/${aid}/upvote`, {});
    const countSpan = btn.querySelector(".vote-count");
    if (countSpan && data && data.upvotes !== undefined) {
      countSpan.textContent = data.upvotes;
    }
  } catch (err) {
    console.error("Upvote failed:", err);
  }
};

window.flagQaItem = async (itemType, itemId, btn) => {
  if (!confirm(`Are you sure you want to flag this ${itemType} as inappropriate?`)) return;
  try {
    await window.API.postJSON("/api/qa/flag", { item_type: itemType, item_id: itemId });
    btn.disabled = true;
    btn.textContent = "Flagged";
    btn.style.color = "var(--text-muted)";
  } catch (err) {
    console.error("Flag item failed:", err);
  }
};

let flashTimerInterval = null;

window.renderEMIInfo = (price) => {
  const emiInfo = document.getElementById("pdp-emi-info");
  const emiValue = document.getElementById("pdp-emi-value");
  if (!emiInfo || !emiValue) return;

  if (price >= 1500) {
    const emi = Math.round(price / 12 * 1.12);
    emiValue.textContent = `₹${emi}/month`;
    emiInfo.style.display = "flex";
  } else {
    emiInfo.style.display = "none";
  }
};

window.checkPdpFlashSale = async (productId) => {
  const block = document.getElementById("pdp-flash-sale-block");
  const timer = document.getElementById("pdp-flash-timer");
  const warning = document.getElementById("pdp-flash-stock-warning");
  if (!block || !timer || !warning) return;

  try {
    const sales = await window.API.getJSON("/api/flash-sales/active");
    const activeSale = sales.find(s => s.product_id === productId);

    if (activeSale && activeSale.remaining_stock > 0) {
      block.style.display = "block";
      warning.textContent = `Only ${activeSale.remaining_stock} items left at this flash price!`;
      
      // Override selling price displayed
      document.getElementById("pdp-selling-price").textContent = `₹${activeSale.flash_price}`;
      
      // Update EMI based on flash price
      window.renderEMIInfo(activeSale.flash_price);

      if (flashTimerInterval) clearInterval(flashTimerInterval);

      const endTime = new Date(activeSale.expires_at).getTime();

      flashTimerInterval = setInterval(() => {
        const now = new Date().getTime();
        const diff = endTime - now;

        if (diff <= 0) {
          clearInterval(flashTimerInterval);
          block.style.display = "none";
          window.location.reload();
        } else {
          const hours = Math.floor(diff / (1000 * 60 * 60));
          const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
          const seconds = Math.floor((diff % (1000 * 60)) / 1000);
          timer.textContent = `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
        }
      }, 1000);
    } else {
      block.style.display = "none";
    }
  } catch (err) {
    console.error("Failed to check flash sale:", err);
  }
};


