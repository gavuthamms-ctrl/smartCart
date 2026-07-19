// Product Listing Page DOM Controller for Smart Cart

// Core PLP state
let activeFilters = {
  category: null,
  price_min: null,
  price_max: null,
  brand: [],
  rating_min: null,
  color: [],
  discount_min: null,
  q: null
};

let activeSort = "popularity";
let currentPage = 1;
let hasMore = false;
let isLoading = false;

document.addEventListener("DOMContentLoaded", () => {
  // 1. Read initial state from URL
  parseUrlParams();
  
  // 2. Perform initial fetch and render
  fetchProducts(false);

  // 3. Initialize infinite scroll observer
  initInfiniteScroll();

  // 4. Register mobile drawer toggle handlers
  const filterToggle = document.getElementById("mobile-filter-toggle");
  const filterSidebar = document.getElementById("filters-sidebar");
  const filterClose = document.getElementById("mobile-filter-close");

  if (filterToggle && filterSidebar) {
    filterToggle.addEventListener("click", () => filterSidebar.classList.add("open"));
  }
  if (filterClose && filterSidebar) {
    filterClose.addEventListener("click", () => filterSidebar.classList.remove("open"));
  }

  // 5. Wire header search bar autocomplete
  initHeaderSearchAutocomplete();
});

