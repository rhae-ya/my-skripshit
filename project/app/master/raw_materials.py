"""
CRUD: Bahan Baku
==================
Satuan stok (untuk mencatat persediaan) dan satuan resep (untuk kebutuhan per produk)
dipisah. Mengubah satuan TIDAK mengubah angka stok yang sudah tersimpan.
"""

from decimal import Decimal

from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required

from app.auth.decorators import pemilik_required
from app.master import master_bp
from app.extensions import db
from app.models import RawMaterial, RecipeDetail
from app.master.forms import RawMaterialForm
from app.services.satuan_service import (
    pilihan_satuan, normalisasi_satuan, satuan_resep_efektif, perlu_input_konversi,
    peringatan_konversi, label_satuan,
)

SAMA_DENGAN_STOK = ""  # nilai dropdown "Sama dengan satuan stok"


def _nama_dipakai(nama, kecuali_id=None):
    """True kalau nama bahan sudah dipakai bahan lain (tanpa membedakan huruf besar/kecil dan spasi tepi)."""
    q = RawMaterial.query.filter(db.func.lower(db.func.trim(RawMaterial.nama_buah)) == (nama or "").strip().lower())
    if kecuali_id is not None:
        q = q.filter(RawMaterial.id != kecuali_id)
    return q.first() is not None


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

    # Satuan takaran tiap baris resep dipilih di halaman Resep Produk, jadi tidak diubah di sini.
    return peringatan_konversi(item)


@master_bp.route("/bahan-baku")
@login_required
@pemilik_required
def bahan_list():
    bahan = RawMaterial.query.order_by(RawMaterial.nama_buah).all()
    return render_template("master/bahan/list.html", bahan=bahan)


@master_bp.route("/bahan-baku/tambah", methods=["GET", "POST"])
@login_required
@pemilik_required
def bahan_tambah():
    form = RawMaterialForm()
    _siapkan_pilihan(form)

    if form.validate_on_submit():
        if _nama_dipakai(form.nama_buah.data):
            form.nama_buah.errors.append("Nama bahan baku sudah dipakai bahan lain.")
        else:
            item = RawMaterial(
                nama_buah=form.nama_buah.data.strip(),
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
@pemilik_required
def bahan_edit(id):
    item = RawMaterial.query.get_or_404(id)
    form = RawMaterialForm(obj=item)
    _siapkan_pilihan(form, item.satuan, item.satuan_resep)
    if request.method == "GET":
        form.satuan.data = normalisasi_satuan(item.satuan)  # 'Kg' lama -> 'kg' agar terpilih di dropdown
        form.satuan_resep.data = normalisasi_satuan(item.satuan_resep) if item.satuan_resep else SAMA_DENGAN_STOK

    if form.validate_on_submit():
        if _nama_dipakai(form.nama_buah.data, kecuali_id=item.id):
            form.nama_buah.errors.append("Nama bahan baku sudah dipakai bahan lain.")
        else:
            item.nama_buah = form.nama_buah.data.strip()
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
            if peringatan:
                flash(peringatan + " Stok tidak akan dikurangi otomatis sebelum konversi diatur.", "warning")
            return redirect(url_for("master.bahan_list"))

    return render_template("master/bahan/form.html", form=form, judul="Edit Bahan Baku")


@master_bp.route("/bahan-baku/<int:id>/hapus", methods=["POST"])
@login_required
@pemilik_required
def bahan_hapus(id):
    item = RawMaterial.query.get_or_404(id)
    nama = item.nama_buah
    db.session.delete(item)
    db.session.commit()
    flash(f"Bahan baku '{nama}' berhasil dihapus.", "success")
    return redirect(url_for("master.bahan_list"))
