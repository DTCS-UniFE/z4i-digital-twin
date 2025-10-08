import signal
from threading import Event, Thread

from flask_app import FlaskServerThread
from healthcheck_app import FlaskHealthcheckServerThread
from twin_interno_SISMA import MqttClient

# Per dire ai thread di terminare
stop_event = Event()


# Funzione per intercettare il segnale di interruzione
def handle_shutdown_signal(signum, _):
    print(f"Segnale {signum} ricevuto, terminazione in corso...")
    stop_event.set()


# SIGINT (anche CTRL-C)
signal.signal(signal.SIGINT, handle_shutdown_signal)
# SIGTERM (lo manda Docker ai container)
signal.signal(signal.SIGTERM, handle_shutdown_signal)


# Intervallo di aggiornamento dello stato attuale (in secondi)
UPDATE_INTERVAL = 1


if __name__ == "__main__":
    mqtt_client = MqttClient()

    # Avvio del thread per il client MQTT
    mqtt_thread = Thread(target=mqtt_client.start, args=(stop_event,))
    mqtt_thread.start()

    # Avvio dell'app Flask in un thread separato
    flask_thread = FlaskServerThread(mqtt_client, stop_event)
    flask_thread.start()

    # Flask per Healthcheck
    flask_healthcheck_thread = FlaskHealthcheckServerThread(stop_event)
    flask_healthcheck_thread.start()

    # Loop per aggiornare lo stato attuale ogni x secondi
    while not stop_event.is_set():
        mqtt_client.update_current_state()
        stop_event.wait(timeout=UPDATE_INTERVAL)

    print("AD: Joining all threads...")
    mqtt_thread.join()
    flask_thread.join()
    print("AD: All threads joined")
