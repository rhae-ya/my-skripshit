"""
Blueprint: Rencana Belanja
============================
Karyawan (atau Pemilik) memilih periode (3 / 7 / 14 hari), sistem menebak penjualan tiap jus
dengan model Random Forest aktif, menghitung kebutuhan buah dari resep, membatasinya dengan
masa simpan buah, lalu menguranginya dengan stok. Setiap rencana disimpan ke database dan
menjadi daftar belanja untuk Pemilik.

Setelah belanja, Pemilik menekan "Sudah Dibeli" (jumlahnya boleh diubah dulu) dan stok
semua buah langsung bertambah. Tombol ini khusus Pemilik.
"""

import json
from datetime import datetime
from decimal import Decimal, InvalidOperation

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user

from app.auth.decorators import pemilik_required
from app.extensions import db
from app.models import ModelTraining, RencanaBelanja, RawMaterial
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
            flash("Sistem belum siap menebak penjualan. Latih model dulu di menu Latih Ulang Sistem.", "error")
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
        isian_dibeli={d.id: _angka_isian(d.beli) for d in rencana.details},
        format_tanggal=format_tanggal,
    )


def _angka_isian(nilai):
    """Angka awal untuk kotak isian: tanpa pemisah ribuan, koma sebagai desimal (2000 / 0,08)."""
    if not nilai:
        return "0"
    return format(Decimal(str(nilai)).normalize(), "f").replace(".", ",")


def _baca_jumlah(teks):
    """'1,5' / '1.5' / '' -> Decimal; None kalau bukan angka atau negatif."""
    teks = (teks or "").strip().replace(",", ".") or "0"
    try:
        nilai = Decimal(teks)
    except InvalidOperation:
        return None
    return nilai if nilai.is_finite() and 0 <= nilai < Decimal("1000000") else None


@rencana_bp.route("/<int:rencana_id>/dibeli", methods=["POST"])
@login_required
@pemilik_required
def sudah_dibeli(rencana_id):
    """Tambahkan jumlah yang dibeli ke stok tiap buah, lalu tandai rencana ini sudah dibeli."""
    rencana = RencanaBelanja.query.get_or_404(rencana_id)
    if rencana.dibeli_pada:
        flash("Rencana ini sudah ditandai dibeli sebelumnya, stok tidak ditambah lagi.", "error")
        return redirect(url_for("rencana.detail", rencana_id=rencana.id))

    jumlah = {}
    for d in rencana.details:
        nilai = _baca_jumlah(request.form.get(f"dibeli_{d.id}"))
        if nilai is None:
            flash(f"Jumlah {d.nama_buah} tidak valid. Isi dengan angka, misalnya 2 atau 0,5.", "error")
            return redirect(url_for("rencana.detail", rencana_id=rencana.id))
        jumlah[d.id] = nilai

    ditambah = 0
    for d in rencana.details:
        d.jumlah_dibeli = jumlah[d.id]
        bahan = RawMaterial.query.get(d.raw_material_id) if d.raw_material_id else None
        if bahan and jumlah[d.id] > 0:
            bahan.stok_saat_ini = (Decimal(str(bahan.stok_saat_ini)) + jumlah[d.id]).quantize(Decimal("0.0001"))
            ditambah += 1
    rencana.dibeli_pada = datetime.now()
    db.session.commit()

    flash(f"Tersimpan. Stok {ditambah} buah sudah ditambah." if ditambah
          else "Tersimpan. Tidak ada buah yang dibeli, stok tidak berubah.", "success")
    return redirect(url_for("rencana.detail", rencana_id=rencana.id))
