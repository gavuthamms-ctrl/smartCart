// Global Cart Controller for Smart Cart

// Helper for rolling numeric transitions
window.rollTransition = (element, newText) => {
  if (element.textContent === newText) return;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
    element.textContent = newText;
    return;
  }
  const oldText = element.textContent;
  element.innerHTML = `
    <span class="roll-container">
      <span class="roll-inner">
        <span class="roll-item">${oldText}</span>
        <span class="roll-item">${newText}</span>
      </span>
    </span>
  `;
  const inner = element.querySelector('.roll-inner');
  if (inner) {
    inner.getBoundingClientRect(); // force reflow
    inner.classList.add('roll-active');
  }
  setTimeout(() => {
    element.textContent = newText;
  }, 350);
};

// Helper for success button morph
function morphButtonToSuccess(btn) {
  if (!btn) return;
  const originalHtml = btn.innerHTML;
  btn.disabled = true;
  btn.innerHTML = `<span class="material-symbols-outlined" style="font-size: 14px; margin-right: 4px; vertical-align: middle;">check</span><span>Added</span>`;
  btn.style.backgroundColor = "#2e7d32";
  btn.style.color = "#ffffff";

  setTimeout(() => {
    btn.innerHTML = originalHtml;
    btn.style.backgroundColor = "";
    btn.style.color = "";
    btn.disabled = false;
  }, 1500);
}

// Helper for flying thumbnail along a curved arc
function triggerFlyToCart(sourceImg, targetIcon) {
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  if (!sourceImg || !targetIcon) return;

  const srcRect = sourceImg.getBoundingClientRect();
  const destRect = targetIcon.getBoundingClientRect();

  const flyer = document.createElement("img");
  flyer.src = sourceImg.src;
  flyer.style.position = "fixed";
  flyer.style.top = `${srcRect.top}px`;
  flyer.style.left = `${srcRect.left}px`;
  flyer.style.width = `${srcRect.width}px`;
  flyer.style.height = `${srcRect.height}px`;
  flyer.style.zIndex = "9999";
  flyer.style.borderRadius = "50%";
  flyer.style.pointerEvents = "none";
  flyer.style.objectFit = "cover";
  
  flyer.style.transition = `
    transform 600ms cubic-bezier(0.16, 1, 0.3, 1),
    width 600ms cubic-bezier(0.16, 1, 0.3, 1),
    height 600ms cubic-bezier(0.16, 1, 0.3, 1),
    opacity 600ms cubic-bezier(0.16, 1, 0.3, 1)
  `;

  document.body.appendChild(flyer);
  flyer.getBoundingClientRect(); // force reflow

  const targetX = destRect.left + destRect.width / 2 - (srcRect.left + srcRect.width / 2);
  const targetY = destRect.top + destRect.height / 2 - (srcRect.top + srcRect.height / 2);

  flyer.style.transform = `translate(${targetX}px, ${targetY}px)`;
  flyer.style.width = "40px";
  flyer.style.height = "40px";
  flyer.style.opacity = "0.1";

  setTimeout(() => {
    flyer.remove();
    targetIcon.classList.add("pulse-active");
    setTimeout(() => {
      targetIcon.classList.remove("pulse-active");
    }, 300);
  }, 600);
}

