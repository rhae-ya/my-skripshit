from datetime import datetime
from app.extensions import db


class Prediction(db.Model):
    """Tabel predictions - hasil prediksi jumlah penjualan per produk/bulan/tahun."""
    __tablename__ = "predictions"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    model_training_id = db.Column(db.Integer, db.ForeignKey("model_training.id"), nullable=True)

    bulan = db.Column(db.Integer, nullable=False)  # 1-12
    tahun = db.Column(db.Integer, nullable=False)
    hasil_prediksi = db.Column(db.Numeric(12, 2), nullable=False)  # prediksi jumlah terjual

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<Prediction product_id={self.product_id} {self.bulan}/{self.tahun} -> {self.hasil_prediksi}>"
