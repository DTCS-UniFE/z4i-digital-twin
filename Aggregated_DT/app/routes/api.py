import json
import logging
import os
import time
from datetime import datetime, timedelta

from app.config import config_dict
from app.decorators.require_login import login_required
from app.services.firewall_manager import get_fw_man_instance
from app.services.secure_access_manager import get_sec_acc_man_instance
from app.utility.misc import extract_dt_type_and_name
from flask import Blueprint, jsonify, request

logger = logging.getLogger(__name__)

bp = Blueprint("api", __name__)

# Recupera le istanze globali
firewall_manager = get_fw_man_instance()
secure_access_manager = get_sec_acc_man_instance()


@bp.route("/api/access_stats")
@login_required
def api_access_stats():
    """API per ottenere statistiche complete sugli accessi"""
    limit = request.args.get("limit", 50, type=int)
    period = request.args.get("period", "all")

    # Ottieni la cronologia completa degli accessi
    access_history = secure_access_manager.get_access_history(limit=limit)

    # Se la cronologia è vuota, crea alcuni dati di test
    if not access_history:
        current_time = int(time.time())
        access_history = [
            {
                "access_id": f"ACC_{current_time}_TEST_1",
                "timestamp": current_time - 3600,
                "resource_type": "DT",
                "resource_id": "1",
                "user_id": "system",
                "action": "data_access",
                "status": "completed",
                "duration": 2.5,
                "dt_name": "SISMA",
            },
            {
                "access_id": f"ACC_{current_time}_TEST_2",
                "timestamp": current_time - 1800,
                "resource_type": "DT",
                "resource_id": "2",
                "user_id": "system",
                "action": "data_access",
                "status": "completed",
                "duration": 1.8,
                "dt_name": "DMG",
            },
            {
                "access_id": f"ACC_{current_time}_TEST_3",
                "timestamp": current_time - 600,
                "resource_type": "DT",
                "resource_id": "1",
                "user_id": "system",
                "action": "traffic_open",
                "status": "active",
                "start_time": current_time - 600,
                "dt_name": "SISMA",
            },
        ]

    # Filtra per periodo se necessario
    if period != "all":
        if period == "day":
            # Inizio della giornata corrente
            today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            start_timestamp = int(today.timestamp())
        elif period == "week":
            # Inizio della settimana corrente (lunedì)
            today = datetime.now()
            days_from_monday = today.weekday()
            monday = (today - timedelta(days=days_from_monday)).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            start_timestamp = int(monday.timestamp())
        elif period == "month":
            # Inizio del mese corrente
            start_of_month = datetime.now().replace(
                day=1, hour=0, minute=0, second=0, microsecond=0
            )
            start_timestamp = int(start_of_month.timestamp())
        else:
            start_timestamp = 0

        access_history = [
            access
            for access in access_history
            if access.get("timestamp", 0) >= start_timestamp
        ]

    # Calcola statistiche orarie
    hourly_stats = {}
    for access in access_history:
        hour = datetime.fromtimestamp(access.get("timestamp", 0)).strftime("%H:00")
        hourly_stats[hour] = hourly_stats.get(hour, 0) + 1

    # Calcola statistiche per risorsa
    resource_stats = {}
    for access in access_history:
        resource = access.get("dt_name", "Sconosciuto")
        resource_stats[resource] = resource_stats.get(resource, 0) + 1

    # Calcola altri dati statistici
    active_accesses = [a for a in access_history if a.get("status") == "active"]
    completed_accesses = [
        a for a in access_history if a.get("status") == "completed" and "duration" in a
    ]
    avg_duration = 0
    if completed_accesses:
        avg_duration = sum(a.get("duration", 0) for a in completed_accesses) / len(
            completed_accesses
        )

    success_rate = 100.0
    if access_history:
        success_rate = len(completed_accesses) / len(access_history) * 100

    return jsonify(
        {
            "hourly_stats": hourly_stats,
            "resource_stats": resource_stats,
            "access_history": access_history[:limit],
            "total_accesses": len(access_history),
            "active_accesses": len(active_accesses),
            "avg_duration": round(avg_duration, 2),
            "success_rate": round(success_rate, 1),
        }
    )


