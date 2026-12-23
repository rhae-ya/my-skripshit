"""
CRUD: User
============
Mengelola akun untuk login beserta perannya (Pemilik atau Karyawan).
Hanya Pemilik yang bisa membuka menu ini.
"""

from flask import render_template, redirect, url_for, flash
from flask_login import login_required, current_user

from app.auth.decorators import pemilik_required
from app.master import master_bp
from app.extensions import db
from app.models import User
from app.master.forms import UserForm


@master_bp.route("/user")
@login_required
@pemilik_required
def user_list():
    users = User.query.order_by(User.nama).all()
    return render_template("master/user/list.html", users=users)


@master_bp.route("/user/tambah", methods=["GET", "POST"])
@login_required
@pemilik_required
def user_tambah():
    form = UserForm()

    if form.validate_on_submit():
        if not form.password.data:
            form.password.errors.append("Password wajib diisi untuk user baru.")
        elif User.query.filter_by(username=form.username.data).first():
            form.username.errors.append("Username sudah dipakai, pilih yang lain.")
        else:
            user = User(nama=form.nama.data, username=form.username.data, role=form.role.data)
            user.set_password(form.password.data)
            db.session.add(user)
            db.session.commit()
            flash(f"User '{user.nama}' berhasil ditambahkan sebagai {user.label_peran}.", "success")
            return redirect(url_for("master.user_list"))

    return render_template("master/user/form.html", form=form, judul="Tambah User", mode="tambah")


@master_bp.route("/user/<int:id>/edit", methods=["GET", "POST"])
@login_required
@pemilik_required
def user_edit(id):
    user = User.query.get_or_404(id)
    # PasswordField tidak pernah menampilkan isinya, jadi hash lama tidak ikut tampil di form.
    # (Dulu password.data dikosongkan di sini; akibatnya password baru yang diketik ikut terhapus
    # sebelum divalidasi dan ganti password selalu gagal dengan pesan "Minimal 6 karakter".)
    form = UserForm(obj=user)
    akun_sendiri = user.id == current_user.id

    if form.validate_on_submit():
        username_dipakai = User.query.filter(User.username == form.username.data, User.id != user.id).first()

        if username_dipakai:
            form.username.errors.append("Username sudah dipakai, pilih yang lain.")
        elif akun_sendiri and form.role.data != user.role:
            # Kalau pemilik menurunkan perannya sendiri, bisa jadi tidak ada lagi yang bisa membuka menu Akun.
            form.role.errors.append("Kamu tidak bisa mengubah peran akun sendiri.")
        else:
            user.nama = form.nama.data
            user.username = form.username.data
            user.role = form.role.data
            if form.password.data:  # hanya update password kalau diisi
                user.set_password(form.password.data)
            db.session.commit()
            flash(f"User '{user.nama}' berhasil diperbarui.", "success")
            return redirect(url_for("master.user_list"))

    return render_template("master/user/form.html", form=form, judul="Edit User", mode="edit",
                           akun_sendiri=akun_sendiri)


@master_bp.route("/user/<int:id>/hapus", methods=["POST"])
@login_required
@pemilik_required
def user_hapus(id):
    user = User.query.get_or_404(id)

    if user.id == current_user.id:
        flash("Kamu tidak bisa menghapus akun sendiri.", "error")
        return redirect(url_for("master.user_list"))

    nama = user.nama
    db.session.delete(user)
    db.session.commit()
    flash(f"User '{nama}' berhasil dihapus.", "success")
    return redirect(url_for("master.user_list"))
