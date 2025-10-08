import os
import secrets
import threading
from datetime import timedelta

from DT_interno_DMG import (
    get_alarm_data,
    get_axes_data,
    get_dmg_data,
    get_spindle_data,
    get_status_data,
)
from DT_interno_PAC3220 import (
    get_active_power_data,
    get_pac_data,
    get_reactive_power_data,
    get_total_energy_data,
    get_voltage_data,
)
from flask import Flask, jsonify, redirect, request
from flask_jwt_extended import JWTManager, create_access_token, jwt_required
from werkzeug.serving import make_server

app = Flask(__name__)

app.config["JWT_SECRET_KEY"] = secrets.token_hex()
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=1)
jwt = JWTManager(app)

USERNAME = os.getenv("USERNAME")
PASSWORD = os.getenv("PASSWORD")


@app.post("/login")
def login():
    username = request.json.get("username", None)
    password = request.json.get("password", None)
    print(f"Login attempt with username: {username} and password: {password}")
    if username != USERNAME or password != PASSWORD:
        print("Invalid credentials, denying access")
        return jsonify({"msg": "Bad username or password"}), 401
    access_token = create_access_token(identity=username)
    print(f"Valid credentials, access granted with token: {access_token}")
    return jsonify(access_token=access_token)


@app.after_request
def add_no_cache_headers(response):
    # Aggiunge gli header per evitare il caching
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response


@app.get("/all")
@jwt_required()
def get_all_dmg_pac_data():
    stato_mandrino, stato_assi, stato_macchina, stato_allarmi = get_dmg_data()
    stato_tensione, stato_potenza_attiva, stato_potenza_reattiva, stato_energia = (
        get_pac_data()
    )

    # Creiamo un dizionario con tutti i dati
    response_data = {
        "stato_allarmi": stato_allarmi,
        "stato_assi": stato_assi,
        "stato_energia": stato_energia,
        "stato_macchina": stato_macchina,
        "stato_mandrino": stato_mandrino,
        "stato_potenza_attiva": stato_potenza_attiva,
        "stato_potenza_reattiva": stato_potenza_reattiva,
        "stato_tensione": stato_tensione,
    }

    # Risponde con i dati in formato JSON
    return jsonify(response_data), 200


@app.get("/")
@jwt_required()
def all():
    return redirect("/all")


######################
# ---- DMG MORI ---- #
######################

# inizializza 4 strutture dati da inserirci i dati delle 4 funzioni sopra


@app.route("/api/get_spindle", methods=["GET"])
@jwt_required()
def get_spindle():
    stato_mandrino = get_spindle_data()
    return jsonify(stato_mandrino), 200


# respond with assi data
@app.route("/api/get_axes", methods=["GET"])
@jwt_required()
def get_axes():
    stato_assi = get_axes_data()
    return jsonify(stato_assi), 200


# respond with machine status data
@app.route("/api/get_status", methods=["GET"])
@jwt_required()
def get_status():
    stato_macchina = get_status_data()
    return jsonify(stato_macchina), 200


# respond with alarm data
@app.route("/api/get_alarm", methods=["GET"])
@jwt_required()
def get_alarm():
    stato_allarmi = get_alarm_data()
    return jsonify(stato_allarmi), 200


########################################
# ---- DISPOSITIVO MODBUS PAC3220 ---- #
########################################


# respond with voltage status data
@app.route("/api/get_voltage", methods=["GET"])
@jwt_required()
def get_voltage():
    stato_tensione = get_voltage_data()
    return jsonify(stato_tensione), 200


# respond with active power data
@app.route("/api/get_active_power", methods=["GET"])
@jwt_required()
def get_active_power():
    stato_potenza_attiva = get_active_power_data()
    return jsonify(stato_potenza_attiva), 200


# respond with reactive power data
@app.route("/api/get_reactive_power", methods=["GET"])
@jwt_required()
def get_reactive_power():
    stato_potenza_reattiva = get_reactive_power_data()
    return jsonify(stato_potenza_reattiva), 200


# respond with total energy data
@app.route("/api/get_total_energy", methods=["GET"])
@jwt_required()
def get_total_energy():
    stato_energia = get_total_energy_data()
    return jsonify(stato_energia), 200


class FlaskServerThread(threading.Thread):
    def __init__(self, stop_event: threading.Event):
        super().__init__()
        self.stop_event = stop_event
        self.server = make_server("0.0.0.0", 5000, app, ssl_context="adhoc")
        # Timeout di ricezione richieste, non per servire una richiesta.
        # Serve per controllare periodicamente se arriva l'evento di stop.
        self.server.timeout = 1

    def run(self):
        print("Starting DMG Flask server...")
        while not self.stop_event.is_set():
            self.server.handle_request()  # Handles one request per loop

        print("DMG Flask server shutdown...")
        self.server.server_close()
