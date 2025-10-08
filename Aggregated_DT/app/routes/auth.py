import logging
from datetime import datetime, timezone

from app.models import db
from app.models.user import User
from flask import Blueprint, flash, redirect, render_template, session, url_for
from flask_wtf import FlaskForm
from werkzeug.security import check_password_hash, generate_password_hash
from wtforms import PasswordField, StringField, SubmitField
from wtforms.validators import DataRequired, EqualTo, Length

logger = logging.getLogger(__name__)

bp = Blueprint("auth", __name__)


class RegistrationForm(FlaskForm):
    username = StringField(
        "Username",
        validators=[
            DataRequired(message="Il campo username è obbligatorio."),
            Length(
                min=4, max=25, message="Lo username deve essere tra 4 e 25 caratteri."
            ),
        ],
    )
    password = PasswordField(
        "Password",
        validators=[
            DataRequired(message="Il campo password è obbligatorio."),
            Length(min=6, message="La password deve essere almeno di 6 caratteri."),
        ],
    )
    confirm_password = PasswordField(
        "Conferma Password",
        validators=[
            DataRequired(message="Devi confermare la password."),
            EqualTo("password", message="Le password devono corrispondere."),
        ],
    )
    submit = SubmitField("Registrati")


class LoginForm(FlaskForm):
    username = StringField(
        "Username",
        validators=[DataRequired(message="Il campo username è obbligatorio.")],
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired(message="Il campo password è obbligatorio.")],
    )
    submit = SubmitField("Accedi")


# Rotta di registrazione
@bp.route("/register", methods=["GET", "POST"])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        username = form.username.data
        password = form.password.data
        hashed_password = generate_password_hash(password)
        new_user = User(username=username, password=hashed_password)

        try:
            db.session.add(new_user)
            db.session.commit()
            logger.info("Nuovo utente registrato: %s", username)
            flash("Registrazione avvenuta con successo!", "success")
            return redirect(url_for("auth.login"))
        except Exception as e:
            logger.error("Errore nella registrazione utente: %s", e, exc_info=1)
            flash("Username già in uso o errore nel database.", "error")
            return redirect(url_for("auth.register"))

    return render_template("register.html", form=form)


# Rotta di login
@bp.route("/login", methods=["GET", "POST"])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        username = form.username.data
        password = form.password.data

        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session["user_id"] = user.id
            # Aggiorna last_login
            user.last_login = datetime.now(timezone.utc)
            db.session.commit()
            logger.info(f"Login effettuato: {username}")
            flash("Accesso effettuato con successo!", "success")
            return redirect(url_for("index.index"))
        else:
            logger.warning(f"Tentativo di login fallito per utente: {username}")
            flash("Credenziali errate. Riprova.", "error")

    return render_template("login.html", form=form)


# Rotta di logout
@bp.route("/logout")
def logout():
    session.pop("user_id", None)
    flash("Logout effettuato.", "success")
    return redirect(url_for("auth.login"))
