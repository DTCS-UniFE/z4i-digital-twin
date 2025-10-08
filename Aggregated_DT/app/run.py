from app.utility.logger import setup_logging

# Imposta la configurazione del logging per tutti i moduli.
# Da fare prima di tutto il resto, o la configurazione non
# sarà applicata ai moduli che vengono importati prima di
# eseguire
setup_logging()

import logging
import os
import signal
import threading

import app.adt.ADT_DMG as ADT_DMG
import app.adt.ADT_sisma as ADT_sisma
from app import create_app
from app.config import config_dict
from app.decorators import jinja_extensions
from app.services.firewall_manager import get_fw_man_instance
from app.services.traffic_manager import TrafficManager
from werkzeug.serving import make_server

# Inizializza Flask
app = create_app()
jinja_extensions.register_filters(app)
jinja_extensions.register_context_processors(app)

# Per terminare
stop_event = threading.Event()


# Funzione per intercettare il segnale di interruzione
def handle_shutdown_signal(signum, _):
    logger.info("Segnale %s ricevuto, terminazione in corso...", signum)
    stop_event.set()


# SIGINT (anche CTRL-C)
signal.signal(signal.SIGINT, handle_shutdown_signal)
# SIGTERM (lo manda Docker ai container)
signal.signal(signal.SIGTERM, handle_shutdown_signal)


logger = logging.getLogger(__name__)

# Prepara le cartelle e i file necessari
for dt in ["sisma", "dmg"]:
    dt_dir = config_dict[f"{dt}_base_dir"]
    stats_dir = config_dict[f"{dt}_stats_dir"]
    os.makedirs(dt_dir, exist_ok=True)
    os.makedirs(stats_dir, exist_ok=True)
    stats_file = config_dict[f"{dt}_stats_file"]
    traffic_file = config_dict[f"{dt}_traffic_file"]
    for file_path in [stats_file, traffic_file]:
        if not os.path.exists(file_path):
            with open(file_path, "w") as f:
                f.write("[]")

# Impostiamo le regole del firewall per la connessione ai SDT
# allo stato desiderato.
fw_man = get_fw_man_instance()
traffic_manager_sisma = TrafficManager(dt_id=1).get_instance(dt_id=1)
traffic_manager_dmg = TrafficManager(dt_id=2).get_instance(dt_id=2)
sisma_rule_uuid = config_dict["rule_uuids"]["1"]
dmg_rule_uuid = config_dict["rule_uuids"]["2"]

ports_are_open: bool = config_dict["ports_are_open_on_startup"]
traffic_manager_sisma.set_traffic_status(ports_are_open)
traffic_manager_dmg.set_traffic_status(ports_are_open)

# Avvia gli script di acquisizione in background
try:
    threading.Thread(target=ADT_sisma.run, args=(stop_event,), daemon=True).start()
    logger.info("Thread ADT_sisma avviato con successo")
    threading.Thread(target=ADT_DMG.run, args=(stop_event,), daemon=True).start()
    logger.info("Thread ADT_DMG avviato con successo")
except Exception as e:
    logger.error("Errore nell'avvio dei thread: %s", e, exc_info=1)


if __name__ == "__main__":
    if config_dict["flask_debug"]:
        from werkzeug.debug import DebuggedApplication

        app = DebuggedApplication(app, evalex=True)

    server = make_server("0.0.0.0", 5000, app)
    # Timeout di ricezione richieste, non per servire una richiesta.
    # Serve per controllare periodicamente se arriva l'evento di stop.
    server.timeout = 1
    logger.info("Starting ADT Flask server...")
    while not stop_event.is_set():
        server.handle_request()  # Handles one request per loop

    logger.info("ADT Flask server shutdown...")
    server.server_close()
