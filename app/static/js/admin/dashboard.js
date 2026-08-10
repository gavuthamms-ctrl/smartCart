// Playful-Premium Admin Dashboard JavaScript Controller
let activePanel = "overview";
let currentSupplierId = null;
let currentOrderId = null;
let salesChartInstance = null;
let categoryChartInstance = null;

// Product Editor State
let currentSpecs = [];
let currentVariants = [];
let categoriesList = []; // flat categories mapping

document.addEventListener("DOMContentLoaded", async () => {
  // Load categories list cache first
  await cacheCategories();
  // Load initial panel
  await loadOverviewAnalytics();
});

async function cacheCategories() {
  try {
    const cats = await window.API.getJSON("/api/categories");
    // Flatten categories list for dropdown selection
    categoriesList = [];
    cats.forEach(parent => {
      categoriesList.push({ id: parent.id, name: parent.name, is_parent: true });
      if (parent.children) {
        parent.children.forEach(child => {
          categoriesList.push({ id: child.id, name: `${parent.name} > ${child.name}`, is_parent: false });
        });
      }
    });
    
    // Populate Category Filters and editor dropdowns
    const filterSelect = document.getElementById("catalog-category-filter");
    if (filterSelect) {
      filterSelect.innerHTML = '<option value="">All Categories</option>' + categoriesList.map(c => `
        <option value="${c.id}">${c.name}</option>
      `).join("");
    }

    const formSelect = document.getElementById("form-category");
    if (formSelect) {
      formSelect.innerHTML = categoriesList.map(c => `
        <option value="${c.id}">${c.name}</option>
      `).join("");
    }
  } catch (err) {
    console.error("Failed to load categories:", err);
  }
}

// Switch navigation panel
window.switchPanel = async (panelName) => {
  activePanel = panelName;
  
  // Highlight active sidebar item
  document.querySelectorAll(".admin-nav-btn").forEach(btn => {
    btn.classList.remove("active");
  });
  const activeBtn = document.getElementById(`btn-${panelName}`);
  if (activeBtn) activeBtn.classList.add("active");

  // Show active panel
  document.querySelectorAll(".admin-panel").forEach(p => p.classList.remove("active"));
  document.getElementById(`panel-${panelName}`).classList.add("active");

  // Load appropriate data
  if (panelName === "overview") await loadOverviewAnalytics();
  else if (panelName === "products") {
    hideProductFormPanel();
    await loadAdminProducts();
  }
  else if (panelName === "orders") {
    hideOrderDetailPanel();
    await loadAdminOrders();
  }
  else if (panelName === "coupons") await loadAdminCoupons();
  else if (panelName === "suppliers") {
    await loadAdminSuppliers();
    await populateCostMappingProductSelect();
  }
  else if (panelName === "homepage-slides") await loadAdminSlides();
};

