// Admin Dashboard Controller for Smart Cart

let activePanel = "overview";
let currentSupplierId = null;
let currentOrderId = null;

// Valid progressive order status transitions map
const TRANSITION_MAP = {
    "placed": ["confirmed", "cancelled"],
    "confirmed": ["packed", "cancelled"],
    "packed": ["shipped", "cancelled"],
    "shipped": ["out_for_delivery"],
    "out_for_delivery": ["delivered"],
    "delivered": ["returned"],
    "returned": ["refunded"],
    "cancelled": [],
    "refunded": []
};

document.addEventListener("DOMContentLoaded", async () => {
  // Load initial view
  await loadOverviewAnalytics();
});

// Panel switcher
window.switchPanel = async (panelName) => {
  activePanel = panelName;
  
  // Update sidebar buttons
  document.querySelectorAll(".admin-nav-btn").forEach(btn => {
    btn.classList.remove("active");
    if (btn.textContent.toLowerCase().includes(panelName)) {
      btn.classList.add("active");
    }
  });

  // Toggle panels
  document.querySelectorAll(".admin-panel").forEach(p => p.classList.remove("active"));
  document.getElementById(`panel-${panelName}`).classList.add("active");

  // Load relevant data
  if (panelName === "overview") await loadOverviewAnalytics();
  else if (panelName === "products") await loadAdminProducts();
  else if (panelName === "homepage-slides") await loadAdminSlides();
  else if (panelName === "coupons") await loadAdminCoupons();
  else if (panelName === "suppliers") {
    await loadAdminSuppliers();
    await populateCostMappingProductSelect();
  }
  else if (panelName === "orders") await loadAdminOrders();
};

// ==========================================
// 1. OVERVIEW & ANALYTICS
// ==========================================
async function loadOverviewAnalytics() {
  try {
    const data = await window.API.getJSON("/api/admin/analytics/overview");
    
    // Revenue calculations
    let todayRev = 0;
    let todayOrders = 0;
    const todayStr = new Date().toISOString().split("T")[0];
    const todayData = data.daily_orders_revenue.find(d => d.date === todayStr);
    if (todayData) {
      todayRev = todayData.revenue;
      todayOrders = todayData.order_count;
    }

    document.getElementById("stat-revenue").textContent = `₹${todayRev}`;
    document.getElementById("stat-orders").textContent = todayOrders;
    document.getElementById("stat-abandonment").textContent = `${data.cart_abandonment_rate}%`;
    document.getElementById("stat-unassigned").textContent = data.unassigned_products_count;

    // Render best sellers list
    const bestSellersBox = document.getElementById("best-sellers-list");
    if (data.best_sellers.length === 0) {
      bestSellersBox.innerHTML = `<p style="font-size:0.8rem; color:var(--text-secondary);">No items sold in the last 7 days.</p>`;
    } else {
      bestSellersBox.innerHTML = data.best_sellers.map(item => `
        <div style="display:flex; justify-content:space-between; font-size:0.85rem; border-bottom:1px dashed rgba(0,0,0,0.05); padding-bottom:6px;">
          <span>${item.title}</span>
          <span style="font-weight:bold; color:var(--accent-secondary);">${item.units_sold} units</span>
        </div>
      `).join("");
    }

    // Render low stock list
    const lowStockBox = document.getElementById("low-stock-list");
    if (data.low_stock.length === 0) {
      lowStockBox.innerHTML = `<p style="font-size:0.8rem; color:var(--accent-secondary);">All items are well stocked.</p>`;
    } else {
      lowStockBox.innerHTML = data.low_stock.map(item => `
        <div style="display:flex; justify-content:space-between; font-size:0.85rem; border-bottom:1px dashed rgba(0,0,0,0.05); padding-bottom:6px;">
          <span>${item.title}</span>
          <span style="font-weight:bold; color:var(--error);">${item.stock_qty} left</span>
        </div>
      `).join("");
    }

    // Render simple sales trend bars
    const chartBox = document.getElementById("chart-bars-container");
    if (data.daily_orders_revenue.length === 0) {
      chartBox.innerHTML = `<p style="font-size:0.8rem; color:var(--text-secondary); width:100%; text-align:center; padding-bottom:50px;">No sales data available yet.</p>`;
    } else {
      const maxRev = Math.max(...data.daily_orders_revenue.map(d => d.revenue), 1000);
      chartBox.innerHTML = data.daily_orders_revenue.map(d => {
        const heightPercent = (d.revenue / maxRev) * 100;
        return `
          <div style="display:flex; flex-direction:column; align-items:center; flex:1; gap:6px;">
            <span style="font-size:0.7rem; font-weight:bold; color:var(--accent-primary);">₹${d.revenue}</span>
            <div style="width:24px; height:${Math.max(5, heightPercent * 1.2)}px; background:var(--accent-primary); border-radius:4px 4px 0 0;"></div>
            <span style="font-size:0.65rem; color:var(--text-secondary);">${d.date.substring(8, 10)}</span>
          </div>
        `;
      }).join("");
    }

  } catch (err) {
    console.error(err);
  }
}

