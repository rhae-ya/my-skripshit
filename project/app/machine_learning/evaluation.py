"""
Machine Learning - Evaluation
===============================
Fungsi murni untuk menghitung metrik evaluasi model (tidak bergantung Flask/DB).
"""

import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def calculate_mae(y_true, y_pred):
    return float(mean_absolute_error(y_true, y_pred))


def calculate_rmse(y_true, y_pred):
    return float(np.sqrt(mean_squared_error(y_true, y_pred)))


def calculate_r2(y_true, y_pred):
    return float(r2_score(y_true, y_pred))


def get_feature_importance(model, feature_names):
    """Return list of dict [{'fitur': ..., 'importance': ...}, ...] terurut dari yang paling penting."""
    importances = model.feature_importances_
    hasil = [
        {"fitur": nama, "importance": float(nilai)}
        for nama, nilai in zip(feature_names, importances)
    ]
    return sorted(hasil, key=lambda x: x["importance"], reverse=True)
