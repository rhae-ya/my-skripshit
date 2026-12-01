"""
Blueprint: Buah Dibuang (Waste)
=================================
Pemilik cukup mencatat buah apa, tanggal berapa, dan berapa yang dibuang.
- Stok buah otomatis berkurang sejumlah yang dibuang.
- Buah terpakai dihitung otomatis dari penjualan x resep (lihat waste_service).
- Persentase waste ditampilkan per bulan.
"""

from decimal import Decimal

from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required

from app.extensions import db
from app.models import Waste, RawMaterial
from app.waste.forms import WasteForm
from app.services import waste_service
from app.services.satuan_service import label_satuan, format_angka

waste_bp = Blueprint("waste", __name__)


def _populate_bahan_choices(form):
    form.raw_material_id.choices = [
        (b.id, f"{b.nama_buah} ({label_satuan(b.satuan)})")
        for b in RawMaterial.query.order_by(RawMaterial.nama_buah).all()
    ]


def _flash_stok_minus(bahan):
    if bahan is not None and Decimal(str(bahan.stok_saat_ini)) < 0:
        flash(f"Stok {bahan.nama_buah} di sistem jadi minus ({format_angka(bahan.stok_saat_ini, 2)} "
              f"{label_satuan(bahan.satuan)}). Cek dan perbaiki stoknya di menu Bahan Baku & Stok.", "warning")


@waste_bp.route("/")
@login_required
def index():
    data = Waste.query.order_by(Waste.tanggal.desc(), Waste.id.desc()).limit(100).all()
    bulanan = waste_service.ringkasan_bulanan(limit_bulan=12)

    # Bulan yang rinciannya ditampilkan: dari ?bulan=YYYY-MM, default bulan terakhir yang ada catatan
    dipilih = bulanan[-1] if bulanan else None
    pilihan = request.args.get("bulan", "")
    for r in bulanan:
        if pilihan == f"{r['tahun']}-{r['bulan']:02d}":
            dipilih = r

    return render_template(
        "waste/index.html",
        data=data,
        bulanan=bulanan,
        dipilih=dipilih,
        chart={"labels": [r["label"] for r in bulanan], "data": [r["rata_rata"] or 0 for r in bulanan]},
    )


@waste_bp.route("/tambah", methods=["GET", "POST"])
@login_required
def tambah():
    form = WasteForm()
    _populate_bahan_choices(form)

    if not form.raw_material_id.choices:
        flash("Tambahkan data Bahan Baku dulu sebelum mencatat buah dibuang.", "error")
        return redirect(url_for("master.bahan_list"))

    if form.validate_on_submit():
        item = Waste(raw_material_id=form.raw_material_id.data, tanggal=form.tanggal.data,
                     buah_busuk=form.buah_busuk.data)
        waste_service.isi_otomatis(item)
        bahan = waste_service.kurangi_stok(item)
        db.session.add(item)
        db.session.commit()
        flash(f"Tercatat: {bahan.nama_buah} dibuang {format_angka(item.buah_busuk, 2)} {label_satuan(bahan.satuan)}. "
              f"Stok sudah dikurangi.", "success")
        _flash_stok_minus(bahan)
        return redirect(url_for("waste.index"))

    return render_template("waste/form.html", form=form, judul="Catat Buah Dibuang")


@waste_bp.route("/<int:id>/edit", methods=["GET", "POST"])
@login_required
def edit(id):
    item = Waste.query.get_or_404(id)
    form = WasteForm(obj=item)
    _populate_bahan_choices(form)

    if form.validate_on_submit():
        stok_ikut = item.stok_terpotong  # catatan lama (sebelum fitur ini) tidak pernah mengurangi stok
        waste_service.kembalikan_stok(item)
        item.raw_material_id = form.raw_material_id.data
        item.tanggal = form.tanggal.data
        item.buah_busuk = form.buah_busuk.data
        waste_service.isi_otomatis(item)
        bahan = waste_service.kurangi_stok(item) if stok_ikut else None
        db.session.commit()
        flash("Catatan buah dibuang berhasil diperbarui." + (" Stok sudah disesuaikan." if stok_ikut else ""), "success")
        _flash_stok_minus(bahan)
        return redirect(url_for("waste.index"))

    return render_template("waste/form.html", form=form, judul="Edit Buah Dibuang", item=item)


@waste_bp.route("/<int:id>/hapus", methods=["POST"])
@login_required
def hapus(id):
    item = Waste.query.get_or_404(id)
    stok_ikut = item.stok_terpotong
    waste_service.kembalikan_stok(item)
    db.session.delete(item)
    db.session.commit()
    flash("Catatan buah dibuang berhasil dihapus." + (" Stok dikembalikan." if stok_ikut else ""), "success")
    return redirect(url_for("waste.index"))