// ==========================================
// 2. PRODUCTS CRUD
// ==========================================
async function loadAdminProducts() {
  const body = document.getElementById("table-products-body");
  try {
    const prods = await window.API.getJSON("/api/admin/products");
    body.innerHTML = prods.map(p => `
      <tr>
        <td>${p.id}</td>
        <td style="font-weight:bold;">${p.title}</td>
        <td>Category #${p.id}</td>
        <td>₹${p.price}</td>
        <td>₹${p.selling_price}</td>
        <td>${p.brand || "N/A"}</td>
        <td style="color: ${p.has_supplier ? 'var(--accent-secondary)' : 'var(--error)'}; font-weight:bold;">
          ${p.has_supplier ? 'Yes' : 'No'}
        </td>
        <td>
          ${p.variants.map(v => `${v.color}: <strong>${v.stock_qty}</strong>`).join("<br>")}
        </td>
        <td>
          <button class="btn-cta" onclick="deleteAdminProduct(${p.id})" style="background:var(--error); font-size:0.75rem; padding:4px 8px; min-height:28px;">Delete</button>
        </td>
      </tr>
    `).join("");
  } catch (err) {
    console.error(err);
  }
}

window.openAddProductModal = () => document.getElementById("modal-product").style.display = "flex";
window.closeProductModal = () => document.getElementById("modal-product").style.display = "none";

window.submitAddProduct = async () => {
  const title = document.getElementById("prod-title").value.trim();
  const description = document.getElementById("prod-desc").value.trim();
  const slug = document.getElementById("prod-slug").value.trim();
  const price = parseInt(document.getElementById("prod-price").value);
  const selling = parseInt(document.getElementById("prod-selling").value);
  const cat = parseInt(document.getElementById("prod-category").value);
  const brand = document.getElementById("prod-brand").value.trim();

  if (!title || !slug || isNaN(price) || isNaN(selling)) {
    alert("Please fill in all required fields.");
    return;
  }

  try {
    const newProd = await window.API.postJSON("/api/admin/products", {
      title, description, slug, price, selling_price: selling, category_id: cat, brand
    });

    // Seed a default variant so it shows on PLP/PDP immediately
    await window.API.postJSON(`/api/admin/products/${newProd.id}/variants`, {
      color: "Black",
      stock_qty: 50,
      sku: `${slug.toUpperCase()}-BLK`
    });

    closeProductModal();
    await loadAdminProducts();
  } catch (err) {
    alert(err.message || "Failed to create product.");
  }
};

window.deleteAdminProduct = async (id) => {
  if (!confirm("Are you sure you want to delete this product?")) return;
  try {
    await window.API.deleteJSON(`/api/admin/products/${id}`);
    await loadAdminProducts();
  } catch (err) {
    alert(err.message);
  }
};

// ==========================================
// 3. HOMEPAGE SLIDES
// ==========================================
async function loadAdminSlides() {
  const body = document.getElementById("table-slides-body");
  try {
    const slides = await window.API.getJSON("/api/admin/homepage-slides");
    body.innerHTML = slides.map(s => `
      <tr>
        <td>${s.id}</td>
        <td style="text-transform:uppercase; font-size:0.75rem;">${s.type}</td>
        <td><img src="${s.image_url}" style="width:80px; height:45px; object-fit:cover; border-radius:4px;"></td>
        <td>${s.title || "N/A"}</td>
        <td>${s.active ? 'Yes' : 'No'}</td>
        <td>
          <button class="btn-cta" onclick="deleteAdminSlide(${s.id})" style="background:var(--error); font-size:0.75rem; padding:4px 8px; min-height:28px;">Delete</button>
        </td>
      </tr>
    `).join("");
  } catch (err) {
    console.error(err);
  }
}

