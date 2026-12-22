/* ==========================================================
   Paws & Clover — Full-Stack Client App (Vanilla ES6 JS)
   ========================================================== */

const state = {
  user: null,
  products: [],
  categories: ['All'],
  selectedCategory: 'All',
  wishlistIds: new Set(),
  cart: JSON.parse(localStorage.getItem('pc_cart') || '[]'),
  promoCode: '',
  adminTab: 'products',
};

const fmt = (n) => `₹${Number(n || 0).toLocaleString('en-IN', { maximumFractionDigits: 2 })}`;

function esc(value) {
  return String(value ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function stars(rating) {
  const full = Math.round(Number(rating || 0));
  if (!full) return 'No reviews yet';
  return '★'.repeat(full) + '☆'.repeat(5 - full);
}

let toastTimer;
function toast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, 2800);
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || `Request failed (${res.status})`);
  return data;
}

/* ----------------------------------------------------------
   Navigation Views
   ---------------------------------------------------------- */
function showView(name) {
  document.querySelectorAll('.app-view').forEach((sec) => { sec.hidden = sec.id !== `view-${name}`; });
  document.querySelectorAll('.nav-tab').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.view === name);
  });
  window.scrollTo({ top: 0, behavior: 'smooth' });
  if (name === 'wishlist') loadWishlist();
  if (name === 'spa') loadAppointments();
  if (name === 'account') renderAccountView();
  if (name === 'admin') loadAdminDashboard();
}

/* ----------------------------------------------------------
   Auth & Session Sync
   ---------------------------------------------------------- */
async function refreshSession() {
  try {
    const { user } = await api('/api/auth/me');
    state.user = user;
    updateNavForAuth();
    if (user) {
      if (state.cart.length) {
        const synced = await api('/api/cart/sync', { method: 'POST', body: JSON.stringify({ items: state.cart }) });
        state.cart = synced.items;
        localStorage.removeItem('pc_cart');
      } else {
        const c = await api('/api/cart');
        state.cart = c.items;
      }
      const w = await api('/api/wishlist');
      state.wishlistIds = new Set(w.ids);
    } else {
      state.wishlistIds = new Set();
    }
    updateBadges();
  } catch (err) {
    console.error(err);
  }
}

function updateNavForAuth() {
  const acctBtn = document.getElementById('accountTabBtn');
  const adminBtn = document.getElementById('adminTabBtn');
  if (state.user) {
    acctBtn.textContent = state.user.name.split(' ')[0];
    adminBtn.hidden = state.user.role !== 'admin';
  } else {
    acctBtn.textContent = 'Account';
    adminBtn.hidden = true;
  }
}

function updateBadges() {
  const totalQty = state.cart.reduce((s, item) => s + Number(item.quantity || 0), 0);
  document.getElementById('cartCount').textContent = String(totalQty);
  const wEl = document.getElementById('wishCount');
  if (state.wishlistIds.size > 0) {
    wEl.textContent = String(state.wishlistIds.size);
    wEl.hidden = false;
  } else {
    wEl.hidden = true;
  }
}

/* ----------------------------------------------------------
   Catalog Loading & Product Cards
   ---------------------------------------------------------- */
function renderProductCards(target, list) {
  if (!list.length) {
    target.innerHTML = `<div class="panel-card" style="grid-column:1/-1; text-align:center;">No items match your filters right now. Try clearing search or price range!</div>`;
    return;
  }
  target.innerHTML = list.map((p) => {
    const saved = state.wishlistIds.has(p.id);
    const out = p.stock <= 0;
    return `
      <article class="prod-card">
        <div class="prod-img-wrap" data-open="${p.id}">
          <img src="${esc(p.image_url)}" alt="${esc(p.name)}" loading="lazy" />
          ${p.badge ? `<span class="prod-badge">${esc(p.badge)}</span>` : ''}
          <button class="wish-btn ${saved ? 'saved' : ''}" data-wish="${p.id}" type="button" aria-label="Save to wishlist">
            ${saved ? '♥' : '♡'}
          </button>
        </div>
        <div class="prod-body">
          <div class="prod-meta-row">
            <span>${esc(p.category)}</span>
            <span>${esc(p.pet_type)} · ${out ? 'Sold out' : `${p.stock} left`}</span>
          </div>
          <div class="prod-title" data-open="${p.id}">${esc(p.name)}</div>
          <div class="prod-rating">${stars(p.avg_rating)} <span style="color:var(--ink-muted)">(${p.review_count || 0})</span></div>
          <div class="prod-foot">
            <div>
              <span class="price">${fmt(p.price)}</span>
              ${p.compare_price ? `<span class="price-old">${fmt(p.compare_price)}</span>` : ''}
            </div>
            <button class="add-mini" data-add="${p.id}" type="button" ${out ? 'disabled' : ''}>
              ${out ? 'Out' : '+ Add'}
            </button>
          </div>
        </div>
      </article>
    `;
  }).join('');

  target.querySelectorAll('[data-open]').forEach((el) => {
    el.addEventListener('click', () => openProductModal(Number(el.dataset.open)));
  });
  target.querySelectorAll('[data-add]').forEach((el) => {
    el.addEventListener('click', () => addToCart(Number(el.dataset.add)));
  });
  target.querySelectorAll('[data-wish]').forEach((el) => {
    el.addEventListener('click', (e) => {
      e.stopPropagation();
      toggleWishlist(Number(el.dataset.wish));
    });
  });
}

