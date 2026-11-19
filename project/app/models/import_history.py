from datetime import datetime
from app.extensions import db


class ImportHistory(db.Model):
    """
    Tabel import_history - riwayat import data penjualan dari halaman Data Penjualan.
    Hanya mencatat proses import; datanya sendiri tetap disimpan di tabel `sales`.
    """
    __tablename__ = "import_history"

    id = db.Column(db.Integer, primary_key=True)
    nama_file = db.Column(db.String(255), nullable=False)
    waktu_import = db.Column(db.DateTime, nullable=False, default=datetime.now)
    jumlah_berhasil = db.Column(db.Integer, nullable=False, default=0)
    jumlah_gagal = db.Column(db.Integer, nullable=False, default=0)       # baris tidak valid
    jumlah_duplikat = db.Column(db.Integer, nullable=False, default=0)    # baris duplikat yang dilewati
    status = db.Column(db.String(20), nullable=False, default="Berhasil")  # Berhasil / Sebagian / Dibatalkan / Gagal
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    user = db.relationship("User")

    def __repr__(self):
        return f"<ImportHistory {self.nama_file} {self.status}>"
