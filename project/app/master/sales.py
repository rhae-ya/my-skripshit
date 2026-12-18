"""
CRUD: Data Penjualan
======================
Data inilah yang jadi dataset utama Machine Learning (tabel `sales`).
Tampilan halaman dikelompokkan Tahun -> Bulan -> Minggu; transaksi satu minggu
baru dimuat (lazy) ketika accordion minggu dibuka.

Import & Export ada di sales_import.py dan sales_export.py (blueprint yang sama).
"""

from datetime import date

from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required
from sqlalchemy.exc import SQLAlchemyError

from app.auth.decorators import pemilik_required
from app.master import master_bp
from app.extensions import db
from app.models import Sale, Product, ImportHistory
from app.master.forms import SaleForm
from app.services import sales_period_service as periode
from app.services import stock_service as stok


def _populate_product_choices(form):
    form.product_id.choices = [(p.id, p.nama_jus) for p in Product.query.order_by(Product.nama_jus).all()]


def _flash_peringatan_stok(peringatan):
    if peringatan:
        flash("Peringatan stok: " + stok.ringkas_peringatan(peringatan), "warning")


def redirect_ke_periode(tanggal):
    """Kembali ke halaman penjualan pada bulan dari `tanggal` (supaya data yang baru diubah langsung terlihat)."""
    return redirect(url_for("master.penjualan_list", tahun=tanggal.year, bulan=tanggal.month))


def _redirect_konteks_modal():
    """Kembali ke periode yang sedang dibuka saat form modal gagal divalidasi."""
    tahun = request.form.get("ctx_tahun", type=int)
    bulan = request.form.get("ctx_bulan", type=int)
    if tahun and bulan and 1 <= bulan <= 12:
        return redirect(url_for("master.penjualan_list", tahun=tahun, bulan=bulan))
    return redirect(url_for("master.penjualan_list"))


def _flash_error_form(form):
    for field_errors in form.errors.values():
        for pesan in field_errors:
            flash(str(pesan), "error")
            return
    flash("Data tidak valid.", "error")


def _tentukan_periode_awal(today):
    """Bulan default saat halaman dibuka: bulan ini, atau bulan terakhir yang punya data jika bulan ini kosong."""
    if periode.ringkasan_bulan_per_tahun(today.year).get(today.month):
        return today.year, today.month
    terakhir = periode.bulan_terakhir_ada_data()
    return terakhir if terakhir else (today.year, today.month)


@master_bp.route("/penjualan")
@login_required
def penjualan_list():
    today = date.today()
    tahun = request.args.get("tahun", type=int)
    bulan = request.args.get("bulan", type=int)
    if not (tahun and bulan and 1990 <= tahun <= 2100 and 1 <= bulan <= 12):
        tahun, bulan = _tentukan_periode_awal(today)

    # ---- Ringkasan periode (semua dari database) ----
    total_trx, total_qty = periode.statistik_global()
    per_bulan = periode.ringkasan_bulan_per_tahun(tahun)
    ringkas_bulan = per_bulan.get(bulan, {"transaksi": 0, "terjual": 0})
    minggu_list = periode.ringkasan_minggu_dalam_bulan(tahun, bulan)

    # Kartu "minggu ini": minggu berjalan jika bulan yang dibuka adalah bulan ini;
    # selain itu, minggu terakhir yang punya transaksi pada bulan yang dibuka.
    adalah_bulan_ini = (tahun, bulan) == (today.year, today.month)
    if adalah_bulan_ini:
        minggu_kartu = next(m for m in minggu_list if m["nomor"] == periode.minggu_dari_tanggal(today))
    else:
        berdata = [m for m in minggu_list if m["transaksi"] > 0]
        minggu_kartu = berdata[-1] if berdata else minggu_list[0]

    daftar_tahun = sorted(set(periode.tahun_tersedia()) | {today.year, tahun})

    chart = {
        "labels": periode.NAMA_BULAN_SINGKAT[1:],
        "terjual": [per_bulan.get(b, {}).get("terjual", 0) for b in range(1, 13)],
        "transaksi": [per_bulan.get(b, {}).get("transaksi", 0) for b in range(1, 13)],
    }

    # Riwayat import butuh tabel import_history (migrasi). Jika belum di-upgrade, halaman utama tetap jalan.
    riwayat_belum_siap = False
    try:
        riwayat = ImportHistory.query.order_by(ImportHistory.waktu_import.desc()).limit(10).all()
    except SQLAlchemyError:
        db.session.rollback()
        riwayat, riwayat_belum_siap = [], True
    produk = Product.query.order_by(Product.nama_jus).all()

    return render_template(
        "master/penjualan/list.html",
        tahun=tahun, bulan=bulan, nama_bulan=periode.NAMA_BULAN[bulan],
        adalah_bulan_ini=adalah_bulan_ini,
        total_trx=total_trx, total_qty=total_qty,
        ringkas_bulan=ringkas_bulan, minggu_list=minggu_list, minggu_kartu=minggu_kartu,
        daftar_tahun=daftar_tahun, per_bulan=per_bulan,
        nama_bulan_list=periode.NAMA_BULAN, nama_bulan_singkat=periode.NAMA_BULAN_SINGKAT,
        chart=chart, riwayat=riwayat, riwayat_belum_siap=riwayat_belum_siap, produk=produk, hari_ini=today,
    )