async function loadProducts() {
  const params = new URLSearchParams();
  const q = document.getElementById('searchInput').value.trim();
  const pet = document.getElementById('petTypeFilter').value;
  const maxP = document.getElementById('priceFilter').value;
  const sort = document.getElementById('sortFilter').value;
  const inStock = document.getElementById('inStockCheck').checked;

  if (q) params.set('q', q);
  if (state.selectedCategory !== 'All') params.set('category', state.selectedCategory);
  if (pet !== 'All') params.set('pet_type', pet);
  if (maxP) params.set('max_price', maxP);
  if (sort) params.set('sort', sort);
  if (inStock) params.set('in_stock', 'true');

  const data = await api(`/api/products?${params.toString()}`);
  state.products = data.products;
  state.categories = ['All', ...data.categories];

  const pills = document.getElementById('categoryPills');
  pills.innerHTML = state.categories.map((c) => `
    <button class="cat-pill ${c === state.selectedCategory ? 'active' : ''}" data-cat="${esc(c)}" type="button">${esc(c)}</button>
  `).join('');
  pills.querySelectorAll('.cat-pill').forEach((b) => {
    b.addEventListener('click', () => {
      state.selectedCategory = b.dataset.cat;
      loadProducts();
    });
  });

  document.getElementById('resultsMeta').textContent = `Showing ${data.products.length} product${data.products.length === 1 ? '' : 's'}`;
  renderProductCards(document.getElementById('productGrid'), data.products);
}

/* ----------------------------------------------------------
   Product Detail & Reviews Modal
   ---------------------------------------------------------- */
async function openProductModal(id) {
  const modal = document.getElementById('productModal');
  const body = document.getElementById('productModalBody');
  const { product: p } = await api(`/api/products/${id}`);
  const saved = state.wishlistIds.has(p.id);

  body.innerHTML = `
    <div class="prod-modal-grid">
      <div class="prod-modal-img"><img src="${esc(p.image_url)}" alt="${esc(p.name)}" /></div>
      <div>
        <span class="eyebrow">${esc(p.category)} · ${esc(p.pet_type)}</span>
        <h3 style="font-family:var(--serif); font-size:1.7rem; font-weight:500;">${esc(p.name)}</h3>
        <div class="prod-rating" style="margin:0.4rem 0 0.85rem;">${stars(p.avg_rating)} (${p.review_count} reviews)</div>
        <div style="margin-bottom:0.9rem;">
          <span class="price" style="font-size:1.35rem;">${fmt(p.price)}</span>
          ${p.compare_price ? `<span class="price-old">${fmt(p.compare_price)}</span>` : ''}
        </div>
        <p style="color:var(--ink-soft); margin:0 0 0.8rem;">${esc(p.description)}</p>
        ${p.details ? `<p class="muted" style="margin-bottom:1.1rem;">${esc(p.details)}</p>` : ''}
        <p class="muted" style="margin-bottom:1rem;">Availability: <strong>${p.stock > 0 ? `${p.stock} in stock` : 'Out of stock'}</strong></p>
        <div style="display:flex; gap:0.65rem; flex-wrap:wrap;">
          <button class="btn btn-primary" id="modalAddBtn" type="button" ${p.stock <= 0 ? 'disabled' : ''}>Add to Basket</button>
          <button class="btn btn-outline" id="modalWishBtn" type="button">${saved ? '♥ Saved' : '♡ Save'}</button>
        </div>
      </div>
    </div>

    <div class="review-box">
      <h4 style="font-family:var(--serif); font-size:1.2rem; margin-bottom:0.6rem;">Customer Reviews</h4>
      <div id="modalReviews">
        ${p.reviews.length ? p.reviews.map((r) => `
          <div class="review-item">
            <div style="display:flex; justify-content:space-between;">
              <strong>${esc(r.user_name)}</strong>
              <span style="color:var(--amber);">${'★'.repeat(r.rating)}${'☆'.repeat(5 - r.rating)}</span>
            </div>
            <p style="margin:0.25rem 0 0; color:var(--ink-soft);">${esc(r.comment)}</p>
          </div>
        `).join('') : '<p class="muted">No reviews yet. Be the first to share your thoughts!</p>'}
      </div>

      ${state.user ? `
        <form id="reviewForm" style="margin-top:1rem; display:grid; gap:0.6rem;">
          <div class="form-row">
            <label class="field" style="margin:0;"><span>Rating</span>
              <select id="revRating">
                <option value="5">5 — Loved it</option>
                <option value="4">4 — Very good</option>
                <option value="3">3 — Good</option>
                <option value="2">2 — Fair</option>
                <option value="1">1 — Needs work</option>
              </select>
            </label>
          </div>
          <label class="field" style="margin:0;"><span>Write a review</span>
            <textarea id="revComment" rows="2" placeholder="How did your pet like it?" required></textarea>
          </label>
          <button class="btn btn-outline btn-sm" type="submit" style="justify-self:start;">Submit Review</button>
        </form>
      ` : '<p class="muted" style="margin-top:0.85rem;">Sign in to leave a review.</p>'}
    </div>
  `;

  document.getElementById('modalAddBtn').onclick = () => addToCart(p.id);
  document.getElementById('modalWishBtn').onclick = async () => {
    await toggleWishlist(p.id);
    openProductModal(p.id);
  };
  document.getElementById('reviewForm')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      await api(`/api/products/${p.id}/reviews`, {
        method: 'POST',
        body: JSON.stringify({
          rating: Number(document.getElementById('revRating').value),
          comment: document.getElementById('revComment').value.trim(),
        }),
      });
      toast('Review published!');
      openProductModal(p.id);
      loadProducts();
    } catch (err) {
      toast(err.message);
    }
  });

  modal.hidden = false;
}

