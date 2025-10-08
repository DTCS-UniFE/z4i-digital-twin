import os
import secrets
from datetime import timedelta
from threading import Event, Thread

from flask import Flask, jsonify, redirect, request
from flask_jwt_extended import JWTManager, create_access_token, jwt_required
from twin_interno_SISMA import MqttClient
from werkzeug.serving import make_server

mqtt_client = None

app = Flask(__name__)

app.config["JWT_SECRET_KEY"] = secrets.token_hex()
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=1)
jwt = JWTManager(app)

USERNAME = os.getenv("USERNAME")
PASSWORD = os.getenv("PASSWORD")

no_messages_available = "No message available for this topic"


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
def get_all_messages():
    if mqtt_client.all_messages:  # Verifica se ci sono dati nel buffer unificato
        return jsonify(mqtt_client.current_state), 200
    else:
        return jsonify({"error": "No messages available"}), 404


@app.get("/")
@jwt_required()
def all():
    return redirect("/all")


@app.get("/IODIAG_SENSORS")
@jwt_required()
def get_IODIAG_SENSORS():
    if "IODIAG_SENSORS" in mqtt_client.current_state:
        return jsonify(mqtt_client.current_state["IODIAG_SENSORS"]), 200
    else:
        return jsonify({"error": no_messages_available})


@app.get("/IODIAG_AIR")
@jwt_required()
def get_IODIAG_AIR():
    if "IODIAG_AIR" in mqtt_client.current_state:
        return jsonify(mqtt_client.current_state["IODIAG_AIR"]), 200
    else:
        return jsonify({"error": no_messages_available})


@app.get("/IODIAG_GAS")
@jwt_required()
def get_IODIAG_GAS():
    if "IODIAG_GAS" in mqtt_client.current_state:
        return jsonify(mqtt_client.current_state["IODIAG_GAS"]), 200
    else:
        return jsonify({"error": no_messages_available})


@app.get("/IODIAG_O2MANAGER")
@jwt_required()
def get_IODIAG_O2MANAGER():
    if "IODIAG_O2MANAGER" in mqtt_client.current_state:
        return jsonify(mqtt_client.current_state["IODIAG_O2MANAGER"]), 200
    else:
        return jsonify({"error": no_messages_available})


@app.get("/IODIAG_FILTER")
@jwt_required()
def get_IODIAG_FILTER():
    if "IODIAG_FILTER" in mqtt_client.current_state:
        return jsonify(mqtt_client.current_state["IODIAG_FILTER"]), 200
    else:
        return jsonify({"error": no_messages_available})


@app.get("/IODIAG_PREHEATING")
@jwt_required()
def get_IODIAG_PREHEATING():
    if "IODIAG_PREHEATING" in mqtt_client.current_state:
        return jsonify(mqtt_client.current_state["IODIAG_PREHEATING"]), 200
    else:
        return jsonify({"error": no_messages_available})


@app.get("/MOTORDIAG_WORK_CHAMBER")
@jwt_required()
def get_MOTORDIAG_WORK_CHAMBER():
    if "MOTORDIAG_WORK_CHAMBER" in mqtt_client.current_state:
        return jsonify(mqtt_client.current_state["MOTORDIAG_WORK_CHAMBER"]), 200
    else:
        return jsonify({"error": no_messages_available})


@app.get("/MOTORDIAG_SUPPLY1_CHAMBER")
@jwt_required()
def get_MOTORDIAG_SUPPLY1_CHAMBER():
    if "MOTORDIAG_SUPPLY1_CHAMBER" in mqtt_client.current_state:
        return jsonify(mqtt_client.current_state["MOTORDIAG_SUPPLY1_CHAMBER"]), 200
    else:
        return jsonify({"error": no_messages_available})


@app.get("/MOTORDIAG_SUPPLY2_CHAMBER")
@jwt_required()
def get_MOTORDIAG_SUPPLY2_CHAMBER():
    if "MOTORDIAG_SUPPLY2_CHAMBER" in mqtt_client.current_state:
        return jsonify(mqtt_client.current_state["MOTORDIAG_SUPPLY2_CHAMBER"]), 200
    else:
        return jsonify({"error": no_messages_available})


@app.get("/MOTORDIAG_COATER")
@jwt_required()
def get_MOTORDIAG_COATER():
    if "MOTORDIAG_COATER" in mqtt_client.current_state:
        return jsonify(mqtt_client.current_state["MOTORDIAG_COATER"]), 200
    else:
        return jsonify({"error": no_messages_available})


@app.get("/MEM_USAGE")
@jwt_required()
def get_MEM_USAGE():
    if "MEM_USAGE" in mqtt_client.current_state:
        return jsonify(mqtt_client.current_state["MEM_USAGE"]), 200
    else:
        return jsonify({"error": no_messages_available})


@app.get("/IODIAG_OVERFLOWBIN")
@jwt_required()
def get_IODIAG_OVERFLOWBIN():
    if "IODIAG_OVERFLOWBIN" in mqtt_client.current_state:
        return jsonify(mqtt_client.current_state["IODIAG_OVERFLOWBIN"]), 200
    else:
        return jsonify({"error": no_messages_available})


@app.get("/IODIAG_LASER")
@jwt_required()
def get_IODIAG_LASER():
    if "IODIAG_LASER" in mqtt_client.current_state:
        return jsonify(mqtt_client.current_state["IODIAG_LASER"]), 200
    else:
        return jsonify({"error": no_messages_available})


@app.get("/IODIAG_ENV")
@jwt_required()
def get_IODIAG_ENV():
    if "IODIAG_ENV" in mqtt_client.current_state:
        return jsonify(mqtt_client.current_state["IODIAG_ENV"]), 200
    else:
        return jsonify({"error": no_messages_available})


class FlaskServerThread(Thread):
    def __init__(self, _mqtt_client: MqttClient, stop_event: Event):
        super().__init__()
        self.stop_event = stop_event
        self.server = make_server("0.0.0.0", 5000, app, ssl_context="adhoc")
        # Timeout di ricezione richieste, non per servire una richiesta.
        # Serve per controllare periodicamente se arriva l'evento di stop.
        self.server.timeout = 1
        global mqtt_client
        mqtt_client = _mqtt_client

    def run(self):
        print("Starting AD Flask server...")
        while not self.stop_event.is_set():
            self.server.handle_request()  # Handles one request per loop

        print("AD Flask server shutdown...")
        self.server.server_close()