@master_bp.route("/penjualan/minggu")
@login_required
def penjualan_minggu():
    """Potongan HTML tabel transaksi untuk satu minggu (dimuat saat accordion dibuka)."""
    tahun = request.args.get("tahun", type=int)
    bulan = request.args.get("bulan", type=int)
    minggu = request.args.get("minggu", type=int)
    try:
        if not (tahun and bulan and minggu and 1 <= bulan <= 12):
            raise ValueError
        awal, akhir = periode.rentang_minggu(tahun, bulan, minggu)
    except ValueError:
        return "Periode tidak valid.", 400

    transaksi = periode.transaksi_periode(awal, akhir)
    return render_template("master/penjualan/_minggu_tabel.html", transaksi=transaksi)


@master_bp.route("/penjualan/tambah", methods=["GET", "POST"])
@login_required
def penjualan_tambah():
    dari_modal = bool(request.form.get("modal"))
    form = SaleForm()
    _populate_product_choices(form)

    if not form.product_id.choices:
        flash("Tambahkan data Produk Jus dulu sebelum input penjualan.", "error")
        return redirect(url_for("master.produk_list"))

    if form.validate_on_submit():
        item = Sale(
            tanggal=form.tanggal.data,
            product_id=form.product_id.data,
            jumlah_terjual=form.jumlah_terjual.data,
        )
        diproses, peringatan = stok.terapkan_penjualan(form.product_id.data, form.jumlah_terjual.data, arah=-1)
        item.stok_terpotong = diproses > 0
        db.session.add(item)
        db.session.commit()
        flash("Data penjualan berhasil ditambahkan.", "success")
        _flash_peringatan_stok(peringatan)
        return redirect_ke_periode(item.tanggal)

    if dari_modal and request.method == "POST":
        _flash_error_form(form)
        return _redirect_konteks_modal()

    return render_template("master/penjualan/form.html", form=form, judul="Tambah Data Penjualan")


@master_bp.route("/penjualan/<int:id>/edit", methods=["GET", "POST"])
@login_required
def penjualan_edit(id):
    item = Sale.query.get_or_404(id)
    dari_modal = bool(request.form.get("modal"))
    form = SaleForm(obj=item)
    _populate_product_choices(form)

    if form.validate_on_submit():
        # Kembalikan stok dari penjualan lama, lalu kurangi lagi sesuai data baru
        peringatan = []
        if item.stok_terpotong:
            peringatan += stok.terapkan_penjualan(item.product_id, item.jumlah_terjual, arah=+1)[1]
        item.tanggal = form.tanggal.data
        item.product_id = form.product_id.data
        item.jumlah_terjual = form.jumlah_terjual.data
        # Hanya penjualan yang memang sudah mengurangi stok yang dikoreksi; data lama dibiarkan.
        if item.stok_terpotong:
            diproses, p = stok.terapkan_penjualan(item.product_id, item.jumlah_terjual, arah=-1)
            peringatan += p
            item.stok_terpotong = diproses > 0
        db.session.commit()
        flash("Data penjualan berhasil diperbarui.", "success")
        _flash_peringatan_stok(peringatan)
        return redirect_ke_periode(item.tanggal)

    if dari_modal and request.method == "POST":
        _flash_error_form(form)
        return _redirect_konteks_modal()

    return render_template("master/penjualan/form.html", form=form, judul="Edit Data Penjualan")


BATAS_HAPUS_MASSAL = 5000


@master_bp.route("/penjualan/hapus-massal", methods=["POST"])
@login_required
@pemilik_required
def penjualan_hapus_massal():
    """Hapus banyak data penjualan sekaligus (khusus Pemilik, karena data penjualan adalah data latih model).

    `ids` = id dipisah koma (satu field agar tidak kena batas jumlah field form).
    """
    mentah = request.form.get("ids", "")
    try:
        ids = list({int(x) for x in mentah.split(",") if x.strip()})
    except ValueError:
        ids = []

    if not ids:
        flash("Tidak ada data penjualan yang dipilih.", "error")
        return _redirect_konteks_modal()
    if len(ids) > BATAS_HAPUS_MASSAL:
        flash(f"Terlalu banyak data dipilih sekaligus (maksimal {BATAS_HAPUS_MASSAL}).", "error")
        return _redirect_konteks_modal()

    data = Sale.query.filter(Sale.id.in_(ids)).all()
    if not data:
        flash("Data yang dipilih tidak ditemukan (mungkin sudah dihapus).", "error")
        return _redirect_konteks_modal()

    try:
        # Stok dikembalikan hanya untuk penjualan yang memang pernah mengurangi stok
        peringatan = stok.terapkan_banyak(
            [(s.product_id, s.jumlah_terjual) for s in data if s.stok_terpotong], arah=+1)
        for s in data:
            db.session.delete(s)
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        flash("Gagal menghapus data penjualan. Tidak ada data yang diubah.", "error")
        return _redirect_konteks_modal()

    flash(f"{len(data)} data penjualan berhasil dihapus.", "success")
    _flash_peringatan_stok(peringatan)
    return _redirect_konteks_modal()


@master_bp.route("/penjualan/<int:id>/hapus", methods=["POST"])
@login_required
def penjualan_hapus(id):
    item = Sale.query.get_or_404(id)
    tanggal = item.tanggal
    peringatan = []
    if item.stok_terpotong:  # hanya penjualan yang pernah mengurangi stok yang mengembalikan stok
        peringatan = stok.terapkan_penjualan(item.product_id, item.jumlah_terjual, arah=+1)[1]
    db.session.delete(item)
    db.session.commit()
    flash("Data penjualan berhasil dihapus.", "success")
    _flash_peringatan_stok(peringatan)
    return redirect_ke_periode(tanggal)
