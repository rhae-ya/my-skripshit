from flask_wtf import FlaskForm
from wtforms import RadioField, SubmitField

from app.services.rencana_belanja_service import PILIHAN_PERIODE, PERIODE_DEFAULT


class RencanaBelanjaForm(FlaskForm):
    periode_hari = RadioField(
        "Belanja untuk berapa hari?",
        coerce=int,
        choices=[(n, f"{n} hari") for n in PILIHAN_PERIODE],
        default=PERIODE_DEFAULT,
    )
    submit = SubmitField("Buat Rencana Belanja")
