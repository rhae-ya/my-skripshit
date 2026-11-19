"""
Blueprint: Master
===================
Menangani semua CRUD data master: Produk Jus, Bahan Baku, Resep,
Penjualan, dan User. Dipisah per file (products.py, raw_materials.py, dst)
supaya tetap rapi, tapi semuanya berbagi satu blueprint yang sama.
"""

from flask import Blueprint

master_bp = Blueprint("master", __name__)

# Import di bagian bawah (setelah master_bp dibuat) supaya masing-masing
# file route bisa `from app.master import master_bp` tanpa circular import.
from app.master import products   # noqa: E402,F401
from app.master import raw_materials  # noqa: E402,F401
from app.master import recipes  # noqa: E402,F401
from app.master import sales  # noqa: E402,F401
from app.master import sales_import  # noqa: E402,F401
from app.master import sales_export  # noqa: E402,F401
from app.master import users  # noqa: E402,F401
