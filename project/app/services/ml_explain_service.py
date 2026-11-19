"""
ML Explain Service
=====================
Menerjemahkan angka dan istilah teknis machine learning ke bahasa awam,
supaya bisa dipahami oleh pengguna UMKM yang tidak familiar dengan
istilah statistik/data science.
"""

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


def interpretasi_r2(r2):
    """
    Terjemahkan R2 Score (0-1) jadi label kualitas + penjelasan singkat
    dalam bahasa awam, supaya user tidak perlu tahu arti statistik R2.
    """
    if r2 is None:
        return {
            "label": "Belum ada data",
            "persen": None,
            "tingkat": "netral",
            "deskripsi": "Model belum pernah dilatih.",
        }

    persen = round(float(r2) * 100)

    if r2 >= 0.7:
        return {
            "label": "Sangat Baik",
            "persen": persen,
            "tingkat": "baik",
            "deskripsi": "Model sangat akurat dalam menangkap pola penjualan.",
        }
    elif r2 >= 0.5:
        return {
            "label": "Baik",
            "persen": persen,
            "tingkat": "baik",
            "deskripsi": "Model cukup akurat, hasil prediksi bisa diandalkan untuk perencanaan.",
        }
    elif r2 >= 0.3:
        return {
            "label": "Cukup",
            "persen": persen,
            "tingkat": "cukup",
            "deskripsi": "Model lumayan, tapi masih bisa ditingkatkan (coba tambah data penjualan).",
        }
    else:
        return {
            "label": "Perlu Ditingkatkan",
            "persen": persen,
            "tingkat": "kurang",
            "deskripsi": "Model belum menangkap pola dengan baik. Tambahkan lebih banyak data penjualan, lalu latih ulang.",
        }


def deskripsi_mae(mae):
    """Kalimat sederhana yang menjelaskan arti MAE tanpa perlu tahu istilahnya."""
    if mae is None:
        return ""
    return f"Rata-rata, hasil prediksi meleset sekitar {mae:.0f} cup dari penjualan yang sebenarnya."