# Funzione per calcolare il timestamp di inizio del periodo
def get_start_timestamp(period):
    today = datetime.today().replace(hour=0, minute=0, second=0, microsecond=0)
    if period == "day":
        return int(today.timestamp())
    elif period == "week":
        # Inizio della settimana corrente (lunedì)
        days_from_monday = today.weekday()
        monday = today - timedelta(days=days_from_monday)
        return int(monday.timestamp())
    elif period == "month":
        # Inizio del mese corrente
        start_of_month = today.replace(day=1)
        return int(start_of_month.timestamp())
    else:
        return 0  # 'all', nessun filtro


@bp.route("/api/traffic_stats")
@login_required
def api_traffic_stats():
    """API endpoint per statistiche di traffico filtrate per periodo"""
    period = request.args.get("period", "day")

    # Ottieni il timestamp di inizio per il periodo richiesto
    start_timestamp = get_start_timestamp(period)

    # Calcola statistiche per SISMA nel periodo selezionato
    sisma_mean = 0
    sisma_max = 0
    sisma_daily_toggles = 0

    sisma_stats_file = config_dict["sisma_stats_file"]
    sisma_traffic_file = config_dict["sisma_traffic_file"]

    try:
        if not os.path.exists(sisma_stats_file):
            raise FileNotFoundError(f"{sisma_stats_file} does not exist!")

        with open(sisma_stats_file, "r") as f:
            sisma_stats = json.load(f)

        # Filtra i dati in base al periodo selezionato
        filtered_sisma_stats = [
            stat for stat in sisma_stats if stat.get("timestamp", 0) >= start_timestamp
        ]

        # Calcola tempi medi e massimi sui dati filtrati
        if filtered_sisma_stats:
            sisma_mean = sum(
                stat.get("mean", 0) for stat in filtered_sisma_stats
            ) / len(filtered_sisma_stats)
            sisma_max = max(
                stat.get("maximum_time", 0) for stat in filtered_sisma_stats
            )

        if not os.path.exists(sisma_traffic_file):
            raise FileNotFoundError(f"{sisma_traffic_file} does not exist!")

        with open(sisma_traffic_file, "r") as f:
            sisma_traffic = json.load(f)

        # Conta il numero di modifiche al traffico nel periodo selezionato
        sisma_daily_toggles = len(
            [
                toggle
                for toggle in sisma_traffic
                if toggle.get("timestamp", 0) >= start_timestamp
            ]
        )
    except Exception as e:
        logger.error("Errore nel calcolo delle statistiche SISMA: %s", e, exc_info=1)

    # Calcola statistiche per DMG nel periodo selezionato
    dmg_mean = 0
    dmg_max = 0
    dmg_daily_toggles = 0

    dmg_stats_file = config_dict["dmg_stats_file"]
    dmg_traffic_file = config_dict["dmg_traffic_file"]

    try:
        if not os.path.exists(dmg_stats_file):
            raise FileNotFoundError(f"{dmg_stats_file} does not exist!")

        with open(dmg_stats_file, "r") as f:
            dmg_stats = json.load(f)

        # Filtra i dati in base al periodo selezionato
        filtered_dmg_stats = [
            stat for stat in dmg_stats if stat.get("timestamp", 0) >= start_timestamp
        ]

        # Calcola tempi medi e massimi sui dati filtrati
        if filtered_dmg_stats:
            dmg_mean = sum(stat.get("mean", 0) for stat in filtered_dmg_stats) / len(
                filtered_dmg_stats
            )
            dmg_max = max(stat.get("maximum_time", 0) for stat in filtered_dmg_stats)

        if not os.path.exists(dmg_traffic_file):
            raise FileNotFoundError(f"{dmg_traffic_file} does not exist!")

        with open(dmg_traffic_file, "r") as f:
            dmg_traffic = json.load(f)

        # Conta il numero di modifiche al traffico nel periodo selezionato
        dmg_daily_toggles = len(
            [
                toggle
                for toggle in dmg_traffic
                if toggle.get("timestamp", 0) >= start_timestamp
            ]
        )
    except Exception as e:
        logger.error("Errore nel calcolo delle statistiche DMG: %s", e, exc_info=1)

    # Calcola il tasso di successo nel periodo selezionato
    sisma_success_rate = 0
    dmg_success_rate = 0

    try:
        if not os.path.exists(sisma_stats_file):
            raise FileNotFoundError(f"{sisma_stats_file} does not exist!")

        with open(sisma_stats_file, "r") as f:
            sisma_stats = json.load(f)

        # Filtra per periodo
        filtered_stats = [
            stat for stat in sisma_stats if stat.get("timestamp", 0) >= start_timestamp
        ]

        # Calcola il tasso di successo totale nel periodo
        total_success = sum(stat.get("success_count", 0) for stat in filtered_stats)
        total_count = sum(stat.get("total_count", 0) for stat in filtered_stats)

        if total_count > 0:
            sisma_success_rate = total_success / total_count * 100
    except Exception as e:
        logger.error(
            "Errore nel calcolo del tasso di successo SISMA: %s", e, exc_info=1
        )

    try:
        if not os.path.exists(dmg_stats_file):
            raise FileNotFoundError(f"{dmg_stats_file} does not exist!")

        with open(dmg_stats_file, "r") as f:
            dmg_stats = json.load(f)

        # Filtra per periodo
        filtered_stats = [
            stat for stat in dmg_stats if stat.get("timestamp", 0) >= start_timestamp
        ]

        # Calcola il tasso di successo totale nel periodo
        total_success = sum(stat.get("success_count", 0) for stat in filtered_stats)
        total_count = sum(stat.get("total_count", 0) for stat in filtered_stats)

        if total_count > 0:
            dmg_success_rate = total_success / total_count * 100
    except Exception as e:
        logger.error("Errore nel calcolo del tasso di successo DMG: %s", e, exc_info=1)

    # Preparazione dati per i grafici
    sisma_data_points = []
    dmg_data_points = []

    try:
        if not os.path.exists(sisma_stats_file):
            raise FileNotFoundError(f"{sisma_stats_file} does not exist!")

        with open(sisma_stats_file, "r") as f:
            sisma_stats = json.load(f)

        # Filtra per periodo e ordina per timestamp
        filtered_stats = [
            stat for stat in sisma_stats if stat.get("timestamp", 0) >= start_timestamp
        ]
        filtered_stats.sort(key=lambda x: x.get("timestamp", 0))

        # Crea punti dati per il grafico
        for stat in filtered_stats:
            date_str = datetime.fromtimestamp(stat.get("timestamp", 0)).strftime(
                "%Y-%m-%d %H:%M"
            )
            sisma_data_points.append(
                {
                    "date": date_str,
                    "mean": stat.get("mean", 0),
                    "max": stat.get("maximum_time", 0),
                    "success_rate": (
                        (
                            stat.get("success_count", 0)
                            / stat.get("total_count", 1)
                            * 100
                        )
                        if stat.get("total_count", 0) > 0
                        else 0
                    ),
                }
            )
    except Exception as e:
        logger.error(
            "Errore nella preparazione dei dati del grafico SISMA: %s", e, exc_info=1
        )

    try:
        if not os.path.exists(dmg_stats_file):
            raise FileNotFoundError(f"{dmg_stats_file} does not exist!")

        with open(dmg_stats_file, "r") as f:
            dmg_stats = json.load(f)

        # Filtra per periodo e ordina per timestamp
        filtered_stats = [
            stat for stat in dmg_stats if stat.get("timestamp", 0) >= start_timestamp
        ]
        filtered_stats.sort(key=lambda x: x.get("timestamp", 0))

        # Crea punti dati per il grafico
        for stat in filtered_stats:
            date_str = datetime.fromtimestamp(stat.get("timestamp", 0)).strftime(
                "%Y-%m-%d %H:%M"
            )
            dmg_data_points.append(
                {
                    "date": date_str,
                    "mean": stat.get("mean", 0),
                    "max": stat.get("maximum_time", 0),
                    "success_rate": (
                        (
                            stat.get("success_count", 0)
                            / stat.get("total_count", 1)
                            * 100
                        )
                        if stat.get("total_count", 0) > 0
                        else 0
                    ),
                }
            )
    except Exception as e:
        logger.error(
            "Errore nella preparazione dei dati del grafico DMG: %s", e, exc_info=1
        )

    # Calcola periodo in formato stringa per la UI
    period_text = "Oggi"
    if period == "week":
        period_text = "Questa Settimana"
    elif period == "month":
        period_text = "Questo Mese"
    elif period == "all":
        period_text = "Tutti i Dati"

    return jsonify(
        {
            "sisma_mean": sisma_mean,
            "sisma_max": sisma_max,
            "sisma_daily_toggles": sisma_daily_toggles,
            "sisma_success_rate": sisma_success_rate,
            "dmg_mean": dmg_mean,
            "dmg_max": dmg_max,
            "dmg_daily_toggles": dmg_daily_toggles,
            "dmg_success_rate": dmg_success_rate,
            "sisma_data_points": sisma_data_points,
            "dmg_data_points": dmg_data_points,
            "period": period,
            "period_text": period_text,
            "timestamp": int(time.time()),
        }
    )


