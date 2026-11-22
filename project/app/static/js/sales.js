// ==========================================================
// Halaman Data Penjualan: modal, accordion minggu (lazy load),
// export (fetch + loading), toast.
// Dipakai oleh templates/master/penjualan/list.html
// ==========================================================
(function () {
    'use strict';

    const root = document.getElementById('salesRoot');
    if (!root) return;

    // ---------- Toast ----------
    function showToast(pesan, tipe) {
        let box = document.getElementById('toastContainer');
        if (!box) {
            box = document.createElement('div');
            box.id = 'toastContainer';
            box.className = 'fixed top-4 left-1/2 -translate-x-1/2 z-[70] space-y-2 w-full max-w-md px-4';
            document.body.appendChild(box);
        }
        const warna = tipe === 'error' ? 'bg-red-50 text-red-600 border-red-100'
            : tipe === 'success' ? 'bg-green-50 text-brand-green border-green-100'
            : 'bg-blue-50 text-blue-600 border-blue-100';
        const t = document.createElement('div');
        t.className = 'flex items-start justify-between gap-3 px-4 py-2.5 rounded-lg text-sm shadow-lg border ' + warna;
        const span = document.createElement('span');
        span.textContent = pesan;
        const btn = document.createElement('button');
        btn.className = 'opacity-50 hover:opacity-100 leading-none';
        btn.textContent = '✕';
        btn.onclick = function () { t.remove(); };
        t.append(span, btn);
        box.appendChild(t);
        setTimeout(function () { t.style.transition = 'opacity .4s'; t.style.opacity = '0'; setTimeout(function () { t.remove(); }, 400); }, 4500);
    }

    // ---------- Loading overlay ----------
    const overlay = document.getElementById('loadingOverlay');
    const loadingText = document.getElementById('loadingText');
    function showLoading(teks) {
        if (loadingText) loadingText.textContent = teks || 'Memproses...';
        if (overlay) overlay.classList.remove('hidden');
    }
    function hideLoading() { if (overlay) overlay.classList.add('hidden'); }

    // ---------- Modal ----------
    function openModal(id) {
        const m = document.getElementById(id);
        if (!m) return;
        m.classList.remove('hidden');
        document.body.classList.add('overflow-hidden');
        const first = m.querySelector('input:not([type=hidden]), select');
        if (first) setTimeout(function () { first.focus(); }, 30);
    }
    function closeModals() {
        document.querySelectorAll('.js-modal').forEach(function (m) { m.classList.add('hidden'); });
        document.body.classList.remove('overflow-hidden');
    }

    document.addEventListener('click', function (e) {
        const opener = e.target.closest('[data-modal-open]');
        if (opener) { openModal(opener.dataset.modalOpen); return; }
        if (e.target.closest('[data-modal-close]')) { closeModals(); return; }

        if (e.target.closest('#btnTambah') || e.target.closest('[data-action="tambah"]')) { bukaFormTambah(); return; }

        const edit = e.target.closest('.js-edit-sale');
        if (edit) { bukaFormEdit(edit); return; }

        const toggle = e.target.closest('.js-minggu-toggle');
        if (toggle) { toggleMinggu(toggle); }
    });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeModals(); });

    // Dibuka dari menu Machine Learning > Import Dataset (?import=1)
    try {
        if (new URLSearchParams(window.location.search).get('import') === '1') {
            openModal('importModal');
        }
    } catch (err) { /* abaikan */ }

    // ---------- Tambah / Edit ----------
    const saleForm = document.getElementById('saleForm');
    function bukaFormTambah() {
        document.getElementById('saleModalTitle').textContent = 'Tambah Penjualan';
        saleForm.action = root.dataset.urlTambah;
        saleForm.reset();
        document.getElementById('saleTanggal').value = root.dataset.defaultTanggal;
        openModal('saleModal');
    }
    function bukaFormEdit(btn) {
        document.getElementById('saleModalTitle').textContent = 'Edit Penjualan';
        saleForm.action = btn.dataset.action;
        document.getElementById('saleTanggal').value = btn.dataset.tanggal;
        document.getElementById('saleProduk').value = btn.dataset.produk;
        document.getElementById('saleJumlah').value = btn.dataset.jumlah;
        openModal('saleModal');
    }

    // ---------- Accordion minggu (lazy load) ----------
    function toggleMinggu(btn) {
        const nomor = btn.dataset.minggu;
        const panel = document.getElementById('minggu-' + nomor);
        const buka = btn.getAttribute('aria-expanded') !== 'true';
        btn.setAttribute('aria-expanded', buka ? 'true' : 'false');
        const chevron = btn.querySelector('.js-chevron');
        if (chevron) chevron.classList.toggle('rotate-180', buka);
        panel.classList.toggle('hidden', !buka);

        if (buka && panel.dataset.loaded !== '1') {
            panel.innerHTML = '<p class="px-5 py-6 text-sm text-gray-400 text-center">Memuat transaksi...</p>';
            const url = root.dataset.urlMinggu + '?tahun=' + root.dataset.tahun + '&bulan=' + root.dataset.bulan + '&minggu=' + nomor;
            fetch(url, { headers: { 'X-Requested-With': 'fetch' }, credentials: 'same-origin' })
                .then(function (r) {
                    if (!r.ok) throw new Error('gagal');
                    return r.text();
                })
                .then(function (html) { panel.innerHTML = html; panel.dataset.loaded = '1'; sinkronPilihan(panel); })
                .catch(function () {
                    panel.innerHTML = '<p class="px-5 py-6 text-sm text-red-500 text-center">Gagal memuat transaksi. Tutup lalu buka kembali untuk mencoba lagi.</p>';
                });
        }
    }

    // ---------- Pilih banyak transaksi & hapus massal ----------
    // Pilihan disimpan di Set supaya tetap ada walau minggu lain dibuka/ditutup (isinya dimuat bertahap).
    const terpilih = new Set();
    const bar = document.getElementById('barPilihan');
    const lblJumlah = document.getElementById('jumlahPilihan');

    function perbaruiBar() {
        if (!bar) return;
        lblJumlah.textContent = terpilih.size;
        bar.classList.toggle('hidden', terpilih.size === 0);
    }
    // Samakan centang di tabel (baris + kotak "pilih semua") dengan isi Set
    function sinkronPilihan(panel) {
        panel.querySelectorAll('.js-pilih-baris').forEach(function (cb) { cb.checked = terpilih.has(cb.value); });
        const semua = panel.querySelector('.js-pilih-minggu');
        if (semua) {
            const baris = panel.querySelectorAll('.js-pilih-baris');
            const n = panel.querySelectorAll('.js-pilih-baris:checked').length;
            semua.checked = baris.length > 0 && n === baris.length;
            semua.indeterminate = n > 0 && n < baris.length;
        }
        perbaruiBar();
    }

    document.addEventListener('change', function (e) {
        const t = e.target;
        if (t.classList.contains('js-pilih-baris')) {
            if (t.checked) terpilih.add(t.value); else terpilih.delete(t.value);
            sinkronPilihan(t.closest('[id^="minggu-"]') || document);
        } else if (t.classList.contains('js-pilih-minggu')) {
            const panel = t.closest('[id^="minggu-"]') || document;
            panel.querySelectorAll('.js-pilih-baris').forEach(function (cb) {
                cb.checked = t.checked;
                if (t.checked) terpilih.add(cb.value); else terpilih.delete(cb.value);
            });
            sinkronPilihan(panel);
        }
    });

    const btnBatalPilih = document.getElementById('btnBatalPilih');
    if (btnBatalPilih) {
        btnBatalPilih.addEventListener('click', function () {
            terpilih.clear();
            document.querySelectorAll('.js-pilih-baris, .js-pilih-minggu').forEach(function (cb) {
                cb.checked = false; cb.indeterminate = false;
            });
            perbaruiBar();
        });
    }
    const btnHapusPilihan = document.getElementById('btnHapusPilihan');
    if (btnHapusPilihan) {
        btnHapusPilihan.addEventListener('click', function () {
            if (terpilih.size === 0) return;
            document.getElementById('idsHapusMassal').value = Array.from(terpilih).join(',');
            confirmDelete(document.getElementById('formHapusMassal'),
                'Hapus ' + terpilih.size + ' data penjualan yang dipilih? Tindakan ini tidak bisa dibatalkan.');
        });
    }

    // ---------- Import ----------
    const importForm = document.getElementById('importForm');
    if (importForm) {
        importForm.addEventListener('submit', function (e) {
            const f = document.getElementById('importFile').files[0];
            if (!f) return;
            const ext = f.name.split('.').pop().toLowerCase();
            if (['xlsx', 'xls', 'csv', 'docx'].indexOf(ext) === -1) {
                e.preventDefault();
                showToast('Format file tidak didukung. Gunakan .xlsx, .xls, .csv, atau .docx.', 'error');
                return;
            }
            showLoading('Membaca & memvalidasi file...');
        });
    }

    // ---------- Export ----------
    const expPeriode = document.getElementById('expPeriode');
    const expTahun = document.getElementById('expTahun');
    const expBulan = document.getElementById('expBulan');
    const expMinggu = document.getElementById('expMinggu');

    function updateExportForm() {
        const jenis = expPeriode.value;
        document.querySelectorAll('[data-exp-field]').forEach(function (box) {
            const tampil = box.dataset.expField.split(' ').indexOf(jenis) !== -1;
            box.classList.toggle('hidden', !tampil);
        });
        // Minggu 5 hanya ada jika bulan punya lebih dari 28 hari
        const hari = new Date(parseInt(expTahun.value, 10), parseInt(expBulan.value, 10), 0).getDate();
        const opt5 = expMinggu.querySelector('option[value="5"]');
        opt5.disabled = hari <= 28;
        opt5.textContent = hari <= 28 ? 'Minggu 5 (tidak ada pada bulan ini)'
            : 'Minggu 5 (tanggal 29–' + hari + ')';
        if (hari <= 28 && expMinggu.value === '5') expMinggu.value = '4';
    }
    if (expPeriode) {
        [expPeriode, expTahun, expBulan].forEach(function (s) { s.addEventListener('change', updateExportForm); });
        updateExportForm();
    }

    function namaFileDariHeader(res, cadangan) {
        const cd = res.headers.get('Content-Disposition') || '';
        const m = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(cd);
        return m ? decodeURIComponent(m[1]) : cadangan;
    }

    const btnExport = document.getElementById('btnDoExport');
    if (btnExport) {
        btnExport.addEventListener('click', function () {
            const form = document.getElementById('exportForm');
            const fmt = form.querySelector('input[name="format"]:checked').value;
            const jenis = expPeriode.value;
            const p = new URLSearchParams({ format: fmt, periode: jenis });
            if (['tahun', 'bulan', 'minggu'].indexOf(jenis) !== -1) p.set('tahun', expTahun.value);
            if (['bulan', 'minggu'].indexOf(jenis) !== -1) p.set('bulan', expBulan.value);
            if (jenis === 'minggu') p.set('minggu', expMinggu.value);
            if (jenis === 'rentang') {
                const dari = document.getElementById('expDari').value;
                const sampai = document.getElementById('expSampai').value;
                if (!dari || !sampai) { showToast('Isi tanggal mulai dan tanggal akhir.', 'error'); return; }
                if (sampai < dari) { showToast('Tanggal akhir tidak boleh lebih awal dari tanggal mulai.', 'error'); return; }
                p.set('dari', dari); p.set('sampai', sampai);
            }

            closeModals();
            showLoading('Menyiapkan file ' + fmt.toUpperCase() + '...');
            fetch(root.dataset.urlExport + '?' + p.toString(), {
                headers: { 'X-Requested-With': 'fetch' }, credentials: 'same-origin'
            })
                .then(function (res) {
                    if (!res.ok) {
                        return res.json().catch(function () { return {}; }).then(function (j) {
                            throw new Error(j.message || 'Export gagal. Silakan coba lagi.');
                        });
                    }
                    return res.blob().then(function (blob) { return { blob: blob, nama: namaFileDariHeader(res, 'data-penjualan.' + fmt) }; });
                })
                .then(function (hasil) {
                    const a = document.createElement('a');
                    a.href = URL.createObjectURL(hasil.blob);
                    a.download = hasil.nama;
                    document.body.appendChild(a);
                    a.click();
                    a.remove();
                    setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000);
                    showToast('File ' + hasil.nama + ' berhasil diunduh.', 'success');
                })
                .catch(function (err) { showToast(err.message, 'error'); })
                .finally(hideLoading);
        });
    }
})();
