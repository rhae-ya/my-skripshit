"""
Machine Learning - Training
=============================
Fungsi murni untuk melatih Random Forest (tidak bergantung Flask/Database),
supaya mudah ditest terpisah dari web app-nya.
"""

import os
from datetime import datetime

import joblib
from sklearn.ensemble import RandomForestRegressor

from app.machine_learning.preprocessing import preprocess_pipeline
from app.machine_learning.evaluation import (
    calculate_mae, calculate_rmse, calculate_r2, get_feature_importance, prediksi_pembanding_rata_rata,
)

PROPORSI_UJI = 0.2  # 20% hari buka terakhir jadi data uji


class DataTidakCukupError(ValueError):
    """Data terlalu sedikit untuk dibagi jadi data latih dan data uji. Pesannya aman ditampilkan ke pengguna."""


def bagi_berdasarkan_waktu(df_bersih, proporsi_uji=PROPORSI_UJI):
    """
    Bagi data jadi data latih dan data uji BERDASARKAN URUTAN TANGGAL (tidak diacak).

    Hari-hari paling awal -> data latih, 20% hari buka terakhir -> data uji.
    Jadi model diuji seperti dipakai sungguhan: menebak hari-hari yang belum
    pernah dilihatnya. Satu tanggal tidak pernah terpecah ke dua bagian.

    Contoh: 128 hari buka -> 102 hari pertama untuk latih, 26 hari terakhir untuk uji.
    Return: (df_latih, df_uji)
    """
    tanggal = sorted(df_bersih["tanggal"].unique())
    if len(tanggal) < 2:
        raise DataTidakCukupError(
            "Data penjualan minimal harus mencakup 2 hari buka supaya bisa dibagi jadi data latih dan data uji."
        )

    jumlah_hari_uji = max(1, round(len(tanggal) * proporsi_uji))
    tanggal_awal_uji = tanggal[-jumlah_hari_uji]

    df_latih = df_bersih[df_bersih["tanggal"] < tanggal_awal_uji]
    df_uji = df_bersih[df_bersih["tanggal"] >= tanggal_awal_uji]
    return df_latih, df_uji


def _periode(df):
    """Teks rentang tanggal, mis. '01-01-2026 s/d 04-05-2026'."""
    return f"{df['tanggal'].min().strftime('%d-%m-%Y')} s/d {df['tanggal'].max().strftime('%d-%m-%Y')}"


def _buat_model(params):
    return RandomForestRegressor(
        n_estimators=params.get("n_estimators", 100),
        max_depth=params.get("max_depth") or None,
        random_state=params.get("random_state", 42),
        min_samples_split=params.get("min_samples_split", 2),
        min_samples_leaf=params.get("min_samples_leaf", 1),
    )


def latih_model_dari_dataframe(df, params):
    """
    Terima DataFrame mentah (kolom: tanggal, product_id, jumlah_terjual) dan
    parameter hyperparameter, kembalikan model terlatih + hasil evaluasinya.

    Alur:
    1. Data dibagi berdasarkan waktu (lihat bagi_berdasarkan_waktu).
    2. Model uji dilatih dengan data latih, lalu dinilai dengan data uji -> MAE, RMSE, R2.
       Pada data uji yang sama dihitung juga nilai pembanding "tebak rata-rata tiap produk".
    3. Setelah dinilai, model FINAL dilatih ulang dengan seluruh data (latih + uji),
       supaya ikut belajar dari hari-hari terbaru. Model final inilah yang disimpan
       dan dipakai di halaman Prediksi. Feature importance diambil dari model final.

    params: dict berisi n_estimators, max_depth, random_state,
            min_samples_split, min_samples_leaf
    """
    df_bersih, feature_columns = preprocess_pipeline(df)
    df_latih, df_uji = bagi_berdasarkan_waktu(df_bersih)

    X_train, y_train = df_latih[feature_columns], df_latih["jumlah_terjual"]
    X_test, y_test = df_uji[feature_columns], df_uji["jumlah_terjual"]

    model_uji = _buat_model(params)
    model_uji.fit(X_train, y_train)
    y_pred_test = model_uji.predict(X_test)

    y_pembanding = prediksi_pembanding_rata_rata(df_latih, df_uji)
    pembanding = {
        "mae": calculate_mae(y_test, y_pembanding),
        "rmse": calculate_rmse(y_test, y_pembanding),
        "r2_score": calculate_r2(y_test, y_pembanding),
    }

    model = _buat_model(params)
    model.fit(df_bersih[feature_columns], df_bersih["jumlah_terjual"])

    hasil_evaluasi = {
        "mae": calculate_mae(y_test, y_pred_test),
        "rmse": calculate_rmse(y_test, y_pred_test),
        "r2_score": calculate_r2(y_test, y_pred_test),
        "feature_importance": get_feature_importance(model, feature_columns),
        "jumlah_data_training": len(X_train),
        "jumlah_data_testing": len(X_test),
        "periode_latih": _periode(df_latih),
        "periode_uji": _periode(df_uji),
        "pembanding": pembanding,
    }

    # Disimpan sebagai JSON (kolom model_training.actual_vs_pred) untuk halaman Evaluasi Model.
    # Selain titik grafik (urut tanggal), ikut disimpan periode dan nilai pembanding
    # supaya tidak perlu menambah kolom baru di database.
    actual_vs_pred = {
        "actual": [float(v) for v in y_test.tolist()],
        "predicted": [round(float(v), 2) for v in y_pred_test],
        "periode_latih": hasil_evaluasi["periode_latih"],
        "periode_uji": hasil_evaluasi["periode_uji"],
        "pembanding": pembanding,
    }

    return model, feature_columns, hasil_evaluasi, actual_vs_pred


def simpan_model(model, feature_columns, folder, nama_file=None):
    """Simpan model + daftar kolom fitur (dibutuhkan lagi saat prediksi) ke 1 file joblib."""
    os.makedirs(folder, exist_ok=True)
    if nama_file is None:
        nama_file = f"model_{datetime.now().strftime('%Y%m%d_%H%M%S')}.joblib"

    filepath = os.path.join(folder, nama_file)
    joblib.dump({"model": model, "feature_columns": feature_columns}, filepath)
    return filepath


def muat_model(filepath):
    """Muat kembali model + daftar kolom fitur dari file joblib (dipakai saat prediksi, Tahap 10)."""
    data = joblib.load(filepath)
    return data["model"], data["feature_columns"]
