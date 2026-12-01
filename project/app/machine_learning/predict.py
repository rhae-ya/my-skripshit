"""
Machine Learning - Prediction
===============================
Helper bersama untuk memprediksi penjualan harian dengan model Random Forest aktif.
Dipakai oleh halaman Prediksi (per bulan, admin) dan Rencana Belanja (beberapa hari ke depan).
"""

from datetime import timedelta

import pandas as pd

# Hari tutup rutin Local Juice (0 = Senin ... 5 = Sabtu, 6 = Minggu).
# Hari ini tidak ikut diprediksi, karena tidak ada penjualan sama sekali.
HARI_TUTUP = {5}


def hari_buka(tanggal):
    return tanggal.weekday() not in HARI_TUTUP


def hari_buka_berikutnya(tanggal):
    """Tanggal itu sendiri kalau toko buka, kalau tutup geser ke hari buka berikutnya."""
    while not hari_buka(tanggal):
        tanggal += timedelta(days=1)
    return tanggal


def bangun_fitur(product_id, daftar_tanggal, feature_columns):
    """
    Bangun 1 baris fitur per tanggal untuk 1 produk, dengan urutan kolom sama persis
    seperti saat model dilatih (fitur kalender + one-hot produk).
    """
    baris = []
    for tgl in daftar_tanggal:
        row = {
            "hari": tgl.day,
            "bulan": tgl.month,
            "tahun": tgl.year,
            "minggu_ke": int(pd.Timestamp(tgl).isocalendar().week),
            "hari_dalam_minggu": tgl.weekday(),
        }
        for kolom in feature_columns:
            if kolom.startswith("produk_"):
                row[kolom] = 0
        kolom_produk_ini = f"produk_{product_id}"
        if kolom_produk_ini in row:
            row[kolom_produk_ini] = 1
        baris.append(row)

    return pd.DataFrame(baris, columns=feature_columns)


def prediksi_harian(model, feature_columns, product_id, daftar_tanggal):
    """Prediksi jumlah terjual (cup) untuk tiap tanggal. Return list float, tidak pernah negatif."""
    if not daftar_tanggal:
        return []
    X = bangun_fitur(product_id, daftar_tanggal, feature_columns)
    return [max(float(n), 0.0) for n in model.predict(X)]
