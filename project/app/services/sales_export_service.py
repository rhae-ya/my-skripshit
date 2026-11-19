"""
Sales Export Service
======================
Membuat file Data Penjualan (Excel / CSV / PDF) untuk periode tertentu.
Semua format berisi: judul, periode, tanggal pembuatan, tabel transaksi
(No, Tanggal, Nama Produk, Jumlah Terjual), total transaksi, dan total produk terjual.
"""

import csv
import io
from datetime import datetime

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

JUDUL = "Data Penjualan Local Juice"
SUBJUDUL = "UMKM Local Juice - Sistem Prediksi Bahan Baku Jus"
HEADER_TABEL = ["No.", "Tanggal", "Nama Produk", "Jumlah Terjual"]
HIJAU = "1E4B33"  # brand green aplikasi

FORMAT_DIDUKUNG = {
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "csv": "text/csv; charset=utf-8",
    "pdf": "application/pdf",
}


def nama_file(slug, ekstensi):
    """Contoh: data-penjualan_local-juice_2026-11_minggu-1.xlsx"""
    return f"data-penjualan_local-juice_{slug}.{ekstensi}"


def _baris(transaksi):
    """Ubah daftar Sale menjadi tuple (no, tanggal, nama_produk, jumlah)."""
    return [(i, s.tanggal, s.product.nama_jus, s.jumlah_terjual) for i, s in enumerate(transaksi, start=1)]


def _total(baris):
    return len(baris), sum(b[3] for b in baris)


def _dibuat_pada():
    return datetime.now().strftime("%d-%m-%Y %H:%M")


# ----------------------------------------------------------------
# Excel
# ----------------------------------------------------------------
def buat_xlsx(transaksi, periode):
    baris = _baris(transaksi)
    total_trx, total_qty = _total(baris)

    wb = Workbook()
    ws = wb.active
    ws.title = "Data Penjualan"

    tipis = Side(style="thin", color="D6D3D1")
    garis = Border(left=tipis, right=tipis, top=tipis, bottom=tipis)

    ws.merge_cells("A1:D1")
    ws["A1"] = JUDUL
    ws["A1"].font = Font(bold=True, size=16, color=HIJAU)
    ws.merge_cells("A2:D2")
    ws["A2"] = SUBJUDUL
    ws["A2"].font = Font(size=10, color="78716C")
    ws["A4"], ws["B4"] = "Periode", periode["label"]
    ws["A5"], ws["B5"] = "Dibuat pada", _dibuat_pada()
    for sel in ("A4", "A5"):
        ws[sel].font = Font(bold=True)

    baris_header = 7
    for j, teks in enumerate(HEADER_TABEL, start=1):
        sel = ws.cell(row=baris_header, column=j, value=teks)
        sel.font = Font(bold=True, color="FFFFFF")
        sel.fill = PatternFill("solid", fgColor=HIJAU)
        sel.alignment = Alignment(horizontal="center" if j != 3 else "left", vertical="center")
        sel.border = garis
    ws.row_dimensions[baris_header].height = 22

    r = baris_header
    for no, tanggal, produk, jumlah in baris:
        r += 1
        ws.cell(row=r, column=1, value=no).alignment = Alignment(horizontal="center")
        c_tgl = ws.cell(row=r, column=2, value=tanggal)
        c_tgl.number_format = "DD-MM-YYYY"
        c_tgl.alignment = Alignment(horizontal="center")
        ws.cell(row=r, column=3, value=produk)
        c_qty = ws.cell(row=r, column=4, value=jumlah)
        c_qty.number_format = "#,##0"
        c_qty.alignment = Alignment(horizontal="right")
        for j in range(1, 5):
            ws.cell(row=r, column=j).border = garis

    # Baris total
    r += 2
    ws.cell(row=r, column=3, value="Total Transaksi").font = Font(bold=True)
    c = ws.cell(row=r, column=4, value=total_trx)
    c.number_format = "#,##0"
    c.font = Font(bold=True)
    r += 1
    ws.cell(row=r, column=3, value="Total Produk Terjual").font = Font(bold=True)
    c = ws.cell(row=r, column=4, value=total_qty)
    c.number_format = "#,##0"
    c.font = Font(bold=True)
    for rr in (r - 1, r):
        for j in (3, 4):
            ws.cell(row=rr, column=j).fill = PatternFill("solid", fgColor="F5F5F4")
            ws.cell(row=rr, column=j).border = garis

    # Lebar kolom otomatis dari isi tabel (judul/periode di atas tabel diabaikan)
    lebar = {1: 6, 2: 14, 3: 22, 4: 16}
    for row in ws.iter_rows(min_row=baris_header):
        for sel in row:
            if sel.value is None:
                continue
            teks = sel.value.strftime("%d-%m-%Y") if hasattr(sel.value, "strftime") else str(sel.value)
            lebar[sel.column] = max(lebar[sel.column], len(teks) + 3)
    for kolom, w in lebar.items():
        ws.column_dimensions[get_column_letter(kolom)].width = min(w, 60)

    ws.freeze_panes = ws.cell(row=baris_header + 1, column=1)
    ws.page_setup.orientation = "portrait"
    ws.print_title_rows = f"{baris_header}:{baris_header}"

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


