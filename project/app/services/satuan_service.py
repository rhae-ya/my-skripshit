"""
Satuan Bahan Baku
===================
Daftar satuan operasional bahan baku + helper tampilan.

Satuan disimpan sebagai teks pendek di kolom `raw_materials.satuan`
(dan disalin ke `recipe_details.satuan`), jadi tidak ada perubahan struktur
database. Nilai yang disimpan: "gram", "kg", "ml", "buah".
"""

import math
from decimal import Decimal

# (nilai yang disimpan, label di dropdown) - satuan lama tetap dipertahankan
SATUAN_CHOICES = [
    ("gram", "Gram"),
    ("kg", "Kg"),
    ("ml", "ml"),
    ("buah", "Per Buah"),
]

# Label singkat untuk dipakai di belakang angka ("5 Buah", "200 Gram")
LABEL_ANGKA = {"gram": "Gram", "kg": "Kg", "ml": "ml", "buah": "Buah"}


def normalisasi_satuan(nilai):
    """Samakan 'Kg', ' GRAM ', 'Per Buah' dst ke nilai kanonik; satuan lain dibiarkan apa adanya."""
    teks = (nilai or "").strip()
    kecil = teks.lower()
    if kecil in ("per buah", "buah"):
        return "buah"
    if kecil in dict(SATUAN_CHOICES):
        return kecil
    return teks


def pilihan_satuan(satuan_saat_ini=None):
    """
    Pilihan dropdown. Kalau data lama memakai satuan di luar daftar (mis. 'liter'),
    satuan itu ikut ditampilkan supaya form edit tidak mengubahnya diam-diam.
    """
    pilihan = list(SATUAN_CHOICES)
    saat_ini = normalisasi_satuan(satuan_saat_ini)
    if saat_ini and saat_ini not in dict(SATUAN_CHOICES):
        pilihan.append((saat_ini, saat_ini))
    return pilihan


def label_satuan(nilai):
    """Label satuan untuk ditampilkan di belakang angka."""
    kanonik = normalisasi_satuan(nilai)
    return LABEL_ANGKA.get(kanonik, kanonik)


def label_satuan_resep(bahan):
    """Label satuan resep sebuah bahan baku (untuk template)."""
    return label_satuan(satuan_resep_efektif(bahan))


def format_angka(nilai, maks_desimal=3):
    """1000 -> '1.000', 0.5 -> '0,5', Decimal('150.500') -> '150,5' (format Indonesia)."""
    if nilai is None or nilai == "":
        return "-"
    angka = Decimal(str(nilai))
    teks = f"{angka:,.{maks_desimal}f}"            # 1,234.500
    if "." in teks:
        teks = teks.rstrip("0").rstrip(".")
    return teks.replace(",", "_").replace(".", ",").replace("_", ".")


# Konversi fisik yang pasti (tidak perlu diatur admin): berapa satuan resep dalam 1 satuan stok
_KONVERSI_FISIK = {
    ("kg", "gram"): Decimal("1000"),
    ("gram", "kg"): Decimal("0.001"),
}


def satuan_resep_efektif(bahan):
    """Satuan resep bahan; kosong berarti sama dengan satuan stok."""
    return normalisasi_satuan(bahan.satuan_resep or bahan.satuan)


def faktor_konversi(bahan):
    """
    Berapa satuan resep dalam 1 satuan stok (Decimal), atau None kalau belum bisa ditentukan.
    - satuan sama               -> 1
    - Kg <-> Gram               -> konversi fisik (1 Kg = 1.000 Gram)
    - selain itu                -> nilai yang diatur admin (konversi_resep), tidak ada tebakan
    """
    stok = normalisasi_satuan(bahan.satuan)
    resep = satuan_resep_efektif(bahan)
    if stok == resep:
        return Decimal("1")
    if (stok, resep) in _KONVERSI_FISIK:
        return _KONVERSI_FISIK[(stok, resep)]
    if bahan.konversi_resep is not None and Decimal(str(bahan.konversi_resep)) > 0:
        return Decimal(str(bahan.konversi_resep))
    return None


def perlu_input_konversi(satuan_stok, satuan_resep):
    """True kalau admin harus mengisi konversi (kedua satuan berbeda dan bukan konversi fisik)."""
    stok, resep = normalisasi_satuan(satuan_stok), normalisasi_satuan(satuan_resep or satuan_stok)
    return stok != resep and (stok, resep) not in _KONVERSI_FISIK


def ke_satuan_stok(bahan, jumlah_resep):
    """Ubah jumlah dalam satuan resep menjadi satuan stok (Decimal), None kalau konversi belum diatur."""
    faktor = faktor_konversi(bahan)
    if faktor is None:
        return None
    return Decimal(str(jumlah_resep)) / faktor


def keterangan_konversi(bahan):
    """Teks ringkas untuk tampilan, mis. '1 Kg = 4 Buah'. None kalau satuan sama."""
    stok, resep = normalisasi_satuan(bahan.satuan), satuan_resep_efektif(bahan)
    if stok == resep:
        return None
    faktor = faktor_konversi(bahan)
    if faktor is None:
        return None
    return f"1 {label_satuan(stok)} = {format_angka(faktor, 4)} {label_satuan(resep)}"


def peringatan_konversi(bahan):
    """Pesan peringatan kalau konversi bahan belum diatur, selain itu None."""
    if faktor_konversi(bahan) is None:
        return (f"Konversi {bahan.nama_buah} belum diatur "
                f"({label_satuan(bahan.satuan)} ke {label_satuan(satuan_resep_efektif(bahan))}).")
    return None


def bulatkan_pembelian(jumlah, satuan):
    """Bahan hitungan buah tidak bisa dibeli pecahan -> dibulatkan ke atas."""
    if normalisasi_satuan(satuan) == "buah":
        return float(math.ceil(round(jumlah, 6)))
    return round(jumlah, 2)
