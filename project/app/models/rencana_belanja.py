from datetime import datetime
from app.extensions import db


class RencanaBelanja(db.Model):
    """
    Tabel rencana_belanja - 1 rencana belanja buah yang dibuat pemilik untuk beberapa hari ke depan.
    Disimpan supaya nanti bisa dibandingkan dengan catatan waste (apakah belanja sesuai rencana
    mengurangi buah yang terbuang).
    """
    __tablename__ = "rencana_belanja"

    id = db.Column(db.Integer, primary_key=True)
    dibuat_pada = db.Column(db.DateTime, nullable=False, default=datetime.now)
    tanggal_mulai = db.Column(db.Date, nullable=False)     # hari buka pertama setelah hari dibuat
    tanggal_selesai = db.Column(db.Date, nullable=False)   # hari terakhir periode (inklusif)
    periode_hari = db.Column(db.Integer, nullable=False)   # 3 / 7 / 14 (hari kalender)
    jumlah_hari_buka = db.Column(db.Integer, nullable=False)
    model_training_id = db.Column(db.Integer, db.ForeignKey("model_training.id", ondelete="SET NULL"), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    # JSON: [{"nama_jus": ..., "total_cup": ...}] - tebakan penjualan per produk selama periode
    rincian_produk = db.Column(db.Text, nullable=True)
    # JSON: daftar teks peringatan (produk tanpa resep, produk belum dikenal model, dst)
    peringatan = db.Column(db.Text, nullable=True)
    # Diisi saat pemilik menekan "Sudah Dibeli" (stok bertambah sesuai jumlah_dibeli tiap buah)
    dibeli_pada = db.Column(db.DateTime, nullable=True)

    user = db.relationship("User")
    model_training = db.relationship("ModelTraining")
    details = db.relationship("RencanaBelanjaDetail", backref="rencana", cascade="all, delete-orphan",
                              order_by="RencanaBelanjaDetail.nama_buah")

    def __repr__(self):
        return f"<RencanaBelanja {self.tanggal_mulai} {self.periode_hari} hari>"


class RencanaBelanjaDetail(db.Model):
    """Tabel rencana_belanja_detail - 1 baris per bahan baku dalam 1 rencana belanja (satuan stok)."""
    __tablename__ = "rencana_belanja_detail"

    id = db.Column(db.Integer, primary_key=True)
    rencana_id = db.Column(db.Integer, db.ForeignKey("rencana_belanja.id", ondelete="CASCADE"), nullable=False)
    raw_material_id = db.Column(db.Integer, db.ForeignKey("raw_materials.id", ondelete="SET NULL"), nullable=True)
    nama_buah = db.Column(db.String(100), nullable=False)  # salinan, tetap terbaca walau bahan dihapus
    satuan = db.Column(db.String(20), nullable=False)      # satuan stok

    kebutuhan = db.Column(db.Numeric(14, 4), nullable=True)  # None kalau konversi satuan belum diatur
    stok = db.Column(db.Numeric(14, 4), nullable=False, default=0)
    beli = db.Column(db.Numeric(14, 4), nullable=True)       # max(kebutuhan - stok, 0); None kalau kebutuhan None
    jumlah_dibeli = db.Column(db.Numeric(14, 4), nullable=True)  # yang benar-benar dibeli (diisi saat "Sudah Dibeli")

    dihitung_sampai = db.Column(db.Date, nullable=False)    # dibatasi masa simpan buah
    beli_lagi_tanggal = db.Column(db.Date, nullable=True)   # diisi kalau masa simpan < periode
    catatan = db.Column(db.String(255), nullable=True)

    def __repr__(self):
        return f"<RencanaBelanjaDetail {self.nama_buah} beli={self.beli}>"
