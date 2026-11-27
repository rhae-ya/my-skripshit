"""
Blueprint: Prediction
========================
Alur: Admin/Owner pilih Produk + Bulan + Tahun -> sistem menghasilkan
fitur untuk setiap hari BUKA di bulan tsb -> model Random Forest yang aktif
memprediksi tiap hari -> dijumlahkan jadi total prediksi 1 bulan.
"""

import calendar
from datetime import date

import pandas as pd
from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required

from app.extensions import db
from app.models import Product, ModelTraining, Prediction
from app.prediction.forms import PredictionForm
from app.machine_learning.train import muat_model
from app.services.material_service import hitung_kebutuhan_bahan_baku

prediction_bp = Blueprint("prediction", __name__)

NAMA_BULAN = [
    "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]

# Hari tutup rutin Local Juice (0 = Senin ... 5 = Sabtu, 6 = Minggu).
# Hari ini tidak ikut diprediksi, karena tidak ada penjualan sama sekali.
HARI_TUTUP = {5}


def _bangun_fitur_harian(product_id, bulan, tahun, feature_columns):
    """Bangun 1 baris fitur untuk setiap hari buka dalam bulan tsb, sesuai skema fitur model."""
    jumlah_hari = calendar.monthrange(tahun, bulan)[1]
    baris = []

    for hari in range(1, jumlah_hari + 1):
        tgl = date(tahun, bulan, hari)
        if tgl.weekday() in HARI_TUTUP:
            continue
        row = {
            "hari": tgl.day,
            "bulan": tgl.month,
            "tahun": tgl.year,
            "minggu_ke": int(pd.Timestamp(tgl).isocalendar().week),
            "hari_dalam_minggu": tgl.weekday(),
        }
        for kolom in feature_columns:
            if kolom.startswith("produk_"):
                row[kolom] = 0

        kolom_produk_ini = f"produk_{product_id}"
        if kolom_produk_ini in row:
            row[kolom_produk_ini] = 1

        baris.append(row)

    return pd.DataFrame(baris)


@prediction_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    model_aktif = ModelTraining.query.filter_by(is_active=True).first()

    if not model_aktif:
        flash("Belum ada model yang ditraining. Latih model dulu di menu Training Model.", "error")
        return redirect(url_for("training.index"))

    form = PredictionForm()
    form.product_id.choices = [(p.id, p.nama_jus) for p in Product.query.order_by(Product.nama_jus).all()]

    if not form.product_id.choices:
        flash("Tambahkan data Produk Jus dulu sebelum melakukan prediksi.", "error")
        return redirect(url_for("master.produk_list"))

    if form.validate_on_submit():
        model, feature_columns = muat_model(model_aktif.model_path)

        kolom_produk_ini = f"produk_{form.product_id.data}"
        if kolom_produk_ini not in feature_columns:
            flash(
                "Produk ini belum ada di data penjualan saat model terakhir ditraining, "
                "jadi belum bisa diprediksi. Latih ulang model dulu di menu Training Model.",
                "error",
            )
            return redirect(url_for("prediction.index"))

        df_fitur = _bangun_fitur_harian(form.product_id.data, form.bulan.data, form.tahun.data, feature_columns)
        X = df_fitur[feature_columns]

        prediksi_harian = model.predict(X)
        total_prediksi = float(prediksi_harian.sum())

        prediksi_baru = Prediction(
            product_id=form.product_id.data,
            bulan=form.bulan.data,
            tahun=form.tahun.data,
            hasil_prediksi=round(total_prediksi, 2),
            model_training_id=model_aktif.id,
        )
        db.session.add(prediksi_baru)
        db.session.commit()

        flash("Prediksi berhasil dibuat! Berikut hasil dan kebutuhan bahan bakunya.", "success")
        return redirect(url_for("prediction.detail", prediction_id=prediksi_baru.id))

    riwayat = Prediction.query.order_by(Prediction.created_at.desc()).limit(10).all()

    return render_template(
        "prediction/index.html",
        form=form,
        riwayat=riwayat,
        nama_bulan=NAMA_BULAN,
    )


@prediction_bp.route("/<int:prediction_id>")
@login_required
def detail(prediction_id):
    """Detail 1 hasil prediksi: total penjualan + kebutuhan bahan baku otomatis dari resep."""
    prediksi = Prediction.query.get_or_404(prediction_id)

    kebutuhan_bahan = hitung_kebutuhan_bahan_baku(prediksi.product_id, prediksi.hasil_prediksi)
    jumlah_perlu_beli = sum(1 for b in kebutuhan_bahan if b["stok_cukup"] is False)

    return render_template(
        "prediction/detail.html",
        prediksi=prediksi,
        nama_bulan=NAMA_BULAN,
        kebutuhan_bahan=kebutuhan_bahan,
        jumlah_perlu_beli=jumlah_perlu_beli,
    )