@bp.route("/api/firewall_status")
@login_required
def api_firewall_status():
    """
    Restituisce un JSON con lo stato dettagliato delle regole del firewall.
    """
    try:
        # Ottieni tutte le regole dal firewall
        all_rules_response = firewall_manager.get_all_rules()
        rule_details = []

        if all_rules_response and "rows" in all_rules_response:
            for rule in all_rules_response["rows"]:
                # Ottieni i dettagli della regola
                details = firewall_manager.get_rule_details(rule.get("uuid"))

                # Estrai il DT dal nome se presente
                dt_type = ""
                name = rule.get("description", "")

                dt_type, name = extract_dt_type_and_name(name)

                # Aggiungi alla lista dei dettagli
                rule_details.append(
                    {
                        "uuid": rule.get("uuid", ""),
                        "name": name,
                        "dt": dt_type,
                        "enabled": rule.get("enabled") == "1",
                        "action_from_rule": rule.get("action", "unknown"),
                        "action_from_details": details.get("action", "unknown"),
                        "type": details.get("type", "unknown"),
                        "raw_rule": rule,
                        "raw_details": details,
                    }
                )

        return jsonify({"total_rules": len(rule_details), "rules": rule_details})

    except Exception as e:
        logger.error("Errore nell'API firewall_status: %s", e, exc_info=1)
        return jsonify({"error": str(e)})


