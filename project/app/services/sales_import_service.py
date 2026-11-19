"""
Sales Import Service
======================
Membaca file penjualan (.xlsx, .xls, .csv, .docx), memvalidasi tiap baris,
mencocokkan nama produk, dan mendeteksi duplikat - SEBELUM disimpan ke database.

Format kolom (header tidak case-sensitive, beberapa alias diterima):
    Tanggal | Nama Produk | Jumlah Terjual

Dipisah dari import_service.py (modul "Import Dataset") supaya perilaku modul
lama tidak berubah. Pembacaan CSV/Excel di sini sengaja mengembalikan sel
mentah (bukan DataFrame) agar header bisa dideteksi walau file diawali judul
laporan (mis. hasil export aplikasi ini sendiri).
"""

import csv
import io
import re
from datetime import date, datetime

import pandas as pd

EXT_DIDUKUNG = {"xlsx", "xls", "csv", "docx"}

ALIAS_KOLOM = {
    "tanggal": {"tanggal", "tgl", "date", "tanggal transaksi", "tanggal penjualan"},
    "produk": {"produk", "nama produk", "nama jus", "jus", "product", "nama_produk", "produk jus"},
    "jumlah": {"jumlah terjual", "jumlah", "qty", "terjual", "jumlah_terjual", "quantity", "total terjual"},
}

FORMAT_TANGGAL = ["%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d", "%d.%m.%Y", "%Y/%m/%d", "%d-%m-%y", "%d/%m/%y"]


class SalesImportError(ValueError):
    """Error yang pesannya aman ditampilkan langsung ke pengguna."""


# ----------------------------------------------------------------
# Normalisasi
# ----------------------------------------------------------------
def normalisasi_nama(teks):
    """Huruf kecil + rapikan spasi, dipakai untuk mencocokkan nama produk."""
    return re.sub(r"\s+", " ", str(teks or "")).strip().lower()


def _kosong(nilai):
    if nilai is None:
        return True
    try:
        if pd.isna(nilai):
            return True
    except (TypeError, ValueError):
        pass
    return str(nilai).strip() == ""


def _ke_teks(nilai):
    return "" if _kosong(nilai) else str(nilai).strip()


def _kolom_dari_header(sel):
    """Petakan teks header ke 'tanggal' / 'produk' / 'jumlah', atau None."""
    kunci = re.sub(r"\s+", " ", _ke_teks(sel).replace("_", " ")).strip().lower()
    kunci_asli = _ke_teks(sel).strip().lower()
    for nama, alias in ALIAS_KOLOM.items():
        if kunci in alias or kunci_asli in alias:
            return nama
    return None


