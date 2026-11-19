from flask_wtf import FlaskForm
from wtforms import SelectField, DecimalField, SubmitField
from wtforms.fields import DateField
from wtforms.validators import DataRequired, NumberRange


class WasteForm(FlaskForm):
    raw_material_id = SelectField("Bahan Baku", coerce=int, validators=[DataRequired()])
    tanggal = DateField("Tanggal", validators=[DataRequired()], format="%Y-%m-%d")
    sisa_buah = DecimalField("Sisa Buah", validators=[DataRequired(), NumberRange(min=0)], places=2)
    buah_busuk = DecimalField("Buah Busuk", validators=[DataRequired(), NumberRange(min=0)], places=2)
    buah_terpakai = DecimalField("Buah Terpakai", validators=[DataRequired(), NumberRange(min=0)], places=2)
    submit = SubmitField("Simpan")