/* ----------------------------------------------------------
   Wishlist
   ---------------------------------------------------------- */
async function toggleWishlist(productId) {
  if (!state.user) {
    toast('Sign in to save items to your wishlist.');
    showView('account');
    return;
  }
  try {
    const res = await api('/api/wishlist/toggle', { method: 'POST', body: JSON.stringify({ product_id: productId }) });
    state.wishlistIds = new Set(res.ids);
    updateBadges();
    toast(res.saved ? 'Saved to wishlist ♥' : 'Removed from wishlist');
    renderProductCards(document.getElementById('productGrid'), state.products);
    if (!document.getElementById('view-wishlist').hidden) loadWishlist();
  } catch (err) {
    toast(err.message);
  }
}

async function loadWishlist() {
  const grid = document.getElementById('wishlistGrid');
  if (!state.user) {
    grid.innerHTML = `<div class="panel-card" style="grid-column:1/-1;">Sign in from the Account tab to view your saved favorites.</div>`;
    return;
  }
  const { items } = await api('/api/wishlist');
  renderProductCards(grid, items);
}

/* ----------------------------------------------------------
   Cart & Checkout
   ---------------------------------------------------------- */
function saveGuestCart() {
  if (!state.user) localStorage.setItem('pc_cart', JSON.stringify(state.cart));
}

async function addToCart(productId) {
  const prod = state.products.find((p) => p.id === productId);
  if (state.user) {
    try {
      const res = await api('/api/cart', { method: 'POST', body: JSON.stringify({ product_id: productId, quantity: 1 }) });
      state.cart = res.items;
    } catch (err) {
      toast(err.message);
      return;
    }
  } else {
    if (!prod || prod.stock <= 0) return toast('Out of stock.');
    const existing = state.cart.find((i) => i.product_id === productId);
    if (existing) existing.quantity = Math.min(prod.stock, existing.quantity + 1);
    else state.cart.push({ product_id: prod.id, name: prod.name, price: prod.price, stock: prod.stock, image_url: prod.image_url, category: prod.category, quantity: 1 });
    saveGuestCart();
  }
  updateBadges();
  toast('Added to basket!');
  renderCart();
}

async function changeCartQty(productId, qty) {
  if (state.user) {
    const res = qty <= 0
      ? await api(`/api/cart/${productId}`, { method: 'DELETE' })
      : await api(`/api/cart/${productId}`, { method: 'PUT', body: JSON.stringify({ quantity: qty }) });
    state.cart = res.items;
  } else {
    if (qty <= 0) state.cart = state.cart.filter((i) => i.product_id !== productId);
    else {
      const item = state.cart.find((i) => i.product_id === productId);
      if (item) item.quantity = Math.min(item.stock || 99, qty);
    }
    saveGuestCart();
  }
  updateBadges();
  renderCart();
}

function calcTotals() {
  const subtotal = state.cart.reduce((s, i) => s + Number(i.price) * Number(i.quantity), 0);
  const discount = state.promoCode === 'PAWS10' ? subtotal * 0.10 : 0;
  const shipping = state.cart.length === 0 || subtotal - discount >= 1500 ? 0 : 99;
  const total = Math.max(0, subtotal - discount + shipping);
  return { subtotal, discount, shipping, total };
}

