from flask_wtf import FlaskForm
from wtforms import IntegerField, SubmitField
from wtforms.validators import DataRequired, NumberRange, Optional


class TrainingForm(FlaskForm):
    n_estimators = IntegerField(
        "n_estimators (jumlah pohon)",
        validators=[DataRequired(), NumberRange(min=10, max=1000)],
        default=100,
    )
    max_depth = IntegerField(
        "max_depth (kosongkan = tanpa batas)",
        validators=[Optional(), NumberRange(min=1, max=100)],
    )
    random_state = IntegerField(
        "random_state",
        validators=[DataRequired()],
        default=42,
    )
    min_samples_split = IntegerField(
        "min_samples_split",
        validators=[DataRequired(), NumberRange(min=2, max=50)],
        default=2,
    )
    min_samples_leaf = IntegerField(
        "min_samples_leaf",
        validators=[DataRequired(), NumberRange(min=1, max=50)],
        default=40,  # hasil uji coba: 1 membuat model menghafal data latih, 40 memberi MAE terkecil
    )
    submit = SubmitField("Latih Model Sekarang")
