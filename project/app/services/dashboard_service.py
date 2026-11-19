"""
Dashboard Service
===================
Kumpulan fungsi query & agregasi data untuk ditampilkan di Dashboard.
Dipisah dari route (controller) supaya route tetap ringkas.

Semua fungsi mengembalikan dict siap pakai Chart.js:
    {"labels": [...], "data": [...]}
"""

from sqlalchemy import func, extract
from app.extensions import db
from app.models import Sale, Prediction, Waste

NAMA_BULAN = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def get_sales_chart_data(limit_bulan=6):
    """Total penjualan per bulan (gabungan semua produk)."""
    year_expr = extract("year", Sale.tanggal)
    month_expr = extract("month", Sale.tanggal)

    hasil = (
        db.session.query(
            year_expr.label("tahun"),
            month_expr.label("bulan"),
            func.sum(Sale.jumlah_terjual).label("total"),
        )
        .group_by(year_expr, month_expr)
        .order_by(year_expr, month_expr)
        .all()
    )

    labels = [f"{NAMA_BULAN[int(b) - 1]} {int(t)}" for t, b, _ in hasil]
    data = [int(total) for _, _, total in hasil]

    return {"labels": labels[-limit_bulan:], "data": data[-limit_bulan:]}


def get_prediction_chart_data(limit_bulan=6):
    """Total hasil prediksi per bulan (gabungan semua produk)."""
    hasil = (
        db.session.query(
            Prediction.tahun,
            Prediction.bulan,
            func.sum(Prediction.hasil_prediksi).label("total"),
        )
        .group_by(Prediction.tahun, Prediction.bulan)
        .order_by(Prediction.tahun, Prediction.bulan)
        .all()
    )

    labels = [f"{NAMA_BULAN[b - 1]} {t}" for t, b, _ in hasil]
    data = [float(total) for _, _, total in hasil]

    return {"labels": labels[-limit_bulan:], "data": data[-limit_bulan:]}


def get_waste_chart_data(limit_bulan=6):
    """Rata-rata persentase waste per bulan (gabungan semua bahan baku)."""
    year_expr = extract("year", Waste.tanggal)
    month_expr = extract("month", Waste.tanggal)

    hasil = (
        db.session.query(
            year_expr.label("tahun"),
            month_expr.label("bulan"),
            func.avg(Waste.waste_percentage).label("rata_rata"),
        )
        .group_by(year_expr, month_expr)
        .order_by(year_expr, month_expr)
        .all()
    )

    labels = [f"{NAMA_BULAN[int(b) - 1]} {int(t)}" for t, b, _ in hasil]
    data = [round(float(rata), 2) if rata is not None else 0 for _, _, rata in hasil]

    return {"labels": labels[-limit_bulan:], "data": data[-limit_bulan:]}
