from datetime import datetime
from app.extensions import db


class ModelTraining(db.Model):
    """
    Tabel model_training - menyimpan riwayat training Random Forest:
    parameter yang dipakai, hasil evaluasi, dan lokasi file model tersimpan.
    """
    __tablename__ = "model_training"

    id = db.Column(db.Integer, primary_key=True)

    # Hyperparameter (bisa diubah dari halaman admin - Tahap 9)
    n_estimators = db.Column(db.Integer, nullable=False, default=100)
    max_depth = db.Column(db.Integer, nullable=True)
    random_state = db.Column(db.Integer, nullable=False, default=42)
    min_samples_split = db.Column(db.Integer, nullable=False, default=2)
    min_samples_leaf = db.Column(db.Integer, nullable=False, default=1)

    # Hasil evaluasi (Tahap 11)
    mae = db.Column(db.Numeric(12, 4), nullable=True)
    rmse = db.Column(db.Numeric(12, 4), nullable=True)
    r2_score = db.Column(db.Numeric(6, 4), nullable=True)

    model_path = db.Column(db.String(255), nullable=True)   # lokasi file .joblib
    is_active = db.Column(db.Boolean, default=False)         # model yang dipakai untuk prediksi
    trained_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Disimpan sebagai JSON text, dipakai untuk halaman Evaluasi Model (Tahap 11):
    # grafik Actual vs Prediction, Scatter Plot, dan Feature Importance
    feature_importance = db.Column(db.Text, nullable=True)
    actual_vs_pred = db.Column(db.Text, nullable=True)

    predictions = db.relationship("Prediction", backref="model_training", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<ModelTraining id={self.id} r2={self.r2_score}>"
