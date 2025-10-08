import json
import os
import traceback

import requests
from app.config import config_dict
from app.decorators.require_login import login_required
from app.services import firewall_manager
from app.utility.misc import extract_dt_type_and_name
from flask import Blueprint, jsonify

bp = Blueprint("debug", __name__)


@bp.route("/debug_dmg")
@login_required
def debug_dmg():
    """Endpoint di debug per visualizzare lo stato del DMG"""
    base_dir = config_dict["dmg_base_dir"]
    stats_file = os.path.join(base_dir, "stats", "stats.json")

    debug_info = {
        "files_in_dir": os.listdir(base_dir) if os.path.exists(base_dir) else [],
        "stats_exists": os.path.exists(stats_file),
        "stats_content": None,
        "data_files": {},
    }

    # Carica stats.json
    if os.path.exists(stats_file):
        try:
            with open(stats_file, "r") as f:
                debug_info["stats_content"] = json.load(f)
        except Exception as e:
            debug_info["stats_error"] = str(e)

    # Carica i file di dati
    for filename in os.listdir(base_dir):
        if (
            filename.endswith(".json")
            and not filename.startswith("stats")
            and not filename.startswith("traffic_status")
        ):
            file_path = os.path.join(base_dir, filename)
            try:
                with open(file_path, "r") as f:
                    debug_info["data_files"][filename] = json.load(f)
            except Exception as e:
                debug_info["data_files"][filename] = {"error": str(e)}

    # Aggiungi informazioni sulla connessione
    try:
        response = requests.get(
            f"http://{config_dict['dt_dmg_host']}:{config_dict['dt_dmg_port']}/api/get_status",
            timeout=5,
        )
        debug_info["api_test"] = {
            "status_code": response.status_code,
            "content": response.json() if response.status_code == 200 else None,
        }
    except Exception as e:
        debug_info["api_test"] = {"error": str(e)}

    return jsonify(debug_info)


@bp.route("/debug/rule/<uuid>")
@login_required
def debug_rule(uuid):
    """Endpoint temporaneo per debug di una regola specifica."""
    try:
        # Ottieni i dettagli raw dalla API
        rule_details_raw = firewall_manager.get_rule_details(uuid)

        # Ottieni come viene processata dal controller
        rule_processed = None
        all_rules_response = firewall_manager.get_all_rules()
        if all_rules_response and "rows" in all_rules_response:
            for rule in all_rules_response["rows"]:
                if rule.get("uuid") == uuid:
                    # Riproduci il codice che processa la regola
                    rule_details = firewall_manager.get_rule_details(rule.get("uuid"))

                    # Estrai il DT dal nome se presente nel formato "DT_X_..."
                    dt_type = ""
                    name = rule.get("description", "")

                    dt_type, name = extract_dt_type_and_name(name)

                    rule_processed = {
                        "dt": dt_type,
                        "name": name,
                        "source": rule_details.get("source_net", "any"),
                        "destination": rule_details.get("destination_net", "any"),
                        "protocol": rule_details.get("protocol", "any"),
                        "port": rule_details.get("destination_port", ""),
                        "uuid": rule.get("uuid", ""),
                        # vvv Qui è dove l'azione viene presa
                        "action": rule_details.get("action", "pass"),
                        "state": (
                            "Attiva" if rule.get("enabled") == "1" else "Disattiva"
                        ),
                    }
                    break

        # Restituisci tutte le informazioni raccolte
        return jsonify(
            {
                "uuid": uuid,
                "raw_api_response": rule_details_raw,
                "processed_for_ui": rule_processed,
                "action_in_raw": rule_details_raw.get("action", "N/A"),
                "action_processed": (
                    rule_processed.get("action", "N/A") if rule_processed else "N/A"
                ),
            }
        )

    except Exception as e:
        return jsonify({"error": str(e), "traceback": traceback.format_exc()})
