from flask_wtf import FlaskForm
from wtforms import IntegerField, SubmitField
from wtforms.validators import DataRequired, NumberRange, Optional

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
        validators=[DataRequired(), NumberRange(min=10, max=1000)],
        default=PARAMETER_BAWAAN["n_estimators"],
    )
    max_depth = IntegerField(
        "max_depth (kosongkan = tanpa batas)",
        validators=[Optional(), NumberRange(min=1, max=100)],
    )
    random_state = IntegerField(
        "random_state",
        validators=[DataRequired()],
        default=PARAMETER_BAWAAN["random_state"],
    )
    min_samples_split = IntegerField(
        "min_samples_split",
        validators=[DataRequired(), NumberRange(min=2, max=50)],
        default=PARAMETER_BAWAAN["min_samples_split"],
    )
    min_samples_leaf = IntegerField(
        "min_samples_leaf",
        validators=[DataRequired(), NumberRange(min=1, max=50)],
        default=PARAMETER_BAWAAN["min_samples_leaf"],
    )
    submit = SubmitField("Latih Model Sekarang")
