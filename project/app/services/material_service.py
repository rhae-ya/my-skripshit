"""
Material Needs Service
=========================
Menghitung kebutuhan bahan baku berdasarkan resep produk + hasil prediksi
penjualan, lalu membandingkannya dengan stok saat ini untuk menghasilkan
rekomendasi pembelian.

Kebutuhan dihitung dalam SATUAN RESEP, lalu dikonversi ke SATUAN STOK sebelum
dibandingkan dengan stok (supaya apel-ke-apel: Kg dengan Kg).

Contoh:
    Prediksi: Jus Apel = 100 cup, resep 1 Buah Apel per cup
    Konversi: 1 Kg = 4 Buah
    Maka    : 100 Buah = 25 Kg dibutuhkan. Stok 20 Kg -> beli 5 Kg

Kalau konversi belum diatur, kebutuhan tetap ditampilkan dalam satuan resep tetapi
perbandingan stok tidak dihitung (stok_cukup = None) dan tidak ada angka karangan.
"""

from decimal import Decimal

from app.models import Recipe
from app.services.satuan_service import (
    normalisasi_satuan, satuan_resep_efektif, ke_satuan_stok, bulatkan_pembelian, peringatan_konversi,
)


def hitung_kebutuhan_bahan_baku(product_id, total_prediksi):
    """
    Untuk 1 produk dan total prediksi penjualan (jumlah cup dalam periode
    tertentu), hitung kebutuhan tiap bahan baku berdasarkan resep produk itu.

    Return list of dict, satu dict per bahan baku:
        {
            raw_material_id, nama_buah,
            satuan,               -> satuan RESEP
            jumlah_per_produk,    -> dari resep (satuan resep), kebutuhan per 1 cup
            total_kebutuhan,      -> jumlah_per_produk x total_prediksi (satuan resep)
            satuan_stok,          -> satuan stok bahan
            total_kebutuhan_stok, -> total kebutuhan dalam satuan stok (None kalau konversi belum diatur)
            stok_saat_ini,        -> dalam satuan stok
            rekomendasi_beli,     -> max(kebutuhan_stok - stok, 0) dalam satuan stok (None kalau konversi belum diatur)
            stok_cukup,           -> True / False, atau None kalau konversi belum diatur
            peringatan,           -> teks peringatan atau None
        }
    """
    recipe = Recipe.query.filter_by(product_id=product_id).first()

    if not recipe or not recipe.details:
        return []

    # Dari MySQL, hasil prediksi bisa berupa Decimal; samakan jadi float/Decimal sebelum dihitung
    total_prediksi = float(total_prediksi)

    hasil = []
    for detail in recipe.details:
        bahan = detail.raw_material
        jumlah_per_produk = float(detail.jumlah_dibutuhkan)
        total_kebutuhan = jumlah_per_produk * total_prediksi
        stok = float(bahan.stok_saat_ini)

        kebutuhan_stok = ke_satuan_stok(
            bahan, Decimal(str(detail.jumlah_dibutuhkan)) * Decimal(str(total_prediksi)), detail.satuan)
        if kebutuhan_stok is None:
            total_stok = rekomendasi = stok_cukup = None
        else:
            total_stok = float(kebutuhan_stok)
            selisih = total_stok - stok
            stok_cukup = selisih <= 0
            rekomendasi = bulatkan_pembelian(max(selisih, 0), bahan.satuan)

        hasil.append({
            "raw_material_id": bahan.id,
            "nama_buah": bahan.nama_buah,
            "satuan": normalisasi_satuan(detail.satuan),
            "jumlah_per_produk": jumlah_per_produk,
            "total_kebutuhan": round(total_kebutuhan, 2),
            "satuan_stok": normalisasi_satuan(bahan.satuan),
            "total_kebutuhan_stok": None if total_stok is None else round(total_stok, 2),
            "stok_saat_ini": round(stok, 2),
            "rekomendasi_beli": rekomendasi,
            "stok_cukup": stok_cukup,
            "peringatan": peringatan_konversi(bahan, detail.satuan),
        })

    return hasil
