import json
import logging
import os
import time
from pathlib import Path

import requests
from app.config import config_dict

logger = logging.getLogger(__name__)

fw_man = None


class FirewallManager:
    def __init__(
        self,
        api_url: str,
        api_key: str,
        api_secret: str,
        verify_ssl: bool = False,
        state_file: str = "firewall_state.json",
    ):
        """
        Inizializza il manager del firewall con le credenziali e l'URL dell'API.
        :param api_url: URL base dell'API (es. "https://192.168.41.69")
        :param api_key: API key per l'autenticazione
        :param api_secret: API secret per l'autenticazione
        :param verify_ssl: Se False, disabilita la verifica SSL (utile per test in ambienti interni)
        :param state_file: Percorso al file di stato del firewall
        """
        self.api_url = api_url.rstrip("/")
        self.api_key = api_key
        self.api_secret = api_secret
        self.verify_ssl = verify_ssl
        self.rule_uuids = config_dict["rule_uuids"]
        self.dt_names = config_dict["dt_names"]

        # path al file di cache locale
        self.state_file = Path(state_file)
        if not self.state_file.exists():
            # inizializza cache vuota
            self.state_file.write_text(json.dumps({"rules": []}, indent=2))

    def get_rule_details(self, rule_uuid: str) -> dict:
        """
        Ottiene i dettagli di una regola specifica.
        :param rule_uuid: UUID della regola
        :return: Dizionario con i dettagli della regola
        """
        url = f"{self.api_url}/api/firewall/filter/getRule/{rule_uuid}"
        try:
            response = requests.get(
                url,
                auth=(self.api_key, self.api_secret),
                verify=self.verify_ssl,
                timeout=10,
            )
            response.raise_for_status()
            result = response.json()

            logger.debug(
                "Risposta API per %s: %s...", rule_uuid, json.dumps(result)[:200]
            )

            # I dettagli sono annidati sotto 'rule'
            if "rule" in result:
                rule_data = result["rule"]

                action = "pass"  # Valore predefinito

                # Estrai l'azione corretta esaminando la struttura completa
                if isinstance(rule_data.get("action"), dict):
                    # Cerca l'azione selezionata nel dizionario
                    for act_key, act_value in rule_data["action"].items():
                        if (
                            isinstance(act_value, dict)
                            and act_value.get("selected") == 1
                        ):
                            action = act_key
                            logger.debug(
                                "Azione trovata nel dizionario 'action': %s", action
                            )
                            break
                elif rule_data.get("action"):
                    # Se è una stringa diretta
                    action = rule_data.get("action")
                    logger.debug("Azione trovata direttamente: %s", action)
                # Se non troviamo un'azione chiara, controlla il campo 'type'
                if rule_data.get("type"):
                    action = rule_data.get("type")
                    logger.debug("Azione presa dal campo 'type': %s", action)

                return {
                    "enabled": rule_data.get("enabled"),
                    "source_net": rule_data.get("source_net"),
                    "destination_net": rule_data.get("destination_net"),
                    "protocol": self._extract_protocol(rule_data),
                    "destination_port": rule_data.get("destination_port", "any"),
                    "description": rule_data.get("description"),
                    "action": action,
                }
            return {}
        except requests.RequestException as e:
            logger.error(
                "Errore nel recupero dettagli regola %s: %s", rule_uuid, e, exc_info=1
            )
            return {}

    def _extract_protocol(self, rule_data):
        """
        Estrae il protocollo dalla struttura della regola.
        """
        protocol = "any"
        if isinstance(rule_data.get("protocol"), dict):
            # Cerca il protocollo selezionato
            for proto, value in rule_data["protocol"].items():
                if isinstance(value, dict) and value.get("selected") == 1:
                    protocol = proto
                    break
        elif rule_data.get("protocol"):
            protocol = rule_data.get("protocol")
        return protocol

    def is_connected(self):
        """Verifica se la connessione al firewall è attiva"""
        try:
            # Prova ad ottenere una risposta semplice dal firewall
            response = requests.get(
                f"{self.api_url}/api/core/firmware/status",
                auth=(self.api_key, self.api_secret),
                verify=self.verify_ssl,
                timeout=5,
            )
            return response.status_code == 200
        except requests.RequestException:
            return False

    def create_rule(self, rule_data: dict, interface: str = "opt2") -> dict:
        url = f"{self.api_url}/api/firewall/filter/addRule"

        # Gestisci la descrizione in base alla presenza del dt_id
        description = rule_data.get("name")
        if rule_data.get("dt_id"):
            description = f"DT_{rule_data['dt_id']}_{rule_data['name']}"

        # Log dettagliato dei dati di input
        logger.debug(
            "Dati di input per la creazione regola: %s", json.dumps(rule_data, indent=2)
        )

        # Ottieni l'elenco delle interfacce disponibili
        available_interfaces = self.get_available_interfaces()
        logger.debug("Interfacce disponibili: %s", available_interfaces)

        interface = interface.lower()
        if interface not in available_interfaces:
            return {
                "error": f"Interfaccia selezionata {interface} non è fra le interfacce disponibili"
            }

        # Formatta correttamente il protocollo per OPNsense
        protocol = rule_data.get("protocol", "TCP").lower()

        # Usa la nuova funzione per ottenere la struttura corretta del protocollo
        protocol_data = self.get_protocol_structure(protocol)
        # Sembra che il protocollo debba essere in maiuscolo o non viene riconosciuto
        protocol = protocol_data.upper()
        logger.debug(
            "Struttura protocollo: %s, da inviare: %s",
            json.dumps(protocol_data, indent=2),
            protocol,
        )

        # Costruisci il payload con i parametri corretti per l'interfaccia WAN
        opnsense_data = {
            "rule": {
                "enabled": "1",
                "action": rule_data.get("action", "pass"),
                "quick": "1",
                "interface": interface,
                "interfacenot": "0",
                "direction": "in",
                "ipprotocol": "inet",
                "protocol": protocol,  # Usa la stringa semplice del protocollo
                "source": {"net": rule_data.get("source", "any")},
                "destination": {"net": rule_data.get("destination", "any")},
                "destination_port": (
                    str(rule_data.get("port", "")) if rule_data.get("port") else ""
                ),
                "description": description,
                "log": "1",
                "gateway": "",
                "type": "pass",
                "state_type": "keep state",
            }
        }

        logger.debug(
            "Dati formattati per OPNsense: %s", json.dumps(opnsense_data, indent=2)
        )

        try:
            # Prima otteniamo un savepoint
            save_url = f"{self.api_url}/api/firewall/filter/savepoint"
            save_response = requests.post(
                save_url, auth=(self.api_key, self.api_secret), verify=self.verify_ssl
            )
            logger.debug("Risposta savepoint completa: %s", save_response.text)
            logger.debug("Risposta savepoint status: %s", save_response.status_code)

            # Poi creiamo la regola
            logger.debug("Inviando richiesta a: %s", url)
            response = requests.post(
                url,
                json=opnsense_data,
                auth=(self.api_key, self.api_secret),
                verify=self.verify_ssl,
                timeout=30,
            )
            logger.debug(
                "Risposta dalla creazione regola: Status %s, Body: %s",
                response.status_code,
                response.text,
            )

            # Analisi dettagliata della risposta
            if response.status_code != 200:
                logger.error("Status code non valido: %s", response.status_code)
                return {
                    "error": "Errore HTTP %s: %s"
                    % (response.status_code, response.text)
                }

            result = response.json()
            logger.debug("Risposta JSON parsificata: %s", json.dumps(result, indent=2))

            if result.get("result") == "saved":
                apply_result = self.apply_changes()
                logger.debug("Risultato apply_changes: %s", apply_result)
                if apply_result:
                    return {
                        "success": True,
                        "message": "Regola creata con successo",
                    }
                else:
                    return {"error": "Errore nell'applicare le modifiche"}
            else:
                # Log dettagliato dell'errore
                logger.error(
                    "La risposta non contiene 'result' = 'saved': %s",
                    json.dumps(result, indent=2),
                )
                # Cerchiamo di ottenere un messaggio di errore più specifico
                error_message = "Errore sconosciuto"
                if "validations" in result:
                    error_message = "Errori di validazione: %s" % json.dumps(
                        result["validations"]
                    )
                elif "status" in result:
                    error_message = "Status: %s" % result["status"]
                return {"error": error_message}
        except json.JSONDecodeError as e:
            logger.error("Errore nel parsing JSON della risposta: %s", e, exc_info=1)
            return {"error": "Risposta non valida: %s" % response.text[:200]}
        except Exception as e:
            logger.error(
                "Eccezione durante la creazione della regola: %s", e, exc_info=1
            )
            return {"error": str(e)}

    def get_available_interfaces(self) -> list:
        """
        Ottiene l'elenco delle interfacce disponibili dal firewall
        :return: Lista delle interfacce disponibili
        """
        try:
            url = f"{self.api_url}/api/interfaces/overview/interfaces_info"

            response = requests.get(
                url, auth=(self.api_key, self.api_secret), verify=self.verify_ssl
            )

            data = response.json()

            interface_names = [
                iface["identifier"]
                for iface in data["rows"]
                if iface.get("identifier") and iface != "lo0"
            ]

            return interface_names
        except Exception as e:
            logger.error("Errore nel recupero delle interfacce: %s", e, exc_info=1)
            # In caso di errore restituiamo le interfacce che abbiamo definito nel
            # nostro deployment automatico con Vagrant
            return ["wan", "lan", "opt1", "opt2"]

    def get_protocol_structure(self, protocol_name: str) -> str:
        """
        Restituisce la struttura corretta del protocollo basata sul nome
        :param protocol_name: Nome del protocollo (tcp, udp, any, ecc.)
        :return: Il formato corretto del protocollo per l'API OPNsense
        """
        # Nelle nuove versioni di OPNsense, il protocollo potrebbe essere una stringa semplice
        protocol_name = protocol_name.lower()

        # Mappa dei protocolli validi
        valid_protocols = [
            "any",
            "tcp",
            "udp",
            "tcp/udp",
            "icmp",
            "igmp",
            "carp",
            "pfsync",
            "esp",
        ]

        if protocol_name in valid_protocols:
            return protocol_name
        else:
            # Default to any if unknown
            return "any"

    def toggle_rule(self, rule_uuid: str, enable: bool) -> bool:
        """
        Attiva o disattiva una regola esistente.
        :param rule_uuid: UUID della regola da modificare
        :param enable: True per attivare, False per disattivare
        :return: True se l'operazione è riuscita, False altrimenti
        """
        try:
            # Crea savepoint prima della modifica
            save_url = f"{self.api_url}/api/firewall/filter/savepoint"
            save_response = requests.post(
                save_url, auth=(self.api_key, self.api_secret), verify=self.verify_ssl
            )
            save_response.raise_for_status()
            logger.debug("Savepoint creato")

            # In OPNsense, enabled="1" significa checkbox selezionata (regola attiva)
            # enabled="0" significa checkbox deselezionata (regola disattiva)
            url = f"{self.api_url}/api/firewall/filter/toggleRule/{rule_uuid}/{'1' if enable else '0'}"

            logger.debug("Toggle regola %s - URL: %s", rule_uuid, url)
            response = requests.post(
                url,
                auth=(self.api_key, self.api_secret),
                verify=self.verify_ssl,
                timeout=10,
            )
            logger.debug(
                "Risposta toggle: %s - %s", response.status_code, response.text
            )

            if response.status_code == 200:
                # Applica le modifiche
                apply_result = self.apply_changes()
                logger.debug("Risultato apply_changes: %s", apply_result)
                return apply_result

            logger.error("Errore nella chiamata toggle: %s", response.status_code)
            return False
        except requests.RequestException as e:
            logger.error(
                "Errore nel toggle della regola %s: %s", rule_uuid, e, exc_info=1
            )
            return False

    def toggle_rule_by_dt(self, enable_port: bool, dt: int) -> bool:
        """
        Attiva o disattiva una regola del firewall per un Digital Twin specifico.
        Mantiene la compatibilità con la vecchia funzione toggle_rule.

        Args:
            enable_port (bool): True per abilitare la porta, False per disabilitarla
            dt (int): ID del Digital Twin (1 per SISMA, 2 per DMG)

        Returns:
            bool: True se l'operazione è riuscita, False altrimenti
        """
        try:
            dt_str = str(dt)
            if dt_str not in self.rule_uuids:
                logger.error("UUID non trovato per il Digital Twin %s", dt)
                return False

            rule_uuid = self.rule_uuids[dt_str]
            dt_name = self.dt_names.get(dt_str, f"DT_{dt}")

            logger.debug(
                "Modificando stato traffico per %s a %s",
                dt_name,
                "aperto" if enable_port else "chiuso",
            )

            # In OPNsense, la regola abilitata (1) consente il traffico PASSANTE
            # quindi enable_port=True -> enable=True (per abilitare la regola)
            # e viceversa

            # Chiamata al metodo toggle_rule
            result = self.toggle_rule(rule_uuid, enable_port)
            return result
        except Exception as e:
            logger.error("Errore in toggle_rule_by_dt: %s", e, exc_info=1)

    def delete_rule(self, rule_uuid: str) -> bool:
        """
        Elimina una regola esistente.
        :param rule_uuid: UUID della regola da eliminare
        :return: True se la regola è stata eliminata con successo, False altrimenti
        """
        try:
            # Verifica che la regola esista
            rule_details = self.get_rule_details(rule_uuid)
            if not rule_details:
                logger.error("Regola %s non trovata", rule_uuid)
                return False

            logger.info(
                "Eliminazione regola %s - dettagli: %s", rule_uuid, rule_details
            )

            # Crea savepoint
            save_url = f"{self.api_url}/api/firewall/filter/savepoint"
            save_response = requests.post(
                save_url, auth=(self.api_key, self.api_secret), verify=self.verify_ssl
            )
            save_response.raise_for_status()
            logger.debug("Savepoint creato: %s", save_response.text)

            # Elimina regola
            delete_url = f"{self.api_url}/api/firewall/filter/delRule/{rule_uuid}"  # Nota: cambiato da deleteRule a delRule
            logger.debug("Tentativo eliminazione regola URL: %s", delete_url)

            response = requests.post(
                delete_url,
                auth=(self.api_key, self.api_secret),
                verify=self.verify_ssl,
                timeout=10,
            )
            logger.info(
                "Risposta eliminazione: %s - %s", response.status_code, response.text
            )
            response.raise_for_status()

            if response.status_code == 200:
                return self.apply_changes()
            return False
        except requests.RequestException as e:
            logger.error(
                "Errore nell'eliminazione della regola %s: %s", rule_uuid, e, exc_info=1
            )
            return False

    def get_all_rules(self, interface: str = "opt2") -> dict:
        """
        Recupera tutte le regole dal firewall OPNsense relative all'interfaccia specificata
        o, di default, dell'interfaccia OPT2.
        :return: Dizionario con le regole
        """
        # Ora utilizziamo l'API searchRule specificando l'interfaccia
        url = f"{self.api_url}/api/firewall/filter/searchRule?current=1&rowCount=100&interface={interface}"
        try:
            logger.debug("Chiamata API a: %s", url)
            response = requests.get(
                url,
                auth=(self.api_key, self.api_secret),
                verify=self.verify_ssl,
                timeout=10,
            )
            logger.debug("Status code: %s", response.status_code)
            logger.debug("Response body: %s...", response.text[:500])
            response.raise_for_status()

            # Verifica se la risposta è valida JSON
            try:
                result = response.json()
                logger.info("Recuperate %s regole", len(result.get("rows", [])))
                return result
            except json.JSONDecodeError as e:
                logger.error("Errore nel parsing JSON: %s", e, exc_info=1)
                logger.error("Response non valida: %s", response.text[:200])
                return {"rows": []}
        except requests.RequestException as e:
            logger.error("Errore nel recupero delle regole: %s", e, exc_info=1)
            return {"rows": []}

    def check_duplicate_rule(self, rule_data):
        """Verifica se esiste già una regola con gli stessi parametri"""
        all_rules = self.get_all_rules()
        if "filter" in all_rules and "rules" in all_rules["filter"]:
            for existing_rule in all_rules["filter"]["rules"].get("rule", {}).values():
                ex_src_net = existing_rule.get("source_net", "ex_src_net")
                ex_dst_net = existing_rule.get("destination_net", "ex_dst_net")
                ex_proto = existing_rule.get("protocol", "ex_proto")
                ex_dst_port = existing_rule.get("destination_port", "ex_port")
                new_src = rule_data.get("source", "new_src")
                new_dst = rule_data.get("destination", "new_dst")
                new_proto = rule_data.get("protocol", "new_proto")
                new_port = str(rule_data.get("port", "new_port"))
                if (
                    ex_src_net == new_src
                    and ex_dst_net == new_dst
                    and ex_proto == new_proto
                    and ex_dst_port == new_port
                ):
                    return True
        return False

    def apply_changes(self) -> bool:
        """Applica le modifiche e aspetta la conferma"""
        apply_url = f"{self.api_url}/api/firewall/filter/apply"

        try:
            logger.debug("Invio richiesta apply a: %s", apply_url)
            apply_response = requests.post(
                apply_url,
                auth=(self.api_key, self.api_secret),
                verify=self.verify_ssl,
                timeout=30,  # Aumenta il timeout a 30 secondi
            )
            logger.debug(
                "Risposta apply: %s - %s",
                apply_response.status_code,
                apply_response.text,
            )
            if apply_response.status_code != 200:
                logger.error(
                    "Apply ha restituito status code: %s", apply_response.status_code
                )
                return False

            try:
                result = apply_response.json()
                if result.get("status").lower().strip() == "ok":
                    logger.debug("Apply completato con successo")
                else:
                    logger.warning(
                        "Apply ha restituito status non-ok: %s",
                        result.get("status"),
                    )
            except json.JSONDecodeError:
                logger.warning(
                    "Risposta apply non è JSON valido: %s", apply_response.text
                )
            return True

        except Exception as e:
            logger.error("Eccezione nell'applicare le modifiche: %s", e, exc_info=1)
            return False

    def update_rule(self, uuid: str, rule_data: dict) -> dict:
        """
        Aggiorna una regola esistente del firewall
        :param uuid: UUID della regola da aggiornare
        :param rule_data: Nuovi dati della regola
        :return: Dizionario con il risultato dell'operazione
        """
        try:
            # Gestisci la descrizione mantenendo il DT se presente
            original_rule = self.get_rule_details(uuid)
            description = rule_data.get("name")

            # Se c'è un dt_id nel form, usalo per costruire il nome
            if rule_data.get("dt_id"):
                description = f"DT_{rule_data['dt_id']}_{description}"
            # Se non c'è un dt_id ma la regola originale aveva un prefisso DT, mantienilo
            elif original_rule.get("description", "").startswith("DT_"):
                dt_prefix = "_".join(original_rule["description"].split("_")[:2])
                description = f"{dt_prefix}_{description}"

            url = f"{self.api_url}/api/firewall/filter/setRule/{uuid}"

            # Ottieni il formato corretto del protocollo
            protocol = rule_data.get("protocol", "any").lower()
            protocol_value = self.get_protocol_structure(protocol)

            opnsense_data = {
                "rule": {
                    "enabled": "1",  # Assicuriamoci che la regola sia abilitata
                    "sequence": "1",
                    "action": rule_data.get("action", "pass"),
                    "quick": "1",
                    "interface": "wan",  # Usa stringa invece di array
                    "interfacenot": "0",
                    "direction": "in",
                    "ipprotocol": "inet",
                    "protocol": protocol_value,  # Usiamo il formato corretto del protocollo
                    "source": {"net": rule_data.get("source", "any")},
                    "destination": {"net": rule_data.get("destination", "any")},
                    "destination_port": (
                        str(rule_data.get("port", "")) if rule_data.get("port") else ""
                    ),
                    "description": description,
                    "log": "1",
                    "type": "pass",
                    "state_type": "keep state",
                }
            }

            logger.info(
                "Aggiornamento regola %s: %s", uuid, json.dumps(opnsense_data, indent=2)
            )
            response = requests.post(
                url,
                json=opnsense_data,
                auth=(self.api_key, self.api_secret),
                verify=self.verify_ssl,
                timeout=30,
            )
            response.raise_for_status()
            result = response.json()

            if result.get("result") == "saved":
                # Applica le modifiche
                if self.apply_changes():
                    return {
                        "success": True,
                        "message": "Regola aggiornata con successo",
                    }

            return {"success": False, "error": "Errore nell'aggiornamento della regola"}
        except Exception as e:
            logger.error("Errore nell'aggiornamento della regola: %s", e, exc_info=1)
            return {"success": False, "error": str(e)}

    def list_available_rules(self) -> list:
        """
        Recupera tutte le regole disponibili da OPNsense che possono essere associate ai DT
        Specificando ora esplicitamente l'interfaccia WAN
        """
        try:
            # Ora chiama get_all_rules che già specificherà l'interfaccia WAN
            all_rules = self.get_all_rules()

            # Log per debug
            logger.info(
                "Recuperate %s regole in totale", len(all_rules.get("rows", []))
            )

            # Lista vuota per le regole
            dt_rules = []

            # Estrai le regole dalla risposta all_rules
            for rule in all_rules.get("rows", []):
                # Log del contenuto di ogni regola
                logger.debug("Regola: %s", json.dumps(rule))

                description = rule.get("description", "").lower()

                # Allarga i criteri di filtro per includere più tipi di regole
                # Includi regole con descrizione che contiene dt, digital twin, api, auto rule, adt, sdt
                if (
                    description.startswith("dt_")
                    or "digital twin" in description
                    or "api" in description
                    or "auto rule" in description
                    or "adt" in description
                    or "sdt" in description
                ):
                    # Log della regola trovata
                    logger.info("Regola trovata: %s", rule.get("description"))

                    dt_rules.append(
                        {
                            "uuid": rule.get("uuid"),
                            "name": rule.get("description"),
                            "source": rule.get("source"),
                            "destination": rule.get("destination"),
                            "protocol": rule.get("protocol"),
                            "port": rule.get("destination_port"),
                            "enabled": rule.get("enabled") == "1",
                        }
                    )

            # Se non sono state trovate regole con i filtri sopra, includi tutte le regole (solo per debug)
            if not dt_rules:
                logger.warning(
                    "Nessuna regola trovata con i filtri specificati. Probabile problema nella risposta API."
                )
                logger.info("Struttura della risposta API:")
                logger.info("%s", json.dumps(all_rules, indent=2)[:500])
                logger.info("Includendo tutte le regole WAN per debug:")
                for rule in all_rules.get("rows", []):
                    dt_rules.append(
                        {
                            "uuid": rule.get("uuid"),
                            "name": rule.get("description"),
                            "source": rule.get("source"),
                            "destination": rule.get("destination"),
                            "protocol": rule.get("protocol"),
                            "port": rule.get("destination_port"),
                            "enabled": rule.get("enabled") == "1",
                        }
                    )

            return dt_rules
        except Exception as e:
            logger.error(
                "Errore nel recupero delle regole disponibili: %s", e, exc_info=1
            )
            return []


def get_fw_man_instance() -> FirewallManager:
    global fw_man
    if not fw_man:
        fw_man = FirewallManager(
            api_url=config_dict["api_url"],
            api_key=config_dict["api_key"],
            api_secret=config_dict["api_secret"],
            verify_ssl=config_dict["firewall_verify_ssl"],
            state_file="firewall_state.json",
        )

    return fw_man
