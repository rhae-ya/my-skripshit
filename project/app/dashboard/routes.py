"""
Blueprint: Dashboard (Beranda)
================================
Halaman utama setelah login:
- Kotak "Yang perlu dilakukan hari ini" (catat penjualan, rencana belanja, buah dibuang)
- Kartu statistik, grafik penjualan, belanja terakhir, dan grafik buah terbuang.
"""

from flask import Blueprint, render_template
from flask_login import login_required

from app.models import Product, RawMaterial, Sale, RencanaBelanja
from app.services.dashboard_service import get_sales_chart_data, status_hari_ini
from app.services import waste_service
from app.services.rencana_belanja_service import format_tanggal

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@login_required
def index():
    stats = {
        "total_produk": Product.query.count(),
        "total_bahan_baku": RawMaterial.query.count(),
        "total_penjualan": Sale.query.count(),
        "total_rencana": RencanaBelanja.query.count(),
    }

    return render_template(
        "dashboard/index.html",
        stats=stats,
        status=status_hari_ini(),
        sales_chart=get_sales_chart_data(),
        waste_chart=waste_service.data_grafik(),
        format_tanggal=format_tanggal,
    )
