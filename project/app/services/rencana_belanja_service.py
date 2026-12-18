"""
Rencana Belanja Service
=========================
Menjawab pertanyaan pemilik: "buah apa saja yang perlu dibeli, dan berapa banyak,
untuk beberapa hari ke depan?"

Langkah:
1. Periode dimulai dari hari buka berikutnya (besok, atau lusa kalau besok Sabtu/tutup),
   sepanjang 3 / 7 / 14 hari kalender. Hari tutup tidak dihitung.
2. Untuk setiap produk yang punya resep, model Random Forest aktif menebak jumlah cup
   yang terjual tiap hari buka.
3. Tebakan cup x takaran resep = kebutuhan buah. Kebutuhan dari semua produk dijumlah per buah
   lalu diubah ke satuan stok.
4. Kalau masa simpan buah lebih pendek dari periode, kebutuhannya hanya dihitung sampai
   masa simpan habis, dan pemilik diingatkan untuk belanja lagi.
5. Beli = kebutuhan - stok sekarang (tidak pernah negatif, tanpa cadangan).
"""

import json
from datetime import date, timedelta
from decimal import Decimal

from app.extensions import db
from app.models import Product, Recipe, RencanaBelanja, RencanaBelanjaDetail
from app.machine_learning.predict import hari_buka, hari_buka_berikutnya, prediksi_harian
from app.services.satuan_service import (
    normalisasi_satuan, ke_satuan_stok, bulatkan_pembelian, peringatan_konversi,
)

PILIHAN_PERIODE = (3, 7, 14)
PERIODE_DEFAULT = 7

NAMA_BULAN_PENDEK = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def format_tanggal(tgl):
    """date(2026, 12, 2) -> '2 Des 2026'."""
    return f"{tgl.day} {NAMA_BULAN_PENDEK[tgl.month]} {tgl.year}"


def hitung_rencana_belanja(model, feature_columns, periode_hari, hari_ini=None):
    """
    Hitung rencana belanja tanpa menyimpan apa pun ke database.

    Return dict:
        tanggal_mulai, tanggal_selesai, periode_hari, jumlah_hari_buka,
        rincian_produk : [{"nama_jus", "total_cup"}]
        bahan          : [{raw_material_id, nama_buah, satuan, kebutuhan, stok, beli,
                           dihitung_sampai, beli_lagi_tanggal, catatan}]   (satuan stok)
        peringatan     : [teks]
    """
    hari_ini = hari_ini or date.today()
    mulai = hari_buka_berikutnya(hari_ini + timedelta(days=1))
    selesai = mulai + timedelta(days=periode_hari - 1)
    tanggal_buka = [d for d in (mulai + timedelta(days=i) for i in range(periode_hari)) if hari_buka(d)]

    peringatan = []
    tanpa_resep, belum_dikenal = [], []
    rincian_produk = []
    # raw_material_id -> {"bahan": RawMaterial, "pemakaian": [(RecipeDetail, {tanggal: cup})]}
    per_bahan = {}

    for produk in Product.query.order_by(Product.nama_jus).all():
        resep = Recipe.query.filter_by(product_id=produk.id).first()
        if not resep or not resep.details:
            tanpa_resep.append(produk.nama_jus)
            continue
        if f"produk_{produk.id}" not in feature_columns:
            belum_dikenal.append(produk.nama_jus)
            continue

        cup_harian = dict(zip(tanggal_buka, prediksi_harian(model, feature_columns, produk.id, tanggal_buka)))
        rincian_produk.append({"nama_jus": produk.nama_jus, "total_cup": round(sum(cup_harian.values()), 1)})

        for detail in resep.details:
            data = per_bahan.setdefault(detail.raw_material_id, {"bahan": detail.raw_material, "pemakaian": []})
            data["pemakaian"].append((detail, cup_harian))

    if tanpa_resep:
        peringatan.append(f"Belum punya resep, jadi buahnya tidak dihitung: {', '.join(tanpa_resep)}. "
                          f"Isi resepnya di menu Resep Produk kalau produk ini memakai buah.")
    if belum_dikenal:
        peringatan.append(f"Belum dikenal sistem (belum ada penjualannya saat model terakhir dilatih), "
                          f"jadi buahnya tidak dihitung: {', '.join(belum_dikenal)}. Latih ulang model di menu Latih Ulang Sistem.")

    bahan_list = [_hitung_satu_bahan(d["bahan"], d["pemakaian"], mulai, selesai, periode_hari)
                  for d in per_bahan.values()]
    bahan_list.sort(key=lambda b: b["nama_buah"].lower())

    return {
        "tanggal_mulai": mulai,
        "tanggal_selesai": selesai,
        "periode_hari": periode_hari,
        "jumlah_hari_buka": len(tanggal_buka),
        "rincian_produk": rincian_produk,
        "bahan": bahan_list,
        "peringatan": peringatan,
    }


