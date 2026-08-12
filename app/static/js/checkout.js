// Checkout Page Wizard Controller for Smart Cart

let currentStep = 1;
let checkoutSummary = null;
let selectedAddressId = null;
let appliedCouponCode = null;

document.addEventListener("DOMContentLoaded", async () => {
  await loadCheckoutSummary();
});

// ==========================================
// API DATA LOADER
// ==========================================
async function loadCheckoutSummary() {
  try {
    const data = await window.API.getJSON("/api/checkout/summary");
    checkoutSummary = data;

    // Check empty cart redirection
    if (!data.items || data.items.length === 0) {
      alert("Your cart is empty. Redirecting to home.");
      window.location.href = "/";
      return;
    }

    // 1. Render Address options
    renderAddressOptions(data.addresses);
    
    // 2. Render Sticky Order Summary right column
    renderSummaryTotals(data.totals);
    renderSummaryItems(data.items);

    // 3. Display Stock warning alerts if any
    const banner = document.getElementById("stock-warning-banner");
    const warningText = document.getElementById("stock-warning-text");
    if (data.warnings && data.warnings.length > 0) {
      warningText.innerHTML = data.warnings.map(w => `&bull; ${w}`).join("<br>");
      banner.style.display = "block";
    } else {
      banner.style.display = "none";
    }

  } catch (err) {
    console.error("Failed to load checkout summary:", err);
    if (err.status === 401) {
      alert("Please log in to proceed to checkout.");
      window.location.href = "/account";
    }
  }
}

// ==========================================
// RENDER COMPONENT HELPERS
// ==========================================
function renderAddressOptions(addresses) {
  const container = document.getElementById("saved-addresses-list");
  if (addresses.length === 0) {
    container.innerHTML = `<p style="color: var(--text-secondary);">No saved addresses. Please add a new address below.</p>`;
    return;
  }

  container.innerHTML = addresses.map((addr, idx) => {
    // Choose default address automatically
    const isChecked = addr.is_default || idx === 0;
    if (isChecked) {
      selectedAddressId = addr.id;
    }
    return `
      <label class="address-option-card ${isChecked ? 'selected' : ''}" onclick="selectAddress(${addr.id})">
        <input type="radio" name="checkout-address" value="${addr.id}" ${isChecked ? 'checked' : ''}>
        <div>
          <h4 style="margin: 0 0 5px 0;">${addr.name}</h4>
          <p style="margin: 0; font-size: 0.85rem; color: var(--text-secondary); line-height: 1.4;">
            ${addr.line1}, ${addr.city}, ${addr.state} - ${addr.pincode}<br>
            Phone: ${addr.phone}
          </p>
        </div>
      </label>
    `;
  }).join("");
}

window.selectAddress = (id) => {
  selectedAddressId = id;
  const cards = document.querySelectorAll(".address-option-card");
  cards.forEach(card => card.classList.remove("selected"));
  
  // Find current radio and add selected class
  const radios = document.getElementsByName("checkout-address");
  radios.forEach(r => {
    if (parseInt(r.value) === id) {
      r.checked = true;
      r.closest(".address-option-card").classList.add("selected");
    }
  });
};

function renderSummaryTotals(totals) {
  const fields = [
    { id: "sum-subtotal", val: `₹${totals.subtotal}` },
    { id: "sum-discount", val: `-₹${totals.discount_total}` },
    { id: "sum-delivery", val: totals.delivery_fee > 0 ? `₹${totals.delivery_fee}` : "FREE" },
    { id: "sum-total", val: `₹${totals.total}` }
  ];
  fields.forEach(f => {
    const el = document.getElementById(f.id);
    if (el) {
      const prevVal = el.textContent;
      if (prevVal !== f.val) {
        el.textContent = f.val;
        el.classList.add("highlight-flash");
        setTimeout(() => el.classList.remove("highlight-flash"), 400);
      }
    }
  });
}