# ----------------------------------------------------------------
# CSV
# ----------------------------------------------------------------
def buat_csv(transaksi, periode):
    baris = _baris(transaksi)
    total_trx, total_qty = _total(baris)

    teks = io.StringIO()
    w = csv.writer(teks)
    w.writerow([JUDUL])
    w.writerow(["Periode", periode["label"]])
    w.writerow(["Dibuat pada", _dibuat_pada()])
    w.writerow([])
    w.writerow(HEADER_TABEL)
    for no, tanggal, produk, jumlah in baris:
        w.writerow([no, tanggal.strftime("%d-%m-%Y"), produk, jumlah])
    w.writerow([])
    w.writerow(["", "", "Total Transaksi", total_trx])
    w.writerow(["", "", "Total Produk Terjual", total_qty])

    # utf-8-sig (BOM) supaya Excel membaca karakter dengan benar
    buf = io.BytesIO(teks.getvalue().encode("utf-8-sig"))
    return buf


# ----------------------------------------------------------------
# PDF
# ----------------------------------------------------------------
def _footer_halaman(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#78716C"))
    canvas.drawString(2 * cm, 1.2 * cm, "Local Juice - Data Penjualan")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Halaman {doc.page}")
    canvas.restoreState()


def buat_pdf(transaksi, periode):
    baris = _baris(transaksi)
    total_trx, total_qty = _total(baris)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4, topMargin=1.8 * cm, bottomMargin=2 * cm, leftMargin=2 * cm, rightMargin=2 * cm,
        title=JUDUL, author="Local Juice",
    )
    styles = getSampleStyleSheet()
    judul = ParagraphStyle("Judul", parent=styles["Title"], textColor=colors.HexColor("#" + HIJAU), alignment=0, spaceAfter=2)
    sub = ParagraphStyle("Sub", parent=styles["Normal"], textColor=colors.HexColor("#78716C"), fontSize=9)

    story = [
        Paragraph(JUDUL, judul),
        Paragraph(SUBJUDUL, sub),
        Spacer(1, 12),
    ]

    meta = Table(
        [["Periode", ":", periode["label"]], ["Dibuat pada", ":", _dibuat_pada()],
         ["Total transaksi", ":", f"{total_trx:,}".replace(",", ".")],
         ["Total produk terjual", ":", f"{total_qty:,}".replace(",", ".")]],
        colWidths=[3.6 * cm, 0.5 * cm, 12 * cm],
    )
    meta.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2), ("TOPPADDING", (0, 0), (-1, -1), 2),
    ]))
    story += [meta, Spacer(1, 14)]

    data = [HEADER_TABEL]
    for no, tanggal, produk, jumlah in baris:
        data.append([str(no), tanggal.strftime("%d-%m-%Y"), produk, f"{jumlah:,}".replace(",", ".")])
    if not baris:
        data.append(["", "", "Tidak ada transaksi pada periode ini", ""])
    data.append(["", "", "Total Transaksi", f"{total_trx:,}".replace(",", ".")])
    data.append(["", "", "Total Produk Terjual", f"{total_qty:,}".replace(",", ".")])

    tabel = Table(data, colWidths=[1.4 * cm, 3 * cm, 9 * cm, 3.6 * cm], repeatRows=1)
    tabel.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#" + HIJAU)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ALIGN", (0, 0), (1, -1), "CENTER"),
        ("ALIGN", (3, 0), (3, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -3), 0.4, colors.HexColor("#E7E5E4")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -3), [colors.white, colors.HexColor("#FAFAF9")]),
        ("BACKGROUND", (0, -2), (-1, -1), colors.HexColor("#F5F5F4")),
        ("FONTNAME", (0, -2), (-1, -1), "Helvetica-Bold"),
        ("ALIGN", (2, -2), (2, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(tabel)

    doc.build(story, onFirstPage=_footer_halaman, onLaterPages=_footer_halaman)
    buf.seek(0)
    return buf


BUILDER = {"xlsx": buat_xlsx, "csv": buat_csv, "pdf": buat_pdf}
