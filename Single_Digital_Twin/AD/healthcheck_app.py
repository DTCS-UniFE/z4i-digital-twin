from threading import Event, Thread

from flask import Flask
from werkzeug.serving import make_server

app = Flask(__name__)


@app.route("/", defaults={"path": ""})
@app.route("/<path:path>")
def catch_all(path):
    return "OK"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=6000)


class FlaskHealthcheckServerThread(Thread):
    def __init__(self, stop_event: Event):
        super().__init__()
        self.stop_event = stop_event
        self.server = make_server("0.0.0.0", 6000, app)
        # Timeout di ricezione richieste, non per servire una richiesta.
        # Serve per controllare periodicamente se arriva l'evento di stop.
        self.server.timeout = 1

    def run(self):
        print("Starting AD Healthcheck Flask server...")
        while not self.stop_event.is_set():
            self.server.handle_request()  # Handles one request per loop

        print("AD Healthcheck Flask server shutdown...")
        self.server.server_close()
