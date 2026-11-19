"""
CRUD: Bahan Baku
==================
Satuan stok (untuk mencatat persediaan) dan satuan resep (untuk kebutuhan per produk)
dipisah. Mengubah satuan TIDAK mengubah angka stok yang sudah tersimpan.
"""

from decimal import Decimal

from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required

from app.master import master_bp
from app.extensions import db
from app.models import RawMaterial, RecipeDetail
from app.master.forms import RawMaterialForm
from app.services.satuan_service import (
    pilihan_satuan, normalisasi_satuan, satuan_resep_efektif, perlu_input_konversi,
    peringatan_konversi, label_satuan,
)

SAMA_DENGAN_STOK = ""  # nilai dropdown "Sama dengan satuan stok"


def _siapkan_pilihan(form, satuan_stok_lama=None, satuan_resep_lama=None):
    form.satuan.choices = pilihan_satuan(satuan_stok_lama)
    pilihan_resep = pilihan_satuan(satuan_resep_lama)
    form.satuan_resep.choices = [(SAMA_DENGAN_STOK, "Sama dengan satuan stok")] + pilihan_resep


def _simpan_satuan(item, form):
    """Terapkan satuan & konversi dari form ke bahan (tanpa menyentuh stok). Return list pesan peringatan."""
    item.satuan = form.satuan.data
    resep = normalisasi_satuan(form.satuan_resep.data) if form.satuan_resep.data else None
    item.satuan_resep = None if (not resep or resep == normalisasi_satuan(form.satuan.data)) else resep

    if perlu_input_konversi(item.satuan, item.satuan_resep):
        item.konversi_resep = form.konversi_resep.data  # boleh kosong -> diberi peringatan, tidak ditebak
    else:
        item.konversi_resep = None                      # satuan sama / Kg<->Gram: konversi otomatis

    # Satuan di baris resep selalu mengikuti satuan resep bahan (angka jumlahnya tidak diubah)
    if item.id:
        RecipeDetail.query.filter_by(raw_material_id=item.id).update({"satuan": satuan_resep_efektif(item)})
    return peringatan_konversi(item)


@master_bp.route("/bahan-baku")
@login_required
def bahan_list():
    bahan = RawMaterial.query.order_by(RawMaterial.nama_buah).all()
    return render_template("master/bahan/list.html", bahan=bahan)


@master_bp.route("/bahan-baku/tambah", methods=["GET", "POST"])
@login_required
def bahan_tambah():
    form = RawMaterialForm()
    _siapkan_pilihan(form)

    if form.validate_on_submit():
        item = RawMaterial(
            nama_buah=form.nama_buah.data,
            satuan=form.satuan.data,
            harga=form.harga.data,
            stok_saat_ini=form.stok_saat_ini.data,
            minimal_stok=form.minimal_stok.data,
            masa_simpan_hari=form.masa_simpan_hari.data,
        )
        peringatan = _simpan_satuan(item, form)
        db.session.add(item)
        db.session.commit()
        flash(f"Bahan baku '{item.nama_buah}' berhasil ditambahkan.", "success")
        if peringatan:
            flash(peringatan + " Isi konversi lewat Edit agar stok bisa dikurangi otomatis.", "warning")
        return redirect(url_for("master.bahan_list"))

    return render_template("master/bahan/form.html", form=form, judul="Tambah Bahan Baku")


@master_bp.route("/bahan-baku/<int:id>/edit", methods=["GET", "POST"])
@login_required
def bahan_edit(id):
    item = RawMaterial.query.get_or_404(id)
    form = RawMaterialForm(obj=item)
    _siapkan_pilihan(form, item.satuan, item.satuan_resep)
    if request.method == "GET":
        form.satuan.data = normalisasi_satuan(item.satuan)  # 'Kg' lama -> 'kg' agar terpilih di dropdown
        form.satuan_resep.data = normalisasi_satuan(item.satuan_resep) if item.satuan_resep else SAMA_DENGAN_STOK

    if form.validate_on_submit():
        satuan_resep_lama = satuan_resep_efektif(item)
        item.nama_buah = form.nama_buah.data
        item.harga = form.harga.data
        # Mengganti satuan TIDAK mengubah angka stok. Form menampilkan stok 2 desimal, jadi angka
        # hanya diganti kalau admin benar-benar mengubahnya (menjaga presisi hasil pengurangan stok).
        if Decimal(str(form.stok_saat_ini.data)).quantize(Decimal("0.01")) != Decimal(str(item.stok_saat_ini)).quantize(Decimal("0.01")):
            item.stok_saat_ini = form.stok_saat_ini.data
        item.minimal_stok = form.minimal_stok.data
        item.masa_simpan_hari = form.masa_simpan_hari.data
        peringatan = _simpan_satuan(item, form)
        db.session.commit()
        flash(f"Bahan baku '{item.nama_buah}' berhasil diperbarui.", "success")
        if satuan_resep_efektif(item) != satuan_resep_lama and item.recipe_details:
            flash(f"Satuan resep {item.nama_buah} berubah ke {label_satuan(satuan_resep_efektif(item))}. "
                  "Angka jumlah di resep tidak dikonversi otomatis, mohon periksa kembali.", "warning")
        if peringatan:
            flash(peringatan + " Stok tidak akan dikurangi otomatis sebelum konversi diatur.", "warning")
        return redirect(url_for("master.bahan_list"))

    return render_template("master/bahan/form.html", form=form, judul="Edit Bahan Baku")


@master_bp.route("/bahan-baku/<int:id>/hapus", methods=["POST"])
@login_required
def bahan_hapus(id):
    item = RawMaterial.query.get_or_404(id)
    nama = item.nama_buah
    db.session.delete(item)
    db.session.commit()
    flash(f"Bahan baku '{nama}' berhasil dihapus.", "success")
    return redirect(url_for("master.bahan_list"))
