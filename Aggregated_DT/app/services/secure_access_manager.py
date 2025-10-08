import json
import logging
import os
import threading
import time
from contextlib import contextmanager
from typing import Dict, List

from app.config import config_dict

logger = logging.getLogger(__name__)

sec_acc_man = None


class SecureAccessManager:
    def __init__(self):
        # Usa environment variable da modulo config
        self.config = {"rule_uuids": config_dict["rule_uuids"]}
        self._lock = threading.Lock()
        self.access_history_file = "access_history.json"
        self._load_access_history()
        self._active_accesses = {}  # Per tracciare gli accessi attivi
        # Dizionario per tenere traccia degli utenti bloccati temporaneamente
        self._temp_blocklist = {}
        self._failed_attempts = {}  # Dizionario per contare i tentativi falliti

    def is_blocked(self, user_id, resource_type, resource_id):
        """Verifica se un utente è bloccato per una determinata risorsa."""
        block_key = f"{user_id}:{resource_type}:{resource_id}"

        with self._lock:
            # Controlla se l'utente è nella blocklist
            if block_key in self._temp_blocklist:
                # Controlla se il blocco è scaduto
                if time.time() > self._temp_blocklist[block_key]:
                    # Rimuovi il blocco scaduto
                    del self._temp_blocklist[block_key]
                    # Resetta anche i tentativi falliti
                    if block_key in self._failed_attempts:
                        del self._failed_attempts[block_key]
                    return False
                else:
                    # Blocco ancora attivo
                    return True

            return False

    def record_failed_attempt(self, user_id, resource_type, resource_id):
        """Registra un tentativo fallito e verifica se è necessario bloccare l'utente."""
        block_key = f"{user_id}:{resource_type}:{resource_id}"

        with self._lock:
            # Incrementa il contatore dei tentativi falliti
            if block_key not in self._failed_attempts:
                self._failed_attempts[block_key] = {
                    "count": 0,
                    "first_attempt": time.time(),
                }

            self._failed_attempts[block_key]["count"] += 1

            # Verifica se è necessario bloccare l'utente (5 tentativi falliti in 10 minuti)
            if (
                self._failed_attempts[block_key]["count"] >= 5
                and time.time() - self._failed_attempts[block_key]["first_attempt"]
                < 600
            ):
                # Blocca l'utente per 30 minuti
                self._temp_blocklist[block_key] = time.time() + 1800
                logger.warning(
                    "Utente %s bloccato per 30 minuti dopo 5 tentativi falliti su %s:%s",
                    user_id,
                    resource_type,
                    resource_id,
                )

                # Registra l'evento di blocco nella cronologia degli accessi
                block_record = {
                    "access_id": f"BLOCK_{int(time.time())}",
                    "timestamp": int(time.time()),
                    "resource_type": resource_type,
                    "resource_id": resource_id,
                    "user_id": user_id,
                    "action": "block",
                    "status": "security_block",
                    "duration": 1800,  # 30 minuti in secondi
                    "dt_name": self._get_resource_name(resource_type, resource_id),
                }

                self.access_history.append(block_record)
                self._save_access_history()

                return True

            # Se sono passati più di 10 minuti dal primo tentativo, resetta il contatore
            if time.time() - self._failed_attempts[block_key]["first_attempt"] > 600:
                self._failed_attempts[block_key] = {
                    "count": 1,
                    "first_attempt": time.time(),
                }

            return False

    @contextmanager
    def secure_access(
        self, resource_type: str, resource_id: str, user_id: str, action: str
    ):
        """Context manager per gestire l'accesso sicuro alle risorse."""
        # Verifica se l'utente è bloccato
        if self.is_blocked(user_id, resource_type, resource_id):
            logger.warning(
                "Tentativo di accesso bloccato per %s su %s:%s",
                user_id,
                resource_type,
                resource_id,
            )

            # Crea un record di tentativo bloccato
            access_id = f"BLOCKED_{int(time.time())}_{resource_type}_{resource_id}"

            record = {
                "access_id": access_id,
                "timestamp": int(time.time()),
                "resource_type": resource_type,
                "resource_id": resource_id,
                "user_id": user_id,
                "action": action,
                "status": "blocked",
                "dt_name": self._get_resource_name(resource_type, resource_id),
                "dt_id": resource_id,
            }

            with self._lock:
                self.access_history.append(record)
                self._save_access_history()

            # Alza un'eccezione che sarà catturata dal chiamante
            raise PermissionError(
                "Accesso bloccato temporaneamente per troppi tentativi falliti"
            )

        access_id = self.create_access_record(
            resource_type, resource_id, user_id, action
        )

        try:
            self.start_access(access_id)
            logger.info("Accesso sicuro iniziato per %s %s", resource_type, resource_id)
            yield

            # Mantieni l'accesso attivo per 3 secondi per la visualizzazione
            time.sleep(3)

        except Exception as e:
            # Registra un tentativo fallito
            self.record_failed_attempt(user_id, resource_type, resource_id)
            logger.error(
                "Errore nell'accesso sicuro per %s %s: %s",
                resource_type,
                resource_id,
                e,
                exc_info=1,
            )
            raise

        finally:
            self.complete_access(access_id)
            logger.info(
                "Accesso sicuro completato per %s %s", resource_type, resource_id
            )

    def _load_access_history(self):
        """Carica la cronologia degli accessi."""
        try:
            with open(self.access_history_file, "r") as f:
                self.access_history = json.load(f)
                logger.info(
                    "Cronologia accessi caricata: %d record", len(self.access_history)
                )
        except FileNotFoundError:
            self.access_history = []
            with open(self.access_history_file, "w") as f:
                json.dump(self.access_history, f)
            logger.info("Nuovo file di cronologia accessi vuoto creato")
        except Exception as e:
            logger.error(
                "Errore nel caricamento della cronologia accessi: %s", e, exc_info=1
            )
            self.access_history = []

    def _save_access_history(self):
        """Salva la cronologia degli accessi."""
        try:
            with open(self.access_history_file, "w") as f:
                json.dump(self.access_history, f, indent=2)
        except Exception as e:
            logger.error(
                "Errore nel salvataggio della cronologia accessi: %s", e, exc_info=1
            )

    def create_access_record(
        self, resource_type: str, resource_id: str, user_id: str, action: str
    ) -> str:
        """Crea un nuovo record di accesso."""
        access_id = f"ACC_{int(time.time())}_{resource_type}_{resource_id}"

        record = {
            "access_id": access_id,
            "timestamp": int(time.time()),
            "resource_type": resource_type,
            "resource_id": resource_id,
            "user_id": user_id,
            "action": action,
            "status": "pending",
            "duration": 0,
            "dt_name": self._get_resource_name(resource_type, resource_id),
            "dt_id": resource_id,
        }

        with self._lock:
            self.access_history.append(record)
            self._active_accesses[access_id] = record
            self._save_access_history()

        return access_id

    def start_access(self, access_id: str) -> bool:
        """Inizia un accesso (apre la porta)."""
        with self._lock:
            if access_id in self._active_accesses:
                record = self._active_accesses[access_id]
                record["status"] = "active"
                record["start_time"] = time.time()
                self._save_access_history()
                logger.info("Accesso %s iniziato", access_id)
                return True
        return False

    def complete_access(self, access_id: str) -> bool:
        """Completa un accesso (chiude la porta)."""
        with self._lock:
            if access_id in self._active_accesses:
                record = self._active_accesses[access_id]
                record["status"] = "completed"
                record["end_time"] = time.time()
                record["duration"] = round(record["end_time"] - record["start_time"], 3)
                # Find the record in access_history and update it
                for i, hist_record in enumerate(self.access_history):
                    if hist_record["access_id"] == access_id:
                        self.access_history[i] = record
                        break
                del self._active_accesses[access_id]
                self._save_access_history()
                logger.info(
                    "Accesso %s completato in %f s", access_id, record["duration"]
                )
                return True
        return False

    def _get_resource_name(self, resource_type: str, resource_id: str) -> str:
        """Ottiene il nome della risorsa."""
        if resource_type == "FIREWALL":
            return "FIREWALL_RULE"
        elif resource_type == "DT":
            if resource_id == "1":
                return "SISMA"
            elif resource_id == "2":
                return "DMG"
        return f"{resource_type}_{resource_id}"

    def get_access_history(self, limit: int = 50) -> List[Dict]:
        """Ottiene la cronologia degli accessi con dettagli aggiuntivi."""
        with self._lock:
            # Ordina per timestamp decrescente
            sorted_history = sorted(
                self.access_history, key=lambda x: x["timestamp"], reverse=True
            )

            # Aggiungi informazioni aggiuntive
            for record in sorted_history[:limit]:
                if record["status"] == "active" and "start_time" in record:
                    # Calcola durata per accessi attivi
                    record["duration"] = round(time.time() - record["start_time"], 3)

            return sorted_history[:limit]


def get_sec_acc_man_instance() -> SecureAccessManager:
    global sec_acc_man
    if not sec_acc_man:
        sec_acc_man = SecureAccessManager()

    return sec_acc_man
