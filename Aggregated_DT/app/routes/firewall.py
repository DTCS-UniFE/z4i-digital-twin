import json
import logging

from app.config import config_dict
from app.decorators.require_login import login_required
from app.services.firewall_manager import get_fw_man_instance
from app.services.secure_access_manager import get_sec_acc_man_instance
from app.utility.misc import extract_dt_type_and_name
from flask import Blueprint, jsonify, render_template, request, session

logger = logging.getLogger(__name__)

bp = Blueprint("firewall", __name__)

# Recupera le istanze globali
firewall_manager = get_fw_man_instance()
secure_access_manager = get_sec_acc_man_instance()


@bp.route("/firewall_dashboard")
@login_required
def firewall_dashboard():
    try:
        all_rules_response = firewall_manager.get_all_rules()
        logger.debug("Risposta API firewall: %s...", json.dumps(all_rules_response))
        rules = []

        if all_rules_response and "rows" in all_rules_response:
            for rule in all_rules_response["rows"]:
                # Ottieni i dettagli completi della regola
                rule_details = firewall_manager.get_rule_details(rule.get("uuid"))

                logger.info(
                    f"Rule {rule.get('uuid')} action: {rule_details.get('action', 'N/A')}"
                )

                dt_type = ""
                name = rule.get("description", "")

                dt_type, name = extract_dt_type_and_name(name)

                # Assicurati di ottenere l'azione corretta dai dettagli della regola
                rule_details = firewall_manager.get_rule_details(rule.get("uuid"))
                action = rule_details.get("action", "unknown")

                rules.append(
                    {
                        "dt": dt_type,
                        "name": name,
                        "source": rule_details.get("source_net", "any"),
                        "destination": rule_details.get("destination_net", "any"),
                        "protocol": rule_details.get("protocol", "any"),
                        "port": rule_details.get("destination_port", ""),
                        "uuid": rule.get("uuid", ""),
                        "action": action,  # Usa l'azione estratta correttamente
                        "state": (
                            "Attiva" if rule.get("enabled") == "1" else "Disattiva"
                        ),
                    }
                )

        logger.info("Regole elaborate: %d, tutte le regole: %s", len(rules), rules)
        return render_template("firewall_dashboard.html", rules=rules)

    except Exception as e:
        logger.error(f"Errore nel recupero delle regole: {str(e)}")
        return render_template("firewall_dashboard.html", rules=[], error=str(e))


@bp.route("/firewall/rule/<uuid>", methods=["GET", "POST", "DELETE"])
@login_required
def manage_rule(uuid):
    if request.method == "GET":
        rule = firewall_manager.get_rule_details(uuid)
        return jsonify(rule)
    elif request.method == "DELETE":
        result = firewall_manager.delete_rule(uuid)
        return jsonify({"success": result})
    elif request.method == "POST":
        action = request.form.get("action")
        if action == "toggle":
            result = firewall_manager.toggle_rule(
                uuid, request.form.get("enable") == "true"
            )
            return jsonify({"success": result})
    return jsonify({"error": "Invalid request"}), 400


@bp.route("/firewall_status")
@login_required
def firewall_status():
    """
    Endpoint per ottenere lo stato corrente delle regole del firewall
    """
    status = {}
    rule_uuids = config_dict["rule_uuids"]

    for _, uuid in rule_uuids.items():
        rule_details = firewall_manager.get_rule_details(uuid)
        logger.info("Dettagli regola: %s", rule_details)
        if rule_details:
            status[uuid] = {
                "state": (
                    "Attiva" if rule_details.get("enabled", "0") == "1" else "Disattiva"
                ),
                "name": rule_details.get("name", "Sconosciuta"),
            }

    return jsonify(status)


@bp.route("/firewall/available_rules")
@login_required
def available_rules():
    """Endpoint per ottenere le regole disponibili da OPNsense"""
    rules = firewall_manager.list_available_rules()
    return jsonify(rules)


def handle_create_rule(request):
    rule_data = {
        "name": request.form.get("name"),
        "source": request.form.get("source"),
        "destination": request.form.get("destination"),
        "protocol": request.form.get("protocol"),
        "port": request.form.get("port", ""),
        "dt_id": request.form.get("dt_id", ""),
        "action": request.form.get("rule_action"),
    }

    # Verifica campi obbligatori
    required_fields = {
        "name": rule_data["name"],
        "source": rule_data["source"],
        "destination": rule_data["destination"],
        "protocol": rule_data["protocol"],
    }

    if not all(required_fields.values()):
        logger.error("Dati mancanti nella creazione della regola: %s", rule_data)
        return (
            jsonify(
                {
                    "success": False,
                    "error": "I campi nome, sorgente, destinazione e protocollo sono obbligatori",
                }
            ),
            400,
        )

    # Verifica duplicati
    if firewall_manager.check_duplicate_rule(rule_data):
        logger.warning("Tentativo di creare una regola duplicata: %s", rule_data)
        return (
            jsonify(
                {
                    "success": False,
                    "error": "Esiste già una regola con questi parametri",
                }
            ),
            400,
        )

    result = firewall_manager.create_rule(rule_data)
    if result.get("success"):
        logger.info("Regola creata con successo: %s", rule_data)
        return (
            jsonify({"success": True, "message": "Regola creata con successo"}),
            200,
        )
    else:
        logger.error("Errore nella creazione della regola: %s", result.get("error"))
        return jsonify({"success": False, "error": result.get("error")}), 400


