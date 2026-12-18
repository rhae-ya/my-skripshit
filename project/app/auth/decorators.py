"""
Pembatas menu khusus Pemilik
==============================
`@login_required` memastikan pengguna sudah login. `@pemilik_required` menambah
pemeriksaan peran: Karyawan yang membuka menu khusus Pemilik (misalnya lewat URL)
diarahkan ke Beranda dengan pesan, tidak sampai ke halaman tersebut.

Letakkan di bawah `@login_required`:

    @master_bp.route("/produk")
    @login_required
    @pemilik_required
    def produk_list():
        ...
"""

from functools import wraps

from flask import flash, redirect, url_for
from flask_login import current_user


def pemilik_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if not current_user.is_pemilik:
            flash("Menu ini hanya untuk Pemilik.", "error")
            return redirect(url_for("dashboard.index"))
        return view(*args, **kwargs)
    return wrapper
