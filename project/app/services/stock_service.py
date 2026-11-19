"""
Stock Service
===============
Mengurangi / mengembalikan stok bahan baku akibat penjualan.

Alurnya: kebutuhan resep (satuan resep) x jumlah terjual -> dikonversi ke satuan
stok -> dikurangkan dari `raw_materials.stok_saat_ini`.

Aturan penting:
- Kalau konversi bahan belum diatur, stok bahan itu TIDAK disentuh dan hanya
  dikembalikan peringatan (tidak ada konversi karangan sendiri).
- Fungsi di sini tidak melakukan commit; pemanggil yang commit agar penjualan dan
  stok tersimpan dalam satu transaksi.
- Stok boleh menjadi minus (menandakan kekurangan) supaya pengurangan dan pembatalan
  (hapus/ubah penjualan) tetap simetris.
"""

from decimal import Decimal

from app.models import Product, Recipe
from app.services.satuan_service import (
    ke_satuan_stok, label_satuan, normalisasi_satuan, satuan_resep_efektif, peringatan_konversi,
)

PRESISI = Decimal("0.0001")


def terapkan_penjualan(product_id, jumlah, arah=-1):
    """
    arah = -1 : penjualan terjadi -> stok berkurang
    arah = +1 : penjualan dibatalkan / dikoreksi -> stok dikembalikan

    Return (jumlah_bahan_diproses, list_peringatan). Peringatan kosong kalau semua bahan berhasil diproses.
    """
    peringatan = []
    diproses = 0
    if not jumlah:
        return diproses, peringatan

    produk = Product.query.get(product_id)
    nama_produk = produk.nama_jus if produk else f"#{product_id}"
    recipe = Recipe.query.filter_by(product_id=product_id).first()
    if not recipe or not recipe.details:
        peringatan.append(f"{nama_produk} belum punya resep, stok bahan baku tidak dikurangi.")
        return diproses, peringatan

    for detail in recipe.details:
        bahan = detail.raw_material
        if normalisasi_satuan(detail.satuan) != satuan_resep_efektif(bahan):
            peringatan.append(
                f"Satuan resep {bahan.nama_buah} pada {nama_produk} tidak sesuai satuan resep bahan; stok tidak diubah.")
            continue
        kebutuhan_resep = Decimal(str(detail.jumlah_dibutuhkan)) * Decimal(jumlah)
        kebutuhan_stok = ke_satuan_stok(bahan, kebutuhan_resep)
        if kebutuhan_stok is None:
            peringatan.append(f"{peringatan_konversi(bahan)} Stok {bahan.nama_buah} tidak dikurangi.")
            continue
        stok_baru = Decimal(str(bahan.stok_saat_ini)) + arah * kebutuhan_stok
        bahan.stok_saat_ini = stok_baru.quantize(PRESISI)
        diproses += 1
    return diproses, peringatan


def terapkan_banyak(daftar, arah=-1):
    """daftar: iterable (product_id, jumlah). Jumlah per produk dijumlahkan dulu supaya pembulatan sekali saja."""
    total = {}
    for product_id, jumlah in daftar:
        total[product_id] = total.get(product_id, 0) + int(jumlah)
    peringatan = []
    for product_id, jumlah in total.items():
        peringatan.extend(terapkan_penjualan(product_id, jumlah, arah)[1])
    return peringatan


def ringkas_peringatan(peringatan, maks=4):
    """Hilangkan pesan kembar dan batasi panjangnya untuk flash."""
    unik = list(dict.fromkeys(peringatan))
    teks = " ".join(unik[:maks])
    if len(unik) > maks:
        teks += f" (+{len(unik) - maks} peringatan lain)"
    return teks
