from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Length


class LoginForm(FlaskForm):
    username = StringField(
        "Username", validators=[DataRequired(message="Username wajib diisi"),
                                 Length(min=3, max=50, message="Username harus 3 sampai 50 karakter")]
    )
    password = PasswordField(
        "Password", validators=[DataRequired(message="Password wajib diisi")]
    )
    submit = SubmitField("Login")
