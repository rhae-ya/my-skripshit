from datetime import date

from flask_wtf import FlaskForm
from wtforms import SelectField, DecimalField, SubmitField
from wtforms.fields import DateField
from wtforms.validators import DataRequired, InputRequired, NumberRange


class WasteForm(FlaskForm):
    """Pemilik cukup isi buah apa, kapan, dan berapa yang dibuang. Sisanya dihitung otomatis."""
    raw_material_id = SelectField("Buah apa?", coerce=int, validators=[DataRequired()])
    tanggal = DateField("Tanggal dibuang", validators=[DataRequired()], format="%Y-%m-%d", default=date.today)
    buah_busuk = DecimalField(
        "Berapa yang dibuang?",
        validators=[InputRequired(message="Isi jumlah buah yang dibuang."),
                    NumberRange(min=0.01, message="Jumlah harus lebih dari 0.")],
        places=2,
    )
    submit = SubmitField("Simpan")