// ==========================================
// RENDER PRODUCT CARD COMPONENT (Shared from Module 2)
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

  const stars = "★".repeat(Math.round(p.rating_avg)) + "☆".repeat(5 - Math.round(p.rating_avg));

  return `
    <div class="product-card" style="transition-delay: ${index * 30}ms;" data-id="${p.id}">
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
// URL QUERY PARAMS SYNC LOGIC
// ==========================================
function parseUrlParams() {
  const params = new URLSearchParams(window.location.search);
  
  activeFilters.category = params.get("category") || null;
  activeFilters.q = params.get("q") || null;
  activeFilters.price_min = params.get("price_min") ? parseInt(params.get("price_min")) : null;
  activeFilters.price_max = params.get("price_max") ? parseInt(params.get("price_max")) : null;
  activeFilters.brand = params.getAll("brand");
  activeFilters.color = params.getAll("color");
  activeFilters.rating_min = params.get("rating_min") ? parseInt(params.get("rating_min")) : null;
  activeFilters.discount_min = params.get("discount_min") ? parseInt(params.get("discount_min")) : null;
  
  activeSort = params.get("sort") || "popularity";
  currentPage = params.get("page") ? parseInt(params.get("page")) : 1;

  // Sync inputs with parsed values
  document.getElementById("filter-price-min").value = activeFilters.price_min || "";
  document.getElementById("filter-price-max").value = activeFilters.price_max || "";
  document.getElementById("sort-select").value = activeSort;
  document.getElementById("filter-discount-40").checked = activeFilters.discount_min === 40;
  
  const ratingRadios = document.getElementsByName("rating-filter");
  ratingRadios.forEach(r => {
    r.checked = activeFilters.rating_min === parseInt(r.value);
  });
}

function updateUrlQuery() {
  const params = new URLSearchParams();
  
  if (activeFilters.category) params.set("category", activeFilters.category);
  if (activeFilters.q) params.set("q", activeFilters.q);
  if (activeFilters.price_min !== null) params.set("price_min", activeFilters.price_min);
  if (activeFilters.price_max !== null) params.set("price_max", activeFilters.price_max);
  if (activeFilters.rating_min !== null) params.set("rating_min", activeFilters.rating_min);
  if (activeFilters.discount_min !== null) params.set("discount_min", activeFilters.discount_min);
  
  activeFilters.brand.forEach(b => params.append("brand", b));
  activeFilters.color.forEach(c => params.append("color", c));
  
  if (activeSort !== "popularity") params.set("sort", activeSort);
  if (currentPage > 1) params.set("page", currentPage);

  const newUrl = `${window.location.pathname}?${params.toString()}`;
  window.history.pushState({ path: newUrl }, "", newUrl);
}

// ==========================================
// DATA FETCHING & RENDERING ENGINE
// ==========================================
async function fetchProducts(append = false) {
  if (isLoading) return;
  isLoading = true;

  const sentinel = document.getElementById("plp-loading-sentinel");
  if (sentinel) sentinel.style.display = "block";

  // Build API Query url
  const apiParams = new URLSearchParams();
  if (activeFilters.category) apiParams.set("category", activeFilters.category);
  if (activeFilters.q) apiParams.set("q", activeFilters.q);
  if (activeFilters.price_min !== null) apiParams.set("price_min", activeFilters.price_min);
  if (activeFilters.price_max !== null) apiParams.set("price_max", activeFilters.price_max);
  if (activeFilters.rating_min !== null) apiParams.set("rating_min", activeFilters.rating_min);
  if (activeFilters.discount_min !== null) apiParams.set("discount_min", activeFilters.discount_min);
  
  activeFilters.brand.forEach(b => apiParams.append("brand", b));
  activeFilters.color.forEach(c => apiParams.append("color", c));
  
  apiParams.set("sort", activeSort);
  apiParams.set("page", currentPage);
  apiParams.set("page_size", 16);

  try {
    const data = await window.API.getJSON(`/api/products?${apiParams.toString()}`);
    
    hasMore = data.has_more;
    renderResults(data, append);
    renderFacets(data.facets);
    renderChips();
    
    // Update Page Header Title
    updateHeaderTitle();
  } catch (err) {
    console.error("Failed to fetch products:", err);
  } finally {
    isLoading = false;
    if (sentinel) sentinel.style.display = "none";
  }
}

function updateHeaderTitle() {
  const titleHeader = document.getElementById("plp-category-title");
  if (activeFilters.q) {
    titleHeader.textContent = `Search results for "${activeFilters.q}"`;
  } else if (activeFilters.category) {
    // Convert category slug to Title Case
    const catTitle = activeFilters.category.replace("-", " ").replace(/\b\w/g, c => c.toUpperCase());
    titleHeader.textContent = catTitle;
  } else {
    titleHeader.textContent = "Explore Catalog";
  }
}

function renderResults(data, append) {
  const grid = document.getElementById("product-grid");
  const emptyState = document.getElementById("plp-empty-state");
  const countText = document.getElementById("results-count");

  countText.textContent = `${data.total_count} items found`;

  if (data.items.length === 0 && !append) {
    grid.innerHTML = "";
    emptyState.style.display = "block";
    return;
  }
  
  emptyState.style.display = "none";

  const cardsHtml = data.items.map((p, idx) => renderProductCard(p, idx)).join("");
  
  if (append) {
    grid.insertAdjacentHTML("beforeend", cardsHtml);
  } else {
    grid.innerHTML = cardsHtml;
  }

  // Stagger reveal animations
  const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!prefersReduced) {
    const cards = grid.querySelectorAll(".product-card");
    cards.forEach(card => {
      // Fade in freshly loaded cards
      setTimeout(() => {
        card.style.opacity = 1;
        card.style.transform = "translateY(0)";
      }, 50);
    });
  }
}

function renderFacets(facets) {
  if (!facets) return;

  // 1. Render Brands Checkbox List
  const brandContainer = document.getElementById("facet-brands");
  if (brandContainer) {
    brandContainer.innerHTML = facets.brand.map(b => {
      const isChecked = activeFilters.brand.includes(b.value);
      return `
        <label class="filter-checkbox-label">
          <input type="checkbox" value="${b.value}" ${isChecked ? "checked" : ""} onchange="handleBrandChange(event)">
          <span>${b.value} (${b.count})</span>
        </label>
      `;
    }).join("");
  }

  // 2. Render Colors Swatches List
  const colorContainer = document.getElementById("facet-colors");
  if (colorContainer) {
    colorContainer.innerHTML = facets.color.map(c => {
      const isActive = activeFilters.color.includes(c.value);
      return `
        <button class="swatch-btn ${isActive ? 'active' : ''}" onclick="toggleColorSwatch('${c.value}')">
          ${c.value} (${c.count})
        </button>
      `;
    }).join("");
  }
}

function renderChips() {
  const chipContainer = document.getElementById("active-filter-chips");
  if (!chipContainer) return;

  let chips = [];

  if (activeFilters.category) {
    chips.push(`<span class="filter-chip">Category: ${activeFilters.category} <span class="remove-chip" onclick="removeFilter('category')">✕</span></span>`);
  }
  if (activeFilters.q) {
    chips.push(`<span class="filter-chip">Search: ${activeFilters.q} <span class="remove-chip" onclick="removeFilter('q')">✕</span></span>`);
  }
  if (activeFilters.price_min !== null) {
    chips.push(`<span class="filter-chip">Price: > ₹${activeFilters.price_min} <span class="remove-chip" onclick="removeFilter('price_min')">✕</span></span>`);
  }
  if (activeFilters.price_max !== null) {
    chips.push(`<span class="filter-chip">Price: < ₹${activeFilters.price_max} <span class="remove-chip" onclick="removeFilter('price_max')">✕</span></span>`);
  }
  if (activeFilters.rating_min !== null) {
    chips.push(`<span class="filter-chip">Rating: ${activeFilters.rating_min}★ & up <span class="remove-chip" onclick="removeFilter('rating_min')">✕</span></span>`);
  }
  if (activeFilters.discount_min !== null) {
    chips.push(`<span class="filter-chip">Discount: > ${activeFilters.discount_min}% <span class="remove-chip" onclick="removeFilter('discount_min')">✕</span></span>`);
  }
  
  activeFilters.brand.forEach(b => {
    chips.push(`<span class="filter-chip">${b} <span class="remove-chip" onclick="removeMultiFilter('brand', '${b}')">✕</span></span>`);
  });

  activeFilters.color.forEach(c => {
    chips.push(`<span class="filter-chip">${c} <span class="remove-chip" onclick="removeMultiFilter('color', '${c}')">✕</span></span>`);
  });

  chipContainer.innerHTML = chips.join("");
}

// ==========================================
// FILTER TRIGGER & ACTIONS HANDLERS
// ==========================================
window.applyPriceFilter = () => {
  const minVal = document.getElementById("filter-price-min").value;
  const maxVal = document.getElementById("filter-price-max").value;

  activeFilters.price_min = minVal !== "" ? parseInt(minVal) : null;
  activeFilters.price_max = maxVal !== "" ? parseInt(maxVal) : null;
  
  triggerQueryChange();
};

window.handleBrandChange = (e) => {
  const brandName = e.target.value;
  if (e.target.checked) {
    activeFilters.brand.push(brandName);
  } else {
    activeFilters.brand = activeFilters.brand.filter(b => b !== brandName);
  }
  triggerQueryChange();
};

window.toggleColorSwatch = (colorName) => {
  if (activeFilters.color.includes(colorName)) {
    activeFilters.color = activeFilters.color.filter(c => c !== colorName);
  } else {
    activeFilters.color.push(colorName);
  }
  triggerQueryChange();
};

window.applyRatingFilter = (rating) => {
  activeFilters.rating_min = rating;
  triggerQueryChange();
};

window.toggleDiscountFilter = (e) => {
  activeFilters.discount_min = e.target.checked ? 40 : null;
  triggerQueryChange();
};

window.handleSortChange = (e) => {
  activeSort = e.target.value;
  triggerQueryChange();
};

window.removeFilter = (key) => {
  activeFilters[key] = null;
  if (key === "price_min") document.getElementById("filter-price-min").value = "";
  if (key === "price_max") document.getElementById("filter-price-max").value = "";
  if (key === "rating_min") {
    document.getElementsByName("rating-filter").forEach(r => r.checked = false);
  }
  if (key === "discount_min") {
    document.getElementById("filter-discount-40").checked = false;
  }
  triggerQueryChange();
};

window.removeMultiFilter = (key, value) => {
  activeFilters[key] = activeFilters[key].filter(item => item !== value);
  triggerQueryChange();
};

window.clearAllFilters = () => {
  activeFilters = {
    category: null,
    price_min: null,
    price_max: null,
    brand: [],
    rating_min: null,
    color: [],
    discount_min: null,
    q: null
  };
  
  document.getElementById("filter-price-min").value = "";
  document.getElementById("filter-price-max").value = "";
  document.getElementById("filter-discount-40").checked = false;
  document.getElementsByName("rating-filter").forEach(r => r.checked = false);
  
  triggerQueryChange();
};

function triggerQueryChange() {
  currentPage = 1;
  updateUrlQuery();
  fetchProducts(false);
}

// ==========================================
// INFINITE SCROLL LOADER
// ==========================================
function initInfiniteScroll() {
  const sentinel = document.getElementById("plp-loading-sentinel");
  if (!sentinel) return;

  const observer = new IntersectionObserver((entries) => {
    entries.forEach(e => {
      if (e.isIntersecting && hasMore && !isLoading) {
        currentPage++;
        updateUrlQuery();
        fetchProducts(true);
      }
    });
  }, { threshold: 0.1 });

  observer.observe(sentinel);
}

// ==========================================
// SEARCH BAR DEBOUNCED AUTOCOMPLETE
// ==========================================
function initHeaderSearchAutocomplete() {
  const searchInput = document.getElementById("search-input");
  const suggestionsBox = document.getElementById("search-suggestions-dropdown");
  if (!searchInput || !suggestionsBox) return;

  let debounceTimer;

  searchInput.addEventListener("input", () => {
    clearTimeout(debounceTimer);
    const q = searchInput.value.trim();
    
    if (q.length < 2) {
      suggestionsBox.style.display = "none";
      return;
    }

    debounceTimer = setTimeout(async () => {
      try {
        const data = await window.API.getJSON(`/api/search/suggest?q=${encodeURIComponent(q)}`);
        renderAutocomplete(data);
      } catch (err) {
        console.error("Suggestions error:", err);
      }
    }, 300);
  });

  // Handle enter key press on search bar
  searchInput.addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      e.preventDefault();
      const val = searchInput.value.trim();
      if (val) {
        suggestionsBox.style.display = "none";
        window.location.href = `/products?q=${encodeURIComponent(val)}`;
      }
    }
  });

  // Hide suggestions when clicking outside
  document.addEventListener("click", (e) => {
    if (!searchInput.contains(e.target) && !suggestionsBox.contains(e.target)) {
      suggestionsBox.style.display = "none";
    }
  });
}

function renderAutocomplete(data) {
  const suggestionsBox = document.getElementById("search-suggestions-dropdown");
  const searchInput = document.getElementById("search-input");

  if (data.products.length === 0 && data.categories.length === 0) {
    suggestionsBox.style.display = "none";
    return;
  }

  // Calculate position below the search bar input dynamically
  const rect = searchInput.getBoundingClientRect();
  suggestionsBox.style.left = `${rect.left + window.scrollX}px`;
  suggestionsBox.style.top = `${rect.bottom + window.scrollY + 5}px`;
  suggestionsBox.style.width = `${rect.width}px`;

  let html = "";

  if (data.categories.length > 0) {
    html += `
      <div class="suggest-section">
        <h5>Categories</h5>
        ${data.categories.map(c => `
          <a href="/products?category=${c.slug}" class="suggest-item">
            <span>📁 ${c.name}</span>
          </a>
        `).join("")}
      </div>
    `;
  }

  if (data.products.length > 0) {
    html += `
      <div class="suggest-section">
        <h5>Products</h5>
        ${data.products.map(p => `
          <a href="/products/${p.slug}" class="suggest-item">
            <img src="${p.thumbnail}" alt="${p.title}">
            <span>${p.title}</span>
          </a>
        `).join("")}
      </div>
    `;
  }

  suggestionsBox.innerHTML = html;
  suggestionsBox.style.display = "flex";
}

// ==========================================
// INTERACTIVE STUBS (Add to Cart / Wishlist)
// ==========================================
function addToCartStub(id) {
  console.log(`Add to Cart Clicked for Product ID: ${id}. Real logic wired in Module 4.`);
}

function toggleWishlistStub(id) {
  console.log(`Wishlist Toggle Clicked for Product ID: ${id}. Real logic wired in Module 4.`);
}
