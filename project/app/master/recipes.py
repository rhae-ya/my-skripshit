"""
CRUD: Resep Produk
=====================
Setiap Produk Jus memiliki satu Recipe (header), dan Recipe punya banyak
RecipeDetail (baris komposisi bahan baku). Inilah yang mewujudkan relasi
many-to-many antara Product <-> RawMaterial, sesuai permintaan rancangan sistem.
"""

from flask import render_template, redirect, url_for, flash, abort
from flask_login import login_required

from app.master import master_bp
from app.extensions import db
from app.models import Product, RawMaterial, Recipe, RecipeDetail
from app.master.forms import RecipeDetailForm, RecipeJumlahForm
from app.services.satuan_service import (
    label_satuan, label_satuan_resep, format_angka, satuan_resep_efektif, peringatan_konversi,
)


@master_bp.route("/resep")
@login_required
def resep_list():
    produk = Product.query.order_by(Product.nama_jus).all()
    return render_template("master/resep/list.html", produk=produk)


def _get_or_create_recipe(product_id):
    """Setiap produk otomatis punya 1 Recipe header. Dibuat saat pertama kali dibuka."""
    recipe = Recipe.query.filter_by(product_id=product_id).first()
    if not recipe:
        recipe = Recipe(product_id=product_id, keterangan="Resep Standar")
        db.session.add(recipe)
        db.session.commit()
    return recipe


@master_bp.route("/resep/<int:product_id>", methods=["GET", "POST"])
@login_required
def resep_detail(product_id):
    product = Product.query.get_or_404(product_id)
    recipe = _get_or_create_recipe(product_id)

    daftar_bahan = RawMaterial.query.order_by(RawMaterial.nama_buah).all()
    if not daftar_bahan:
        flash("Tambahkan data Bahan Baku dulu sebelum membuat resep.", "error")
        return redirect(url_for("master.bahan_list"))

    form = RecipeDetailForm()
    form.raw_material_id.choices = [(rm.id, f"{rm.nama_buah} ({label_satuan_resep(rm)})") for rm in daftar_bahan]

    if form.validate_on_submit():
        bahan = RawMaterial.query.get(form.raw_material_id.data)
        sudah_ada = RecipeDetail.query.filter_by(recipe_id=recipe.id, raw_material_id=bahan.id).first()

        if sudah_ada:
            flash(f"'{bahan.nama_buah}' sudah ada di resep ini. Ubah jumlahnya lewat kolom Jumlah di tabel.", "error")
        else:
            detail = RecipeDetail(
                recipe_id=recipe.id,
                raw_material_id=bahan.id,
                jumlah_dibutuhkan=form.jumlah_dibutuhkan.data,
                satuan=satuan_resep_efektif(bahan),  # otomatis ikut SATUAN RESEP bahan baku
            )
            db.session.add(detail)
            db.session.commit()
            flash(
                f"'{bahan.nama_buah}' ({format_angka(detail.jumlah_dibutuhkan)} {label_satuan(detail.satuan)}) "
                f"ditambahkan ke resep {product.nama_jus}.", "success")
            if peringatan_konversi(bahan):
                flash(peringatan_konversi(bahan) + " Atur di Bahan Baku > Edit agar stok bisa dikurangi otomatis.", "warning")

        return redirect(url_for("master.resep_detail", product_id=product_id))

    return render_template(
        "master/resep/detail.html", product=product, recipe=recipe, form=form,
        satuan_bahan={rm.id: label_satuan_resep(rm) for rm in daftar_bahan},
        edit_form=RecipeJumlahForm(),
        peringatan_konversi={rm.id: peringatan_konversi(rm) for rm in daftar_bahan if peringatan_konversi(rm)},
    )


@master_bp.route("/resep/<int:product_id>/detail/<int:detail_id>/ubah", methods=["POST"])
@login_required
def resep_detail_ubah(product_id, detail_id):
    detail = RecipeDetail.query.get_or_404(detail_id)
    if detail.recipe.product_id != product_id:
        abort(404)

    form = RecipeJumlahForm()
    if form.validate_on_submit():
        detail.jumlah_dibutuhkan = form.jumlah_dibutuhkan.data
        detail.satuan = satuan_resep_efektif(detail.raw_material)
        db.session.commit()
        flash(
            f"Jumlah '{detail.raw_material.nama_buah}' diubah menjadi "
            f"{format_angka(detail.jumlah_dibutuhkan)} {label_satuan(detail.satuan)}.", "success")
    else:
        pesan = next((e for errs in form.errors.values() for e in errs), "Jumlah tidak valid.")
        flash(pesan, "error")
    return redirect(url_for("master.resep_detail", product_id=product_id))


@master_bp.route("/resep/<int:product_id>/detail/<int:detail_id>/hapus", methods=["POST"])
@login_required
def resep_detail_hapus(product_id, detail_id):
    detail = RecipeDetail.query.get_or_404(detail_id)
    nama_bahan = detail.raw_material.nama_buah
    db.session.delete(detail)
    db.session.commit()
    flash(f"'{nama_bahan}' dihapus dari resep.", "success")
    return redirect(url_for("master.resep_detail", product_id=product_id))