window.openAddSlideModal = () => document.getElementById("modal-slide").style.display = "flex";
window.closeSlideModal = () => document.getElementById("modal-slide").style.display = "none";

window.submitAddSlide = async () => {
  const type = document.getElementById("slide-type").value;
  const image = document.getElementById("slide-image").value.trim();
  const title = document.getElementById("slide-title").value.trim();
  const subtitle = document.getElementById("slide-subtitle").value.trim();

  if (!image) {
     alert("Image URL is required.");
     return;
  }

  try {
    await window.API.postJSON("/api/admin/homepage-slides", {
      type, image_url: image, title, subtitle
    });
    closeSlideModal();
    await loadAdminSlides();
  } catch (err) {
    alert(err.message);
  }
};

window.deleteAdminSlide = async (id) => {
  try {
    await window.API.deleteJSON(`/api/admin/homepage-slides/${id}`);
    await loadAdminSlides();
  } catch (err) {
    alert(err.message);
  }
};

// ==========================================
// 4. COUPON CODES
// ==========================================
async function loadAdminCoupons() {
  const body = document.getElementById("table-coupons-body");
  try {
    const coupons = await window.API.getJSON("/api/admin/coupons");
    body.innerHTML = coupons.map(c => `
      <tr>
        <td>${c.id}</td>
        <td style="font-weight:bold;">${c.code}</td>
        <td>${c.discount_type}</td>
        <td>${c.discount_type === 'percent' ? `${c.discount_value}%` : `₹${c.discount_value}`}</td>
        <td>₹${c.min_cart_value}</td>
        <td>${c.active ? 'Yes' : 'No'}</td>
        <td>${c.expires_at ? new Date(c.expires_at).toLocaleDateString() : 'N/A'}</td>
        <td>
          <button class="btn-cta" onclick="deleteAdminCoupon(${c.id})" style="background:var(--error); font-size:0.75rem; padding:4px 8px; min-height:28px;">Delete</button>
        </td>
      </tr>
    `).join("");
  } catch (err) {
    console.error(err);
  }
}

window.openAddCouponModal = () => document.getElementById("modal-coupon").style.display = "flex";
window.closeCouponModal = () => document.getElementById("modal-coupon").style.display = "none";

window.submitAddCoupon = async () => {
  const code = document.getElementById("coup-code").value.trim();
  const type = document.getElementById("coup-type").value;
  const value = parseInt(document.getElementById("coup-value").value);
  const minVal = parseInt(document.getElementById("coup-min").value);

  if (!code || isNaN(value)) {
    alert("Please enter a code and discount value.");
    return;
  }

  try {
    await window.API.postJSON("/api/admin/coupons", {
      code, discount_type: type, discount_value: value, min_cart_value: minVal
    });
    closeCouponModal();
    await loadAdminCoupons();
  } catch (err) {
    alert(err.message);
  }
};

window.deleteAdminCoupon = async (id) => {
  try {
    await window.API.deleteJSON(`/api/admin/coupons/${id}`);
    await loadAdminCoupons();
  } catch (err) {
    alert(err.message);
  }
};

// ==========================================
// 5. SUPPLIERS AND COSTS
// ==========================================
async function loadAdminSuppliers() {
  const body = document.getElementById("table-suppliers-body");
  try {
    const suppliers = await window.API.getJSON("/api/admin/suppliers");
    body.innerHTML = suppliers.map(s => `
      <tr onclick="selectSupplier(${s.id}, '${s.name}')" style="cursor:pointer;">
        <td>${s.id}</td>
        <td style="font-weight:bold;">${s.name}</td>
        <td>${s.avg_dispatch_days} days</td>
        <td>${s.active ? 'Yes' : 'No'}</td>
        <td>
          <button class="btn-cta" onclick="openCostMappingModal(event, ${s.id})" style="font-size:0.75rem; padding:4px 8px; min-height:28px;">Map Cost</button>
        </td>
      </tr>
    `).join("");
  } catch (err) {
    console.error(err);
  }
}

