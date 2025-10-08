import json
import logging
import os
import time

from app.config import config_dict
from app.decorators.require_login import login_required
from app.services.traffic_manager import TrafficManager
from app.utility.misc import is_valid_data_file
from flask import Blueprint, jsonify

logger = logging.getLogger(__name__)

bp = Blueprint("dt_data", __name__)

traffic_manager_sisma = TrafficManager(dt_id=1).get_instance(dt_id=1)
traffic_manager_dmg = TrafficManager(dt_id=2).get_instance(dt_id=2)


def load_recent_data_files(base_dir):
    data = {}

    for filename in [f for f in os.listdir(base_dir) if is_valid_data_file(f)]:
        file_path = os.path.join(base_dir, filename)
        try:
            with open(file_path, "r") as f:
                content = json.load(f)
                # Verifica che i dati siano recenti (ultimi 60 secondi)
                if content.get("timestamp", 0) > (int(time.time()) - 60):
                    data[filename] = content
        except Exception as e:
            logger.error(
                "Errore nella lettura del file %s: %s",
                filename,
                e,
                exc_info=1,
            )

    logger.debug("Caricati %d file", len(data))
    return data


# Rotte per i dati dei Digital Twin
@bp.route("/data/SISMA")
@login_required
def data_sisma():
    data = {}
    # Ottieni lo stato attuale del traffico per SISMA
    traffic_open = traffic_manager_sisma.get_current_status() == "open"

    # Verifica lo stato della connessione (indipendentemente dal traffico)
    base_dir = config_dict["sisma_base_dir"]
    stats_file = config_dict["sisma_stats_file"]
    connection_ok = False

    try:
        with open(stats_file, "r") as f:
            content = json.load(f)
            # Forza l'aggiornamento del timestamp se è troppo vecchio
            current_time = int(time.time())

            for filename in os.listdir(base_dir):
                if filename.endswith(".json") and not filename.startswith("stats"):
                    file_path = os.path.join(base_dir, filename)

            # 5 minuti
            if "timestamp" in content and (current_time - content["timestamp"]) > 300:
                logger.warning("Timestamp obsoleto in %s, aggiornamento...", filename)
                content["timestamp"] = current_time
                # Risalva il file con il timestamp aggiornato
                with open(file_path, "w") as f_write:
                    json.dump(content, f_write, indent=2)
            else:
                connection_ok = True

            data[filename] = content
    except FileNotFoundError as e:
        logger.warning(
            "File %s non trovato o permessi insufficienti: %s",
            stats_file,
            e,
            exc_info=1,
        )
    except Exception as e:
        logger.error("Errore nella verifica connessione SISMA: %s", e, exc_info=1)
        connection_ok = False

    # Se il traffico è chiuso ma il DT è connesso, restituisci uno stato speciale
    # Visto che abbiamo comunque il recupero dei dati, li mandiamo
    if not traffic_open and connection_ok:
        try:
            data = load_recent_data_files(base_dir)
        except Exception as e:
            logger.error("Errore nella lettura dei dati SISMA: %s", e, exc_info=1)
            data = {}
        return jsonify(
            {
                "traffic_closed": True,
                "dt_connected": True,
                "timestamp": int(time.time()),
                "dt_data": data,
            }
        )
    # Se il traffico è chiuso e il DT è disconnesso
    elif not traffic_open and not connection_ok:
        return jsonify(
            {
                "traffic_closed": True,
                "dt_connected": False,
                "timestamp": int(time.time()),
            }
        )
    # Se la connessione è già stata verificata come KO, non serve procedere
    elif not connection_ok:
        return jsonify(
            {
                "error": {
                    "message": "Digital Twin non raggiungibile",
                    "status": "disconnected",
                    "timestamp": int(time.time()),
                }
            }
        )

    # A questo punto sappiamo che: traffic_open == True && connection_ok == True
    # Procedi con la lettura dei dati dal DT
    try:
        data = load_recent_data_files(base_dir)
        return jsonify(data)
    except Exception as e:
        logger.error("Errore nella lettura dei dati SISMA: %s", e, exc_info=1)
        return jsonify({})


@bp.route("/data/DMG")
@login_required
def data_dmg():
    data = {}
    # Ottieni lo stato attuale del traffico per DMG
    traffic_open = traffic_manager_dmg.get_current_status() == "open"

    # Verifica lo stato della connessione
    base_dir = config_dict["dmg_base_dir"]
    stats_file = config_dict["dmg_stats_file"]
    connection_ok = False

    try:
        with open(stats_file, "r") as f:
            content = json.load(f)
            if content and isinstance(content, list):
                # Controlla se ci sono stati recenti
                last_update = content[-1].get("timestamp", 0)
                current_time = int(time.time())
                time_diff = current_time - last_update
                logger.info("Differenza temporale: %d secondi", time_diff)

                # Considera connesso anche se lo stato è error ma con update recenti
                if time_diff < 30:
                    connection_ok = True
                    logger.info("Connessione DMG OK")
                else:
                    logger.info(
                        "Connessione DMG non recente: %d secondi fa, stato: %s",
                        time_diff,
                        content[-1].get("connection_status"),
                    )
            else:
                logger.warning("stats.json vuoto o non valido: %s", content)
    except OSError as e:
        logger.warning(
            "Errore nella lettura del file %s: %s",
            stats_file,
            e,
            exc_info=1,
        )
    except Exception as e:
        logger.error("Errore nella verifica connessione DMG: %s", e, exc_info=1)
        connection_ok = False

    # Se il traffico è chiuso ma il DT è connesso, restituisci uno stato speciale
    # Visto che abbiamo comunque il recupero dei dati, li mandiamo
    if not traffic_open and connection_ok:
        try:
            data = load_recent_data_files(base_dir)
        except Exception as e:
            logger.error("Errore nella lettura dei dati SISMA: %s", e, exc_info=1)
            data = {}
        return jsonify(
            {
                "traffic_closed": True,
                "dt_connected": True,
                "timestamp": int(time.time()),
                "dt_data": data,
            }
        )
    # Se il traffico è chiuso e il DT è disconnesso
    elif not traffic_open and not connection_ok:
        return jsonify(
            {
                "traffic_closed": True,
                "dt_connected": False,
                "timestamp": int(time.time()),
            }
        )
    # Se la connessione è già stata verificata come KO, non serve procedere
    elif not connection_ok:
        return jsonify(
            {
                "error": {
                    "message": "Digital Twin non raggiungibile",
                    "status": "disconnected",
                    "timestamp": int(time.time()),
                }
            }
        )

    # A questo punto sappiamo che: traffic_open == True && connection_ok == True
    logger.debug("Traffico aperto e connessione OK, carico i dati DMG")

    # Procedi con la lettura dei dati dal DT
    try:
        data = load_recent_data_files(base_dir)
        return jsonify(data)
    except Exception as e:
        logger.error("Errore nella lettura dei dati DMG: %s", e, exc_info=1)
        return jsonify({})
