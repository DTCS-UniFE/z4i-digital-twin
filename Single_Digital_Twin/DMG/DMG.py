import signal
import threading
import time

from DT_interno_DMG import connect_client, update_data
from DT_interno_PAC3220 import connect_client_modbus, update_modbus_data
from flask_app import FlaskServerThread
from healthcheck_app import FlaskHealthcheckServerThread

# Per dire ai thread di terminare
stop_event = threading.Event()


def handle_shutdown_signal(signum, _):
    print(f"Segnale {signum} ricevuto, terminazione in corso...")
    stop_event.set()


# SIGINT (anche CTRL-C)
signal.signal(signal.SIGINT, handle_shutdown_signal)
# SIGTERM (lo manda Docker ai container)
signal.signal(signal.SIGTERM, handle_shutdown_signal)


def main():
    # connetto a DMG
    while not (client_opcua := connect_client()):
        print("Could not connect to OPCUA server, retrying...")
        time.sleep(3)

    # connetto a sensore PAC3220
    while not (client_modbus := connect_client_modbus()):
        print("Could not connect to Modbus server, retrying...")
        time.sleep(3)

    # creo thread
    flask_thread = FlaskServerThread(stop_event)
    update_3220_data_thread = threading.Thread(
        target=update_modbus_data, args=(client_modbus, stop_event)
    )
    update_thread = threading.Thread(
        target=update_data, args=(client_opcua, stop_event)
    )
    flask_healthcheck_thread = FlaskHealthcheckServerThread(stop_event)

    # avvio thread
    flask_thread.start()
    update_thread.start()
    update_3220_data_thread.start()
    flask_healthcheck_thread.start()

    # Attende che tutti i thread terminino
    print("DMG: Joining all threads...")
    flask_thread.join()
    update_thread.join()
    update_3220_data_thread.join()
    print("DMG: All threads joined")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Errore durante l'esecuzione: {type(e)} {e}")

    print("Programma terminato correttamente")
