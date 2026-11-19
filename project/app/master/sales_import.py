"""
Import Data Penjualan (halaman Data Penjualan)
================================================
Alur: Upload -> Preview & validasi (+ pemetaan produk) -> Konfirmasi -> Simpan ke tabel `sales`
      (+ catatan di `import_history`).

Data disimpan di tabel `sales` yang SAMA dengan input manual, sehingga langsung bisa
dipakai Training, Prediksi, Evaluasi, dan perhitungan kebutuhan bahan baku.
Tidak ada training ulang otomatis.
"""

import io
import os
import re
import time
import uuid

import pandas as pd
from flask import render_template, redirect, url_for, flash, request, current_app, send_file, abort
from flask_login import login_required, current_user
from sqlalchemy.exc import SQLAlchemyError

from app.master import master_bp
from app.master.sales import redirect_ke_periode
from app.extensions import db
from app.models import Product, Sale, ImportHistory
from app.services import sales_import_service as svc
from app.services import stock_service as stok_service

POLA_TOKEN = re.compile(r"^penjualan_[0-9a-f]{32}\.(xlsx|xls|csv|docx)$")
BATAS_TAMPIL_BARIS = 500
UMUR_MAKS_TEMP_DETIK = 24 * 3600


# ----------------------------------------------------------------
# Helper file sementara
# ----------------------------------------------------------------
def _folder():
    return current_app.config["UPLOAD_FOLDER"]


def _path_temp(token):
    if not POLA_TOKEN.match(token or ""):
        abort(404)
    return os.path.join(_folder(), token)


def _path_meta(token):
    return _path_temp(token) + ".meta"


def _nama_asli(token):
    try:
        with open(_path_meta(token), encoding="utf-8") as f:
            return f.read().strip() or token
    except OSError:
        return token


def _hapus_temp(token):
    for p in (_path_temp(token), _path_meta(token)):
        try:
            os.remove(p)
        except OSError:
            pass


def _bersihkan_temp_lama():
    """Hapus file upload sementara milik fitur ini yang sudah lebih dari 24 jam."""
    batas = time.time() - UMUR_MAKS_TEMP_DETIK
    try:
        for nama in os.listdir(_folder()):
            if nama.startswith("penjualan_"):
                p = os.path.join(_folder(), nama)
                if os.path.isfile(p) and os.path.getmtime(p) < batas:
                    os.remove(p)
    except OSError:
        pass


def _catat_riwayat(nama_file, berhasil, gagal, duplikat, status):
    db.session.add(ImportHistory(
        nama_file=nama_file[:255], jumlah_berhasil=berhasil, jumlah_gagal=gagal,
        jumlah_duplikat=duplikat, status=status,
        user_id=current_user.id if current_user.is_authenticated else None,
    ))


def _catat_riwayat_aman(nama_file, berhasil, gagal, duplikat, status):
    """
    Catat riwayat untuk proses yang TIDAK menyimpan data penjualan (gagal / dibatalkan).
    Riwayat hanyalah catatan tambahan: jika tabelnya belum ada (migrasi belum dijalankan)
    atau database bermasalah, jangan sampai pengguna melihat halaman error.
    """
    try:
        _catat_riwayat(nama_file, berhasil, gagal, duplikat, status)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.warning("Riwayat import tidak tersimpan (tabel import_history belum ada? jalankan: flask db upgrade)")


# ----------------------------------------------------------------
# Helper evaluasi
# ----------------------------------------------------------------
def _produk_db():
    return {svc.normalisasi_nama(p.nama_jus): (p.id, p.nama_jus) for p in Product.query.all()}


def _pemetaan_dari_form(form):
    """Baca pilihan pemetaan produk: field unk_<i> (nama di file) + map_<i> (product_id terpilih)."""
    pemetaan, valid_ids = {}, {p.id for p in Product.query.all()}
    i = 0
    while f"unk_{i}" in form:
        norm = form.get(f"unk_{i}", "")
        try:
            pid = int(form.get(f"map_{i}", ""))
        except ValueError:
            pid = None
        if norm and pid in valid_ids:
            pemetaan[norm] = pid
        i += 1
    return pemetaan


