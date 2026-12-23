from flask_wtf import FlaskForm
from wtforms import IntegerField, SubmitField
from wtforms.validators import DataRequired, InputRequired, NumberRange, Optional

# Parameter yang dipakai bila tidak diubah. Karyawan selalu melatih dengan nilai ini;
# hanya Pemilik yang bisa mengubahnya lewat "Pengaturan lanjutan".
PARAMETER_BAWAAN = {
    "n_estimators": 100,
    "max_depth": None,         # tanpa batas
    "random_state": 42,
    "min_samples_split": 2,
    "min_samples_leaf": 40,    # hasil uji coba: 1 membuat model menghafal data latih, 40 memberi MAE terkecil
}


class TrainingForm(FlaskForm):
    n_estimators = IntegerField(
        "n_estimators (jumlah pohon)",
        validators=[DataRequired(message="n_estimators wajib diisi"),
                    NumberRange(min=10, max=1000, message="n_estimators harus 10 sampai 1000")],
        default=PARAMETER_BAWAAN["n_estimators"],
    )
    max_depth = IntegerField(
        "max_depth (kosongkan = tanpa batas)",
        validators=[Optional(), NumberRange(min=1, max=100, message="max_depth harus 1 sampai 100")],
    )
    random_state = IntegerField(
        "random_state",
        # InputRequired supaya 0 tetap diterima; batas atas mengikuti kolom INT di database
        validators=[InputRequired(message="random_state wajib diisi"),
                    NumberRange(min=0, max=2147483647, message="random_state harus 0 sampai 2147483647")],
        default=PARAMETER_BAWAAN["random_state"],
    )
    min_samples_split = IntegerField(
        "min_samples_split",
        validators=[DataRequired(message="min_samples_split wajib diisi"),
                    NumberRange(min=2, max=50, message="min_samples_split harus 2 sampai 50")],
        default=PARAMETER_BAWAAN["min_samples_split"],
    )
    min_samples_leaf = IntegerField(
        "min_samples_leaf",
        validators=[DataRequired(message="min_samples_leaf wajib diisi"),
                    NumberRange(min=1, max=50, message="min_samples_leaf harus 1 sampai 50")],
        default=PARAMETER_BAWAAN["min_samples_leaf"],
    )
    submit = SubmitField("Latih Model Sekarang")