function renderCart() {
  const wrap = document.getElementById('cartItemsWrap');
  const totalsEl = document.getElementById('cartTotals');
  const btn = document.getElementById('proceedCheckoutBtn');

  if (!state.cart.length) {
    wrap.innerHTML = `<p class="muted" style="text-align:center; padding-top:2rem;">Your basket is empty. Explore treats, toys, and cozy beds!</p>`;
    btn.disabled = true;
  } else {
    btn.disabled = false;
    wrap.innerHTML = state.cart.map((i) => `
      <div class="cart-item">
        <img src="${esc(i.image_url)}" alt="${esc(i.name)}" />
        <div>
          <strong style="font-size:0.9rem;">${esc(i.name)}</strong>
          <div class="muted">${fmt(i.price)} each</div>
          <div class="qty-row">
            <button class="qty-btn" data-qty-id="${i.product_id}" data-qty="${i.quantity - 1}" type="button">−</button>
            <span>${i.quantity}</span>
            <button class="qty-btn" data-qty-id="${i.product_id}" data-qty="${i.quantity + 1}" type="button">+</button>
            <button class="link-btn" data-remove="${i.product_id}" type="button" style="margin-left:auto; font-size:0.78rem; color:var(--danger);">Remove</button>
          </div>
        </div>
      </div>
    `).join('');

    wrap.querySelectorAll('[data-qty-id]').forEach((b) => {
      b.onclick = () => changeCartQty(Number(b.dataset.qtyId), Number(b.dataset.qty));
    });
    wrap.querySelectorAll('[data-remove]').forEach((b) => {
      b.onclick = () => changeCartQty(Number(b.dataset.remove), 0);
    });
  }

  const t = calcTotals();
  totalsEl.innerHTML = `
    <div class="totals-row"><span>Subtotal</span><span>${fmt(t.subtotal)}</span></div>
    ${t.discount > 0 ? `<div class="totals-row" style="color:var(--sage);"><span>Promo (PAWS10)</span><span>−${fmt(t.discount)}</span></div>` : ''}
    <div class="totals-row"><span>Shipping</span><span>${t.shipping === 0 ? 'Free' : fmt(t.shipping)}</span></div>
    <div class="totals-row grand"><span>Total</span><span>${fmt(t.total)}</span></div>
  `;
}

function openCart() {
  renderCart();
  document.getElementById('cartDrawer').hidden = false;
  document.getElementById('cartBackdrop').hidden = false;
}
function closeCart() {
  document.getElementById('cartDrawer').hidden = true;
  document.getElementById('cartBackdrop').hidden = true;
}

function openCheckout() {
  closeCart();
  document.getElementById('checkoutForm').hidden = false;
  document.getElementById('orderReceipt').hidden = true;
  if (state.user) {
    document.getElementById('coName').value = state.user.name || '';
    document.getElementById('coEmail').value = state.user.email || '';
    document.getElementById('coAddress').value = state.user.address || '';
  }
  const t = calcTotals();
  document.getElementById('checkoutSummary').innerHTML = `
    <strong>${state.cart.length} item(s)</strong> · Total payable: <strong>${fmt(t.total)}</strong>
    ${state.promoCode ? `<div class="muted">Applied promo: ${esc(state.promoCode)}</div>` : ''}
  `;
  document.getElementById('checkoutModal').hidden = false;
}

/* ----------------------------------------------------------
   Appointments
   ---------------------------------------------------------- */
async function loadAppointments() {
  const hint = document.getElementById('apptAuthHint');
  const list = document.getElementById('myAppointmentsList');
  if (!state.user) {
    hint.textContent = 'Sign in to save appointments to your account.';
    list.innerHTML = `<p class="muted">Sign in from the Account tab to view or manage bookings.</p>`;
    return;
  }
  hint.textContent = `Booking as ${state.user.name}`;
  const { appointments } = await api('/api/appointments');
  if (!appointments.length) {
    list.innerHTML = `<p class="muted">No appointments scheduled yet.</p>`;
    return;
  }
  list.innerHTML = appointments.map((a) => `
    <div class="list-row">
      <div>
        <strong>${esc(a.pet_name)} (${esc(a.species)})</strong> — ${esc(a.service_type)}
        <div class="muted">${esc(a.appointment_date)} at ${esc(a.time_slot)}</div>
        ${a.notes ? `<div class="muted">${esc(a.notes)}</div>` : ''}
      </div>
      <div style="text-align:right;">
        <span class="status-pill ${a.status === 'Cancelled' ? 'cancelled' : ''}">${esc(a.status)}</span>
        ${a.status === 'Confirmed' ? `<div><button class="link-btn" data-cancel-appt="${a.id}" type="button" style="color:var(--danger); font-size:0.78rem;">Cancel</button></div>` : ''}
      </div>
    </div>
  `).join('');

  list.querySelectorAll('[data-cancel-appt]').forEach((b) => {
    b.onclick = async () => {
      await api(`/api/appointments/${b.dataset.cancelAppt}/cancel`, { method: 'PUT' });
      toast('Appointment cancelled.');
      loadAppointments();
    };
  });
}

