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
from sklearn.model_selection import train_test_split

from app.machine_learning.preprocessing import preprocess_pipeline
from app.machine_learning.evaluation import calculate_mae, calculate_rmse, calculate_r2, get_feature_importance


def latih_model_dari_dataframe(df, params):
    """
    Terima DataFrame mentah (kolom: tanggal, product_id, jumlah_terjual) dan
    parameter hyperparameter, kembalikan model terlatih + hasil evaluasinya.

    params: dict berisi n_estimators, max_depth, random_state,
            min_samples_split, min_samples_leaf
    """
    df_bersih, feature_columns = preprocess_pipeline(df)

    X = df_bersih[feature_columns]
    y = df_bersih["jumlah_terjual"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=params.get("random_state", 42)
    )

    model = RandomForestRegressor(
        n_estimators=params.get("n_estimators", 100),
        max_depth=params.get("max_depth") or None,
        random_state=params.get("random_state", 42),
        min_samples_split=params.get("min_samples_split", 2),
        min_samples_leaf=params.get("min_samples_leaf", 1),
    )
    model.fit(X_train, y_train)

    y_pred_test = model.predict(X_test)

    hasil_evaluasi = {
        "mae": calculate_mae(y_test, y_pred_test),
        "rmse": calculate_rmse(y_test, y_pred_test),
        "r2_score": calculate_r2(y_test, y_pred_test),
        "feature_importance": get_feature_importance(model, feature_columns),
        "jumlah_data_training": len(X_train),
        "jumlah_data_testing": len(X_test),
    }

    actual_vs_pred = {
        "actual": [float(v) for v in y_test.tolist()],
        "predicted": [round(float(v), 2) for v in y_pred_test],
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