window.Cart = {
  previousCart: null,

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

  async addToCart(productId, variantId, qty = 1, silent = false, triggerBtn = null) {
    try {
      if (triggerBtn && !silent) {
        morphButtonToSuccess(triggerBtn);
        let img = null;
        const card = triggerBtn.closest('.product-card');
        if (card) {
          img = card.querySelector('.product-card-img-wrapper img');
        } else {
          img = document.getElementById('pdp-main-img');
        }

        const cartIcon = document.querySelector('header button[onclick*="toggleCartDrawer"]') || 
                           document.querySelector('.nav-btn[data-path="/cart"]');
                           
        if (img && cartIcon) {
          triggerFlyToCart(img, cartIcon);
        }
      }

      const cart = await window.API.postJSON("/api/cart", {
        product_id: productId,
        variant_id: variantId,
        qty: qty
      });
      
      this.refreshCartUI(cart);

      if (cart.warning) {
        alert(cart.warning);
      }

      if (!silent && !triggerBtn) {
        this.openDrawer();
        setTimeout(() => {
          this.closeDrawer();
        }, 2500);
      }
    } catch (err) {
      console.error("Failed to add to cart:", err);
      if (err.status === 401 || (err.message && err.message.includes("log in"))) {
        window.showAuthModal();
      } else {
        alert(err.message || "Failed to add item to cart.");
      }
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

  async removeItemWithAnimation(itemId) {
    const row = document.getElementById(`cart-row-${itemId}`);
    if (row) {
      row.style.height = `${row.offsetHeight}px`;
      row.getBoundingClientRect(); // force reflow
      row.classList.add("collapsing");
      setTimeout(async () => {
        await this.removeItem(itemId);
      }, 350);
    } else {
      await this.removeItem(itemId);
    }
  },

  refreshCartUI(cart) {
    if (!cart || !cart.items) return;
    
    // 1. Update header badge count
    const totalQty = cart.items.reduce((sum, item) => sum + item.qty, 0);
    ["cart-count", "cart-count-badge", "cart-count-badge-mobile"].forEach(id => {
      const el = document.getElementById(id);
      if (el) {
        const prevCount = el.textContent;
        el.textContent = totalQty;
        if (prevCount !== String(totalQty)) {
          el.classList.add("scale-in-active");
          setTimeout(() => el.classList.remove("scale-in-active"), 200);
        }
      }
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
      const canMicroUpdate = this.previousCart && 
                             this.previousCart.items.length === cart.items.length && 
                             this.previousCart.items.every((prev, i) => prev.id === cart.items[i].id);

      if (canMicroUpdate) {
        cart.items.forEach((item, i) => {
          const prevItem = this.previousCart.items[i];
          if (prevItem.qty !== item.qty) {
            const qtySpan = document.getElementById(`qty-${item.id}`);
            if (qtySpan) {
              window.rollTransition(qtySpan, String(item.qty));
            }
          }
          const prevPriceText = `₹${prevItem.selling_price * prevItem.qty}`;
          const newPriceText = `₹${item.selling_price * item.qty}`;
          if (prevPriceText !== newPriceText) {
            const priceSpan = document.getElementById(`price-block-${item.id}`);
            if (priceSpan) {
              priceSpan.textContent = newPriceText;
              priceSpan.classList.add("highlight-flash");
              setTimeout(() => priceSpan.classList.remove("highlight-flash"), 400);
            }
          }
        });
      } else {
        list.innerHTML = cart.items.map(item => `
          <div class="cart-item-row" id="cart-row-${item.id}">
            <img src="${item.image}" alt="${item.title}">
            <div class="cart-item-info">
              <h4 class="cart-item-title">${item.title}</h4>
              <span class="cart-item-variant">Color: ${item.color}</span>
              <div class="cart-qty-row">
                <button class="qty-btn" onclick="window.Cart.updateItemQty(${item.id}, ${item.qty - 1})">-</button>
                <span class="cart-item-qty" id="qty-${item.id}">${item.qty}</span>
                <button class="qty-btn" onclick="window.Cart.updateItemQty(${item.id}, ${item.qty + 1})">+</button>
              </div>
            </div>
            <div class="cart-item-price-block">
              <span class="cart-item-price" id="price-block-${item.id}">₹${item.selling_price * item.qty}</span>
              ${item.mrp > item.selling_price ? `<span style="font-size: 0.75rem; text-decoration: line-through; color: var(--text-secondary);">₹${item.mrp * item.qty}</span>` : ""}
            </div>
            <button class="cart-item-remove" onclick="window.Cart.removeItemWithAnimation(${item.id})">&times;</button>
          </div>
        `).join("");
      }
    }

    // Save for next comparison
    this.previousCart = cart;

    // 3. Update Footer Totals with Highlight Flash
    const priceFields = [
      { id: "cart-subtotal", val: `₹${cart.summary.subtotal}` },
      { id: "cart-discounts", val: `-₹${cart.summary.discount_total}` },
      { id: "cart-delivery", val: cart.summary.delivery_fee > 0 ? `₹${cart.summary.delivery_fee}` : "FREE" },
      { id: "cart-total", val: `₹${cart.summary.total}` }
    ];

    priceFields.forEach(field => {
      const el = document.getElementById(field.id);
      if (el) {
        const prevText = el.textContent;
        if (prevText !== field.val) {
          el.textContent = field.val;
          el.classList.add("highlight-flash");
          setTimeout(() => el.classList.remove("highlight-flash"), 400);
        }
      }
    });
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
