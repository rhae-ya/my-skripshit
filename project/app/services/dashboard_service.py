"""
Dashboard Service
===================
Kumpulan fungsi query & agregasi data untuk ditampilkan di Dashboard.
Dipisah dari route (controller) supaya route tetap ringkas.

Fungsi grafik mengembalikan dict siap pakai Chart.js: {"labels": [...], "data": [...]}.
Grafik waste bulanan ada di waste_service.data_grafik().
"""

from datetime import date, timedelta

from sqlalchemy import func, extract
from app.extensions import db
from app.models import Sale, Waste, RencanaBelanja
from app.machine_learning.predict import hari_buka, hari_buka_berikutnya

NAMA_BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def get_sales_chart_data(limit_bulan=6):
    """Total penjualan per bulan (gabungan semua produk)."""
    year_expr = extract("year", Sale.tanggal)
    month_expr = extract("month", Sale.tanggal)

    hasil = (
        db.session.query(
            year_expr.label("tahun"),
            month_expr.label("bulan"),
            func.sum(Sale.jumlah_terjual).label("total"),
        )
        .group_by(year_expr, month_expr)
        .order_by(year_expr, month_expr)
        .all()
    )

    labels = [f"{NAMA_BULAN[int(b) - 1]} {int(t)}" for t, b, _ in hasil]
    data = [int(total) for _, _, total in hasil]

    return {"labels": labels[-limit_bulan:], "data": data[-limit_bulan:]}


def hari_buka_sebelumnya(tanggal):
    """Hari buka terakhir sebelum `tanggal` (lewati hari tutup)."""
    tanggal -= timedelta(days=1)
    while not hari_buka(tanggal):
        tanggal -= timedelta(days=1)
    return tanggal


def belanja_dibutuhkan_lagi(rencana):
    """
    Tanggal pertama yang belum tertutup rencana ini: tanggal "belanja lagi" paling awal
    (buah yang cepat busuk), atau hari buka setelah periode rencana selesai.
    """
    kandidat = [d.beli_lagi_tanggal for d in rencana.details if d.beli_lagi_tanggal]
    kandidat.append(hari_buka_berikutnya(rencana.tanggal_selesai + timedelta(days=1)))
    return min(kandidat)


def status_hari_ini(hari_ini=None):
    """
    Isi kotak "Yang perlu dilakukan hari ini" di Beranda:
    1. Penjualan hari buka terakhir sudah dicatat atau belum.
    2. Rencana belanja: perlu dibuat, perlu ditandai "Sudah Dibeli", atau masih berlaku.
    3. Kapan terakhir mencatat buah dibuang.
    """
    hari_ini = hari_ini or date.today()

    tgl_penjualan = hari_buka_sebelumnya(hari_ini)
    penjualan_tercatat = Sale.query.filter_by(tanggal=tgl_penjualan).first() is not None

    rencana = RencanaBelanja.query.order_by(RencanaBelanja.dibuat_pada.desc()).first()
    besok_buka = hari_buka_berikutnya(hari_ini + timedelta(days=1))
    if rencana is None:
        status_rencana, dibutuhkan_lagi = "buat", None
    else:
        dibutuhkan_lagi = belanja_dibutuhkan_lagi(rencana)
        perlu_beli = any(d.beli for d in rencana.details)
        if besok_buka >= dibutuhkan_lagi:
            status_rencana = "buat"     # rencana terakhir tidak lagi menutup besok -> bikin rencana baru
        elif not rencana.dibeli_pada and perlu_beli:
            status_rencana = "tandai"   # rencana masih berlaku tapi belum ditandai "Sudah Dibeli"
        else:
            status_rencana = "aman"

    waste_terakhir = db.session.query(func.max(Waste.tanggal)).scalar()

    return {
        "tgl_penjualan": tgl_penjualan,
        "penjualan_tercatat": penjualan_tercatat,
        "rencana": rencana,
        "status_rencana": status_rencana,
        "dibutuhkan_lagi": dibutuhkan_lagi,
        "waste_terakhir": waste_terakhir,
    }
