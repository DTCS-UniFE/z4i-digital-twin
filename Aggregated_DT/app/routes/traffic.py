import json
import logging
import os
import time
from datetime import datetime

from app.config import config_dict
from app.decorators.require_login import login_required
from app.services.secure_access_manager import get_sec_acc_man_instance
from app.services.traffic_manager import TrafficManager
from flask import Blueprint, flash, render_template, request, session

logger = logging.getLogger(__name__)

bp = Blueprint("traffic", __name__)

# Recupera l'istanza globale
secure_access_manager = get_sec_acc_man_instance()

traffic_manager_sisma = TrafficManager(dt_id=1).get_instance(dt_id=1)
traffic_manager_dmg = TrafficManager(dt_id=2).get_instance(dt_id=2)


@bp.route("/traffic", methods=["GET", "POST"])
@login_required
def traffic_dashboard():
    if request.method == "POST":
        target = request.form.get("target")
        action = request.form.get("action")
        user_id = session.get("user_id", "unknown")

        # Verifica se è possibile modificare lo stato del traffico (cooldown)
        # if not traffic_lock.can_change_traffic(target):
        #     flash(
        #         f"Impossibile modificare lo stato del traffico {target.upper()}: operazione troppo recente, attendere qualche secondo.",
        #         "warning",
        #     )
        #     return redirect(url_for("traffic.traffic_dashboard"))

        try:
            # Registra l'accesso
            with secure_access_manager.secure_access(
                "DT", "1" if target == "sisma" else "2", user_id, f"traffic_{action}"
            ):
                logger.info("Changing traffic state for %s: %s", target, action)

                # success = traffic_lock.set_traffic_status(target, action == "open")
                if target == "sisma":
                    success = traffic_manager_sisma.set_traffic_status(action == "open")
                else:
                    success = traffic_manager_dmg.set_traffic_status(action == "open")

                if success:
                    flash(
                        f"Traffico {target.upper()} {'aperto' if action == 'open' else 'chiuso'} con successo.",
                        "success",
                    )
                else:
                    flash(
                        f"Errore durante la modifica del traffico {target.upper()}.",
                        "error",
                    )

        except PermissionError as e:
            # Gestisci il caso in cui l'utente è stato bloccato
            flash(
                "Accesso bloccato: troppi tentativi falliti. Riprova più tardi.",
                "error",
            )
            logger.warning("Tentativo di accesso bloccato per l'utente %s", user_id)

        except Exception as e:
            flash(f"Errore: {str(e)}", "error")
            logger.error("Errore nell'accesso: %s", e, exc_info=1)

    sisma_file = config_dict["sisma_stats_file"]
    dmg_file = config_dict["dmg_stats_file"]
    sisma_status = config_dict["sisma_traffic_file"]
    dmg_status = config_dict["dmg_traffic_file"]

    # Carica statistiche e stato del traffico
    sisma_stats = []
    dmg_stats = []
    sisma_traffic_history = []
    dmg_traffic_history = []

    # Variabili per lo stato effettivo della connessione
    sisma_connected = False
    dmg_connected = False

    try:
        # Carica statistiche SISMA
        if not os.path.exists(sisma_file):
            raise FileNotFoundError(f"{sisma_file} does not exist!")

        with open(sisma_file, "r") as f:
            sisma_stats = json.load(f)
            # Verifica se la connessione è attiva (dati recenti)
            if sisma_stats and isinstance(sisma_stats, list):
                last_update = sisma_stats[-1].get("timestamp", 0)
                current_time = int(time.time())
                if (current_time - last_update) < 30 and sisma_stats[-1].get(
                    "connection_status"
                ) == "ok":
                    sisma_connected = True

        # Carica statistiche DMG
        if not os.path.exists(dmg_file):
            raise FileNotFoundError(f"{dmg_file} does not exist!")

        with open(dmg_file, "r") as f:
            dmg_stats = json.load(f)
            # Verifica se la connessione è attiva (dati recenti)
            if dmg_stats and isinstance(dmg_stats, list):
                last_update = dmg_stats[-1].get("timestamp", 0)
                current_time = int(time.time())
                if (current_time - last_update) < 30 and dmg_stats[-1].get(
                    "connection_status"
                ) == "ok":
                    dmg_connected = True

        # Carica storico traffico
        if not os.path.exists(sisma_status):
            raise FileNotFoundError(f"{sisma_status} does not exist!")

        with open(sisma_status, "r") as f:
            sisma_traffic_history = json.load(f)

        if not os.path.exists(dmg_status):
            raise FileNotFoundError(f"{dmg_status} does not exist!")

        with open(dmg_status, "r") as f:
            dmg_traffic_history = json.load(f)

    except Exception as e:
        logger.error("Errore nel caricamento dei dati: %s", e, exc_info=1)
        flash(f"Errore nel caricamento dei dati: {str(e)}", "error")

    # Ottieni lo stato attuale del traffico dalla cache
    sisma_traffic_open = traffic_manager_sisma.get_current_status() == "open"
    dmg_traffic_open = traffic_manager_dmg.get_current_status() == "open"

    # Calcola statistiche giornaliere per SISMA
    sisma_mean = 0
    sisma_max = 0
    sisma_daily_toggles = 0

    if sisma_stats:
        # Filtra i dati di oggi
        today = datetime.today().replace(hour=0, minute=0, second=0, microsecond=0)
        today_timestamp = int(today.timestamp())

        # Calcola tempi medi e massimi solo per i dati di oggi
        today_sisma_stats = [
            stat for stat in sisma_stats if stat.get("timestamp", 0) >= today_timestamp
        ]
        if today_sisma_stats:
            sisma_mean = sum(stat.get("mean", 0) for stat in today_sisma_stats) / len(
                today_sisma_stats
            )
            sisma_max = max(stat.get("maximum_time", 0) for stat in today_sisma_stats)

        # Conta il numero di modifiche al traffico oggi
        if sisma_traffic_history:
            sisma_daily_toggles = len(
                [
                    toggle
                    for toggle in sisma_traffic_history
                    if toggle.get("timestamp", 0) >= today_timestamp
                ]
            )

    # Calcola statistiche giornaliere per DMG
    dmg_mean = 0
    dmg_max = 0
    dmg_daily_toggles = 0

    if dmg_stats:
        # Filtra i dati di oggi
        today = datetime.today().replace(hour=0, minute=0, second=0, microsecond=0)
        today_timestamp = int(today.timestamp())

        # Calcola tempi medi e massimi solo per i dati di oggi
        today_dmg_stats = [
            stat for stat in dmg_stats if stat.get("timestamp", 0) >= today_timestamp
        ]
        if today_dmg_stats:
            dmg_mean = sum(stat.get("mean", 0) for stat in today_dmg_stats) / len(
                today_dmg_stats
            )
            dmg_max = max(stat.get("maximum_time", 0) for stat in today_dmg_stats)

        # Conta il numero di modifiche al traffico oggi
        if dmg_traffic_history:
            dmg_daily_toggles = len(
                [
                    toggle
                    for toggle in dmg_traffic_history
                    if toggle.get("timestamp", 0) >= today_timestamp
                ]
            )

    # Aggiungi questi valori al contesto di render_template
    return render_template(
        "traffic.html",
        sisma_data=sisma_stats if sisma_stats else [],
        dmg_data=dmg_stats if dmg_stats else [],
        sisma_traffic=sisma_traffic_history if sisma_traffic_history else [],
        dmg_traffic=dmg_traffic_history if dmg_traffic_history else [],
        sisma_connected=sisma_connected,
        dmg_connected=dmg_connected,
        sisma_traffic_open=sisma_traffic_open,
        dmg_traffic_open=dmg_traffic_open,
        # can_change_sisma=traffic_lock.can_change_traffic("sisma"),
        # can_change_dmg=traffic_lock.can_change_traffic("dmg"),
        can_change_sisma=True,
        can_change_dmg=True,
        sisma_mean=sisma_mean,
        sisma_max=sisma_max,
        dmg_mean=dmg_mean,
        dmg_max=dmg_max,
        sisma_daily_toggles=sisma_daily_toggles,
        dmg_daily_toggles=dmg_daily_toggles,
    )
