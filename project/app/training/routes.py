"""
Blueprint: Training
=====================
Halaman untuk melatih ulang model Random Forest dengan hyperparameter
yang bisa diatur langsung dari sini. Khusus role Admin.
"""

import json

import pandas as pd
from flask import Blueprint, render_template, redirect, url_for, flash, current_app
from flask_login import login_required

from app.extensions import db
from app.models import Sale, ModelTraining, Product
from app.auth.decorators import role_required
from app.training.forms import TrainingForm
from app.machine_learning.train import latih_model_dari_dataframe, simpan_model, DataTidakCukupError
from app.services.ml_explain_service import interpretasi_model, label_fitur

training_bp = Blueprint("training", __name__)

MINIMAL_DATA = 30  # minimal baris data supaya training masuk akal


@training_bp.route("/", methods=["GET", "POST"])
@login_required
@role_required("admin")
def index():
    form = TrainingForm()
    riwayat = ModelTraining.query.order_by(ModelTraining.trained_at.desc()).limit(10).all()
    total_data = Sale.query.count()

    if form.validate_on_submit():
        if total_data < MINIMAL_DATA:
            flash(
                f"Data penjualan masih terlalu sedikit ({total_data} baris). "
                f"Minimal {MINIMAL_DATA} baris supaya model bisa ditraining dengan baik.",
                "error",
            )
            return redirect(url_for("training.index"))

        # Ambil semua data penjualan jadi DataFrame
        rows = Sale.query.all()
        df = pd.DataFrame([{
            "tanggal": r.tanggal,
            "product_id": r.product_id,
            "jumlah_terjual": r.jumlah_terjual,
        } for r in rows])

        params = {
            "n_estimators": form.n_estimators.data,
            "max_depth": form.max_depth.data,  # None = tanpa batas
            "random_state": form.random_state.data,
            "min_samples_split": form.min_samples_split.data,
            "min_samples_leaf": form.min_samples_leaf.data,
        }

        try:
            model, feature_columns, hasil_evaluasi, actual_vs_pred = latih_model_dari_dataframe(df, params)
        except DataTidakCukupError as e:
            flash(str(e), "error")
            return redirect(url_for("training.index"))
        filepath = simpan_model(model, feature_columns, current_app.config["ML_MODEL_FOLDER"])

        # Nonaktifkan model lama, jadikan model baru ini yang aktif dipakai untuk prediksi
        ModelTraining.query.update({ModelTraining.is_active: False})

        training_baru = ModelTraining(
            n_estimators=params["n_estimators"],
            max_depth=params["max_depth"],
            random_state=params["random_state"],
            min_samples_split=params["min_samples_split"],
            min_samples_leaf=params["min_samples_leaf"],
            mae=hasil_evaluasi["mae"],
            rmse=hasil_evaluasi["rmse"],
            r2_score=hasil_evaluasi["r2_score"],
            model_path=filepath,
            is_active=True,
            feature_importance=json.dumps(hasil_evaluasi["feature_importance"]),
            actual_vs_pred=json.dumps(actual_vs_pred),
        )
        db.session.add(training_baru)
        db.session.commit()

        interpretasi = interpretasi_model(hasil_evaluasi["mae"], hasil_evaluasi["pembanding"]["mae"])
        flash(
            f"Model berhasil dilatih dan diuji dengan penjualan {hasil_evaluasi['periode_uji']}. "
            f"Hasil: {interpretasi['label']} {interpretasi['ringkas']}. {interpretasi['deskripsi']}",
            "success",
        )
        return redirect(url_for("training.index"))

    pembanding_mae = {r.id: _baca_evaluasi(r).get("pembanding", {}).get("mae") for r in riwayat}
    interpretasi_aktif = (
        interpretasi_model(riwayat[0].mae, pembanding_mae[riwayat[0].id]) if riwayat else None
    )

    return render_template(
        "training/index.html",
        form=form,
        riwayat=riwayat,
        total_data=total_data,
        minimal_data=MINIMAL_DATA,
        interpretasi_aktif=interpretasi_aktif,
        pembanding_mae=pembanding_mae,
    )


def _baca_evaluasi(model_training):
    """Isi JSON evaluasi model (titik grafik, periode, pembanding). Model lama bisa tidak punya sebagian kunci."""
    if not model_training.actual_vs_pred:
        return {"actual": [], "predicted": []}
    return json.loads(model_training.actual_vs_pred)


@training_bp.route("/evaluasi")
@training_bp.route("/evaluasi/<int:model_id>")
@login_required
@role_required("admin")
def evaluasi(model_id=None):
    """Halaman evaluasi lengkap: grafik Actual vs Prediction, Scatter Plot, Feature Importance."""
    if model_id:
        model_training = ModelTraining.query.get_or_404(model_id)
    else:
        model_training = ModelTraining.query.filter_by(is_active=True).first()

    if not model_training:
        flash("Belum ada model yang ditraining. Latih model dulu.", "error")
        return redirect(url_for("training.index"))

    feature_importance_raw = (
        json.loads(model_training.feature_importance) if model_training.feature_importance else []
    )
    produk_map = {p.id: p.nama_jus for p in Product.query.all()}
    feature_importance = [
        {"fitur": label_fitur(f["fitur"], produk_map), "importance": f["importance"]}
        for f in feature_importance_raw
    ]

    actual_vs_pred = _baca_evaluasi(model_training)
    pembanding = actual_vs_pred.get("pembanding")

    interpretasi = interpretasi_model(model_training.mae, pembanding["mae"] if pembanding else None)

    return render_template(
        "training/evaluasi.html",
        model_training=model_training,
        feature_importance=feature_importance,
        actual_vs_pred=actual_vs_pred,
        pembanding=pembanding,
        interpretasi=interpretasi,
    )
