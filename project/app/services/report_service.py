"""
Report Service
=================
Generate laporan PDF lengkap: Data Penjualan, Rencana Belanja Terakhir, Evaluasi Model,
Stok Menipis, dan Buah Terbuang per Bulan - digabung jadi 1 file.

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
from app.models import Sale, Product, ModelTraining, RawMaterial, RencanaBelanja
from app.services import waste_service
from app.services.satuan_service import format_angka, label_satuan
from app.services.rencana_belanja_service import format_tanggal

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

    # ---- 2. Rencana Belanja Terakhir ----
    story.append(Paragraph("2. Rencana Belanja Terakhir", heading_style))

    rencana = RencanaBelanja.query.order_by(RencanaBelanja.dibuat_pada.desc()).first()
    if rencana:
        status = (f"sudah dibeli {rencana.dibeli_pada.strftime('%d-%m-%Y')}" if rencana.dibeli_pada
                  else "belum ditandai dibeli")
        story.append(Paragraph(
            f"Untuk {format_tanggal(rencana.tanggal_mulai)} s/d {format_tanggal(rencana.tanggal_selesai)} "
            f"({rencana.jumlah_hari_buka} hari buka), dibuat {rencana.dibuat_pada.strftime('%d-%m-%Y %H:%M')}, {status}.",
            styles["Normal"]))
        story.append(Spacer(1, 6))
        data_tabel = [["Buah", "Butuh", "Stok", "Beli", "Dibeli"]]
        for d in rencana.details:
            satuan = label_satuan(d.satuan)
            data_tabel.append([
                d.nama_buah,
                f"{format_angka(d.kebutuhan, 2)} {satuan}" if d.kebutuhan is not None else "konversi belum diatur",
                f"{format_angka(d.stok, 2)} {satuan}",
                f"{format_angka(d.beli, 2)} {satuan}" if d.beli is not None else "-",
                f"{format_angka(d.jumlah_dibeli, 2)} {satuan}" if d.jumlah_dibeli is not None else "-",
            ])
        tabel = Table(data_tabel, colWidths=[4 * cm, 3.5 * cm, 3 * cm, 3 * cm, 3.2 * cm])
        tabel.setStyle(_tabel_style())
        story.append(tabel)
    else:
        story.append(Paragraph("Belum ada rencana belanja.", styles["Normal"]))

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

    # ---- 4. Stok Menipis (bahan baku dengan stok di bawah minimal) ----
    story.append(Paragraph("4. Stok Menipis (di bawah minimal stok)", heading_style))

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

    # ---- 5. Buah Terbuang per Bulan ----
    story.append(Paragraph("5. Buah Terbuang per Bulan", heading_style))

    bulanan = waste_service.ringkasan_bulanan(limit_bulan=6)
    if bulanan:
        story.append(Paragraph(
            "Terbuang = buah dibuang / (dibuang + terpakai) x 100. Terpakai dihitung dari penjualan x resep. "
            "Angka bulanan = rata-rata semua buah yang dipakai atau dibuang pada bulan itu.",
            styles["Normal"]))
        story.append(Spacer(1, 6))
        data_tabel = [["Bulan", "Rata-rata Terbuang"]]
        for r in bulanan:
            data_tabel.append([r["label"], f"{format_angka(r['rata_rata'], 1)}%"])
        tabel = Table(data_tabel, colWidths=[8 * cm, 8.7 * cm])
        tabel.setStyle(_tabel_style())
        story.append(tabel)

        terakhir = bulanan[-1]
        story.append(Spacer(1, 10))
        story.append(Paragraph(f"Rincian {terakhir['label']}", styles["Heading4"]))
        data_tabel = [["Buah", "Terpakai", "Dibuang", "Terbuang"]]
        for b in terakhir["baris"]:
            satuan = label_satuan(b["satuan"])
            data_tabel.append([b["nama_buah"], f"{format_angka(b['terpakai'], 2)} {satuan}",
                               f"{format_angka(b['dibuang'], 2)} {satuan}", f"{format_angka(b['persen'], 1)}%"])
        tabel = Table(data_tabel, colWidths=[4.5 * cm, 4.5 * cm, 4.5 * cm, 3.2 * cm])
        tabel.setStyle(_tabel_style())
        story.append(tabel)
    else:
        story.append(Paragraph("Belum ada catatan buah dibuang.", styles["Normal"]))

    doc.build(story)
    buffer.seek(0)
    return buffer