/* ----------------------------------------------------------
   Account View (Profile, Pets, Order History)
   ---------------------------------------------------------- */
async function renderAccountView() {
  const authSec = document.getElementById('authSection');
  const dash = document.getElementById('accountDashboard');
  if (!state.user) {
    authSec.hidden = false;
    dash.hidden = true;
    return;
  }
  authSec.hidden = true;
  dash.hidden = false;
  document.getElementById('acctWelcome').textContent = `Hello, ${state.user.name}`;
  document.getElementById('acctEmail').textContent = `${state.user.email} · ${state.user.role === 'admin' ? 'Administrator' : 'Member'}`;
  document.getElementById('profName').value = state.user.name || '';
  document.getElementById('profPhone').value = state.user.phone || '';
  document.getElementById('profAddress').value = state.user.address || '';

  const [petsRes, ordersRes] = await Promise.all([api('/api/pets'), api('/api/orders')]);

  const petsList = document.getElementById('petsList');
  petsList.innerHTML = petsRes.pets.length
    ? petsRes.pets.map((p) => `
      <div class="list-row">
        <div><strong>${esc(p.name)}</strong> · ${esc(p.species)} ${p.breed ? `(${esc(p.breed)})` : ''}
        <div class="muted">${esc(p.age || 'Age not set')} ${p.notes ? `· ${esc(p.notes)}` : ''}</div></div>
        <button class="link-btn" data-del-pet="${p.id}" type="button" style="color:var(--danger); font-size:0.78rem;">Remove</button>
      </div>
    `).join('')
    : '<p class="muted">No pets added yet.</p>';
  petsList.querySelectorAll('[data-del-pet]').forEach((b) => {
    b.onclick = async () => {
      await api(`/api/pets/${b.dataset.delPet}`, { method: 'DELETE' });
      toast('Pet removed.');
      renderAccountView();
    };
  });

  const ordersEl = document.getElementById('ordersHistory');
  ordersEl.innerHTML = ordersRes.orders.length
    ? ordersRes.orders.map((o) => `
      <div class="list-row" style="flex-direction:column; gap:0.4rem;">
        <div style="width:100%; display:flex; justify-content:space-between; flex-wrap:wrap; gap:0.5rem;">
          <strong>${esc(o.order_number)}</strong>
          <span class="status-pill ${o.status === 'Pending' ? 'pending' : o.status === 'Cancelled' ? 'cancelled' : ''}">${esc(o.status)}</span>
        </div>
        <div class="muted">${esc(o.created_at)} · ${esc(o.payment_method)} · Ship to ${esc(o.city)}</div>
        <div style="font-size:0.86rem; color:var(--ink-soft);">
          ${o.items.map((it) => `${esc(it.product_name)} × ${it.quantity}`).join(', ')}
        </div>
        <strong>Total: ${fmt(o.total)}</strong>
      </div>
    `).join('')
    : '<p class="muted">You haven\'t placed any orders yet.</p>';
}

/* ----------------------------------------------------------
   Admin Dashboard
   ---------------------------------------------------------- */