// ==========================================
// 1. OVERVIEW & ANALYTICS (Chart.js)
// ==========================================
async function loadOverviewAnalytics() {
  try {
    const data = await window.API.getJSON("/api/admin/analytics/overview");
    
    // Set Stat cards
    document.getElementById("stat-revenue").textContent = `₹${data.totals.total_revenue.toLocaleString()}`;
    const revChangeEl = document.getElementById("stat-revenue-change");
    const changeVal = data.totals.revenue_change_percent;
    revChangeEl.textContent = `${changeVal >= 0 ? '▲' : '▼'} ${Math.abs(changeVal)}% vs last week`;
    revChangeEl.className = `change ${changeVal >= 0 ? 'up' : 'down'}`;

    document.getElementById("stat-items-sold").textContent = data.totals.total_items_sold;
    document.getElementById("stat-delivered").textContent = data.totals.total_orders_delivered;
    document.getElementById("stat-transit").textContent = data.totals.orders_in_transit;

    // Render Sales Trend Chart.js
    const trendCtx = document.getElementById("salesTrendChart").getContext("2d");
    if (salesChartInstance) salesChartInstance.destroy();
    salesChartInstance = new Chart(trendCtx, {
      type: 'line',
      data: {
        labels: data.daily_orders_revenue.map(d => d.date.substring(5, 10)),
        datasets: [{
          label: 'Revenue (₹)',
          data: data.daily_orders_revenue.map(d => d.revenue),
          borderColor: '#3B5FE0',
          backgroundColor: 'rgba(59, 95, 224, 0.1)',
          fill: true,
          tension: 0.3,
          borderWidth: 3
        }]
      },
      options: {
        responsive: true,
        plugins: { legend: { display: false } },
        scales: { y: { beginAtZero: true } }
      }
    });

    // Render Category Performance Chart.js
    const catCtx = document.getElementById("categoryChart").getContext("2d");
    if (categoryChartInstance) categoryChartInstance.destroy();
    categoryChartInstance = new Chart(catCtx, {
      type: 'doughnut',
      data: {
        labels: data.category_performance.map(c => c.category),
        datasets: [{
          data: data.category_performance.map(c => c.units),
          backgroundColor: ['#3B5FE0', '#fccc38', '#2ecc71', '#9b59b6', '#e67e22']
        }]
      },
      options: {
        responsive: true,
        plugins: { legend: { position: 'bottom' } }
      }
    });

    // Render Best Sellers Table
    const bestSellersBody = document.getElementById("overview-best-sellers");
    if (data.best_sellers.length === 0) {
      bestSellersBody.innerHTML = `<tr><td colspan="3" style="text-align:center;">No data</td></tr>`;
    } else {
      bestSellersBody.innerHTML = data.best_sellers.map(item => `
        <tr>
          <td style="display:flex; align-items:center; gap:10px;">
            ${item.thumbnail ? `<img src="${item.thumbnail}" style="width:30px; height:30px; object-fit:cover; border-radius:4px;">` : ""}
            <strong>${item.title}</strong>
          </td>
          <td>${item.units_sold}</td>
          <td>₹${item.revenue.toLocaleString()}</td>
        </tr>
      `).join("");
    }

    // Render Low Stock Alert Table
    const lowStockBody = document.getElementById("overview-low-stock");
    if (data.low_stock.length === 0) {
      lowStockBody.innerHTML = `<tr><td colspan="3" style="text-align:center; color:#2ecc71;">All stock levels healthy.</td></tr>`;
    } else {
      lowStockBody.innerHTML = data.low_stock.map(item => `
        <tr>
          <td><strong>${item.sku}</strong><br><small>${item.title}</small></td>
          <td style="color:#e74c3c; font-weight:bold;">${item.stock_qty} left</td>
          <td><button class="btn-cta" onclick="editProductFromLowStock(${item.product_id})" style="padding:4px 8px; font-size:0.75rem;">Edit Stock</button></td>
        </tr>
      `).join("");
    }

    // Render Coupons Engine Performance
    const couponsBody = document.getElementById("overview-coupons");
    if (data.coupon_performance.length === 0) {
      couponsBody.innerHTML = `<tr><td colspan="3" style="text-align:center;">No coupon redemptions recorded yet.</td></tr>`;
    } else {
      couponsBody.innerHTML = data.coupon_performance.map(c => `
        <tr>
          <td><strong style="color:var(--primary-color);">${c.code}</strong></td>
          <td>${c.redemptions} usage(s)</td>
          <td>₹${c.total_discount.toLocaleString()} total saved</td>
        </tr>
      `).join("");
    }

  } catch (err) {
    console.error("Overview Analytics Error:", err);
  }
}

function editProductFromLowStock(productId) {
  switchPanel('products');
  setTimeout(() => {
    showProductEditForm(productId);
  }, 100);
}

// ==========================================
// 2. PRODUCT MANAGEMENT & BULK ACTIONS
// ==========================================
let selectedProductIds = new Set();

