"""
Blueprint: Dashboard
=====================
Halaman utama setelah login: kartu statistik + grafik penjualan,
prediksi, dan waste.
"""

from flask import Blueprint, render_template
from flask_login import login_required

from app.models import Product, RawMaterial, Sale, Prediction
from app.services.dashboard_service import (
    get_sales_chart_data,
    get_prediction_chart_data,
    get_waste_chart_data,
)

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@login_required
def index():
    stats = {
        "total_produk": Product.query.count(),
        "total_bahan_baku": RawMaterial.query.count(),
        "total_penjualan": Sale.query.count(),
        "total_prediksi": Prediction.query.count(),
    }

    sales_chart = get_sales_chart_data()
    prediction_chart = get_prediction_chart_data()
    waste_chart = get_waste_chart_data()

    return render_template(
        "dashboard/index.html",
        stats=stats,
        sales_chart=sales_chart,
        prediction_chart=prediction_chart,
        waste_chart=waste_chart,
    )