# ----------------------------------------------------------------
# Pembaca file -> daftar baris (list of list)
# ----------------------------------------------------------------
def _baris_csv(filepath):
    with open(filepath, "rb") as f:
        mentah = f.read()
    for encoding in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            teks = mentah.decode(encoding)
            break
        except UnicodeDecodeError:
            continue
    contoh = teks[:4096]
    try:
        dialect = csv.Sniffer().sniff(contoh, delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    return [list(r) for r in csv.reader(io.StringIO(teks), dialect)]


def _baris_excel(filepath):
    try:
        sheets = pd.read_excel(filepath, header=None, dtype=object, sheet_name=None)
        # Pakai sheet pertama yang punya header penjualan (data tidak harus di sheet pertama)
        semua = [df.values.tolist() for df in sheets.values()]
        for baris in semua:
            if _cari_header(baris) is not None:
                return baris
        return semua[0] if semua else []
    except ImportError as e:
        raise SalesImportError(f"Pustaka pembaca Excel belum terpasang ({e}). Jalankan: pip install -r requirements.txt")
    except Exception as e:
        raise SalesImportError(f"File Excel tidak dapat dibaca ({e}). Pastikan file tidak rusak/terproteksi password.")


def _baris_docx(filepath):
    """Ambil baris dari SEMUA tabel Word yang punya header kolom penjualan (tabel lain diabaikan)."""
    try:
        from docx import Document
    except ImportError:
        raise SalesImportError("Pustaka python-docx belum terpasang. Jalankan: pip install -r requirements.txt")

    try:
        dokumen = Document(filepath)
    except Exception as e:
        raise SalesImportError(f"File Word tidak dapat dibaca ({e}). Pastikan formatnya .docx yang valid.")

    hasil = []
    ada_tabel_cocok = False
    for tabel in dokumen.tables:
        baris_tabel = [[sel.text.strip() for sel in row.cells] for row in tabel.rows]
        if not baris_tabel:
            continue
        if _cari_header(baris_tabel) is None:
            continue  # bukan tabel penjualan
        ada_tabel_cocok = True
        hasil.extend(baris_tabel)

    if not ada_tabel_cocok:
        raise SalesImportError(
            "Tidak ada tabel penjualan di dokumen Word. Tabel harus memiliki kolom: "
            "Tanggal, Nama Produk, Jumlah Terjual."
        )
    return hasil


def _baca_baris_mentah(filepath):
    ext = filepath.rsplit(".", 1)[-1].lower()
    if ext == "csv":
        return _baris_csv(filepath)
    if ext in ("xlsx", "xls"):
        return _baris_excel(filepath)
    if ext == "docx":
        return _baris_docx(filepath)
    raise SalesImportError("Format file tidak didukung. Gunakan .xlsx, .xls, .csv, atau .docx")


# ----------------------------------------------------------------
# Deteksi header & ekstraksi baris data
# ----------------------------------------------------------------
def _cari_header(baris, batas=30):
    """Cari baris header (3 kolom wajib ada). Return (index_baris, {kolom: index_kolom}) atau None."""
    for i, row in enumerate(baris[:batas]):
        peta = {}
        for j, sel in enumerate(row):
            nama = _kolom_dari_header(sel)
            if nama and nama not in peta:
                peta[nama] = j
        if len(peta) == 3:
            return i, peta
    return None


def baca_penjualan(filepath):
    """
    Baca file dan kembalikan baris mentah:
        [{'no': nomor_baris_data, 'tanggal': raw, 'produk': raw, 'jumlah': raw}, ...]
    Raise SalesImportError bila file tidak bisa dibaca / header tidak ditemukan / kosong.
    """
    baris = _baca_baris_mentah(filepath)
    header = _cari_header(baris)
    if header is None:
        raise SalesImportError(
            "Kolom wajib tidak ditemukan. Pastikan ada header: Tanggal, Nama Produk, Jumlah Terjual."
        )
    idx_header, peta = header

    hasil = []
    for row in baris[idx_header + 1:]:
        def ambil(nama):
            j = peta[nama]
            return row[j] if j < len(row) else None

        tanggal, produk, jumlah = ambil("tanggal"), ambil("produk"), ambil("jumlah")
        if _kosong(tanggal) and _kosong(produk) and _kosong(jumlah):
            continue  # baris kosong

        # Baris penutup (mis. "TOTAL ...") pada file hasil export: berhenti membaca
        if _kosong(tanggal) and re.match(r"^\s*total", " ".join(_ke_teks(s) for s in row), re.I):
            break
        # Baris header yang berulang (tabel Word yang terpecah antar halaman)
        if _kolom_dari_header(tanggal) == "tanggal" and _kolom_dari_header(produk) == "produk":
            continue

        hasil.append({"no": len(hasil) + 1, "tanggal": tanggal, "produk": produk, "jumlah": jumlah})

    if not hasil:
        raise SalesImportError("File tidak berisi data penjualan.")
    return hasil


# ----------------------------------------------------------------
# Parsing nilai
# ----------------------------------------------------------------
def parse_tanggal(nilai):
    """Return date, atau raise ValueError dengan pesan yang jelas."""
    if _kosong(nilai):
        raise ValueError("Tanggal wajib diisi")
    if isinstance(nilai, datetime):
        return nilai.date()
    if isinstance(nilai, date):
        return nilai
    if isinstance(nilai, pd.Timestamp):
        return nilai.date()
    if isinstance(nilai, (int, float)) and not isinstance(nilai, bool):
        # Nomor seri tanggal Excel (mis. 46327) -> tanggal
        if 20000 <= float(nilai) <= 80000:
            return (pd.Timestamp("1899-12-30") + pd.Timedelta(days=float(nilai))).date()
        raise ValueError("Format tanggal tidak valid")

    teks = str(nilai).strip()
    teks_tanggal = teks.split(" ")[0] if re.match(r"^\d{4}-\d{2}-\d{2} \d", teks) else teks
    for fmt in FORMAT_TANGGAL:
        try:
            hasil = datetime.strptime(teks_tanggal, fmt).date()
            if hasil.year < 1990 or hasil.year > 2100:
                raise ValueError("Tahun tanggal di luar rentang wajar")
            return hasil
        except ValueError as e:
            if "rentang wajar" in str(e):
                raise
            continue
    raise ValueError(f"Format tanggal tidak valid ('{teks}'), gunakan DD-MM-YYYY")


def parse_jumlah(nilai, boleh_nol=False):
    """Return int positif (atau 0 jika boleh_nol=True), atau raise ValueError."""
    if _kosong(nilai):
        raise ValueError("Jumlah terjual wajib diisi")
    if isinstance(nilai, bool):
        raise ValueError("Jumlah terjual harus berupa bilangan bulat positif")

    if isinstance(nilai, (int,)) or (hasattr(nilai, "dtype") and float(nilai) == int(nilai)):
        angka = int(nilai)
    elif isinstance(nilai, float):
        if not nilai.is_integer():
            raise ValueError("Jumlah terjual harus berupa bilangan bulat positif")
        angka = int(nilai)
    else:
        teks = str(nilai).strip()
        if re.fullmatch(r"-?\d+([.,]0+)?", teks):
            angka = int(re.split(r"[.,]", teks)[0])
        else:
            raise ValueError(f"Jumlah terjual harus berupa bilangan bulat positif ('{teks}')")

    if angka < 0:
        raise ValueError("Jumlah terjual tidak boleh negatif")
    if angka == 0 and not boleh_nol:
        raise ValueError("Jumlah terjual harus lebih dari 0")
    return angka


# ----------------------------------------------------------------
# Evaluasi (validasi + pencocokan produk + duplikat)
# ----------------------------------------------------------------
STATUS_VALID = "valid"
STATUS_DUPLIKAT = "duplikat"
STATUS_INVALID = "invalid"


def evaluasi_baris(baris_mentah, produk_db, pemetaan, kunci_ada):
    """
    Validasi semua baris.

    baris_mentah : keluaran baca_penjualan()
    produk_db    : {nama_ternormalisasi: (product_id, nama_asli)} dari tabel Produk Jus
    pemetaan     : {nama_ternormalisasi_di_file: product_id} pilihan pengguna untuk produk yang tidak cocok
    kunci_ada    : set (tanggal, product_id) yang SUDAH ada di database

    Return list dict: no, tanggal, produk_file, produk_nama, product_id, jumlah, status, error
    Baris pertama dari kombinasi (tanggal, produk) yang sama di dalam file tetap valid;
    kemunculan berikutnya, atau yang sudah ada di database, ditandai duplikat.
    Transaksi tidak pernah digabung otomatis.
    """
    id_ke_nama = {pid: nama for pid, nama in produk_db.values()}
    terlihat = set()
    hasil = []

    for r in baris_mentah:
        item = {
            "no": r["no"], "tanggal": None, "produk_file": _ke_teks(r["produk"]),
            "produk_nama": None, "product_id": None, "jumlah": None,
            "status": STATUS_INVALID, "error": None, "alasan_duplikat": None,
            "tanggal_raw": _ke_teks(r["tanggal"]), "jumlah_raw": _ke_teks(r["jumlah"]),
        }
        errors = []

        try:
            item["tanggal"] = parse_tanggal(r["tanggal"])
        except ValueError as e:
            errors.append(str(e))

        nama_norm = normalisasi_nama(r["produk"])
        if not nama_norm:
            errors.append("Nama produk wajib diisi")
        else:
            if nama_norm in produk_db:
                item["product_id"] = produk_db[nama_norm][0]
            elif pemetaan.get(nama_norm):
                item["product_id"] = pemetaan[nama_norm]
            if item["product_id"] is None:
                errors.append(f"Produk '{item['produk_file']}' tidak ditemukan di Produk Jus")
            else:
                item["produk_nama"] = id_ke_nama.get(item["product_id"])

        try:
            item["jumlah"] = parse_jumlah(r["jumlah"])
        except ValueError as e:
            errors.append(str(e))

        if errors:
            item["error"] = "; ".join(errors)
        else:
            kunci = (item["tanggal"], item["product_id"])
            if kunci in kunci_ada:
                item["status"] = STATUS_DUPLIKAT
                item["alasan_duplikat"] = "Sudah ada di database"
            elif kunci in terlihat:
                item["status"] = STATUS_DUPLIKAT
                item["alasan_duplikat"] = "Muncul lebih dari sekali di file"
            else:
                item["status"] = STATUS_VALID
            terlihat.add(kunci)

        hasil.append(item)
    return hasil


def produk_tidak_dikenal(baris_mentah, produk_db):
    """
    Daftar nama produk di file yang tidak cocok dengan Produk Jus, untuk form pemetaan.
    Return list [(nama_ternormalisasi, nama_tampil, jumlah_baris)] urut kemunculan.
    """
    hitung, tampil = {}, {}
    for r in baris_mentah:
        norm = normalisasi_nama(r["produk"])
        if norm and norm not in produk_db:
            hitung[norm] = hitung.get(norm, 0) + 1
            tampil.setdefault(norm, _ke_teks(r["produk"]))
    return [(k, tampil[k], hitung[k]) for k in hitung]


def hitung_ringkasan(hasil):
    return {
        "total": len(hasil),
        "valid": sum(1 for r in hasil if r["status"] == STATUS_VALID),
        "duplikat": sum(1 for r in hasil if r["status"] == STATUS_DUPLIKAT),
        "invalid": sum(1 for r in hasil if r["status"] == STATUS_INVALID),
    }
