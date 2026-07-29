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

  if (!data || ((!data.products || data.products.length === 0) && (!data.categories || data.categories.length === 0))) {
    suggestionsBox.style.display = "none";
    return;
  }

  // Calculate position below the search bar input dynamically
  const rect = searchInput.getBoundingClientRect();
  suggestionsBox.style.left = `${rect.left + window.scrollX}px`;
  suggestionsBox.style.top = `${rect.bottom + window.scrollY + 5}px`;
  suggestionsBox.style.width = `${rect.width}px`;

  let html = "";

  if (data.categories && data.categories.length > 0) {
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

  if (data.products && data.products.length > 0) {
    html += `
      <div class="suggest-section">
        <h5>Products</h5>
        ${data.products.map(p => `
          <a href="/products/${p.slug}" class="suggest-item">
            <img src="${p.thumbnail || p.image || '/static/images/placeholder.jpg'}" alt="${p.title}">
            <span>${p.title}</span>
          </a>
        `).join("")}
      </div>
    `;
  }

  suggestionsBox.innerHTML = html;
  suggestionsBox.style.display = "flex";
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
