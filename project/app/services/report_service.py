"""
Report Service
=================
Generate laporan PDF lengkap: Data Penjualan, Prediksi, Evaluasi Model,
Rekomendasi Pembelian, dan Waste - digabung jadi 1 file.

CATATAN: sengaja TIDAK memakai karakter unicode seperti '\u00b2' (superscript 2)
di dalam PDF, karena font bawaan ReportLab tidak punya glyph untuk karakter
tersebut (akan tampil sebagai kotak hitam). Pakai teks biasa "R2" saja.
"""

import io
import json
from datetime import datetime

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from sqlalchemy import func

from app.extensions import db
from app.models import Sale, Product, Prediction, ModelTraining, RawMaterial, Waste

NAMA_BULAN = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def _tabel_style():
    return TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#15803d")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ])


def generate_laporan_pdf():
    """Generate laporan PDF lengkap. Return BytesIO buffer siap dikirim lewat send_file()."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        topMargin=2 * cm, bottomMargin=2 * cm, leftMargin=2 * cm, rightMargin=2 * cm,
    )
    styles = getSampleStyleSheet()
    heading_style = ParagraphStyle(
        "SectionHeading", parent=styles["Heading2"],
        textColor=colors.HexColor("#15803d"), spaceBefore=14, spaceAfter=8,
    )
    story = []

    # ---- Cover ----
    story.append(Paragraph("Laporan Sistem Prediksi Bahan Baku Jus", styles["Title"]))
    story.append(Paragraph("UMKM Local Juice", styles["Normal"]))
    story.append(Paragraph(f"Digenerate pada: {datetime.now().strftime('%d-%m-%Y %H:%M')}", styles["Normal"]))
    story.append(Spacer(1, 16))

    # ---- 1. Data Penjualan (ringkasan per produk) ----
    story.append(Paragraph("1. Ringkasan Data Penjualan", heading_style))

    ringkasan = (
        db.session.query(
            Product.nama_jus,
            func.count(Sale.id).label("jumlah_data"),
            func.sum(Sale.jumlah_terjual).label("total_terjual"),
            func.min(Sale.tanggal).label("tanggal_awal"),
            func.max(Sale.tanggal).label("tanggal_akhir"),
        )
        .join(Sale, Sale.product_id == Product.id)
        .group_by(Product.nama_jus)
        .order_by(Product.nama_jus)
        .all()
    )

    if ringkasan:
        data_tabel = [["Produk", "Jumlah Data", "Total Terjual", "Periode"]]
        for r in ringkasan:
            periode = f"{r.tanggal_awal.strftime('%d-%m-%Y')} s/d {r.tanggal_akhir.strftime('%d-%m-%Y')}"
            data_tabel.append([r.nama_jus, str(r.jumlah_data), str(r.total_terjual), periode])

        tabel = Table(data_tabel, colWidths=[4 * cm, 3 * cm, 3 * cm, 6.7 * cm])
        tabel.setStyle(_tabel_style())
        story.append(tabel)
    else:
        story.append(Paragraph("Belum ada data penjualan.", styles["Normal"]))

    story.append(Spacer(1, 12))

    # ---- 2. Prediksi ----
    story.append(Paragraph("2. Riwayat Prediksi Terbaru", heading_style))

    prediksi_list = Prediction.query.order_by(Prediction.created_at.desc()).limit(10).all()

    if prediksi_list:
        data_tabel = [["Tanggal Dibuat", "Produk", "Periode", "Hasil Prediksi"]]
        for p in prediksi_list:
            data_tabel.append([
                p.created_at.strftime("%d-%m-%Y"),
                p.product.nama_jus,
                f"{NAMA_BULAN[p.bulan]} {p.tahun}",
                f"{float(p.hasil_prediksi):.0f} cup",
            ])
        tabel = Table(data_tabel, colWidths=[3.5 * cm, 4 * cm, 3 * cm, 6.2 * cm])
        tabel.setStyle(_tabel_style())
        story.append(tabel)
    else:
        story.append(Paragraph("Belum ada data prediksi.", styles["Normal"]))

    story.append(Spacer(1, 12))

    # ---- 3. Evaluasi Model ----
    story.append(Paragraph("3. Evaluasi Model Aktif", heading_style))

    model_aktif = ModelTraining.query.filter_by(is_active=True).first()
    if model_aktif:
        info = [
            ["Dilatih pada", model_aktif.trained_at.strftime("%d-%m-%Y %H:%M")],
            ["MAE", f"{model_aktif.mae:.3f}" if model_aktif.mae is not None else "-"],
            ["RMSE", f"{model_aktif.rmse:.3f}" if model_aktif.rmse is not None else "-"],
            ["R2 Score", f"{model_aktif.r2_score:.3f}" if model_aktif.r2_score is not None else "-"],
        ]
        evaluasi = json.loads(model_aktif.actual_vs_pred) if model_aktif.actual_vs_pred else {}
        if evaluasi.get("periode_uji"):
            info.append(["Periode data uji", evaluasi["periode_uji"]])
        if evaluasi.get("pembanding"):
            p = evaluasi["pembanding"]
            info.append(["Pembanding", "Tebak rata-rata penjualan harian tiap produk (data uji yang sama)"])
            info.append(["MAE pembanding", f"{p['mae']:.3f}"])
            info.append(["RMSE pembanding", f"{p['rmse']:.3f}"])
            info.append(["R2 pembanding", f"{p['r2_score']:.3f}"])
        info += [
            ["n_estimators", str(model_aktif.n_estimators)],
            ["max_depth", str(model_aktif.max_depth) if model_aktif.max_depth else "tanpa batas"],
        ]
        tabel = Table(info, colWidths=[5 * cm, 11.7 * cm])
        tabel.setStyle(TableStyle([
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f0fdf4")),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story.append(tabel)
    else:
        story.append(Paragraph("Belum ada model yang ditraining.", styles["Normal"]))

    story.append(Spacer(1, 12))

    # ---- 4. Rekomendasi Pembelian (bahan baku dengan stok di bawah minimal) ----
    story.append(Paragraph("4. Rekomendasi Pembelian (Stok Menipis)", heading_style))

    bahan_menipis = RawMaterial.query.filter(RawMaterial.stok_saat_ini < RawMaterial.minimal_stok).all()
    if bahan_menipis:
        data_tabel = [["Bahan Baku", "Stok Saat Ini", "Minimal Stok", "Kurang"]]
        for b in bahan_menipis:
            kurang = float(b.minimal_stok) - float(b.stok_saat_ini)
            data_tabel.append([
                b.nama_buah,
                f"{b.stok_saat_ini} {b.satuan}",
                f"{b.minimal_stok} {b.satuan}",
                f"{kurang:.2f} {b.satuan}",
            ])
        tabel = Table(data_tabel, colWidths=[4 * cm, 4 * cm, 4 * cm, 4.7 * cm])
        tabel.setStyle(_tabel_style())
        story.append(tabel)
    else:
        story.append(Paragraph("Semua stok bahan baku dalam kondisi aman.", styles["Normal"]))

    story.append(Spacer(1, 12))

    # ---- 5. Waste ----
    story.append(Paragraph("5. Data Waste Terbaru", heading_style))

    waste_list = Waste.query.order_by(Waste.tanggal.desc()).limit(10).all()
    if waste_list:
        data_tabel = [["Tanggal", "Bahan Baku", "Busuk", "Terpakai", "Waste %"]]
        for w in waste_list:
            data_tabel.append([
                w.tanggal.strftime("%d-%m-%Y"),
                w.raw_material.nama_buah,
                str(w.buah_busuk),
                str(w.buah_terpakai),
                f"{w.waste_percentage}%" if w.waste_percentage is not None else "-",
            ])
        tabel = Table(data_tabel, colWidths=[3 * cm, 4 * cm, 3 * cm, 3 * cm, 3.7 * cm])
        tabel.setStyle(_tabel_style())
        story.append(tabel)

        rata_rata = db.session.query(func.avg(Waste.waste_percentage)).scalar()
        if rata_rata is not None:
            story.append(Spacer(1, 6))
            story.append(Paragraph(f"Rata-rata waste keseluruhan: {float(rata_rata):.2f}%", styles["Normal"]))
    else:
        story.append(Paragraph("Belum ada data waste.", styles["Normal"]))

    doc.build(story)
    buffer.seek(0)
    return buffer
