// Global Navigation & Header/Footer Controller for Smart Cart

async function checkAuthStatus() {
  try {
    const me = await window.API.getJSON('/api/auth/me');
    if (me && me.role === 'admin') {
      const adminLink = document.getElementById('admin-link');
      if (adminLink) adminLink.style.display = 'block';
    }
  } catch (err) {
    console.log("Not logged in");
  }
}

async function loadFooterCategories() {
  const container = document.getElementById("footer-categories");
  if (!container) return;
  try {
    const categories = await window.API.getJSON("/api/categories");
    container.innerHTML = categories.map(c => `
      <li><a href="/products?category=${c.slug}">${c.name}</a></li>
    `).join("");
  } catch (err) {
    console.error("Failed to load footer categories:", err);
  }
}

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
        const data = await window.API.getJSON(`/api/search/suggestions?q=${encodeURIComponent(q)}`);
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

  if (!data) {
    suggestionsBox.style.display = "none";
    return;
  }

  // Calculate position below the search bar input dynamically
  const rect = searchInput.getBoundingClientRect();
  suggestionsBox.style.left = `${rect.left + window.scrollX}px`;
  suggestionsBox.style.top = `${rect.bottom + window.scrollY + 5}px`;
  suggestionsBox.style.width = `${rect.width}px`;

  let html = "";

  if (data.is_fallback) {
    html += `<div style="padding: 10px 14px; font-size: 0.8rem; color: var(--text-muted); border-bottom: 1px solid var(--glass-border);">No exact matches found. Try:</div>`;
  }

  if (data.categories && data.categories.length > 0) {
    html += `
      <div class="suggest-section" style="padding: 8px 0; border-bottom: 1px solid var(--glass-border);">
        <h5 style="margin: 0 14px 6px 14px; font-size: 0.75rem; text-transform: uppercase; color: var(--text-muted); font-family: var(--font-heading);">Categories</h5>
        ${data.categories.map(c => `
          <a href="/products?category=${c.toLowerCase()}" class="suggest-item" style="display: flex; align-items: center; padding: 6px 14px; text-decoration: none; color: var(--text-primary); font-size: 0.85rem; gap: 8px;">
            <span>📁 ${c}</span>
          </a>
        `).join("")}
      </div>
    `;
  }

  if (data.brands && data.brands.length > 0) {
    html += `
      <div class="suggest-section" style="padding: 8px 0; border-bottom: 1px solid var(--glass-border);">
        <h5 style="margin: 0 14px 6px 14px; font-size: 0.75rem; text-transform: uppercase; color: var(--text-muted); font-family: var(--font-heading);">Brands</h5>
        ${data.brands.map(b => `
          <a href="/products?brand=${encodeURIComponent(b)}" class="suggest-item" style="display: flex; align-items: center; padding: 6px 14px; text-decoration: none; color: var(--text-primary); font-size: 0.85rem; gap: 8px;">
            <span>🏷️ ${b}</span>
          </a>
        `).join("")}
      </div>
    `;
  }

  if (data.products && data.products.length > 0) {
    html += `
      <div class="suggest-section" style="padding: 8px 0;">
        <h5 style="margin: 0 14px 6px 14px; font-size: 0.75rem; text-transform: uppercase; color: var(--text-muted); font-family: var(--font-heading);">Products</h5>
        ${data.products.map(p => `
          <a href="/products/${p.slug}" class="suggest-item" style="display: flex; align-items: center; padding: 6px 14px; text-decoration: none; color: var(--text-primary); font-size: 0.85rem; gap: 10px;">
            <img src="${p.thumbnail || p.image_url || '/static/images/placeholder.jpg'}" alt="${p.title}" style="width: 32px; height: 32px; object-fit: contain; border-radius: 4px; background: var(--glass-surface-alt);">
            <div style="display: flex; flex-direction: column;">
              <span style="font-weight: 500;">${p.title}</span>
              <span style="font-size: 0.75rem; color: var(--accent-primary);">₹${p.selling_price || ''}</span>
            </div>
          </a>
        `).join("")}
      </div>
    `;
  }

  suggestionsBox.innerHTML = html;
  suggestionsBox.style.display = "block";
}

document.addEventListener("DOMContentLoaded", () => {
  checkAuthStatus();
  loadFooterCategories();
  initHeaderSearchAutocomplete();

  // Populate search input if q exists in URL (useful for keeping it synced across page shifts)
  const params = new URLSearchParams(window.location.search);
  const qVal = params.get("q");
  if (qVal) {
    const searchInput = document.getElementById("search-input");
    if (searchInput) searchInput.value = qVal;
  }
});