function renderSummaryItems(items) {
  const container = document.getElementById("summary-items-list");
  container.innerHTML = items.map(item => `
    <div class="summary-item-line">
      <span>${item.title} (Color: ${item.color}) x${item.qty}</span>
      <span style="font-weight: 500;">₹${item.selling_price * item.qty}</span>
    </div>
  `).join("");
}

// ==========================================
// STEP NAVIGATION WIZARD (Panel Switcher)
// ==========================================
window.goToStep = (stepNum) => {
  // Step 1 validation check: address must be selected
  if (stepNum === 2 && currentStep === 1) {
    if (!selectedAddressId) {
      alert("Please select or add a shipping address before continuing.");
      return;
    }
    // Block if stock warnings are present
    if (checkoutSummary.warnings && checkoutSummary.warnings.length > 0) {
      alert("Please resolve the inventory stock alert before proceeding to payment.");
      return;
    }
  }

  // Step 2 validation check
  if (stepNum === 3 && currentStep === 2) {
    // Populate Review Panel text
    const selectedAddress = checkoutSummary.addresses.find(a => a.id === selectedAddressId);
    if (selectedAddress) {
      document.getElementById("review-shipping-address").innerHTML = `
        <strong>${selectedAddress.name}</strong><br>
        ${selectedAddress.line1}, ${selectedAddress.city}, ${selectedAddress.state} - ${selectedAddress.pincode}<br>
        Phone: ${selectedAddress.phone}
      `;
    }
    const payMethod = document.querySelector('input[name="pay-method"]:checked').value;
    document.getElementById("review-payment-method").textContent = payMethod;
  }

  // Toggle active progress bar headers
  document.querySelectorAll(".progress-step").forEach((p, idx) => {
    p.classList.remove("active", "completed");
    if (idx + 1 < stepNum) {
      p.classList.add("completed");
    } else if (idx + 1 === stepNum) {
      p.classList.add("active");
    }
  });

  // Toggle active panel
  document.querySelectorAll(".checkout-step-panel").forEach(p => p.classList.remove("active"));
  document.getElementById(`step-panel-${stepNum}`).classList.add("active");
  currentStep = stepNum;
};

// ==========================================
// IN-LINE ADDRESS ADDITION FORM & VALIDATIONS
// ==========================================
window.showNewAddressForm = () => {
  document.getElementById("new-address-form").style.display = "flex";
};

window.hideNewAddressForm = () => {
  document.getElementById("new-address-form").style.display = "none";
  clearNewAddressErrors();
};

function clearNewAddressErrors() {
  document.getElementById("err-name").textContent = "";
  document.getElementById("err-phone").textContent = "";
  document.getElementById("err-pincode").textContent = "";
  document.getElementById("err-line1").textContent = "";
  document.getElementById("err-city").textContent = "";
  document.getElementById("err-state").textContent = "";
}

window.submitNewAddress = async () => {
  clearNewAddressErrors();

  const name = document.getElementById("addr-name").value.trim();
  const phone = document.getElementById("addr-phone").value.trim();
  const pincode = document.getElementById("addr-pincode").value.trim();
  const line1 = document.getElementById("addr-line1").value.trim();
  const city = document.getElementById("addr-city").value.trim();
  const state = document.getElementById("addr-state").value.trim();
  const isDefault = document.getElementById("addr-default").checked;

  let valid = true;

  if (!name) {
    document.getElementById("err-name").textContent = "Name is required.";
    valid = false;
  }
  if (!phone || phone.length !== 10 || isNaN(phone)) {
    document.getElementById("err-phone").textContent = "Please enter a valid 10-digit phone number.";
    valid = false;
  }
  if (!pincode || pincode.length !== 6 || isNaN(pincode)) {
    document.getElementById("err-pincode").textContent = "Please enter a valid 6-digit pincode.";
    valid = false;
  }
  if (!line1) {
    document.getElementById("err-line1").textContent = "Address Line 1 is required.";
    valid = false;
  }
  if (!city) {
    document.getElementById("err-city").textContent = "City is required.";
    valid = false;
  }
  if (!state) {
    document.getElementById("err-state").textContent = "State is required.";
    valid = false;
  }

  if (!valid) return;

  try {
    const newAddr = await window.API.postJSON("/api/addresses", {
      name, phone, pincode, line1, city, state,
      is_default: isDefault
    });
    
    // Refresh checkoutsummary addresses
    await loadCheckoutSummary();
    
    // Select newly saved address
    selectAddress(newAddr.id);
    
    // Hide form
    hideNewAddressForm();
  } catch (err) {
    alert("Failed to save new address.");
  }
};