@bp.route("/api/access_stats")
@login_required
def access_stats():
    """API endpoint per statistiche accessi"""
    access_history = secure_access_manager.get_access_history(limit=100)

    # Calcola statistiche per grafici
    hourly_stats = {}
    resource_stats = {}
    user_stats = {}

    for access in access_history:
        # Statistiche orarie
        hour = datetime.fromtimestamp(access["timestamp"]).strftime("%H:00")
        hourly_stats[hour] = hourly_stats.get(hour, 0) + 1

        # Statistiche per risorsa
        resource = access.get("dt_name", "Unknown")
        resource_stats[resource] = resource_stats.get(resource, 0) + 1

        # Statistiche per utente
        user = access.get("user_id", "Unknown")
        user_stats[user] = user_stats.get(user, 0) + 1

    return jsonify(
        {
            "hourly_stats": hourly_stats,
            "resource_stats": resource_stats,
            "user_stats": user_stats,
            "total_accesses": len(access_history),
            "active_accesses": len(
                [a for a in access_history if a.get("status") == "active"]
            ),
        }
    )


# Endpoint per ottenere gli accessi attivi
@bp.route("/api/active_accesses")
@login_required
def api_active_accesses():
    """API per ottenere gli accessi attivi in tempo reale"""
    access_history = secure_access_manager.get_access_history(limit=50)
    active_accesses = []

    # Filtra solo gli accessi attivi
    for access in access_history:
        if access.get("status") == "active":
            # Aggiungi il nome del DT per la visualizzazione
            if access.get("resource_type") == "DT":
                if access.get("resource_id") == "1":
                    access["dt_name"] = "SISMA"
                elif access.get("resource_id") == "2":
                    access["dt_name"] = "DMG"
            active_accesses.append(access)

    return jsonify({"active_accesses": active_accesses, "timestamp": int(time.time())})


# Endpoint per controllare lo stato di connessione dei Digital Twin
@bp.route("/api/connection_status/<dt_name>")
@login_required
def check_connection_status(dt_name):
    """API per verificare rapidamente lo stato di connessione di un DT"""
    dt_name = dt_name.lower()
    if dt_name not in ["sisma", "dmg"]:
        return jsonify({"error": "Digital Twin non valido", "connected": False})

    # Verifica lo stato della connessione
    if dt_name == "sisma":
        stats_file = config_dict["sisma_stats_file"]
    else:
        stats_file = config_dict["dmg_stats_file"]

    connection_ok = False

    try:
        if os.path.exists(stats_file):
            with open(stats_file, "r") as f:
                stats = json.load(f)
                if stats and isinstance(stats, list):
                    # Controlla che l'ultimo aggiornamento sia recente
                    last_update = stats[-1].get("timestamp", 0)
                    current_time = int(time.time())
                    if (current_time - last_update) < 30 and stats[-1].get(
                        "connection_status"
                    ) == "ok":
                        connection_ok = True
    except Exception:
        connection_ok = False

    return jsonify(
        {"dt_name": dt_name, "connected": connection_ok, "timestamp": int(time.time())}
    )
