"""
Product Category Service
==========================
Mengelompokkan Produk Jus sesuai jenis menu Local Juice:
Satu Rasa, Dua Rasa, Avoshake, Buah Potong, Juice + Potongan Buah, Pesta Buah.

Kategori ditentukan dari NAMA produk (tabel products tidak punya kolom kategori,
jadi tidak perlu migrasi database). Nama yang tidak cocok aturan mana pun
masuk "Lainnya" supaya tetap tampil.
"""

import re

SATU_RASA = "Satu Rasa"
DUA_RASA = "Dua Rasa"
AVOSHAKE = "Avoshake"
BUAH_POTONG = "Buah Potong"
JUICE_POTONGAN = "Juice + Potongan Buah"
PESTA_BUAH = "Pesta Buah"
LAINNYA = "Lainnya"

# Urutan tampil sama dengan urutan di buku menu
URUTAN_KATEGORI = [SATU_RASA, DUA_RASA, AVOSHAKE, BUAH_POTONG, JUICE_POTONGAN, PESTA_BUAH, LAINNYA]

KETERANGAN = {
    SATU_RASA: "Jus dari satu jenis buah",
    DUA_RASA: "Kombinasi dua rasa buah",
    AVOSHAKE: "Alpukat kocok kemasan box 500ml",
    BUAH_POTONG: "Pilih 1-5 jenis buah",
    JUICE_POTONGAN: "Jus ukuran kecil / besar + potongan buah",
    PESTA_BUAH: "Sop buah kemasan box 500ml",
    LAINNYA: "Produk lain di luar kategori menu",
}

IKON = {
    SATU_RASA: "🧃", DUA_RASA: "🍹", AVOSHAKE: "🥑", BUAH_POTONG: "🍉",
    JUICE_POTONGAN: "🍊", PESTA_BUAH: "🍧", LAINNYA: "📦",
}


def kategori_produk(nama):
    """Tentukan kategori dari nama produk. Urutan aturan penting (yang paling spesifik dulu)."""
    n = re.sub(r"\s+", " ", str(nama or "")).strip().lower()

    if "pesta buah" in n:
        return PESTA_BUAH
    if "potongan" in n:                       # "Juice Alpukat/Mangga + Potongan (Kecil)"
        return JUICE_POTONGAN
    if "buah potong" in n:                    # "Buah Potong Cup", "Buah Potong Box"
        return BUAH_POTONG
    if "pokat" in n or "avoshake" in n or "avo shake" in n:   # "Pokatbox"
        return AVOSHAKE
    if "berry almond" in n or "kombinasi" in n or "mix " in n + " " or "dua rasa" in n:
        return DUA_RASA
    if "air mineral" in n:
        return LAINNYA
    if n.startswith(("jus ", "juice ")):
        return SATU_RASA
    return LAINNYA


def slug(kategori):
    return "kat-" + re.sub(r"[^a-z0-9]+", "-", kategori.lower()).strip("-")


def kelompokkan(produk_list):
    """
    Kelompokkan produk per kategori; di dalam kategori urut harga termurah -> termahal
    (harga sama diurutkan berdasarkan nama). Hanya kategori yang punya produk yang dikembalikan.
    """
    wadah = {k: [] for k in URUTAN_KATEGORI}
    for p in produk_list:
        wadah[kategori_produk(p.nama_jus)].append(p)

    hasil = []
    for k in URUTAN_KATEGORI:
        items = sorted(wadah[k], key=lambda p: (p.harga, p.nama_jus.lower()))
        if not items:
            continue
        hasil.append({
            "nama": k, "slug": slug(k), "ikon": IKON[k], "keterangan": KETERANGAN[k],
            "produk": items, "jumlah": len(items),
            "harga_min": items[0].harga, "harga_max": items[-1].harga,
        })
    return hasil
