from datetime import date
from decimal import Decimal

from flask_wtf import FlaskForm
from wtforms import SelectField, DecimalField, SubmitField
from wtforms.fields import DateField
from wtforms.validators import DataRequired, InputRequired, NumberRange


class WasteForm(FlaskForm):
    """Pemilik cukup isi buah apa, kapan, dan berapa yang dibuang. Sisanya dihitung otomatis."""
    raw_material_id = SelectField("Buah apa?", coerce=int, validators=[DataRequired(message="Pilih buah yang dibuang.")])
    tanggal = DateField("Tanggal dibuang", validators=[DataRequired(message="Tanggal wajib diisi.")], format="%Y-%m-%d",
                        default=date.today)
    buah_busuk = DecimalField(
        "Berapa yang dibuang?",
        # Batas ditulis Decimal: Decimal("0.01") < 0.01 (float) bernilai True sehingga 0,01 sendiri ikut ditolak
        validators=[InputRequired(message="Isi jumlah buah yang dibuang."),
                    NumberRange(min=Decimal("0.01"), message="Jumlah harus lebih dari 0.")],
        places=2,
    )
    submit = SubmitField("Simpan")
