"""
CRUD: Produk Jus
==================
"""

from flask import render_template, redirect, url_for, flash
from flask_login import login_required

from app.auth.decorators import pemilik_required
from app.master import master_bp
from app.extensions import db
from app.models import Product
from app.master.forms import ProductForm
from app.services.product_category_service import kelompokkan


def _nama_dipakai(nama, kecuali_id=None):
    """True kalau nama jus sudah dipakai produk lain (tanpa membedakan huruf besar/kecil dan spasi tepi).
    Nama kembar membuat import penjualan tidak tahu harus memasukkan baris ke produk yang mana."""
    q = Product.query.filter(db.func.lower(db.func.trim(Product.nama_jus)) == (nama or "").strip().lower())
    if kecuali_id is not None:
        q = q.filter(Product.id != kecuali_id)
    return q.first() is not None


@master_bp.route("/produk")
@login_required
@pemilik_required
def produk_list():
    produk = Product.query.all()
    kelompok = kelompokkan(produk)   # per jenis menu, tiap kelompok urut harga termurah -> termahal
    return render_template(
        "master/produk/list.html",
        kelompok=kelompok,
        total=len(produk),
        total_aktif=sum(1 for p in produk if p.status),
    )


@master_bp.route("/produk/tambah", methods=["GET", "POST"])
@login_required
@pemilik_required
def produk_tambah():
    form = ProductForm()

    if form.validate_on_submit():
        if _nama_dipakai(form.nama_jus.data):
            form.nama_jus.errors.append("Nama jus sudah dipakai produk lain.")
        else:
            item = Product(
                nama_jus=form.nama_jus.data.strip(),
                harga=form.harga.data,
                status=form.status.data,
            )
            db.session.add(item)
            db.session.commit()
            flash(f"Produk '{item.nama_jus}' berhasil ditambahkan.", "success")
            return redirect(url_for("master.produk_list"))

    return render_template("master/produk/form.html", form=form, judul="Tambah Produk Jus")


@master_bp.route("/produk/<int:id>/edit", methods=["GET", "POST"])
@login_required
@pemilik_required
def produk_edit(id):
    item = Product.query.get_or_404(id)
    form = ProductForm(obj=item)

    if form.validate_on_submit():
        if _nama_dipakai(form.nama_jus.data, kecuali_id=item.id):
            form.nama_jus.errors.append("Nama jus sudah dipakai produk lain.")
        else:
            item.nama_jus = form.nama_jus.data.strip()
            item.harga = form.harga.data
            item.status = form.status.data
            db.session.commit()
            flash(f"Produk '{item.nama_jus}' berhasil diperbarui.", "success")
            return redirect(url_for("master.produk_list"))

    return render_template("master/produk/form.html", form=form, judul="Edit Produk Jus")


@master_bp.route("/produk/<int:id>/hapus", methods=["POST"])
@login_required
@pemilik_required
def produk_hapus(id):
    item = Product.query.get_or_404(id)
    nama = item.nama_jus
    db.session.delete(item)
    db.session.commit()
    flash(f"Produk '{nama}' berhasil dihapus.", "success")
    return redirect(url_for("master.produk_list"))
