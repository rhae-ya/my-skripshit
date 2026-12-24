"""
Blueprint: Reports
====================
Export Laporan PDF: Data Penjualan, Prediksi, Evaluasi Model,
Rekomendasi Pembelian, dan Waste - digabung jadi 1 file.
"""

from flask import Blueprint, render_template, send_file
from flask_login import login_required

from app.services.report_service import generate_laporan_pdf

reports_bp = Blueprint("reports", __name__)


@reports_bp.route("/")
@login_required
def index():
    return render_template("reports/index.html")


@reports_bp.route("/download")
@login_required
def download():
    buffer = generate_laporan_pdf()
    return send_file(
        buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name="laporan_prediksi_bahan_baku_jus.pdf",
    )
