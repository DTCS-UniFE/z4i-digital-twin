import secrets

from flask import Flask


# Nota: le import di config_dict, db e user sono dentro
# la funzione create_app per motivi di logging.
def create_app():
    from app.config import config_dict

    app = Flask(__name__)

    app.secret_key = secrets.token_hex()

    app.config["SQLALCHEMY_DATABASE_URI"] = config_dict["database_url"]
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    from app.models import db

    db.init_app(app)

    # Importa i modelli (serve per db.create_all,
    # o non viene creata la tabella nel db)
    from app.models import user

    with app.app_context():
        db.create_all()

    # Importa e registra i blueprint
    from app.routes import api, auth, debug, dt_data, firewall, index, status, traffic

    app.register_blueprint(api.bp)
    app.register_blueprint(auth.bp)
    app.register_blueprint(debug.bp)
    app.register_blueprint(dt_data.bp)
    app.register_blueprint(firewall.bp)
    app.register_blueprint(index.bp)
    app.register_blueprint(status.bp)
    app.register_blueprint(traffic.bp)

    app.config["DEBUG"] = config_dict["flask_debug"]
    app.config["HOST"] = config_dict["flask_host"]
    app.config["PORT"] = config_dict["flask_port"]

    return app
