"""
Waste Service
===============
Pemilik cukup mencatat berapa buah yang DIBUANG. Buah yang TERPAKAI tidak perlu diisi,
karena sudah bisa dihitung dari penjualan x takaran resep.

Persentase waste bulanan, per buah:
    waste % = dibuang / (dibuang + terpakai) x 100
    - dibuang  : total catatan buah dibuang pada bulan itu
    - terpakai : total pemakaian buah menurut penjualan bulan itu x resep
Angka bulanan gabungan = rata-rata waste % dari semua buah yang dipakai atau dibuang bulan itu.
Hanya bulan yang punya catatan buah dibuang yang ditampilkan, karena bulan tanpa catatan
tidak bisa dibedakan antara "tidak ada yang dibuang" dan "belum mencatat".
"""

import calendar
from datetime import date
from decimal import Decimal

from sqlalchemy import func, extract

from app.extensions import db
from app.models import Sale, Recipe, RawMaterial, Waste
from app.services.satuan_service import ke_satuan_stok, normalisasi_satuan

PRESISI = Decimal("0.0001")
NAMA_BULAN = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


def pemakaian_dari_penjualan(tgl_awal, tgl_akhir):
    """
    Pemakaian tiap bahan (satuan stok) menurut penjualan pada rentang tanggal (inklusif).
    Return dict {raw_material_id: Decimal}. Baris resep yang konversinya belum diatur dilewati.
    """
    terjual = (
        db.session.query(Sale.product_id, func.sum(Sale.jumlah_terjual))
        .filter(Sale.tanggal >= tgl_awal, Sale.tanggal <= tgl_akhir)
        .group_by(Sale.product_id)
        .all()
    )
    hasil = {}
    for product_id, jumlah in terjual:
        if not jumlah:
            continue
        resep = Recipe.query.filter_by(product_id=product_id).first()
        if not resep:
            continue
        for detail in resep.details:
            pakai = ke_satuan_stok(detail.raw_material,
                                   Decimal(str(detail.jumlah_dibutuhkan)) * Decimal(int(jumlah)), detail.satuan)
            if pakai is not None:
                hasil[detail.raw_material_id] = hasil.get(detail.raw_material_id, Decimal("0")) + pakai
    return hasil


def isi_otomatis(item):
    """Isi buah_terpakai (pemakaian hari itu dari penjualan) dan persentase harian sebuah catatan Waste."""
    pakai = pemakaian_dari_penjualan(item.tanggal, item.tanggal).get(item.raw_material_id, Decimal("0"))
    item.sisa_buah = 0
    item.buah_terpakai = pakai.quantize(Decimal("0.01"))
    item.hitung_waste()


def kurangi_stok(item):
    """Buah dibuang -> stok bahan berkurang. Stok boleh minus (tanda stok di sistem perlu dicek)."""
    bahan = RawMaterial.query.get(item.raw_material_id)
    bahan.stok_saat_ini = (Decimal(str(bahan.stok_saat_ini)) - Decimal(str(item.buah_busuk))).quantize(PRESISI)
    item.stok_terpotong = True
    return bahan


def kembalikan_stok(item):
    """Kebalikan kurangi_stok(), hanya untuk catatan yang memang pernah mengurangi stok."""
    if not item.stok_terpotong:
        return
    bahan = RawMaterial.query.get(item.raw_material_id)
    if bahan:
        bahan.stok_saat_ini = (Decimal(str(bahan.stok_saat_ini)) + Decimal(str(item.buah_busuk))).quantize(PRESISI)
    item.stok_terpotong = False


def _bulan_dengan_catatan():
    """[(tahun, bulan)] yang punya catatan buah dibuang, urut lama -> baru."""
    tahun = extract("year", Waste.tanggal)
    bulan = extract("month", Waste.tanggal)
    baris = db.session.query(tahun, bulan).group_by(tahun, bulan).order_by(tahun, bulan).all()
    return [(int(t), int(b)) for t, b in baris]


def ringkasan_bulan(tahun, bulan):
    """
    Rincian 1 bulan, per buah: [{nama_buah, satuan, dibuang, terpakai, persen}] + rata-rata persen.
    Buah yang tidak dipakai dan tidak dibuang bulan itu tidak ditampilkan.
    """
    awal = date(tahun, bulan, 1)
    akhir = date(tahun, bulan, calendar.monthrange(tahun, bulan)[1])

    dibuang = dict(
        db.session.query(Waste.raw_material_id, func.sum(Waste.buah_busuk))
        .filter(Waste.tanggal >= awal, Waste.tanggal <= akhir)
        .group_by(Waste.raw_material_id)
        .all()
    )
    terpakai = pemakaian_dari_penjualan(awal, akhir)

    baris = []
    for bahan in RawMaterial.query.order_by(RawMaterial.nama_buah).all():
        d = float(dibuang.get(bahan.id) or 0)
        t = float(terpakai.get(bahan.id) or 0)
        if d <= 0 and t <= 0:
            continue
        baris.append({
            "nama_buah": bahan.nama_buah,
            "satuan": normalisasi_satuan(bahan.satuan),
            "dibuang": round(d, 2),
            "terpakai": round(t, 2),
            "persen": round(d / (d + t) * 100, 1),
        })

    rata_rata = round(sum(b["persen"] for b in baris) / len(baris), 1) if baris else None
    return {"label": f"{NAMA_BULAN[bulan]} {tahun}", "tahun": tahun, "bulan": bulan,
            "baris": baris, "rata_rata": rata_rata}


def ringkasan_bulanan(limit_bulan=6):
    """Ringkasan beberapa bulan terakhir yang punya catatan buah dibuang (urut lama -> baru)."""
    return [ringkasan_bulan(t, b) for t, b in _bulan_dengan_catatan()[-limit_bulan:]]


def data_grafik(limit_bulan=6):
    """Format siap Chart.js: {"labels": [...], "data": [...]} (rata-rata waste % per bulan)."""
    bulanan = ringkasan_bulanan(limit_bulan)
    return {"labels": [r["label"] for r in bulanan], "data": [r["rata_rata"] or 0 for r in bulanan]}
