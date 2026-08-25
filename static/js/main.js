/* ============================================================
   CHUDI WALA — Storefront JavaScript
   main.js  |  Cart System + Micro-Animations
   ============================================================ */

'use strict';

// ===== CART UTILITIES =====

function getCart() {
  try {
    return JSON.parse(localStorage.getItem('chudiWalaCart') || '[]');
  } catch { return []; }
}

function saveCart(cart) {
  localStorage.setItem('chudiWalaCart', JSON.stringify(cart));
}

function updateCartBadge() {
  const cart  = getCart();
  const total = cart.reduce((sum, item) => sum + (item.quantity || 1), 0);
  const badge = document.getElementById('cartBadge');
  if (!badge) return;

  const wasHidden = badge.style.display === 'none';
  if (total > 0) {
    badge.textContent = total;
    badge.style.display = 'inline-flex';
    if (!wasHidden) {
      badge.classList.remove('bounce');
      void badge.offsetWidth; // force reflow
      badge.classList.add('bounce');
    }
  } else {
    badge.style.display = 'none';
  }
}

// ===== QUICK ADD FROM PRODUCT CARD =====

function quickAddToCart(id, title, price, image) {
  const item = { id, title, price, size: '', color: '', quantity: 1, image };
  const cart = getCart();
  const idx  = cart.findIndex(c => c.id === id && c.size === '');
  if (idx >= 0) {
    cart[idx].quantity += 1;
  } else {
    cart.push(item);
  }
  saveCart(cart);
  updateCartBadge();
  showToast(`"${title}" cart mein add hua! <a href="/cart">Cart Dekhein →</a>`);
}

// ===== TOAST NOTIFICATION =====

function showToast(html) {
  // Remove existing toast
  const existing = document.querySelector('.cart-toast');
  if (existing) existing.remove();

  const toast = document.createElement('div');
  toast.className = 'cart-toast';
  toast.innerHTML = html;
  document.body.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transform = 'translateX(-50%) translateY(10px)';
    toast.style.transition = 'all 0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, 3000);
}

// ===== MOBILE NAV TOGGLE =====

const navToggle = document.getElementById('navToggle');
const navLinks  = document.getElementById('navLinks');

if (navToggle && navLinks) {
  navToggle.addEventListener('click', () => {
    const isOpen = navLinks.classList.toggle('open');
    navToggle.textContent = isOpen ? '✕' : '☰';
    navToggle.setAttribute('aria-expanded', isOpen);
  });
  // Close on outside click
  document.addEventListener('click', (e) => {
    if (!navToggle.contains(e.target) && !navLinks.contains(e.target)) {
      navLinks.classList.remove('open');
      navToggle.textContent = '☰';
    }
  });
}

// ===== FLASH MESSAGES AUTO-DISMISS =====

setTimeout(() => {
  document.querySelectorAll('.flash').forEach(el => {
    el.style.opacity = '0';
    el.style.transform = 'translateX(110%)';
    el.style.transition = 'all 0.3s ease';
    setTimeout(() => el.remove(), 300);
  });
}, 4000);

// ===== CATEGORY PILL ACTIVE STATE =====

document.querySelectorAll('.cat-pill').forEach(pill => {
  pill.addEventListener('click', function () {
    document.querySelectorAll('.cat-pill').forEach(p => p.classList.remove('active'));
    this.classList.add('active');
  });
});

// ===== CART PAGE HELPERS =====

function renderCartPage() {
  const container = document.getElementById('cartItemsContainer');
  if (!container) return;

  const cart = getCart();

  if (cart.length === 0) {
    container.innerHTML = `
      <div style="text-align:center; padding:80px 20px; color:#999;">
        <div style="font-size:3rem; margin-bottom:16px;">🛒</div>
        <h3>Cart khali hai</h3>
        <p style="margin-top:10px; font-size:0.9rem;">Kuch products add karein</p>
        <a href="/" class="btn-primary" style="margin-top:24px; display:inline-flex;">🪬 Shopping Karein</a>
      </div>`;
    updateCartTotal(0);
    return;
  }

  let html = `<table class="cart-table">
    <thead>
      <tr><th>Product</th><th>Size</th><th>Color</th><th>Qty</th><th>Price</th><th>Remove</th></tr>
    </thead>
    <tbody>`;

  let total = 0;
  cart.forEach((item, idx) => {
    const itemTotal = (item.price || 0) * (item.quantity || 1);
    total += itemTotal;
    const imgSrc = item.image ? `/uploads/${item.image}` : '/static/images/placeholder.jpg';
    html += `
      <tr>
        <td>
          <div class="cart-product-cell">
            <img src="${imgSrc}" class="cart-thumb" alt="${item.title}" onerror="this.src='/static/images/placeholder.jpg'">
            <strong>${item.title}</strong>
          </div>
        </td>
        <td>${item.size || '—'}</td>
        <td>${item.color || '—'}</td>
        <td>
          <div class="cart-qty-control">
            <button onclick="changeCartQty(${idx}, -1)">−</button>
            <span>${item.quantity || 1}</span>
            <button onclick="changeCartQty(${idx}, 1)">+</button>
          </div>
        </td>
        <td>₹${itemTotal.toFixed(0)}</td>
        <td><button class="btn-remove" onclick="removeFromCart(${idx})">🗑</button></td>
      </tr>`;
  });

  html += '</tbody></table>';
  container.innerHTML = html;
  updateCartTotal(total);

  // Update hidden cart_json input for checkout form
  const cartInput = document.getElementById('cartJsonInput');
  if (cartInput) cartInput.value = JSON.stringify(cart);
}

function changeCartQty(idx, delta) {
  const cart = getCart();
  if (!cart[idx]) return;
  cart[idx].quantity = Math.max(1, (cart[idx].quantity || 1) + delta);
  saveCart(cart);
  updateCartBadge();
  renderCartPage();
}

function removeFromCart(idx) {
  const cart = getCart();
  cart.splice(idx, 1);
  saveCart(cart);
  updateCartBadge();
  renderCartPage();
}

function updateCartTotal(total) {
  const el = document.getElementById('cartTotal');
  if (el) el.textContent = `₹${total.toFixed(0)}`;

  const checkoutBtn = document.getElementById('checkoutBtn');
  if (checkoutBtn) {
    const cart = getCart();
    checkoutBtn.disabled = cart.length === 0;
    checkoutBtn.style.opacity = cart.length === 0 ? '0.5' : '1';
  }
}

// ===== CHECKOUT: fill cart_json before submit =====

function prepareCheckout(formEl) {
  const cart = getCart();
  if (cart.length === 0) {
    alert('Cart khali hai! Pehle kuch add karein.');
    return false;
  }
  const input = formEl.querySelector('#cartJsonInput');
  if (input) input.value = JSON.stringify(cart);
  return true;
}

// ===== INIT =====

document.addEventListener('DOMContentLoaded', () => {
  updateCartBadge();
  renderCartPage();  // Only runs if #cartItemsContainer is on page
});
