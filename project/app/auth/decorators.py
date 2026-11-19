"""
Middleware Authentication berbasis Role
==========================================
Flask-Login (`@login_required`) sudah menangani "apakah user sudah login".
Decorator di file ini menambah lapisan berikutnya: "apakah role user
diizinkan mengakses halaman ini" (Admin vs Owner).

Contoh pemakaian (dipakai mulai Tahap 7 - CRUD Master Data):

    from app.auth.decorators import role_required

    @app.route("/admin/users")
    @login_required
    @role_required("admin")
    def kelola_user():
        ...
"""

from functools import wraps
from flask import abort
from flask_login import current_user


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                abort(401)  # belum login
            if current_user.role not in roles:
                abort(403)  # login tapi tidak punya akses (role tidak sesuai)
            return f(*args, **kwargs)
        return decorated_function
    return decorator