def _kunci_ada_di_db(baris_mentah):
    """Set (tanggal, product_id) yang sudah ada di tabel sales pada rentang tanggal file."""
    tanggal = []
    for r in baris_mentah:
        try:
            tanggal.append(svc.parse_tanggal(r["tanggal"]))
        except ValueError:
            pass
    if not tanggal:
        return set()
    rows = db.session.query(Sale.tanggal, Sale.product_id).filter(
        Sale.tanggal >= min(tanggal), Sale.tanggal <= max(tanggal)
    ).all()
    return {(t, p) for t, p in rows}


def _analisis(token, form=None):
    """Baca file temp lalu evaluasi dengan pemetaan dari `form` (jika ada)."""
    baris_mentah = svc.baca_penjualan(_path_temp(token))
    produk_db = _produk_db()
    pemetaan = _pemetaan_dari_form(form) if form is not None else {}
    hasil = svc.evaluasi_baris(baris_mentah, produk_db, pemetaan, _kunci_ada_di_db(baris_mentah))
    return baris_mentah, produk_db, pemetaan, hasil


# ----------------------------------------------------------------
# Routes
# ----------------------------------------------------------------
@master_bp.route("/penjualan/import/upload", methods=["POST"])
@login_required
def penjualan_import_upload():
    file = request.files.get("file")
    if not file or not file.filename:
        flash("Pilih file terlebih dahulu.", "error")
        return redirect(url_for("master.penjualan_list"))

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in svc.EXT_DIDUKUNG:
        flash("Format file tidak didukung. Gunakan .xlsx, .xls, .csv, atau .docx.", "error")
        return redirect(url_for("master.penjualan_list"))

    _bersihkan_temp_lama()
    token = f"penjualan_{uuid.uuid4().hex}.{ext}"
    file.save(_path_temp(token))
    with open(_path_meta(token), "w", encoding="utf-8") as f:
        f.write(os.path.basename(file.filename))

    try:
        svc.baca_penjualan(_path_temp(token))   # cek cepat: header & isi file
    except Exception as e:  # SalesImportError (isi/header salah) atau file rusak / format tak terduga
        nama = _nama_asli(token)
        _hapus_temp(token)
        _catat_riwayat_aman(nama, 0, 0, 0, "Gagal")
        flash(f"Gagal membaca file: {e}", "error")
        return redirect(url_for("master.penjualan_list"))

    return redirect(url_for("master.penjualan_import_preview", token=token))


@master_bp.route("/penjualan/import/preview/<token>", methods=["GET", "POST"])
@login_required
def penjualan_import_preview(token):
    if not os.path.exists(_path_temp(token)):
        flash("File import tidak ditemukan atau sudah kedaluwarsa. Silakan unggah ulang.", "error")
        return redirect(url_for("master.penjualan_list"))

    try:
        baris_mentah, produk_db, pemetaan, hasil = _analisis(token, request.form if request.method == "POST" else None)
    except svc.SalesImportError as e:
        flash(f"Gagal membaca file: {e}", "error")
        return redirect(url_for("master.penjualan_list"))

    ringkasan = svc.hitung_ringkasan(hasil)
    tidak_dikenal = svc.produk_tidak_dikenal(baris_mentah, produk_db)

    # Tampilkan baris bermasalah dulu, lalu baris valid, dibatasi agar halaman tetap ringan
    urutan = {svc.STATUS_INVALID: 0, svc.STATUS_DUPLIKAT: 1, svc.STATUS_VALID: 2}
    tampil = sorted(hasil, key=lambda r: (urutan[r["status"]], r["no"]))[:BATAS_TAMPIL_BARIS]

    return render_template(
        "master/penjualan/import_preview.html",
        token=token, nama_file=_nama_asli(token), hasil=tampil, ringkasan=ringkasan,
        tidak_dikenal=tidak_dikenal, pemetaan=pemetaan,
        produk=Product.query.order_by(Product.nama_jus).all(),
        terpotong=len(hasil) > BATAS_TAMPIL_BARIS, batas=BATAS_TAMPIL_BARIS,
    )


