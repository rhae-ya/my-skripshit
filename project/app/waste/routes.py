"""
Blueprint: Waste
==================
Input: Sisa buah, Buah busuk, Buah terpakai -> otomatis hitung Waste %
(lihat Waste.hitung_waste() di app/models/waste.py).
Tampilkan juga grafik waste per bulan.
"""

from flask import Blueprint, render_template, redirect, url_for, flash
from flask_login import login_required

from app.extensions import db
from app.models import Waste, RawMaterial
from app.waste.forms import WasteForm
from app.services.dashboard_service import get_waste_chart_data

waste_bp = Blueprint("waste", __name__)


def _populate_bahan_choices(form):
    form.raw_material_id.choices = [
        (b.id, f"{b.nama_buah} ({b.satuan})") for b in RawMaterial.query.order_by(RawMaterial.nama_buah).all()
    ]


@waste_bp.route("/")
@login_required
def index():
    data = Waste.query.order_by(Waste.tanggal.desc()).limit(100).all()
    total = Waste.query.count()
    chart = get_waste_chart_data(limit_bulan=12)
    return render_template("waste/index.html", data=data, total=total, chart=chart)


@waste_bp.route("/tambah", methods=["GET", "POST"])
@login_required
def tambah():
    form = WasteForm()
    _populate_bahan_choices(form)

    if not form.raw_material_id.choices:
        flash("Tambahkan data Bahan Baku dulu sebelum mencatat waste.", "error")
        return redirect(url_for("master.bahan_list"))

    if form.validate_on_submit():
        item = Waste(
            raw_material_id=form.raw_material_id.data,
            tanggal=form.tanggal.data,
            sisa_buah=form.sisa_buah.data,
            buah_busuk=form.buah_busuk.data,
            buah_terpakai=form.buah_terpakai.data,
        )
        item.hitung_waste()
        db.session.add(item)
        db.session.commit()
        flash(f"Data waste berhasil dicatat ({item.waste_percentage}%).", "success")
        return redirect(url_for("waste.index"))

    return render_template("waste/form.html", form=form, judul="Catat Waste")


@waste_bp.route("/<int:id>/edit", methods=["GET", "POST"])
@login_required
def edit(id):
    item = Waste.query.get_or_404(id)
    form = WasteForm(obj=item)
    _populate_bahan_choices(form)

    if form.validate_on_submit():
        item.raw_material_id = form.raw_material_id.data
        item.tanggal = form.tanggal.data
        item.sisa_buah = form.sisa_buah.data
        item.buah_busuk = form.buah_busuk.data
        item.buah_terpakai = form.buah_terpakai.data
        item.hitung_waste()
        db.session.commit()
        flash(f"Data waste berhasil diperbarui ({item.waste_percentage}%).", "success")
        return redirect(url_for("waste.index"))

    return render_template("waste/form.html", form=form, judul="Edit Waste")


@waste_bp.route("/<int:id>/hapus", methods=["POST"])
@login_required
def hapus(id):
    item = Waste.query.get_or_404(id)
    db.session.delete(item)
    db.session.commit()
    flash("Data waste berhasil dihapus.", "success")
    return redirect(url_for("waste.index"))