def handle_delete_rule(request):
    uuid = request.form.get("rule_uuid")
    if not uuid:
        logger.error("Tentativo di eliminazione senza UUID")
        return jsonify({"success": False, "error": "UUID regola mancante"}), 400

    logger.info("Tentativo di eliminazione regola con UUID: %s", uuid)
    if firewall_manager.delete_rule(uuid):
        logger.info("Regola %s eliminata con successo", uuid)
        return (
            jsonify({"success": True, "message": "Regola eliminata con successo"}),
            200,
        )
    else:
        logger.error("Errore nell'eliminazione della regola %s", uuid)
        return (
            jsonify(
                {
                    "success": False,
                    "error": "Errore nell'eliminazione della regola",
                }
            ),
            400,
        )


def handle_toggle_rule(request):
    uuid = request.form.get("rule_uuid")
    enable = request.form.get("enable") == "true"

    if not uuid:
        logger.error("Tentativo di toggle senza UUID")
        return jsonify({"success": False, "error": "UUID regola mancante"}), 400

    logger.info(
        "Tentativo di toggle regola %s a %s",
        uuid,
        "attiva" if enable else "disattiva",
    )

    result = firewall_manager.toggle_rule(uuid, enable)

    if result:
        logger.info("Stato regola %s modificato con successo", uuid)
        return (
            jsonify(
                {
                    "success": True,
                    "message": f"Regola {'attivata' if enable else 'disattivata'} con successo",
                }
            ),
            200,
        )
    else:
        logger.error("Errore nel toggle della regola %s", uuid)
        return (
            jsonify(
                {
                    "success": False,
                    "error": "Errore nella modifica dello stato della regola",
                }
            ),
            400,
        )


def handle_update_rule(request):
    uuid = request.form.get("rule_uuid")
    if not uuid:
        logger.error("Tentativo di aggiornamento senza UUID")
        return jsonify({"success": False, "error": "UUID regola mancante"}), 400

    rule_data = {
        "name": request.form.get("name"),
        "source": request.form.get("source"),
        "destination": request.form.get("destination"),
        "protocol": request.form.get("protocol"),
        "port": request.form.get("port", ""),
        "dt_id": request.form.get("dt_id", ""),
        "action": request.form.get("rule_action"),
    }

    # Verifica campi obbligatori
    required_fields = {
        "name": rule_data["name"],
        "source": rule_data["source"],
        "destination": rule_data["destination"],
        "protocol": rule_data["protocol"],
    }

    if not all(required_fields.values()):
        logger.error("Dati mancanti nell'aggiornamento della regola: %s", rule_data)
        return (
            jsonify(
                {
                    "success": False,
                    "error": "I campi nome, sorgente, destinazione e protocollo sono obbligatori",
                }
            ),
            400,
        )

    logger.info(f"Tentativo di aggiornamento regola {uuid}: {rule_data}")
    result = firewall_manager.update_rule(uuid, rule_data)
    if result.get("success"):
        logger.info(f"Regola {uuid} aggiornata con successo")
        return (
            jsonify({"success": True, "message": "Regola aggiornata con successo"}),
            200,
        )
    else:
        logger.error(
            f"Errore nell'aggiornamento della regola {uuid}: {result.get('error')}"
        )
        return jsonify({"success": False, "error": result.get("error")}), 400


@bp.route("/config/firewall", methods=["POST"])
@login_required
def config_firewall():
    try:
        action = request.form.get("action")
        user_id = session.get("user_id", "unknown")

        # Usa secure_access per tracciare l'operazione
        with secure_access_manager.secure_access("FIREWALL", "CONFIG", user_id, action):
            logger.info("Richiesta firewall ricevuta: action=%s", action)

            match action:
                case "create":
                    return handle_create_rule(request)
                case "delete":
                    return handle_delete_rule(request)
                case "toggle":
                    return handle_toggle_rule(request)
                case "update":
                    return handle_update_rule(request)
                case _:
                    logger.error("Azione non valida ricevuta: %s", action)
                    return (
                        jsonify({"success": False, "error": "Azione non valida"}),
                        400,
                    )

    except Exception as e:
        logger.error(f"Errore nella configurazione del firewall: {str(e)}")
        return jsonify({"success": False, "error": str(e)}), 500
