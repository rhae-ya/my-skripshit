from datetime import date

from flask_wtf import FlaskForm
from wtforms import SelectField, IntegerField, SubmitField
from wtforms.validators import DataRequired, NumberRange


class PredictionForm(FlaskForm):
    product_id = SelectField("Produk Jus", coerce=int, validators=[DataRequired()])
    bulan = SelectField(
        "Bulan",
        coerce=int,
        validators=[DataRequired()],
        choices=[
            (1, "Januari"), (2, "Februari"), (3, "Maret"), (4, "April"),
            (5, "Mei"), (6, "Juni"), (7, "Juli"), (8, "Agustus"),
            (9, "September"), (10, "Oktober"), (11, "November"), (12, "Desember"),
        ],
    )
    tahun = IntegerField(
        "Tahun",
        validators=[DataRequired(), NumberRange(min=2020, max=2100)],
        default=date.today().year,
    )
    submit = SubmitField("Prediksi Sekarang")
