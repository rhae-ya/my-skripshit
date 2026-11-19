// ==========================================================
// Custom JavaScript aplikasi - Finishing UI (Tahap 15)
// ==========================================================

// ---------- 1. Sidebar responsif (mobile drawer) ----------
function toggleSidebar() {
    const sidebar = document.getElementById('sidebar');
    const backdrop = document.getElementById('sidebarBackdrop');
    if (!sidebar || !backdrop) return;
    sidebar.classList.toggle('-translate-x-full');
    backdrop.classList.toggle('hidden');
}

// ---------- 2. Dark Mode ----------
function toggleDarkMode() {
    const html = document.documentElement;
    const isDark = html.classList.toggle('dark');
    localStorage.setItem('darkMode', isDark ? 'true' : 'false');
    updateDarkModeIcon(isDark);
}

function updateDarkModeIcon(isDark) {
    const iconLight = document.getElementById('darkModeIconLight');
    const iconDark = document.getElementById('darkModeIconDark');
    if (!iconLight || !iconDark) return;
    iconLight.classList.toggle('hidden', isDark);
    iconDark.classList.toggle('hidden', !isDark);
}

// ---------- 3. Modal Konfirmasi (pengganti confirm() bawaan browser) ----------
let _confirmModalForm = null;

function confirmDelete(form, message) {
    _confirmModalForm = form;
    const msgEl = document.getElementById('confirmModalMessage');
    const modal = document.getElementById('confirmModal');
    if (msgEl) msgEl.textContent = message || 'Apakah kamu yakin ingin menghapus data ini?';
    if (modal) modal.classList.remove('hidden');
    return false; // cegah submit form langsung; submit sungguhan terjadi lewat tombol "Ya, Hapus"
}

function closeConfirmModal() {
    const modal = document.getElementById('confirmModal');
    if (modal) modal.classList.add('hidden');
    _confirmModalForm = null;
}

// ---------- 4. Loading indicator untuk form yang prosesnya agak lama ----------
// Tambahkan class "js-loading-form" ke <form> supaya tombol submit-nya
// otomatis berubah jadi "Memproses..." dan ter-disable saat form dikirim
// (mencegah double-submit dan kasih tau user sistem sedang bekerja).
function setupLoadingForms() {
    document.querySelectorAll('form.js-loading-form').forEach(function (form) {
        form.addEventListener('submit', function () {
            const btn = form.querySelector('button[type="submit"], input[type="submit"]');
            if (btn) {
                btn.dataset.originalText = btn.innerHTML;
                btn.disabled = true;
                btn.innerHTML = '<span class="inline-block animate-spin mr-1">⏳</span> Memproses...';
            }
        });
    });
}

// ---------- 5. Toast auto-dismiss ----------
function setupToastAutoDismiss() {
    document.querySelectorAll('.toast-item').forEach(function (toast, i) {
        setTimeout(function () {
            toast.style.transition = 'opacity 0.4s ease';
            toast.style.opacity = '0';
            setTimeout(function () { toast.remove(); }, 400);
        }, 4000 + i * 300);
    });
}

// ---------- Setup saat halaman dimuat ----------
document.addEventListener('DOMContentLoaded', function () {
    updateDarkModeIcon(document.documentElement.classList.contains('dark'));

    const yesBtn = document.getElementById('confirmModalYes');
    if (yesBtn) {
        yesBtn.addEventListener('click', function () {
            if (_confirmModalForm) _confirmModalForm.submit();
        });
    }

    setupLoadingForms();
    setupToastAutoDismiss();
});