window.selectSupplier = async (id, name) => {
  currentSupplierId = id;
  document.getElementById("supplier-details-title").textContent = `Product Cost mappings for: ${name}`;
  await loadSupplierProducts();
};

async function loadSupplierProducts() {
  const list = document.getElementById("supplier-products-list");
  if (!currentSupplierId) return;

  try {
    const products = await window.API.getJSON(`/api/admin/suppliers/${currentSupplierId}/products`);
    if (products.length === 0) {
      list.innerHTML = `<p style="font-size:0.85rem; color:var(--text-secondary);">No products mapped to this supplier yet.</p>`;
      return;
    }

    list.innerHTML = products.map(p => `
      <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid rgba(0,0,0,0.03); padding-bottom:8px;">
        <div>
          <h5 style="margin:0; font-size:0.85rem;">${p.title}</h5>
          <span style="font-size:0.75rem; color:var(--text-secondary);">Cost Price: <strong>₹${p.cost_price}</strong></span>
        </div>
        <button class="btn-cta" onclick="removeSupplierProductMapping(${p.id})" style="background:var(--error); font-size:0.75rem; padding:2px 6px; min-height:24px;">Remove</button>
      </div>
    `).join("");
  } catch (err) {
    console.error(err);
  }
}

window.openAddSupplierModal = () => document.getElementById("modal-supplier").style.display = "flex";
window.closeSupplierModal = () => document.getElementById("modal-supplier").style.display = "none";

window.submitAddSupplier = async () => {
  const name = document.getElementById("sup-name").value.trim();
  const email = document.getElementById("sup-email").value.trim();
  const phone = document.getElementById("sup-phone").value.trim();
  const pincode = document.getElementById("sup-pincode").value.trim();
  const dispatch = parseInt(document.getElementById("sup-dispatch").value);

  if (!name || !email || !pincode) {
     alert("Please fill in required fields.");
     return;
  }

  try {
    await window.API.postJSON("/api/admin/suppliers", {
      name, contact_email: email, contact_phone: phone, dispatch_pincode: pincode, avg_dispatch_days: dispatch
    });
    closeSupplierModal();
    await loadAdminSuppliers();
  } catch (err) {
    alert(err.message);
  }
};

// Cost Mappings
window.openCostMappingModal = (event, supplierId) => {
  event.stopPropagation(); // Prevent selection trigger
  currentSupplierId = supplierId;
  document.getElementById("modal-cost-mapping").style.display = "flex";
};

window.closeCostMappingModal = () => {
  document.getElementById("modal-cost-mapping").style.display = "none";
};

async function populateCostMappingProductSelect() {
  const select = document.getElementById("map-product-select");
  try {
    const products = await window.API.getJSON("/api/admin/products");
    select.innerHTML = products.map(p => `<option value="${p.id}">${p.title}</option>`).join("");
  } catch (err) {
    console.error(err);
  }
}

window.submitCostMapping = async () => {
  const prodId = parseInt(document.getElementById("map-product-select").value);
  const cost = parseInt(document.getElementById("map-cost-price").value);

  if (isNaN(cost)) {
    alert("Please enter a valid cost price.");
    return;
  }

  try {
    await window.API.postJSON(`/api/admin/suppliers/${currentSupplierId}/products`, {
      product_id: prodId,
      cost_price: cost
    });
    closeCostMappingModal();
    await loadSupplierProducts();
  } catch (err) {
    alert(err.message);
  }
};

window.removeSupplierProductMapping = async (mappingId) => {
  try {
    await window.API.deleteJSON(`/api/admin/suppliers/products/${mappingId}`);
    await loadSupplierProducts();
  } catch (err) {
    alert(err.message);
  }
};