def _hitung_satu_bahan(bahan, pemakaian, mulai, selesai, periode_hari):
    """Kebutuhan 1 buah dari semua produk yang memakainya, dibatasi masa simpan."""
    masa_simpan = bahan.masa_simpan_hari
    sampai, beli_lagi, catatan = selesai, None, None

    if masa_simpan and 0 < masa_simpan < periode_hari:
        calon_beli_lagi = hari_buka_berikutnya(mulai + timedelta(days=masa_simpan))
        if calon_beli_lagi <= selesai:
            sampai = mulai + timedelta(days=masa_simpan - 1)
            beli_lagi = calon_beli_lagi
            catatan = (f"Tahan {masa_simpan} hari, jadi dihitung sampai {format_tanggal(sampai)}. "
                       f"Belanja lagi tanggal {format_tanggal(beli_lagi)}.")
    elif not masa_simpan:
        catatan = "Masa simpan belum diatur, dihitung untuk seluruh periode."

    kebutuhan = Decimal("0")
    pesan_konversi = None
    for detail, cup_harian in pemakaian:
        cup = sum(n for tgl, n in cup_harian.items() if tgl <= sampai)
        jumlah = ke_satuan_stok(bahan, Decimal(str(detail.jumlah_dibutuhkan)) * Decimal(str(cup)), detail.satuan)
        if jumlah is None:
            pesan_konversi = peringatan_konversi(bahan, detail.satuan)
        else:
            kebutuhan += jumlah

    stok = float(bahan.stok_saat_ini or 0)
    if pesan_konversi:
        kebutuhan_akhir = beli = None
        catatan = f"{pesan_konversi} Atur dulu di menu Bahan Baku."
    else:
        kebutuhan_akhir = round(float(kebutuhan), 4)
        beli = bulatkan_pembelian(max(kebutuhan_akhir - stok, 0), bahan.satuan)

    return {
        "raw_material_id": bahan.id,
        "nama_buah": bahan.nama_buah,
        "satuan": normalisasi_satuan(bahan.satuan),
        "kebutuhan": kebutuhan_akhir,
        "stok": stok,
        "beli": beli,
        "dihitung_sampai": sampai,
        "beli_lagi_tanggal": beli_lagi,
        "catatan": catatan,
    }


def simpan_rencana(hasil, model_training_id, user_id):
    """Simpan hasil hitung_rencana_belanja() ke database. Return objek RencanaBelanja."""
    rencana = RencanaBelanja(
        tanggal_mulai=hasil["tanggal_mulai"],
        tanggal_selesai=hasil["tanggal_selesai"],
        periode_hari=hasil["periode_hari"],
        jumlah_hari_buka=hasil["jumlah_hari_buka"],
        model_training_id=model_training_id,
        user_id=user_id,
        rincian_produk=json.dumps(hasil["rincian_produk"]),
        peringatan=json.dumps(hasil["peringatan"]),
    )
    for b in hasil["bahan"]:
        rencana.details.append(RencanaBelanjaDetail(
            raw_material_id=b["raw_material_id"],
            nama_buah=b["nama_buah"],
            satuan=b["satuan"],
            kebutuhan=b["kebutuhan"],
            stok=b["stok"],
            beli=b["beli"],
            dihitung_sampai=b["dihitung_sampai"],
            beli_lagi_tanggal=b["beli_lagi_tanggal"],
            catatan=(b["catatan"] or None) and b["catatan"][:255],
        ))
    db.session.add(rencana)
    db.session.commit()
    return rencana