async function loadAdminDashboard() {
  if (!state.user || state.user.role !== 'admin') return;
  const [ov, prods, orders, appts] = await Promise.all([
    api('/api/admin/overview'),
    api('/api/products'),
    api('/api/admin/orders'),
    api('/api/admin/appointments'),
  ]);

  document.getElementById('adminDbInfo').textContent = `Active SQL Database: ${ov.database.toUpperCase()} · ${ov.low_stock.length} low-stock item(s)`;
  document.getElementById('adminKpis').innerHTML = `
    <div class="kpi-card"><span>Revenue</span><strong>${fmt(ov.revenue)}</strong></div>
    <div class="kpi-card"><span>Orders</span><strong>${ov.orders}</strong></div>
    <div class="kpi-card"><span>Products</span><strong>${ov.products}</strong></div>
    <div class="kpi-card"><span>Customers</span><strong>${ov.customers}</strong></div>
    <div class="kpi-card"><span>Appointments</span><strong>${ov.appointments}</strong></div>
  `;

  // Products pane
  const pPane = document.getElementById('adminProductsPane');
  pPane.innerHTML = `
    <table>
      <thead><tr><th>Product</th><th>Category</th><th>Pet</th><th>Price</th><th>Stock</th><th>Actions</th></tr></thead>
      <tbody>
        ${prods.products.map((p) => `
          <tr>
            <td><strong>${esc(p.name)}</strong></td>
            <td>${esc(p.category)}</td>
            <td>${esc(p.pet_type)}</td>
            <td>${fmt(p.price)}</td>
            <td>${p.stock}</td>
            <td style="white-space:nowrap;">
              <button class="btn btn-outline btn-sm" data-edit-prod="${p.id}" type="button">Edit</button>
              <button class="btn btn-danger" data-del-prod="${p.id}" type="button">Delete</button>
            </td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;
  pPane.querySelectorAll('[data-edit-prod]').forEach((b) => {
    b.onclick = () => {
      const p = prods.products.find((x) => x.id === Number(b.dataset.editProd));
      openAdminProductModal(p);
    };
  });
  pPane.querySelectorAll('[data-del-prod]').forEach((b) => {
    b.onclick = async () => {
      if (!confirm('Delete this product?')) return;
      await api(`/api/admin/products/${b.dataset.delProd}`, { method: 'DELETE' });
      toast('Product deleted.');
      loadAdminDashboard();
      loadProducts();
    };
  });

  // Orders pane
  const oPane = document.getElementById('adminOrdersPane');
  oPane.innerHTML = `
    <table>
      <thead><tr><th>Order #</th><th>Customer</th><th>Total</th><th>Date</th><th>Status</th></tr></thead>
      <tbody>
        ${orders.orders.map((o) => `
          <tr>
            <td><strong>${esc(o.order_number)}</strong></td>
            <td>${esc(o.customer_name)}<div class="muted">${esc(o.customer_email)}</div></td>
            <td>${fmt(o.total)}</td>
            <td>${esc(o.created_at)}</td>
            <td>
              <select data-order-status="${o.id}">
                ${['Pending', 'Processing', 'Shipped', 'Delivered', 'Cancelled'].map((s) => `<option ${o.status === s ? 'selected' : ''}>${s}</option>`).join('')}
              </select>
            </td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  `;
  oPane.querySelectorAll('[data-order-status]').forEach((sel) => {
    sel.onchange = async () => {
      await api(`/api/admin/orders/${sel.dataset.orderStatus}/status`, { method: 'PUT', body: JSON.stringify({ status: sel.value }) });
      toast(`Order updated to ${sel.value}`);
    };
  });

  // Appointments pane
  const aPane = document.getElementById('adminAppointmentsPane');
  aPane.innerHTML = appts.appointments.length ? `
    <table>
      <thead><tr><th>Pet</th><th>Owner</th><th>Service</th><th>When</th><th>Status</th></tr></thead>
      <tbody>
        ${appts.appointments.map((a) => `
          <tr>
            <td><strong>${esc(a.pet_name)}</strong> (${esc(a.species)})</td>
            <td>${esc(a.owner_name)}</td>
            <td>${esc(a.service_type)}</td>
            <td>${esc(a.appointment_date)} · ${esc(a.time_slot)}</td>
            <td>
              <select data-appt-status="${a.id}">
                ${['Confirmed', 'Completed', 'Cancelled'].map((s) => `<option ${a.status === s ? 'selected' : ''}>${s}</option>`).join('')}
              </select>
            </td>
          </tr>
        `).join('')}
      </tbody>
    </table>
  ` : '<p class="muted">No appointments booked yet.</p>';
  aPane.querySelectorAll('[data-appt-status]').forEach((sel) => {
    sel.onchange = async () => {
      await api(`/api/admin/appointments/${sel.dataset.apptStatus}/status`, { method: 'PUT', body: JSON.stringify({ status: sel.value }) });
      toast(`Appointment marked ${sel.value}`);
    };
  });
}

function openAdminProductModal(product = null) {
  document.getElementById('adminProdTitle').textContent = product ? 'Edit Product' : 'Add Product';
  document.getElementById('apId').value = product ? product.id : '';
  document.getElementById('apName').value = product ? product.name : '';
  document.getElementById('apCategory').value = product ? product.category : 'Accessories';
  document.getElementById('apPetType').value = product ? product.pet_type : 'Dog';
  document.getElementById('apPrice').value = product ? product.price : '';
  document.getElementById('apStock').value = product ? product.stock : 10;
  document.getElementById('apBadge').value = product ? product.badge : '';
  document.getElementById('apImage').value = product ? product.image_url : '/static/images/prod-collar.jpg';
  document.getElementById('apDesc').value = product ? product.description : '';
  document.getElementById('apDetails').value = product ? product.details : '';
  document.getElementById('adminProdModal').hidden = false;
}

/* ----------------------------------------------------------
   Event Wiring & Startup
   ---------------------------------------------------------- */
document.addEventListener('DOMContentLoaded', async () => {
  // Set min date on booking input
  const dateInput = document.getElementById('apptDate');
  if (dateInput) dateInput.min = new Date().toISOString().split('T')[0];

  // View switchers
  document.querySelectorAll('[data-view]').forEach((btn) => {
    btn.addEventListener('click', () => showView(btn.dataset.view));
  });

  // Search & filters
  let searchTimer;
  document.getElementById('searchInput').addEventListener('input', () => {
    clearTimeout(searchTimer);
    searchTimer = setTimeout(loadProducts, 200);
  });
  ['petTypeFilter', 'priceFilter', 'sortFilter', 'inStockCheck'].forEach((id) => {
    document.getElementById(id).addEventListener('change', loadProducts);
  });

  // Cart drawer
  document.getElementById('openCartBtn').onclick = openCart;
  document.getElementById('closeCartBtn').onclick = closeCart;
  document.getElementById('cartBackdrop').onclick = closeCart;
  document.getElementById('applyPromoBtn').onclick = () => {
    const code = document.getElementById('promoInput').value.trim().toUpperCase();
    if (code === 'PAWS10') {
      state.promoCode = 'PAWS10';
      toast('Promo PAWS10 applied — 10% off!');
    } else {
      state.promoCode = '';
      toast('Try code PAWS10 for 10% off.');
    }
    renderCart();
  };
  document.getElementById('proceedCheckoutBtn').onclick = openCheckout;

  // Modals close
  document.getElementById('closeProdModal').onclick = () => (document.getElementById('productModal').hidden = true);
  document.getElementById('closeCheckoutModal').onclick = () => (document.getElementById('checkoutModal').hidden = true);
  document.getElementById('closeAdminProdModal').onclick = () => (document.getElementById('adminProdModal').hidden = true);
  document.querySelectorAll('.modal-backdrop').forEach((m) => {
    m.addEventListener('click', (e) => { if (e.target === m) m.hidden = true; });
  });

  // Checkout submit
  document.getElementById('checkoutForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = document.getElementById('placeOrderBtn');
    btn.disabled = true;
    try {
      const res = await api('/api/checkout', {
        method: 'POST',
        body: JSON.stringify({
          customer_name: document.getElementById('coName').value.trim(),
          customer_email: document.getElementById('coEmail').value.trim(),
          shipping_address: document.getElementById('coAddress').value.trim(),
          city: document.getElementById('coCity').value.trim(),
          postal_code: document.getElementById('coPostal').value.trim(),
          payment_method: document.getElementById('coPayment').value,
          promo_code: state.promoCode,
          items: state.cart.map((i) => ({ product_id: i.product_id, quantity: i.quantity })),
        }),
      });
      state.cart = [];
      state.promoCode = '';
      saveGuestCart();
      updateBadges();
      loadProducts();
      document.getElementById('checkoutForm').hidden = true;
      const receipt = document.getElementById('orderReceipt');
      receipt.hidden = false;
      receipt.innerHTML = `
        <span class="eyebrow">Order Confirmed 🎉</span>
        <h3>Thank you, ${esc(res.order.customer_name)}!</h3>
        <p class="muted">Order Number: <strong>${esc(res.order.order_number)}</strong></p>
        <div class="checkout-summary">
          ${res.order.items.map((it) => `<div class="totals-row"><span>${esc(it.product_name)} × ${it.quantity}</span><span>${fmt(it.unit_price * it.quantity)}</span></div>`).join('')}
          <div class="totals-row grand" style="margin-top:0.5rem;"><span>Total Paid</span><span>${fmt(res.order.total)}</span></div>
        </div>
        <button class="btn btn-primary btn-block" id="doneOrderBtn" type="button">Continue Shopping</button>
      `;
      document.getElementById('doneOrderBtn').onclick = () => {
        document.getElementById('checkoutModal').hidden = true;
        showView('shop');
      };
    } catch (err) {
      toast(err.message);
    } finally {
      btn.disabled = false;
    }
  });

  // Newsletter
  document.getElementById('newsletterForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      const res = await api('/api/newsletter', { method: 'POST', body: JSON.stringify({ email: document.getElementById('newsletterEmail').value.trim() }) });
      toast(res.message);
      e.target.reset();
    } catch (err) { toast(err.message); }
  });

  // Auth tabs & forms
  document.querySelectorAll('.auth-tab').forEach((t) => {
    t.onclick = () => {
      document.querySelectorAll('.auth-tab').forEach((x) => x.classList.remove('active'));
      t.classList.add('active');
      document.getElementById('loginForm').hidden = t.dataset.auth !== 'login';
      document.getElementById('registerForm').hidden = t.dataset.auth !== 'register';
    };
  });
  document.getElementById('fillCustomerDemo').onclick = () => {
    document.getElementById('loginEmail').value = 'roshna@example.com';
    document.getElementById('loginPassword').value = 'Paws123!';
  };
  document.getElementById('fillAdminDemo').onclick = () => {
    document.getElementById('loginEmail').value = 'admin@pawsandclover.shop';
    document.getElementById('loginPassword').value = 'Admin123!';
  };
  document.getElementById('loginForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      await api('/api/auth/login', {
        method: 'POST',
        body: JSON.stringify({ email: document.getElementById('loginEmail').value.trim(), password: document.getElementById('loginPassword').value }),
      });
      await refreshSession();
      toast(`Welcome back, ${state.user.name.split(' ')[0]}!`);
      renderAccountView();
      loadProducts();
    } catch (err) { toast(err.message); }
  });
  document.getElementById('registerForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    try {
      await api('/api/auth/register', {
        method: 'POST',
        body: JSON.stringify({
          name: document.getElementById('regName').value.trim(),
          email: document.getElementById('regEmail').value.trim(),
          password: document.getElementById('regPassword').value,
          phone: document.getElementById('regPhone').value.trim(),
        }),
      });
      await refreshSession();
      toast('Account created!');
      renderAccountView();
    } catch (err) { toast(err.message); }
  });
  document.getElementById('logoutBtn').onclick = async () => {
    await api('/api/auth/logout', { method: 'POST' });
    state.user = null;
    state.cart = [];
    state.wishlistIds = new Set();
    updateNavForAuth();
    updateBadges();
    renderAccountView();
    loadProducts();
    toast('Signed out.');
  };

  // Profile & Pets
  document.getElementById('profileForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const res = await api('/api/auth/profile', {
      method: 'PUT',
      body: JSON.stringify({
        name: document.getElementById('profName').value.trim(),
        phone: document.getElementById('profPhone').value.trim(),
        address: document.getElementById('profAddress').value.trim(),
      }),
    });
    state.user = res.user;
    updateNavForAuth();
    toast('Profile saved!');
  });
  document.getElementById('petForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    await api('/api/pets', {
      method: 'POST',
      body: JSON.stringify({
        name: document.getElementById('petName').value.trim(),
        species: document.getElementById('petSpecies').value,
        breed: document.getElementById('petBreed').value.trim(),
        age: document.getElementById('petAge').value.trim(),
      }),
    });
    e.target.reset();
    toast('Pet profile added!');
    renderAccountView();
  });

  // Appointment booking
  document.getElementById('appointmentForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    if (!state.user) {
      toast('Please sign in first to book an appointment.');
      showView('account');
      return;
    }
    try {
      await api('/api/appointments', {
        method: 'POST',
        body: JSON.stringify({
          pet_name: document.getElementById('apptPetName').value.trim(),
          species: document.getElementById('apptSpecies').value,
          service_type: document.getElementById('apptService').value,
          appointment_date: document.getElementById('apptDate').value,
          time_slot: document.getElementById('apptTime').value,
          notes: document.getElementById('apptNotes').value.trim(),
        }),
      });
      e.target.reset();
      toast('Appointment confirmed!');
      loadAppointments();
    } catch (err) { toast(err.message); }
  });

  // Admin subtabs & product form
  document.getElementById('openNewProdBtn').onclick = () => openAdminProductModal();
  document.querySelectorAll('.subtab').forEach((t) => {
    t.onclick = () => {
      document.querySelectorAll('.subtab').forEach((x) => x.classList.remove('active'));
      t.classList.add('active');
      document.getElementById('adminProductsPane').hidden = t.dataset.adminTab !== 'products';
      document.getElementById('adminOrdersPane').hidden = t.dataset.adminTab !== 'orders';
      document.getElementById('adminAppointmentsPane').hidden = t.dataset.adminTab !== 'appointments';
    };
  });
  document.getElementById('adminProdForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = document.getElementById('apId').value;
    const payload = {
      name: document.getElementById('apName').value.trim(),
      category: document.getElementById('apCategory').value,
      pet_type: document.getElementById('apPetType').value,
      price: Number(document.getElementById('apPrice').value),
      stock: Number(document.getElementById('apStock').value),
      badge: document.getElementById('apBadge').value.trim(),
      image_url: document.getElementById('apImage').value,
      description: document.getElementById('apDesc').value.trim(),
      details: document.getElementById('apDetails').value.trim(),
    };
    try {
      if (id) await api(`/api/admin/products/${id}`, { method: 'PUT', body: JSON.stringify(payload) });
      else await api('/api/admin/products', { method: 'POST', body: JSON.stringify(payload) });
      document.getElementById('adminProdModal').hidden = true;
      toast(id ? 'Product updated!' : 'Product created!');
      loadAdminDashboard();
      loadProducts();
    } catch (err) { toast(err.message); }
  });

  // Initial load
  await refreshSession();
  await loadProducts();
});
