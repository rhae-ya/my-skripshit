"""
Machine Learning - Preprocessing
===================================
Fungsi-fungsi murni (tidak bergantung Flask/Database) untuk membersihkan
dan menyiapkan data penjualan sebelum ditraining. Dipisah dari route
supaya gampang ditest sendiri.
"""

import pandas as pd


def handle_missing_value(df):
    """Hapus baris yang datanya tidak lengkap (tanggal/product_id/jumlah_terjual kosong)."""
    return df.dropna(subset=["tanggal", "product_id", "jumlah_terjual"]).copy()


def remove_duplicate(df):
    """
    Gabungkan baris yang tanggal+produknya sama persis (dijumlahkan),
    supaya tidak ada data dobel yang bikin model bias.
    """
    return df.groupby(["tanggal", "product_id"], as_index=False)["jumlah_terjual"].sum()


def isi_hari_tanpa_penjualan(df):
    """
    Lengkapi data supaya setiap produk punya 1 baris untuk setiap HARI BUKA.

    Laporan penjualan hanya mencatat produk yang laku. Kalau baris kosong dibiarkan,
    model hanya belajar dari hari ketika produk laku, sehingga prediksinya kebesaran.

    Aturan:
    - Hari buka = tanggal yang punya minimal 1 transaksi (produk apa pun).
    - Produk yang tidak laku pada hari buka diisi jumlah_terjual = 0.
    - Tanggal tanpa transaksi sama sekali (Sabtu tutup, libur, belum dicatat) TIDAK
      ditambahkan, karena itu bukan penjualan nol.
    - Produk yang dilengkapi = produk yang pernah muncul di data penjualan, dan semuanya
      dianggap sudah ada di menu sejak hari buka pertama.

    Contoh: 2 hari buka x 3 produk = 6 baris, walaupun yang tercatat cuma 4.
    Input harus sudah melalui remove_duplicate (1 baris per tanggal+produk).
    """
    hari_buka = df["tanggal"].unique()
    produk = df["product_id"].unique()
    lengkap = pd.MultiIndex.from_product([hari_buka, produk], names=["tanggal", "product_id"])

    return (
        df.set_index(["tanggal", "product_id"])["jumlah_terjual"]
        .reindex(lengkap, fill_value=0)
        .reset_index()
    )


def sort_by_date(df):
    """Urutkan data berdasarkan tanggal, dari yang paling lama ke terbaru."""
    return df.sort_values("tanggal").reset_index(drop=True)


def feature_engineering(df):
    """
    Tambahkan fitur berbasis tanggal:
    - hari: tanggal dalam bulan (1-31)
    - bulan: 1-12
    - tahun: contoh 2025
    - minggu_ke: minggu ke berapa dalam setahun (1-53)
    - hari_dalam_minggu: 0 (Senin) - 6 (Minggu)
    """
    df = df.copy()
    tanggal = pd.to_datetime(df["tanggal"])

    df["hari"] = tanggal.dt.day
    df["bulan"] = tanggal.dt.month
    df["tahun"] = tanggal.dt.year
    df["minggu_ke"] = tanggal.dt.isocalendar().week.astype(int)
    df["hari_dalam_minggu"] = tanggal.dt.weekday  # 0 = Senin

    return df


def encode_produk(df):
    """
    Encoding kategori produk jadi kolom dummy (one-hot encoding).
    Contoh: product_id 1,2,3 -> kolom produk_1, produk_2, produk_3 (isi 0/1)
    """
    dummies = pd.get_dummies(df["product_id"].astype(int), prefix="produk")
    return pd.concat([df, dummies], axis=1)


FEATURE_COLUMNS_DASAR = ["hari", "bulan", "tahun", "minggu_ke", "hari_dalam_minggu"]


def preprocess_pipeline(df):
    """
    Jalankan seluruh tahap preprocessing secara berurutan:
    1. Handle missing value
    2. Remove duplicate
    3. Isi hari tanpa penjualan dengan 0 (khusus hari buka)
    4. Sort by date
    5. Feature engineering
    6. Encoding

    Input df wajib punya kolom: tanggal, product_id, jumlah_terjual
    Return: (df_hasil, daftar_kolom_fitur)
    """
    df = handle_missing_value(df)
    df = remove_duplicate(df)
    df = isi_hari_tanpa_penjualan(df)
    df = sort_by_date(df)
    df = feature_engineering(df)
    df = encode_produk(df)

    kolom_produk = sorted(c for c in df.columns if c.startswith("produk_"))
    feature_columns = FEATURE_COLUMNS_DASAR + kolom_produk

    return df, feature_columns