async function loadAdminProducts() {
  const searchVal = document.getElementById("catalog-search-input").value;
  const categoryVal = document.getElementById("catalog-category-filter").value;
  const body = document.getElementById("table-products-body");
  
  try {
    const url = `/api/admin/products?search=${encodeURIComponent(searchVal)}&category_id=${categoryVal}`;
    const products = await window.API.getJSON(url);
    
    selectedProductIds.clear();
    document.getElementById("select-all-products").checked = false;
    document.getElementById("product-bulk-bar").style.display = "none";

    body.innerHTML = products.map(p => {
      // Find thumbnail URL from variants safely
      let thumb = "";
      if (p.variants && p.variants.length > 0) {
        const firstVar = p.variants[0];
        if (firstVar.images && firstVar.images.length > 0) {
          const firstImg = firstVar.images[0];
          thumb = typeof firstImg === 'string' ? firstImg : (firstImg.url || "");
        }
      }
      
      return `
        <tr>
          <td><input type="checkbox" class="product-select-chk" data-id="${p.id}" onchange="toggleProductSelection(${p.id})"></td>
          <td>${thumb ? `<img src="${thumb}" style="width:50px; height:50px; object-fit:cover; border-radius:8px; border:1px solid #ddd;">` : "No image"}</td>
          <td><strong>${p.title}</strong><br><small style="color:#777;">Brand: ${p.brand}</small></td>
          <td>${p.category_name}</td>
          <td>₹${p.selling_price} <br><small style="color:#999; text-decoration:line-through;">₹${p.mrp}</small></td>
          <td>${p.total_stock} units</td>
          <td>
            <label class="switch" style="display:inline-block; position:relative; width:44px; height:24px;">
              <input type="checkbox" ${p.active ? 'checked' : ''} onchange="toggleProductActive(${p.id}, this.checked)" style="opacity:0; width:0; height:0;">
              <span class="slider" style="position:absolute; cursor:pointer; top:0; left:0; right:0; bottom:0; background-color:#ccc; border-radius:24px; transition:0.3s; ${p.active ? 'background-color:var(--primary-color);' : ''}"></span>
            </label>
          </td>
          <td>
            <div style="display:flex; gap:6px;">
              <button class="btn-cta" onclick="showProductEditForm(${p.id})" style="padding:4px 8px; font-size:0.75rem;">Edit</button>
              <button class="btn-cta" onclick="deleteProduct(${p.id})" style="padding:4px 8px; font-size:0.75rem; background:#e74c3c;">Delete</button>
            </div>
          </td>
        </tr>
      `;
    }).join("");
  } catch (err) {
    console.error("Load Products Error:", err);
  }
}

window.toggleProductSelection = (id) => {
  if (selectedProductIds.has(id)) {
    selectedProductIds.delete(id);
  } else {
    selectedProductIds.add(id);
  }
  updateBulkBar();
};

window.toggleSelectAllProducts = () => {
  const chkAll = document.getElementById("select-all-products").checked;
  const checkboxes = document.querySelectorAll(".product-select-chk");
  
  selectedProductIds.clear();
  checkboxes.forEach(cb => {
    cb.checked = chkAll;
    const id = parseInt(cb.getAttribute("data-id"));
    if (chkAll) selectedProductIds.add(id);
  });
  updateBulkBar();
};

function updateBulkBar() {
  const bar = document.getElementById("product-bulk-bar");
  const countSpan = document.getElementById("bulk-select-count");
  if (selectedProductIds.size > 0) {
    bar.style.display = "flex";
    countSpan.textContent = `${selectedProductIds.size} products selected`;
  } else {
    bar.style.display = "none";
  }
}

window.triggerBulkStatus = async (activeState) => {
  try {
    await window.API.patchJSON("/api/admin/products/bulk-status", {
      product_ids: Array.from(selectedProductIds),
      active: activeState
    });
    await loadAdminProducts();
  } catch (err) {
    alert(err.message || "Failed to update bulk status.");
  }
};

window.toggleProductActive = async (id, activeState) => {
  try {
    // Re-fetch detail, modify active, and save
    const p = await window.API.getJSON(`/api/admin/products/${id}`);
    p.active = activeState;
    // Map Pydantic spec structure format
    p.variants = p.variants.map(v => ({
      id: v.id,
      color: v.color,
      sku: v.sku,
      stock_qty: v.stock_qty,
      images: v.images
    }));
    await window.API.putJSON(`/api/admin/products/${id}`, p);
    await loadAdminProducts();
  } catch (err) {
    alert(err.message || "Failed to toggle status.");
    await loadAdminProducts();
  }
};

window.deleteProduct = async (id) => {
  if (!confirm("Are you sure you want to delete this product and its variants? This will also remove associated Cloudinary images.")) return;
  try {
    await window.API.deleteJSON(`/api/admin/products/${id}`);
    await loadAdminProducts();
  } catch (err) {
    alert(err.message || "Failed to delete product.");
  }
};