@master_bp.route("/penjualan/import/proses/<token>", methods=["POST"])
@login_required
def penjualan_import_proses(token):
    if not os.path.exists(_path_temp(token)):
        flash("File import tidak ditemukan atau sudah kedaluwarsa. Silakan unggah ulang.", "error")
        return redirect(url_for("master.penjualan_list"))

    nama_file = _nama_asli(token)
    try:
        _, _, _, hasil = _analisis(token, request.form)   # validasi ulang di server, jangan percaya preview
    except svc.SalesImportError as e:
        flash(f"Gagal membaca file: {e}", "error")
        return redirect(url_for("master.penjualan_list"))

    ringkasan = svc.hitung_ringkasan(hasil)
    aksi_duplikat = request.form.get("aksi_duplikat", "lewati")

    # Pengguna memilih membatalkan karena ada duplikat
    if ringkasan["duplikat"] > 0 and aksi_duplikat == "batal":
        _catat_riwayat_aman(nama_file, 0, ringkasan["invalid"], ringkasan["duplikat"], "Dibatalkan")
        _hapus_temp(token)
        flash("Import dibatalkan. Tidak ada data yang disimpan.", "info")
        return redirect(url_for("master.penjualan_list"))

    baris_simpan = [r for r in hasil if r["status"] == svc.STATUS_VALID]
    if not baris_simpan:
        flash("Tidak ada baris valid yang bisa disimpan. Perbaiki pemetaan produk atau file Anda.", "error")
        return redirect(url_for("master.penjualan_import_preview", token=token))

    kurangi_stok = request.form.get("kurangi_stok") == "1"
    peringatan_stok = []
    try:
        for r in baris_simpan:
            diproses = 0
            if kurangi_stok:
                diproses, p = stok_service.terapkan_penjualan(r["product_id"], r["jumlah"], arah=-1)
                peringatan_stok += p
            db.session.add(Sale(tanggal=r["tanggal"], product_id=r["product_id"], jumlah_terjual=r["jumlah"],
                                stok_terpotong=diproses > 0))
        status = "Berhasil" if ringkasan["invalid"] == 0 and ringkasan["duplikat"] == 0 else "Sebagian"
        _catat_riwayat(nama_file, len(baris_simpan), ringkasan["invalid"], ringkasan["duplikat"], status)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        current_app.logger.exception("Import penjualan gagal")
        flash(f"Import gagal disimpan: {e}", "error")
        return redirect(url_for("master.penjualan_import_preview", token=token))

    _hapus_temp(token)

    pesan = f"Import selesai: {len(baris_simpan)} data berhasil disimpan"
    if ringkasan["duplikat"]:
        pesan += f", {ringkasan['duplikat']} duplikat dilewati"
    if ringkasan["invalid"]:
        pesan += f", {ringkasan['invalid']} baris tidak valid diabaikan"
    flash(pesan + ".", "success")
    if peringatan_stok:
        flash("Peringatan stok: " + stok_service.ringkas_peringatan(peringatan_stok), "warning")

    # Buka bulan dari transaksi terbaru yang baru diimpor
    return redirect_ke_periode(max(r["tanggal"] for r in baris_simpan))


@master_bp.route("/penjualan/import/batal/<token>", methods=["POST"])
@login_required
def penjualan_import_batal(token):
    if os.path.exists(_path_temp(token)):
        _catat_riwayat_aman(_nama_asli(token), 0, 0, 0, "Dibatalkan")
        _hapus_temp(token)
    flash("Import dibatalkan.", "info")
    return redirect(url_for("master.penjualan_list"))


@master_bp.route("/penjualan/import/template")
@login_required
def penjualan_import_template():
    """Contoh file CSV dengan format kolom yang benar."""
    contoh = pd.DataFrame({
        "Tanggal": ["01-11-2026", "01-11-2026", "02-11-2026"],
        "Nama Produk": ["Jus Mangga", "Jus Jeruk", "Jus Alpukat"],
        "Jumlah Terjual": [35, 20, 40],
    })
    buf = io.BytesIO(contoh.to_csv(index=False).encode("utf-8-sig"))
    return send_file(buf, mimetype="text/csv", as_attachment=True, download_name="template_import_penjualan.csv")
