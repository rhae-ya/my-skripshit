"""
Blueprint: Rencana Belanja
============================
Halaman utama untuk pemilik (owner) - juga bisa dibuka admin.
Pemilik memilih periode (3 / 7 / 14 hari), sistem menebak penjualan tiap jus dengan
model Random Forest aktif, menghitung kebutuhan buah dari resep, membatasinya dengan
masa simpan buah, lalu menguranginya dengan stok. Setiap rencana disimpan ke database.
"""

import json

from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required, current_user

from app.models import ModelTraining, RencanaBelanja
from app.machine_learning.train import muat_model
from app.rencana.forms import RencanaBelanjaForm
from app.services.rencana_belanja_service import hitung_rencana_belanja, simpan_rencana, format_tanggal

rencana_bp = Blueprint("rencana", __name__)


@rencana_bp.route("/", methods=["GET", "POST"])
@login_required
def index():
    model_aktif = ModelTraining.query.filter_by(is_active=True).first()
    form = RencanaBelanjaForm()

    if form.validate_on_submit():
        if not model_aktif:
            flash("Sistem belum siap menebak penjualan. Minta admin melatih model dulu di menu Training Model.", "error")
            return redirect(url_for("rencana.index"))

        model, feature_columns = muat_model(model_aktif.model_path)
        hasil = hitung_rencana_belanja(model, feature_columns, form.periode_hari.data)
        if not hasil["bahan"]:
            flash("Belum ada buah yang bisa dihitung. Pastikan produk jus sudah punya resep.", "error")
            return redirect(url_for("rencana.index"))

        rencana = simpan_rencana(hasil, model_aktif.id, current_user.id)
        flash("Rencana belanja berhasil dibuat.", "success")
        return redirect(url_for("rencana.detail", rencana_id=rencana.id))

    riwayat = RencanaBelanja.query.order_by(RencanaBelanja.dibuat_pada.desc()).limit(10).all()
    return render_template(
        "rencana/index.html",
        form=form,
        model_aktif=model_aktif,
        riwayat=riwayat,
        format_tanggal=format_tanggal,
    )


@rencana_bp.route("/<int:rencana_id>")
@login_required
def detail(rencana_id):
    rencana = RencanaBelanja.query.get_or_404(rencana_id)
    return render_template(
        "rencana/detail.html",
        rencana=rencana,
        rincian_produk=json.loads(rencana.rincian_produk or "[]"),
        peringatan=json.loads(rencana.peringatan or "[]"),
        jumlah_perlu_beli=sum(1 for d in rencana.details if d.beli),
        format_tanggal=format_tanggal,
    )