// ==========================================
// 2A. CREATE / EDIT PRODUCT FORM
// ==========================================
window.showProductCreateForm = () => {
  document.getElementById("product-list-view").style.display = "none";
  document.getElementById("product-form-panel").style.display = "block";
  document.getElementById("product-form-title").textContent = "Add New Product";
  document.getElementById("product-editor-form").reset();
  document.getElementById("edit-product-id").value = "";
  
  currentSpecs = [
    { key: "Warranty", value: "1 Year" }
  ];
  currentVariants = [
    {
      id: null,
      color: "Black",
      sku: "",
      stock_qty: 10,
      images: []
    }
  ];
  
  renderSpecsRepeater();
  renderVariantsRepeater();
};

window.showProductEditForm = async (id) => {
  document.getElementById("product-list-view").style.display = "none";
  document.getElementById("product-form-panel").style.display = "block";
  document.getElementById("product-form-title").textContent = "Edit Product Details";
  
  try {
    const p = await window.API.getJSON(`/api/admin/products/${id}`);
    document.getElementById("edit-product-id").value = p.id;
    document.getElementById("form-title").value = p.title;
    document.getElementById("form-slug").value = p.slug;
    document.getElementById("form-brand").value = p.brand;
    document.getElementById("form-category").value = p.category_id;
    document.getElementById("form-hsn").value = p.hsn_code || "";
    document.getElementById("form-desc").value = p.description || "";
    document.getElementById("form-mrp").value = p.mrp;
    document.getElementById("form-selling").value = p.selling_price;
    document.getElementById("form-is-deal").checked = p.is_deal;
    document.getElementById("form-active").checked = p.active;
    
    if (p.deal_end_time) {
      document.getElementById("form-deal-end").value = p.deal_end_time.substring(0, 16);
    } else {
      document.getElementById("form-deal-end").value = "";
    }

    // Load specs
    try {
      const parsedSpecs = JSON.parse(p.specs_json);
      currentSpecs = Object.entries(parsedSpecs).map(([key, value]) => ({ key, value }));
    } catch {
      currentSpecs = [];
    }

    // Load variants
    currentVariants = p.variants.map(v => ({
      id: v.id,
      color: v.color,
      sku: v.sku,
      stock_qty: v.stock_qty,
      images: v.images || []
    }));

    renderSpecsRepeater();
    renderVariantsRepeater();

  } catch (err) {
    alert("Failed to load product details: " + err.message);
  }
};

window.hideProductFormPanel = () => {
  document.getElementById("product-list-view").style.display = "block";
  document.getElementById("product-form-panel").style.display = "none";
};

// Specs Repeater Actions
function renderSpecsRepeater() {
  const container = document.getElementById("specs-repeater-container");
  container.innerHTML = currentSpecs.map((spec, index) => `
    <div class="repeater-row" data-index="${index}">
      <input type="text" placeholder="Specification Key (e.g. Battery)" value="${spec.key}" oninput="updateSpecKey(${index}, this.value)" style="flex:1;">
      <input type="text" placeholder="Value (e.g. 40 hours)" value="${spec.value}" oninput="updateSpecVal(${index}, this.value)" style="flex:1;">
      <button type="button" class="btn-cta" style="background:#e74c3c; padding:10px;" onclick="removeSpecRow(${index})">Remove</button>
    </div>
  `).join("");
}

window.addSpecRow = () => {
  currentSpecs.push({ key: "", value: "" });
  renderSpecsRepeater();
};

window.removeSpecRow = (index) => {
  currentSpecs.splice(index, 1);
  renderSpecsRepeater();
};

window.updateSpecKey = (index, val) => { currentSpecs[index].key = val; };
window.updateSpecVal = (index, val) => { currentSpecs[index].value = val; };

