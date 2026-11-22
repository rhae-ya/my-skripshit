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


def _jalur_konversi(bahan):
    """
    Peta {satuan: jumlah satuan itu dalam 1 satuan stok} untuk semua satuan yang BISA dikonversi
    dari satuan stok bahan. Sumbernya hanya fakta pasti (1 Kg = 1.000 Gram) dan konversi yang
    diatur admin di Bahan Baku (mis. 1 Kg = 4 Buah) - tidak ada tebakan.
    """
    stok = normalisasi_satuan(bahan.satuan)
    sisi = []  # (dari, ke, ke_per_1_dari)
    for (a, b), f in _KONVERSI_FISIK.items():
        sisi.append((a, b, f))
    alt = normalisasi_satuan(bahan.satuan_resep) if bahan.satuan_resep else None
    if alt and alt != stok and bahan.konversi_resep is not None and Decimal(str(bahan.konversi_resep)) > 0:
        k = Decimal(str(bahan.konversi_resep))
        sisi.append((stok, alt, k))
        sisi.append((alt, stok, Decimal("1") / k))

    faktor = {stok: Decimal("1")}
    berubah = True
    while berubah:  # graf kecil: ulangi sampai tidak ada satuan baru yang terjangkau
        berubah = False
        for dari, ke, f in sisi:
            if dari in faktor and ke not in faktor:
                faktor[ke] = faktor[dari] * f
                berubah = True
    return faktor


def faktor_konversi(bahan, satuan=None):
    """
    Berapa `satuan` (default: satuan resep bahan) dalam 1 satuan stok (Decimal),
    atau None kalau konversinya belum bisa ditentukan.
    """
    target = normalisasi_satuan(satuan) if satuan else satuan_resep_efektif(bahan)
    return _jalur_konversi(bahan).get(target)


def satuan_terjangkau(bahan):
    """Daftar satuan (nilai kanonik) yang sudah bisa dipakai di resep untuk bahan ini."""
    return list(_jalur_konversi(bahan).keys())


def perlu_input_konversi(satuan_stok, satuan_resep):
    """True kalau admin harus mengisi konversi (kedua satuan berbeda dan bukan konversi fisik)."""
    stok, resep = normalisasi_satuan(satuan_stok), normalisasi_satuan(satuan_resep or satuan_stok)
    return stok != resep and (stok, resep) not in _KONVERSI_FISIK


def ke_satuan_stok(bahan, jumlah_resep, satuan=None):
    """Ubah jumlah dalam `satuan` (default satuan resep bahan) menjadi satuan stok (Decimal), None kalau konversi belum diatur."""
    faktor = faktor_konversi(bahan, satuan)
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


def peringatan_konversi(bahan, satuan=None):
    """Pesan peringatan kalau konversi bahan belum diatur, selain itu None."""
    target = normalisasi_satuan(satuan) if satuan else satuan_resep_efektif(bahan)
    if faktor_konversi(bahan, target) is None:
        return (f"Konversi {bahan.nama_buah} belum diatur "
                f"({label_satuan(bahan.satuan)} ke {label_satuan(target)}).")
    return None


def bulatkan_pembelian(jumlah, satuan):
    """Bahan hitungan buah tidak bisa dibeli pecahan -> dibulatkan ke atas."""
    if normalisasi_satuan(satuan) == "buah":
        return float(math.ceil(round(jumlah, 6)))
    return round(jumlah, 2)