// ==========================================
// 6. ORDERS DASHBOARD
// ==========================================
window.loadAdminOrders = async () => {
  const body = document.getElementById("table-orders-body");
  const statusFilter = document.getElementById("order-status-filter").value;
  document.getElementById("admin-order-modal-view").style.display = "none";

  try {
    const orders = await window.API.getJSON(`/api/admin/orders?status=${statusFilter}`);
    if (orders.length === 0) {
      body.innerHTML = `<tr><td colspan="6" style="text-align:center; padding:20px; color:var(--text-secondary);">No orders found matching filter.</td></tr>`;
      return;
    }

    body.innerHTML = orders.map(o => `
      <tr onclick="viewAdminOrderDetails(${o.id})" style="cursor:pointer;">
        <td>#${o.id}</td>
        <td style="font-weight:bold;">${o.customer_name}</td>
        <td>${o.placed_at}</td>
        <td>₹${o.total}</td>
        <td><span class="order-status-badge badge-${o.status}">${o.status}</span></td>
        <td>
          <button class="btn-cta" style="font-size:0.75rem; padding:4px 8px; min-height:28px;">View Detail</button>
        </td>
      </tr>
    `).join("");
  } catch (err) {
    console.error(err);
  }
};

window.viewAdminOrderDetails = async (orderId) => {
  currentOrderId = orderId;
  const modal = document.getElementById("admin-order-modal-view");
  modal.style.display = "flex";

  try {
    const order = await window.API.getJSON(`/api/admin/orders/${orderId}`);
    document.getElementById("admin-detail-order-number").textContent = `Order Fulfillment Details #${order.id}`;

    // Render Items
    let allRouted = true;
    document.getElementById("admin-detail-items-list").innerHTML = order.items.map(item => {
      if (!item.supplier_id) allRouted = false;
      return `
        <div style="display:flex; justify-content:space-between; align-items:center; border-bottom:1px solid rgba(0,0,0,0.03); padding-bottom:8px;">
          <div>
            <h5 style="margin:0; font-size:0.85rem;">${item.title} x${item.qty}</h5>
            <span style="font-size:0.75rem; color:var(--text-secondary);">Supplier: <strong>${item.supplier_name}</strong></span>
          </div>
          ${item.tracking_id ? `<span style="font-size:0.75rem; background:var(--glass-tint-blue); padding:2px 6px; border-radius:4px;">Tracking: ${item.tracking_id}</span>` : ""}
        </div>
      `;
    }).join("");

    // Hide/Show manual routing button
    const btnRouting = document.getElementById("btn-manual-routing");
    if (allRouted) {
      btnRouting.style.display = "none";
    } else {
      btnRouting.style.display = "block";
    }

    // Populate transitions dropdown based on status transition rules map
    const select = document.getElementById("admin-transition-status-select");
    const allowedNext = TRANSITION_MAP[order.status] || [];
    
    if (allowedNext.length === 0) {
      select.innerHTML = `<option value="">No valid next transitions (Final state reached)</option>`;
    } else {
      select.innerHTML = allowedNext.map(st => `<option value="${st}">${st.replace("_", " ").toUpperCase()}</option>`).join("");
    }

    toggleTrackingIdField();

  } catch (err) {
     console.error(err);
  }
};

window.hideAdminOrderModal = () => {
  document.getElementById("admin-order-modal-view").style.display = "none";
};

window.toggleTrackingIdField = () => {
  const select = document.getElementById("admin-transition-status-select");
  const fieldContainer = document.getElementById("admin-tracking-field-container");
  if (select.value === "shipped") {
    fieldContainer.style.display = "flex";
  } else {
    fieldContainer.style.display = "none";
  }
};

window.triggerManualRouting = async () => {
  try {
    await window.API.postJSON(`/api/admin/orders/${currentOrderId}/route-to-supplier`);
    alert("Order routed successfully.");
    await viewAdminOrderDetails(currentOrderId);
  } catch (err) {
    alert(err.message || "Failed to route order.");
  }
};

window.submitStatusUpdate = async () => {
  const select = document.getElementById("admin-transition-status-select");
  const trackingInput = document.getElementById("admin-tracking-input");
  const noteInput = document.getElementById("admin-note-input");

  const statusVal = select.value;
  const trackingId = trackingInput.value.trim();
  const note = noteInput.value.trim();

  if (!statusVal) {
     alert("No valid status selected.");
     return;
  }

  try {
    await window.API.patchJSON(`/api/admin/orders/${currentOrderId}/status`, {
      status: statusVal,
      tracking_id: trackingId || null,
      note: note || null
    });
    
    // Clear inputs
    trackingInput.value = "";
    noteInput.value = "";
    
    // Reload Details & Table
    await viewAdminOrderDetails(currentOrderId);
    await loadAdminOrders();
  } catch (err) {
    alert(err.message || "Failed to update status transition.");
  }
};