// Variant Repeater Actions
function renderVariantsRepeater() {
  const container = document.getElementById("variants-repeater-container");
  if (currentVariants.length === 0) {
    container.innerHTML = `<p style="color:#888; font-style:italic;">No variants created yet. Hitting save requires at least 1 variant.</p>`;
    return;
  }

  container.innerHTML = currentVariants.map((v, index) => `
    <div class="variant-card" data-index="${index}">
      <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:15px;">
        <h5 style="margin:0; font-size:0.95rem;">Variant #${index + 1}</h5>
        <button type="button" class="btn-cta" style="background:#e74c3c; font-size:0.75rem; padding:4px 8px; min-height:28px;" onclick="removeVariantCard(${index})">Remove Variant</button>
      </div>

      <div class="form-row">
        <div class="form-group">
          <label>Color *</label>
          <input type="text" placeholder="e.g. Frost White" value="${v.color}" oninput="updateVariantField(${index}, 'color', this.value)" required>
        </div>
        <div class="form-group">
          <label>SKU Code * (unique constraint)</label>
          <input type="text" placeholder="e.g. SS-AP-WHT" value="${v.sku}" oninput="updateVariantField(${index}, 'sku', this.value)" required>
        </div>
        <div class="form-group">
          <label>Stock Qty *</label>
          <input type="number" placeholder="e.g. 50" value="${v.stock_qty}" oninput="updateVariantField(${index}, 'stock_qty', this.value)" required>
        </div>
      </div>

      <!-- Cloudinary Upload -->
      <div class="form-group" style="margin-top:15px;">
        <label>Cloudinary Images (jpg/png/webp only, max 8MB)</label>
        <div style="display:flex; gap:10px; align-items:center;">
          <input type="file" accept="image/jpeg,image/png,image/webp" onchange="uploadVariantImage(this, ${index})" style="padding:6px; border:none; background:none;">
          <span style="font-size:0.8rem; color:#777;" id="upload-status-${index}"></span>
        </div>
        
        <div class="img-preview-container" id="img-container-${index}">
          ${(v.images || []).map((img, imgIdx) => `
            <div style="position:relative; width:80px; height:80px;">
              <img src="${img.url}" class="img-preview-thumb">
              <button type="button" class="remove-img-btn" onclick="removeVariantImage(${index}, ${imgIdx})">×</button>
            </div>
          `).join("")}
        </div>
      </div>
    </div>
  `).join("");
}

window.addVariantCard = () => {
  currentVariants.push({
    id: null,
    color: "",
    sku: "",
    stock_qty: 0,
    images: []
  });
  renderVariantsRepeater();
};

window.removeVariantCard = (index) => {
  currentVariants.splice(index, 1);
  renderVariantsRepeater();
};

window.updateVariantField = (index, field, val) => {
  if (field === 'stock_qty') {
    currentVariants[index][field] = parseInt(val) || 0;
  } else {
    currentVariants[index][field] = val;
  }
};

window.uploadVariantImage = async (inputEl, variantIndex) => {
  const file = inputEl.files[0];
  if (!file) return;

  const statusSpan = document.getElementById(`upload-status-${variantIndex}`);
  statusSpan.textContent = "Uploading directly to Cloudinary...";

  const formData = new FormData();
  formData.append("file", file);

  const editId = document.getElementById("edit-product-id").value;
  if (editId) formData.append("product_id", editId);

  try {
    const res = await fetch("/api/admin/upload-image", {
      method: "POST",
      body: formData
    });
    
    if (!res.ok) {
      const errData = await res.json();
      throw new Error(errData.detail || "Upload failed");
    }

    const data = await res.json();
    
    // Add image object to state
    if (!currentVariants[variantIndex].images) currentVariants[variantIndex].images = [];
    currentVariants[variantIndex].images.push({
      url: data.url,
      public_id: data.public_id
    });

    statusSpan.textContent = "Upload complete!";
    renderVariantsRepeater();
  } catch (err) {
    statusSpan.textContent = "";
    alert("Upload failed: " + err.message);
  }
};

window.removeVariantImage = (variantIndex, imgIndex) => {
  currentVariants[variantIndex].images.splice(imgIndex, 1);
  renderVariantsRepeater();
};

window.handleTitleInputForSlug = () => {
  const editId = document.getElementById("edit-product-id").value;
  if (!editId) {
    const title = document.getElementById("form-title").value;
    const slug = title.toLowerCase().trim()
      .replace(/[^\w\s-]/g, '')
      .replace(/[\s-]+/g, '-');
    document.getElementById("form-slug").value = slug;
  }
};

