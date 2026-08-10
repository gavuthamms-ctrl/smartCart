// Global Cart Controller for Smart Cart

window.Cart = {
  async init() {
    // 1. Fetch current cart status on load
    try {
      const cart = await window.API.getJSON("/api/cart");
      this.refreshCartUI(cart);
      
      // Auto-merge guest cart if user is logged in
      const me = await window.API.getJSON("/api/auth/me");
      if (me) {
        const mergedCart = await window.API.postJSON("/api/cart/merge");
        this.refreshCartUI(mergedCart);
      }
    } catch (err) {
      console.log("Cart init warning:", err);
    }
  },

  async addToCart(productId, variantId, qty = 1, silent = false) {
    try {
      const cart = await window.API.postJSON("/api/cart", {
        product_id: productId,
        variant_id: variantId,
        qty: qty
      });
      
      this.refreshCartUI(cart);

      if (cart.warning) {
        alert(cart.warning);
      }

      // Briefly slide open the drawer for feedback if not silent
      if (!silent) {
        this.openDrawer();
        setTimeout(() => {
          this.closeDrawer();
        }, 2500);
      }
    } catch (err) {
      console.error("Failed to add to cart:", err);
      alert(err.message || "Failed to add item to cart.");
    }
  },

  async updateItemQty(itemId, qty) {
    try {
      const cart = await window.API.patchJSON(`/api/cart/${itemId}`, { qty });
      this.refreshCartUI(cart);
      if (cart.warning) {
        alert(cart.warning);
      }
    } catch (err) {
      console.error("Failed to update cart item:", err);
    }
  },

  async removeItem(itemId) {
    try {
      const cart = await window.API.deleteJSON(`/api/cart/${itemId}`);
      this.refreshCartUI(cart);
    } catch (err) {
      console.error("Failed to remove cart item:", err);
    }
  },

  refreshCartUI(cart) {
    if (!cart || !cart.items) return;
    
    // 1. Update header badge count
    const totalQty = cart.items.reduce((sum, item) => sum + item.qty, 0);
    ["cart-count", "cart-count-badge", "cart-count-badge-mobile"].forEach(id => {
      const el = document.getElementById(id);
      if (el) el.textContent = totalQty;
    });

    // 2. Render Drawer list items
    const list = document.getElementById("cart-drawer-items-list");
    if (!list) return;

    if (cart.items.length === 0) {
      list.innerHTML = `
        <div style="text-align: center; padding: 40px 10px; color: var(--text-secondary);">
          <span style="font-size: 2.5rem; display: block; margin-bottom: 10px;">🛒</span>
          Your cart is empty.
        </div>
      `;
    } else {
      list.innerHTML = cart.items.map(item => `
        <div class="cart-item-row">
          <img src="${item.image}" alt="${item.title}">
          <div class="cart-item-info">
            <h4 class="cart-item-title">${item.title}</h4>
            <span class="cart-item-variant">Color: ${item.color}</span>
            <div class="cart-qty-row">
              <button class="qty-btn" onclick="window.Cart.updateItemQty(${item.id}, ${item.qty - 1})">-</button>
              <span class="cart-item-qty">${item.qty}</span>
              <button class="qty-btn" onclick="window.Cart.updateItemQty(${item.id}, ${item.qty + 1})">+</button>
            </div>
          </div>
          <div class="cart-item-price-block">
            <span class="cart-item-price">₹${item.selling_price * item.qty}</span>
            ${item.mrp > item.selling_price ? `<span style="font-size: 0.75rem; text-decoration: line-through; color: var(--text-secondary);">₹${item.mrp * item.qty}</span>` : ""}
          </div>
          <button class="cart-item-remove" onclick="window.Cart.removeItem(${item.id})">&times;</button>
        </div>
      `).join("");
    }

    // 3. Update Footer Totals
    document.getElementById("cart-subtotal").textContent = `₹${cart.summary.subtotal}`;
    document.getElementById("cart-discounts").textContent = `-₹${cart.summary.discount_total}`;
    document.getElementById("cart-delivery").textContent = cart.summary.delivery_fee > 0 ? `₹${cart.summary.delivery_fee}` : "FREE";
    document.getElementById("cart-total").textContent = `₹${cart.summary.total}`;
  },

  openDrawer() {
    const drawer = document.getElementById("cart-drawer");
    const overlay = document.getElementById("cart-drawer-overlay");
    if (drawer && overlay) {
      drawer.classList.add("open");
      overlay.classList.add("open");
      drawer.setAttribute("aria-hidden", "false");
    }
  },

  closeDrawer() {
    const drawer = document.getElementById("cart-drawer");
    const overlay = document.getElementById("cart-drawer-overlay");
    if (drawer && overlay) {
      drawer.classList.remove("open");
      overlay.classList.remove("open");
      drawer.setAttribute("aria-hidden", "true");
    }
  }
};

// Global toggle helper called from links
window.toggleCartDrawer = () => {
  const drawer = document.getElementById("cart-drawer");
  if (drawer && drawer.classList.contains("open")) {
    window.Cart.closeDrawer();
  } else {
    window.Cart.openDrawer();
  }
};

window.navigateToCheckout = () => {
  window.location.href = "/checkout";
};

// Initialize Cart logic
document.addEventListener("DOMContentLoaded", () => {
  window.Cart.init();
});
