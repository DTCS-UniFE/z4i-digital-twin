import json
import logging
import os
import time

from app.decorators.require_login import login_required
from app.services.firewall_manager import get_fw_man_instance
from app.services.secure_access_manager import get_sec_acc_man_instance
from app.services.traffic_manager import TrafficManager
from app.config import config_dict
from flask import Blueprint, jsonify, render_template, session

logger = logging.getLogger(__name__)

bp = Blueprint("status", __name__)

# Recupera le istanze globali
firewall_manager = get_fw_man_instance()
secure_access_manager = get_sec_acc_man_instance()

traffic_manager_sisma = TrafficManager(dt_id=1).get_instance(dt_id=1)
traffic_manager_dmg = TrafficManager(dt_id=2).get_instance(dt_id=2)


# Endpoint di stato del sistema
@bp.route("/system/status")
@login_required
def system_status():
    """Restituisce lo stato complessivo del sistema"""
    # Verifica lo stato dei collegamenti ai DT
    sisma_status_file = config_dict["sisma_stats_file"]
    dmg_status_file = config_dict["dmg_stats_file"]

    sisma_status = "offline"
    dmg_status = "offline"
    sisma_traffic_open = traffic_manager_sisma.get_current_status() == "open"
    dmg_traffic_open = traffic_manager_dmg.get_current_status() == "open"

    # Crea una cache di stato per la sessione se non esiste
    if "last_dt_status" not in session:
        session["last_dt_status"] = {
            "sisma": "offline",
            "dmg": "offline",
            "sisma_traffic": False,
            "dmg_traffic": False,
        }

    try:
        if os.path.exists(sisma_status_file):
            with open(sisma_status_file, "r") as f:
                stats = json.load(f)
                if stats and isinstance(stats, list):
                    # Controlla che l'ultimo aggiornamento sia recente (massimo 30 secondi fa)
                    last_update = stats[-1].get("timestamp", 0)
                    current_time = int(time.time())
                    time_diff = current_time - last_update

                    if time_diff < 30 and stats[-1].get("connection_status") == "ok":
                        sisma_status = "online"
                    # Se i dati sono vecchi meno di un'ora, consideriamo degradato
                    elif time_diff < 3600:
                        sisma_status = "degraded"
                    else:
                        sisma_status = "offline"
    except Exception:
        # In caso di errore, mantieni l'ultimo stato conosciuto
        sisma_status = session["last_dt_status"]["sisma"]

    try:
        if os.path.exists(dmg_status_file):
            with open(dmg_status_file, "r") as f:
                stats = json.load(f)
                if stats and isinstance(stats, list):
                    # Controlla che l'ultimo aggiornamento sia recente (massimo 30 secondi fa)
                    last_update = stats[-1].get("timestamp", 0)
                    current_time = int(time.time())
                    time_diff = current_time - last_update

                    if time_diff < 30 and stats[-1].get("connection_status") == "ok":
                        dmg_status = "online"
                    # Se i dati sono vecchi meno di un'ora, consideriamo degradato
                    elif time_diff < 3600:
                        dmg_status = "degraded"
                    else:
                        dmg_status = "offline"
    except Exception:
        # In caso di errore, mantieni l'ultimo stato conosciuto
        dmg_status = session["last_dt_status"]["dmg"]

    # Aggiorna la cache di stato
    session["last_dt_status"] = {
        "sisma": sisma_status,
        "dmg": dmg_status,
        "sisma_traffic": sisma_traffic_open,
        "dmg_traffic": dmg_traffic_open,
    }

    return jsonify(
        {
            "digital_twins": {"sisma": sisma_status, "dmg": dmg_status},
            "traffic_status": {
                "sisma": "open" if sisma_traffic_open else "closed",
                "dmg": "open" if dmg_traffic_open else "closed",
            },
            "firewall": {
                "status": (
                    "connected" if firewall_manager.is_connected() else "disconnected"
                )
            },
            "app": {"uptime": "running", "version": "1.0.0"},
        }
    )


@bp.route("/access_status")
@login_required
def access_status():
    """
    Pagina di visualizzazione dello stato di accesso Zero Trust.
    Mostra la cronologia degli accessi in tempo reale.
    """
    access_history = secure_access_manager.get_access_history(limit=50)

    # Calcola le statistiche
    total_accesses = len(access_history)
    active_accesses = len([a for a in access_history if a.get("status") == "active"])

    # Durata media
    completed_accesses = [
        a for a in access_history if a.get("status") == "completed" and "duration" in a
    ]
    avg_duration = (
        sum(a["duration"] for a in completed_accesses) / len(completed_accesses)
        if completed_accesses
        else 0
    )

    # Tasso di successo
    success_rate = (
        (len(completed_accesses) / total_accesses * 100) if total_accesses > 0 else 100
    )

    # Statistiche per tipo di risorsa
    firewall_accesses = len(
        [a for a in access_history if a.get("resource_type") == "FIREWALL"]
    )
    dt_accesses = len([a for a in access_history if a.get("resource_type") == "DT"])

    return render_template(
        "access_status.html",
        access_history=access_history,
        total_accesses=total_accesses,
        active_accesses=active_accesses,
        avg_duration=avg_duration,
        success_rate=success_rate,
        firewall_accesses=firewall_accesses,
        dt_accesses=dt_accesses,
    )