window.saveProductForm = async (event) => {
  event.preventDefault();

  const title = document.getElementById("form-title").value.trim();
  const slug = document.getElementById("form-slug").value.trim();
  const brand = document.getElementById("form-brand").value.trim();
  const catId = parseInt(document.getElementById("form-category").value);
  const hsn = document.getElementById("form-hsn").value.trim();
  const desc = document.getElementById("form-desc").value.trim();
  const mrp = parseInt(document.getElementById("form-mrp").value);
  const selling = parseInt(document.getElementById("form-selling").value);
  const isDeal = document.getElementById("form-is-deal").checked;
  const active = document.getElementById("form-active").checked;
  const dealEndStr = document.getElementById("form-deal-end").value;

  if (currentVariants.length === 0) {
    alert("Please add at least 1 variant to save the product.");
    return;
  }

  // Build specs JSON object
  const specsObj = {};
  currentSpecs.forEach(s => {
    if (s.key.trim()) {
      specsObj[s.key.trim()] = s.value.trim();
    }
  });

  const payload = {
    title,
    brand,
    category_id: catId,
    description: desc,
    specs_json: JSON.stringify(specsObj),
    mrp,
    selling_price: selling,
    hsn_code: hsn,
    is_deal: isDeal,
    deal_end_time: dealEndStr ? new Date(dealEndStr).toISOString() : null,
    active,
    slug,
    variants: currentVariants
  };

  const editId = document.getElementById("edit-product-id").value;
  try {
    if (editId) {
      await window.API.putJSON(`/api/admin/products/${editId}`, payload);
    } else {
      await window.API.postJSON("/api/admin/products", payload);
    }
    hideProductFormPanel();
    await loadAdminProducts();
  } catch (err) {
    alert(err.message || "Failed to save product.");
  }
};

// ==========================================
// 3. ORDER & DELIVERY MANAGEMENT
// ==========================================
let currentOrderStatusFilter = "";

window.filterOrdersByStatus = (statusName) => {
  currentOrderStatusFilter = statusName;
  
  // Highlight active badge pill
  document.querySelectorAll("#order-status-badge-pills .badge-pill").forEach(pill => {
    pill.classList.remove("active");
    if (statusName === "" && pill.textContent === "All Orders") pill.classList.add("active");
    else if (pill.textContent.toLowerCase() === statusName.replace("_", " ")) pill.classList.add("active");
  });

  loadAdminOrders();
};

window.loadAdminOrders = async () => {
  const searchVal = document.getElementById("order-search-input").value;
  const body = document.getElementById("table-orders-body-custom");
  hideOrderDetailPanel();

  try {
    const url = `/api/admin/orders?status=${currentOrderStatusFilter}&search=${encodeURIComponent(searchVal)}`;
    const orders = await window.API.getJSON(url);

    if (orders.length === 0) {
      body.innerHTML = `<tr><td colspan="6" style="text-align:center;">No orders found matching criteria.</td></tr>`;
      return;
    }

    body.innerHTML = orders.map(o => `
      <tr onclick="viewAdminOrderDetailsCustom(${o.id})" style="cursor:pointer;">
        <td>#${o.id}</td>
        <td><strong>${o.customer_name}</strong><br><small>${o.customer_email}</small></td>
        <td>${o.placed_at}</td>
        <td>₹${o.total.toLocaleString()}</td>
        <td><span class="order-status-badge badge-${o.status}">${o.status}</span></td>
        <td><button class="btn-cta" style="padding:4px 8px; font-size:0.75rem;">Fulfill</button></td>
      </tr>
    `).join("");

  } catch (err) {
    console.error("Load Orders Error:", err);
  }
};

