"""
Sales Period Service
======================
Logika pengelompokan Data Penjualan: Tahun -> Bulan -> Minggu.

Aturan minggu (konsisten di seluruh aplikasi, termasuk export):
    Minggu 1 = tanggal 1-7, Minggu 2 = 8-14, Minggu 3 = 15-21,
    Minggu 4 = 22-28, Minggu 5 = 29 s/d akhir bulan (jika ada).
Minggu TIDAK pernah melewati batas bulan.
"""

import calendar
from datetime import date

from sqlalchemy import func, extract

from app.extensions import db
from app.models import Sale, Product

NAMA_BULAN = [
    "", "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]
NAMA_BULAN_SINGKAT = ["", "Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]


# ----------------------------------------------------------------
# Helper tanggal / minggu
# ----------------------------------------------------------------
def minggu_dari_tanggal(tanggal):
    """Nomor minggu (1-5) dari sebuah tanggal, berdasarkan aturan 1-7, 8-14, ..."""
    return (tanggal.day - 1) // 7 + 1


def rentang_minggu(tahun, bulan, minggu):
    """Return (tanggal_awal, tanggal_akhir) untuk minggu tertentu. ValueError jika minggu tidak ada."""
    hari_terakhir = calendar.monthrange(tahun, bulan)[1]
    awal = (minggu - 1) * 7 + 1
    if minggu < 1 or awal > hari_terakhir:
        raise ValueError("Minggu tidak tersedia pada bulan tersebut")
    akhir = min(minggu * 7, hari_terakhir)
    return date(tahun, bulan, awal), date(tahun, bulan, akhir)


def daftar_minggu(tahun, bulan):
    """Daftar minggu pada bulan tersebut: [{'nomor', 'awal', 'akhir'}, ...]."""
    hari_terakhir = calendar.monthrange(tahun, bulan)[1]
    jumlah_minggu = (hari_terakhir - 1) // 7 + 1
    hasil = []
    for n in range(1, jumlah_minggu + 1):
        awal, akhir = rentang_minggu(tahun, bulan, n)
        hasil.append({"nomor": n, "awal": awal, "akhir": akhir})
    return hasil


def label_rentang(awal, akhir):
    """'1-7 November' atau '29-30 November' (tidak pernah lintas bulan)."""
    nama = NAMA_BULAN[awal.month]
    if awal == akhir:
        return f"{awal.day} {nama}"
    return f"{awal.day}–{akhir.day} {nama}"


# ----------------------------------------------------------------
# Query ringkasan
# ----------------------------------------------------------------
def tahun_tersedia():
    """Daftar tahun yang punya data penjualan (urut naik)."""
    rows = db.session.query(extract("year", Sale.tanggal)).distinct().all()
    return sorted(int(r[0]) for r in rows if r[0] is not None)


def bulan_terakhir_ada_data():
    """(tahun, bulan) dari transaksi paling baru, atau None jika belum ada data."""
    tgl = db.session.query(func.max(Sale.tanggal)).scalar()
    return (tgl.year, tgl.month) if tgl else None


def ringkasan_bulan_per_tahun(tahun):
    """
    {bulan: {'transaksi': n, 'terjual': n}} untuk seluruh bulan pada satu tahun.
    Satu query saja (dipakai untuk badge navigasi bulan + grafik bulanan).
    """
    bulan_expr = extract("month", Sale.tanggal)
    rows = (
        db.session.query(
            bulan_expr.label("bulan"),
            func.count(Sale.id),
            func.coalesce(func.sum(Sale.jumlah_terjual), 0),
        )
        .filter(extract("year", Sale.tanggal) == tahun)
        .group_by(bulan_expr)
        .all()
    )
    return {int(b): {"transaksi": int(n), "terjual": int(t)} for b, n, t in rows}


def ringkasan_minggu_dalam_bulan(tahun, bulan):
    """
    Daftar minggu pada bulan tersebut beserta jumlah transaksi dan total produk terjual.
    Satu query (group by tanggal), pengelompokan minggu dihitung di Python.
    """
    minggu_list = daftar_minggu(tahun, bulan)
    awal_bulan = minggu_list[0]["awal"]
    akhir_bulan = minggu_list[-1]["akhir"]

    rows = (
        db.session.query(
            Sale.tanggal,
            func.count(Sale.id),
            func.coalesce(func.sum(Sale.jumlah_terjual), 0),
        )
        .filter(Sale.tanggal >= awal_bulan, Sale.tanggal <= akhir_bulan)
        .group_by(Sale.tanggal)
        .all()
    )

    total = {m["nomor"]: {"transaksi": 0, "terjual": 0} for m in minggu_list}
    for tgl, n, t in rows:
        total[minggu_dari_tanggal(tgl)]["transaksi"] += int(n)
        total[minggu_dari_tanggal(tgl)]["terjual"] += int(t)

    for m in minggu_list:
        m["transaksi"] = total[m["nomor"]]["transaksi"]
        m["terjual"] = total[m["nomor"]]["terjual"]
        m["label"] = label_rentang(m["awal"], m["akhir"])
    return minggu_list


def statistik_global():
    """Total transaksi dan total produk terjual untuk seluruh data."""
    n, t = db.session.query(func.count(Sale.id), func.coalesce(func.sum(Sale.jumlah_terjual), 0)).one()
    return int(n), int(t)


def transaksi_periode(awal, akhir):
    """
    Daftar transaksi pada rentang tanggal, urut tanggal lalu nama produk.
    awal/akhir = None berarti tanpa batas (seluruh data).
    """
    q = db.session.query(Sale).join(Product, Sale.product_id == Product.id)
    if awal is not None:
        q = q.filter(Sale.tanggal >= awal)
    if akhir is not None:
        q = q.filter(Sale.tanggal <= akhir)
    return q.order_by(Sale.tanggal, Product.nama_jus, Sale.id).all()


# ----------------------------------------------------------------
# Periode untuk export
# ----------------------------------------------------------------
def _int_atau_error(nilai, nama, minimum, maksimum):
    try:
        angka = int(nilai)
    except (TypeError, ValueError):
        raise ValueError(f"{nama} tidak valid")
    if not (minimum <= angka <= maksimum):
        raise ValueError(f"{nama} tidak valid")
    return angka


def _parse_tanggal_iso(teks, nama):
    try:
        return date.fromisoformat((teks or "").strip())
    except ValueError:
        raise ValueError(f"{nama} tidak valid")


def resolve_periode(args):
    """
    Terjemahkan pilihan periode export (dict/args) menjadi:
        {'awal': date|None, 'akhir': date|None, 'label': str, 'slug': str}
    awal/akhir = None artinya seluruh data. Raise ValueError jika input tidak valid.
    """
    jenis = (args.get("periode") or "semua").strip()

    if jenis == "semua":
        return {"awal": None, "akhir": None, "label": "Seluruh Data", "slug": "semua-data"}

    if jenis == "tahun":
        tahun = _int_atau_error(args.get("tahun"), "Tahun", 1900, 2200)
        return {
            "awal": date(tahun, 1, 1), "akhir": date(tahun, 12, 31),
            "label": f"Tahun {tahun}", "slug": f"{tahun}",
        }

    if jenis == "bulan":
        tahun = _int_atau_error(args.get("tahun"), "Tahun", 1900, 2200)
        bulan = _int_atau_error(args.get("bulan"), "Bulan", 1, 12)
        akhir = date(tahun, bulan, calendar.monthrange(tahun, bulan)[1])
        return {
            "awal": date(tahun, bulan, 1), "akhir": akhir,
            "label": f"{NAMA_BULAN[bulan]} {tahun}", "slug": f"{tahun}-{bulan:02d}",
        }

    if jenis == "minggu":
        tahun = _int_atau_error(args.get("tahun"), "Tahun", 1900, 2200)
        bulan = _int_atau_error(args.get("bulan"), "Bulan", 1, 12)
        minggu = _int_atau_error(args.get("minggu"), "Minggu", 1, 5)
        awal, akhir = rentang_minggu(tahun, bulan, minggu)
        return {
            "awal": awal, "akhir": akhir,
            "label": f"Minggu {minggu} {NAMA_BULAN[bulan]} {tahun} ({label_rentang(awal, akhir)})",
            "slug": f"{tahun}-{bulan:02d}_minggu-{minggu}",
        }

    if jenis == "rentang":
        awal = _parse_tanggal_iso(args.get("dari"), "Tanggal mulai")
        akhir = _parse_tanggal_iso(args.get("sampai"), "Tanggal akhir")
        if akhir < awal:
            raise ValueError("Tanggal akhir tidak boleh lebih awal dari tanggal mulai")
        return {
            "awal": awal, "akhir": akhir,
            "label": f"{awal.strftime('%d-%m-%Y')} s/d {akhir.strftime('%d-%m-%Y')}",
            "slug": f"{awal.isoformat()}_sd_{akhir.isoformat()}",
        }

    raise ValueError("Jenis periode tidak dikenal")
