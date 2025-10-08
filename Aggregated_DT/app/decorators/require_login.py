from functools import wraps

from flask import flash, redirect, session, url_for


# Decoratore per proteggere le rotte
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            flash("Devi effettuare il login per accedere a questa pagina.", "error")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)

    return decorated_function