window.viewAdminOrderDetailsCustom = async (orderId) => {
  currentOrderId = orderId;
  document.getElementById("order-list-view").style.display = "none";
  document.getElementById("order-detail-panel").style.display = "flex";

  try {
    const o = await window.API.getJSON(`/api/admin/orders/${orderId}`);
    document.getElementById("detail-order-heading").textContent = `Order Fulfillment Details #${o.id}`;
    document.getElementById("detail-customer-info").textContent = `Customer: ${o.customer_name} (${o.customer_email})`;
    document.getElementById("detail-shipping-address").textContent = `Shipping to: ${o.shipping_address}`;
    
    document.getElementById("detail-payment-method").textContent = o.payment_method.toUpperCase();
    document.getElementById("detail-payment-status").textContent = o.payment_status.toUpperCase();
    
    document.getElementById("detail-subtotal").textContent = `₹${o.subtotal.toLocaleString()}`;
    document.getElementById("detail-discount").textContent = `- ₹${o.discount_total.toLocaleString()}`;
    document.getElementById("detail-delivery").textContent = `₹${o.delivery_fee.toLocaleString()}`;
    document.getElementById("detail-total").textContent = `Total: ₹${o.total.toLocaleString()}`;

    // Render Order Items with status selection + tracking id overrides
    const itemsList = document.getElementById("order-items-detail-list");
    itemsList.innerHTML = o.items.map(item => `
      <div style="display:flex; justify-content:space-between; gap:20px; align-items:center; border-bottom:1px solid rgba(0,0,0,0.03); padding-bottom:12px;">
        <div style="display:flex; gap:12px; align-items:center; flex:1;">
          ${item.thumbnail ? `<img src="${item.thumbnail}" style="width:50px; height:50px; object-fit:cover; border-radius:8px;">` : ""}
          <div>
            <h6 style="margin:0; font-size:0.9rem;">${item.title}</h6>
            <span style="font-size:0.75rem; color:#777;">SKU: ${item.variant_sku} | Color: ${item.variant_color} | Qty: ${item.qty}</span>
          </div>
        </div>
        
        <div style="display:flex; gap:10px; align-items:center;">
          <!-- Status Dropdown -->
          <div class="form-group" style="width:140px;">
            <select id="item-status-${item.id}" style="padding:6px; font-size:0.8rem; border-radius:8px;">
              <option value="placed" ${item.item_status === 'placed' ? 'selected' : ''}>Placed</option>
              <option value="confirmed" ${item.item_status === 'confirmed' ? 'selected' : ''}>Confirmed</option>
              <option value="packed" ${item.item_status === 'packed' ? 'selected' : ''}>Packed</option>
              <option value="shipped" ${item.item_status === 'shipped' ? 'selected' : ''}>Shipped</option>
              <option value="out_for_delivery" ${item.item_status === 'out_for_delivery' ? 'selected' : ''}>Out for Delivery</option>
              <option value="delivered" ${item.item_status === 'delivered' ? 'selected' : ''}>Delivered</option>
              <option value="cancelled" ${item.item_status === 'cancelled' ? 'selected' : ''}>Cancelled</option>
            </select>
          </div>

          <!-- Tracking Input -->
          <div class="form-group" style="width:140px;">
            <input type="text" id="item-tracking-${item.id}" placeholder="Tracking AWB" value="${item.tracking_id || ''}" style="padding:6px; font-size:0.8rem; border-radius:8px;">
          </div>

          <button type="button" class="btn-cta" onclick="updateOrderItemStatusCustom(${item.id})" style="padding:6px 12px; font-size:0.8rem;">Save</button>
        </div>
      </div>
    `).join("");

    // Render history trail audit logs
    const historyTrail = document.getElementById("detail-history-trail");
    historyTrail.innerHTML = o.history.map(h => `
      <div style="border-left:2px solid var(--primary-color); padding-left:10px; margin-bottom:8px;">
        <span style="font-weight:600; color:var(--primary-color);">${h.status}</span><br>
        <small style="color:#777;">${h.changed_at} - ${h.note || "No note"}</small>
      </div>
    `).join("");

  } catch (err) {
    console.error("View Order Detail Error:", err);
  }
};

window.hideOrderDetailPanel = () => {
  document.getElementById("order-list-view").style.display = "block";
  document.getElementById("order-detail-panel").style.display = "none";
};

window.updateOrderItemStatusCustom = async (itemId) => {
  const statusVal = document.getElementById(`item-status-${itemId}`).value;
  const trackingVal = document.getElementById(`item-tracking-${itemId}`).value.trim();
  
  try {
    await window.API.patchJSON(`/api/admin/orders/${currentOrderId}/items/${itemId}/status`, {
      item_status: statusVal,
      tracking_id: trackingVal || null,
      note: `Updated item status to ${statusVal} with tracking ID: ${trackingVal || 'None'}`
    });
    alert("Order item status updated successfully.");
    await viewAdminOrderDetailsCustom(currentOrderId);
  } catch (err) {
    alert("Failed to update status: " + err.message);
  }
};