// ==========================================
// COUPON APPLICATION
// ==========================================
window.applyCoupon = async () => {
  const input = document.getElementById("coupon-input");
  const errSpan = document.getElementById("coupon-error");
  const code = input.value.trim().toUpperCase();

  errSpan.textContent = "";
  
  // Clean validation states
  input.classList.remove("shake-input");
  const oldBadge = document.getElementById("coupon-success-badge");
  if (oldBadge) oldBadge.remove();

  if (!code) {
    errSpan.style.color = "var(--error)";
    errSpan.textContent = "Please enter a coupon code.";
    input.classList.add("shake-input");
    setTimeout(() => input.classList.remove("shake-input"), 300);
    return;
  }

  try {
    const res = await window.API.postJSON("/api/checkout/apply-coupon", { code });
    appliedCouponCode = res.coupon_code;
    
    // Render updated pricing summary
    renderSummaryTotals(res.totals);
    
    // Show discount confirmation
    errSpan.style.color = "var(--accent-secondary)";
    errSpan.textContent = `Coupon "${res.coupon_code}" applied! Save ₹${res.discount_applied}`;
    
    // Show green checkmark micro-badge next to coupon input
    const badge = document.createElement("span");
    badge.id = "coupon-success-badge";
    badge.className = "material-symbols-outlined text-green-600 scale-in-active ml-2 align-middle";
    badge.style.fontSize = "20px";
    badge.textContent = "check_circle";
    input.parentNode.appendChild(badge);
  } catch (err) {
    errSpan.style.color = "var(--error)";
    errSpan.textContent = err.message || "Invalid coupon code.";
    
    // Shake input
    input.classList.add("shake-input");
    setTimeout(() => input.classList.remove("shake-input"), 300);
  }
};

// ==========================================
// SUBMIT AND PLACE ORDER (Prevention of duplicates)
// ==========================================
window.submitPlaceOrder = async () => {
  const btn = document.getElementById("btn-place-order");
  btn.disabled = true;
  btn.textContent = "Placing Order...";

  const payMethod = document.querySelector('input[name="pay-method"]:checked').value;

  try {
    const orderData = await window.API.postJSON("/api/checkout/place-order", {
      address_id: selectedAddressId,
      payment_method: payMethod,
      coupon_code: appliedCouponCode
    });

    if (payMethod === "cod") {
      // Clear header cart badge count
      const badge = document.getElementById("cart-count");
      if (badge) badge.textContent = "0";
      
      window.location.href = `/order-confirmation/${orderData.order_id}`;
    } else {
      // Simulate gateway payment check redirection
      const session = orderData.payment_session;
      alert(`Simulating redirection to mock gateway URL: ${session.redirect_url}`);
      
      // Simulate gateway callback success after a delay
      const confirmSuccess = confirm("Simulate Successful Gateway Transaction? (Cancel for Failure simulation)");
      
      // Call mock webhook
      await window.API.postJSON("/api/payments/webhook", {
        transaction_id: session.transaction_id,
        order_id: orderData.order_id,
        success: confirmSuccess
      });

      const badge = document.getElementById("cart-count");
      if (badge) badge.textContent = "0";

      if (confirmSuccess) {
        window.location.href = `/order-confirmation/${orderData.order_id}`;
      } else {
        alert("Transaction failed. Order cancelled and items returned to stock.");
        window.location.href = "/";
      }
    }
  } catch (err) {
    alert(err.message || "Failed to place order. Please try again.");
    btn.disabled = false;
    btn.textContent = "Place Order";
  }
};
