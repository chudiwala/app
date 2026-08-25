/* ============================================================
   CHUDI WALA — Admin Panel JavaScript
   admin.js
   ============================================================ */

'use strict';

// ===== SIDEBAR ACTIVE HIGHLIGHTING =====

(function highlightActiveSidebarLink() {
  const path = window.location.pathname;
  document.querySelectorAll('.sidebar-link[data-path]').forEach(link => {
    const p = link.dataset.path;
    if (
      (p === 'dashboard'   && path.includes('/admin/dashboard')) ||
      (p === 'orders'      && path.includes('/admin/order') && !path.includes('kanban') && !path.includes('invoice') && !path.includes('whatsapp')) ||
      (p === 'kanban'      && path.includes('/admin/kanban')) ||
      (p === 'products'    && (path.includes('/admin/product') || path.includes('/admin/size-stock'))) ||
      (p === 'financials'  && path.includes('/admin/financials')) ||
      (p === 'categories'  && path.includes('/admin/categor')) ||
      (p === 'navigation'  && path.includes('/admin/nav'))
    ) {
      link.classList.add('active');
    }
  });
})();

// ===== MOBILE SIDEBAR TOGGLE =====

function toggleSidebar() {
  const sidebar = document.getElementById('adminSidebar');
  if (sidebar) sidebar.classList.toggle('sidebar-open');
}

// Close sidebar when clicking outside on mobile
document.addEventListener('click', (e) => {
  const sidebar = document.getElementById('adminSidebar');
  const hamburger = document.querySelector('.hamburger-btn');
  if (sidebar && hamburger &&
      !sidebar.contains(e.target) &&
      !hamburger.contains(e.target) &&
      sidebar.classList.contains('sidebar-open')) {
    sidebar.classList.remove('sidebar-open');
  }
});

// ===== FLASH MESSAGE AUTO-DISMISS =====

setTimeout(() => {
  document.querySelectorAll('.admin-flash').forEach(el => {
    el.style.opacity = '0';
    el.style.maxHeight = '0';
    el.style.padding = '0';
    el.style.margin = '0';
    el.style.overflow = 'hidden';
    el.style.transition = 'all 0.4s ease';
    setTimeout(() => el.remove(), 400);
  });
}, 4000);

// ===== CONFIRM DELETE (enhance any form with data-confirm) =====

document.querySelectorAll('[data-confirm]').forEach(el => {
  el.addEventListener('click', function (e) {
    if (!confirm(this.dataset.confirm || 'Are you sure?')) {
      e.preventDefault();
    }
  });
});

// ===== IMAGE UPLOAD DRAG & DROP =====

(function setupImageUpload() {
  const areas = document.querySelectorAll('.image-upload-area');
  areas.forEach(area => {
    area.addEventListener('dragover', (e) => {
      e.preventDefault();
      area.classList.add('drag-over');
    });
    area.addEventListener('dragleave', () => area.classList.remove('drag-over'));
    area.addEventListener('drop', (e) => {
      e.preventDefault();
      area.classList.remove('drag-over');
      const files = e.dataTransfer.files;
      if (files.length) {
        // find closest file input and trigger it
        const inp = area.parentElement.querySelector('input[type="file"]');
        if (inp) {
          // Modern browsers: create DataTransfer to set files
          const dt = new DataTransfer();
          dt.items.add(files[0]);
          inp.files = dt.files;
          inp.dispatchEvent(new Event('change'));
        }
      }
    });
  });
})();

// ===== PRODUCT IMAGE UPLOAD (Admin Product Form) =====

let productImages = [];

function initProductImages(existingJson) {
  try {
    productImages = JSON.parse(existingJson || '[]');
  } catch {
    productImages = [];
  }
  renderProductImages();
}

function renderProductImages() {
  const grid  = document.getElementById('imagePreviewGrid');
  const input = document.getElementById('imagesJsonInput');
  if (!grid) return;

  grid.innerHTML = '';
  productImages.forEach((img, idx) => {
    const div = document.createElement('div');
    div.className = 'img-preview-item';
    div.innerHTML = `
      <img src="/uploads/${img}" alt="Image ${idx+1}" onerror="this.src='/static/images/placeholder.jpg'">
      <button type="button" class="img-delete-btn" onclick="removeProductImage(${idx})">✕</button>
    `;
    grid.appendChild(div);
  });

  if (input) input.value = JSON.stringify(productImages);
}

function removeProductImage(idx) {
  productImages.splice(idx, 1);
  renderProductImages();
}

async function uploadProductImage(input) {
  if (!input.files || !input.files[0]) return;
  const formData = new FormData();
  formData.append('image', input.files[0]);

  const area = input.closest('.admin-card')?.querySelector('.image-upload-area');
  if (area) area.innerHTML = '<span class="upload-icon">⏳</span><div style="font-size:0.82rem;">Uploading...</div>';

  try {
    const res  = await fetch('/api/upload-image', { method: 'POST', body: formData });
    const data = await res.json();
    if (data.success) {
      productImages.push(data.filename);
      renderProductImages();
    } else {
      alert('Upload failed: ' + (data.error || 'Unknown error'));
    }
  } catch (err) {
    alert('Upload error: ' + err.message);
  }

  // Reset upload area
  if (area) area.innerHTML = '<span class="upload-icon">📸</span><div style="font-size:0.82rem; color:#7A5C65;">Click or drag to upload more images</div>';
  input.value = '';
}

// ===== SLUG AUTO-GENERATION (re-exported for category form) =====

window.autoGenerateSlug = function(name) {
  const slugInput = document.getElementById('slugInput');
  if (!slugInput) return;
  slugInput.value = name.toLowerCase()
    .replace(/[^a-z0-9\s-]/g, '')
    .replace(/\s+/g, '-')
    .replace(/-+/g, '-')
    .trim();
};