// ==========================================
// 4. COUPON ENGINE ACTIONS
// ==========================================
async function loadAdminCoupons() {
  const body = document.getElementById("table-coupons-body-custom");
  try {
    const coupons = await window.API.getJSON("/api/admin/coupons");
    body.innerHTML = coupons.map(c => `
      <tr>
        <td>${c.id}</td>
        <td style="font-weight:bold; color:var(--primary-color);">${c.code}</td>
        <td style="text-transform:uppercase;">${c.type}</td>
        <td>${c.type === 'percent' ? `${c.value}%` : `₹${c.value}`}</td>
        <td>₹${c.min_cart_value}</td>
        <td>${c.active ? 'Yes' : 'No'}</td>
        <td>${c.expires_at ? new Date(c.expires_at).toLocaleDateString() : 'N/A'}</td>
        <td>
          <button class="btn-cta" onclick="deleteAdminCouponCustom(${c.id})" style="background:#e74c3c; font-size:0.75rem; padding:4px 8px;">Delete</button>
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

window.deleteAdminCouponCustom = async (id) => {
  if (!confirm("Delete this coupon code?")) return;
  try {
    await window.API.deleteJSON(`/api/admin/coupons/${id}`);
    await loadAdminCoupons();
  } catch (err) {
    alert(err.message);
  }
};

// ==========================================
// 5. SUPPLIERS AND COSTS ACTIONS
// ==========================================
async function loadAdminSuppliers() {
  const body = document.getElementById("table-suppliers-body-custom");
  try {
    const suppliers = await window.API.getJSON("/api/admin/suppliers");
    body.innerHTML = suppliers.map(s => `
      <tr onclick="selectSupplierCustom(${s.id}, '${s.name}')" style="cursor:pointer;">
        <td>${s.id}</td>
        <td style="font-weight:bold;">${s.name}</td>
        <td>${s.avg_dispatch_days} days</td>
        <td>${s.active ? 'Yes' : 'No'}</td>
        <td>
          <button class="btn-cta" onclick="openCostMappingModalCustom(event, ${s.id})" style="font-size:0.75rem; padding:4px 8px;">Map Cost</button>
        </td>
      </tr>
    `).join("");
  } catch (err) {
    console.error(err);
  }
}

window.selectSupplierCustom = async (id, name) => {
  currentSupplierId = id;
  document.getElementById("supplier-details-title-custom").textContent = `Cost mappings for: ${name}`;
  await loadSupplierProductsCustom();
};

async function loadSupplierProductsCustom() {
  const list = document.getElementById("supplier-products-list-custom");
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
        <button class="btn-cta" onclick="removeSupplierProductMappingCustom(${p.id})" style="background:#e74c3c; font-size:0.75rem; padding:2px 6px; min-height:24px;">Remove</button>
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

window.openCostMappingModalCustom = (event, supplierId) => {
  event.stopPropagation();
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
    await loadSupplierProductsCustom();
  } catch (err) {
    alert(err.message);
  }
};

window.removeSupplierProductMappingCustom = async (mappingId) => {
  try {
    await window.API.deleteJSON(`/api/admin/suppliers/products/${mappingId}`);
    await loadSupplierProductsCustom();
  } catch (err) {
    alert(err.message);
  }
};

// ==========================================
// 6. HOMEPAGE SLIDES ACTIONS
// ==========================================
async function loadAdminSlides() {
  const body = document.getElementById("table-slides-body-custom");
  try {
    const slides = await window.API.getJSON("/api/admin/homepage-slides");
    body.innerHTML = slides.map(s => `
      <tr>
        <td>${s.id}</td>
        <td style="text-transform:uppercase; font-size:0.75rem;">${s.type}</td>
        <td><img src="${s.image_url}" style="width:80px; height:45px; object-fit:cover; border-radius:4px;"></td>
        <td>${s.headline || "N/A"}</td>
        <td>${s.active ? 'Yes' : 'No'}</td>
        <td>
          <button class="btn-cta" onclick="deleteAdminSlideCustom(${s.id})" style="background:#e74c3c; font-size:0.75rem; padding:4px 8px;">Delete</button>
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

window.deleteAdminSlideCustom = async (id) => {
  if (!confirm("Delete this slide?")) return;
  try {
    await window.API.deleteJSON(`/api/admin/homepage-slides/${id}`);
    await loadAdminSlides();
  } catch (err) {
    alert(err.message);
  }
};
