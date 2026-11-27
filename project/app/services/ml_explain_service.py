"""
ML Explain Service
=====================
Menerjemahkan angka dan istilah teknis machine learning ke bahasa awam,
supaya bisa dipahami oleh pengguna UMKM yang tidak familiar dengan
istilah statistik/data science.
"""

from app.services.satuan_service import format_angka

# Nama fitur teknis -> label yang mudah dipahami
FEATURE_LABELS = {
    "hari": "Tanggal dalam bulan",
    "bulan": "Bulan",
    "tahun": "Tahun",
    "minggu_ke": "Minggu ke berapa dalam setahun",
    "hari_dalam_minggu": "Hari dalam seminggu (weekday/weekend)",
}


def label_fitur(fitur, produk_map=None):
    """
    Ubah nama kolom teknis (mis. 'hari_dalam_minggu', 'produk_3') jadi label
    yang mudah dibaca. produk_map: dict {product_id: nama_jus}, opsional.
    """
    if fitur in FEATURE_LABELS:
        return FEATURE_LABELS[fitur]

    if fitur.startswith("produk_"):
        try:
            pid = int(fitur.split("_", 1)[1])
        except ValueError:
            return fitur
        nama = (produk_map or {}).get(pid, f"Produk #{pid}")
        return f"Jenis produk: {nama}"

    return fitur


BATAS_SETARA = 0.05  # selisih MAE kurang dari 5% dianggap setara dengan pembanding


def interpretasi_model(mae, mae_pembanding=None):
    """
    Nilai model dengan cara yang mudah dipahami dan tidak menyesatkan: bandingkan
    seberapa jauh model meleset (MAE) dengan pembanding sederhana "tebak rata-rata
    penjualan harian tiap produk" pada data uji yang sama.

    Sengaja TIDAK memakai ambang R2 (mis. R2 >= 0,7 = "Sangat Baik") dan tidak
    menampilkan R2 sebagai "% akurat": R2 bukan persentase akurasi, dan tidak ada
    ambang universal untuk menyebut model baik (BAB 2.2.9 skripsi).

    mae_pembanding = None untuk model yang dilatih sebelum fitur pembanding ada.
    Return dict: label, ringkas, tingkat (baik/cukup/kurang/netral), deskripsi.
    """
    if mae is None:
        return {"label": "Belum Ada Data", "ringkas": "", "tingkat": "netral",
                "deskripsi": "Model belum pernah dilatih."}

    mae = float(mae)
    teks = f"Rata-rata, prediksi model meleset {format_angka(mae, 2)} cup per produk per hari."

    if mae_pembanding is None:
        return {"label": "Belum Dibandingkan", "ringkas": "", "tingkat": "netral",
                "deskripsi": teks + " Model ini dilatih sebelum ada pembanding. Latih ulang model "
                                    "untuk melihat apakah model lebih baik daripada tebakan rata-rata."}

    mae_pembanding = float(mae_pembanding)
    teks += (f" Kalau tiap hari cukup ditebak rata-rata penjualan produk itu, "
             f"melesetnya {format_angka(mae_pembanding, 2)} cup.")

    if mae_pembanding > 0:
        selisih = (mae_pembanding - mae) / mae_pembanding  # positif = model lebih baik
    else:
        selisih = 0.0 if mae == 0 else -1.0

    if selisih > BATAS_SETARA:
        return {"label": "Lebih Baik", "ringkas": "dibanding tebakan rata-rata", "tingkat": "baik",
                "deskripsi": teks + f" Meleset model {round(selisih * 100)}% lebih kecil, jadi model "
                                    "menangkap pola penjualan di luar rata-rata."}
    if selisih >= -BATAS_SETARA:
        return {"label": "Setara", "ringkas": "dengan tebakan rata-rata", "tingkat": "cukup",
                "deskripsi": teks + " Model belum menangkap pola tambahan selain rata-rata penjualan tiap produk."}
    return {"label": "Belum Lebih Baik", "ringkas": "dari tebakan rata-rata", "tingkat": "kurang",
            "deskripsi": teks + f" Meleset model {round(-selisih * 100)}% lebih besar. Tambah data penjualan "
                                "atau ubah pengaturan model, lalu latih ulang."}
