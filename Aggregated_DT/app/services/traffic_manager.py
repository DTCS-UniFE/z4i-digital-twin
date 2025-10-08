import fcntl
import json
import logging
import os
import threading
import time
from contextlib import contextmanager
from typing import Dict

from app.config import config_dict
from app.services.firewall_manager import get_fw_man_instance

logger = logging.getLogger(__name__)

firewall_manager = get_fw_man_instance()


class TrafficManager:
    """
    Gestisce l'apertura e la chiusura del traffico secondo i principi di Zero Trust.
    Utilizza un context manager per garantire che le porte vengano chiuse anche in caso di errori.
    """

    # Lock globale condiviso tra tutte le istanze di TrafficManager
    _global_lock = threading.RLock()

    # Dizionario per memorizzare le istanze di TrafficManager per DT
    # Garantisce che esista una sola istanza per ogni DT
    _instances: Dict[int, "TrafficManager"] = {}

    @classmethod
    def get_instance(cls, dt_id: int, max_open_duration: int = 30) -> "TrafficManager":
        """
        Factory method per ottenere un'istanza di TrafficManager.
        Garantisce che esista una sola istanza per ogni DT.

        Args:
            dt_id: ID del Digital Twin
            max_open_duration: Durata massima in secondi del traffico aperto

        Returns:
            TrafficManager: Istanza di TrafficManager per il DT specificato
        """
        with cls._global_lock:
            if dt_id not in cls._instances:
                cls._instances[dt_id] = cls(dt_id, max_open_duration)
            return cls._instances[dt_id]

    def __init__(self, dt_id: int, max_open_duration: int = 30):
        """
        Inizializza il TrafficManager.

        Args:
            dt_id (int): ID del Digital Twin (1 per SISMA, 2 per DMG)
            max_open_duration (int): Durata massima in secondi per cui il traffico può rimanere aperto
        """
        self.dt_id = dt_id
        self.max_open_duration = max_open_duration
        self.dt_name = (
            config_dict["dt_names"]["1"] if dt_id == 1 else config_dict["dt_names"]["2"]
        )
        self._auto_close_timer = None
        self._status_file = (
            config_dict["sisma_traffic_file"]
            if dt_id == 1
            else config_dict["dmg_traffic_file"]
        )

        # Assicurati che la directory e il file esistano
        self._ensure_status_file_exists()

        # Disabilita chiusura automatica all'avvio
        self._auto_close_enabled = False

    def _ensure_status_file_exists(self):
        """Assicura che il file di stato del traffico esista."""
        os.makedirs(os.path.dirname(self._status_file), exist_ok=True)
        if not os.path.exists(self._status_file):
            with open(self._status_file, "w") as f:
                json.dump(
                    [
                        {
                            "timestamp": int(time.time()),
                            "status": "closed",  # Stato predefinito: chiuso
                        }
                    ],
                    f,
                    indent=2,
                )
                logger.info(
                    "File di stato %s creato con stato chiuso", self._status_file
                )

    def enable_auto_close(self, enable: bool = True):
        """
        Abilita o disabilita la chiusura automatica del traffico.

        Args:
            enable (bool): True per abilitare, False per disabilitare
        """
        with TrafficManager._global_lock:
            self._auto_close_enabled = enable
            logger.info(
                "Auto-chiusura per %s %s",
                self.dt_name,
                "abilitata" if enable else "disabilitata",
            )

            # Se abilitata e il traffico è aperto, imposta il timer
            if enable and self.get_current_status() == "open":
                self._schedule_auto_close()
            elif not enable and self._auto_close_timer:
                self._auto_close_timer.cancel()
                self._auto_close_timer = None

    def _schedule_auto_close(self):
        """
        Imposta un timer per chiudere automaticamente il traffico dopo
        un intervallo di tempo definito (max_open_duration).
        """
        # Chiudi eventuali timer precedenti
        if self._auto_close_timer:
            self._auto_close_timer.cancel()

        # Imposta un nuovo timer solo se auto_close è abilitato
        if self._auto_close_enabled:
            self._auto_close_timer = threading.Timer(
                self.max_open_duration, self._auto_close_callback
            )
            self._auto_close_timer.daemon = True
            self._auto_close_timer.start()
            logger.info(
                "Timer di chiusura automatica impostato per %s: %ss",
                self.dt_name,
                self.max_open_duration,
            )

    def _auto_close_callback(self):
        """
        Callback chiamata dal timer per chiudere automaticamente il traffico.
        """
        with TrafficManager._global_lock:
            logger.warning(
                "Chiusura automatica del traffico per %s dopo %ss",
                self.dt_name,
                self.max_open_duration,
            )
            self.set_traffic_status(False)

    def get_current_status(self):
        """
        Ottiene lo stato corrente del traffico dal file di stato.

        Returns:
            str: 'open' o 'closed'
        """
        with TrafficManager._global_lock:
            try:
                with open(self._status_file, "r") as f:
                    fcntl.flock(f.fileno(), fcntl.LOCK_SH)
                    try:
                        status_list = json.load(f)
                        if status_list and isinstance(status_list, list):
                            return status_list[-1]["status"]
                    finally:
                        fcntl.flock(f.fileno(), fcntl.LOCK_UN)
            except Exception as e:
                logger.error(
                    "Errore nella lettura dello stato del traffico: %s", e, exc_info=1
                )

            return "closed"  # Predefinito chiuso per sicurezza

    def set_traffic_status(self, is_open: bool):
        """
        Imposta lo stato del traffico e aggiorna il file di stato.

        Args:
            is_open (bool): True per aprire il traffico, False per chiuderlo

        Returns:
            bool: True se l'operazione è riuscita, False altrimenti
        """
        with TrafficManager._global_lock:
            # Verifica lo stato attuale
            current_status = self.get_current_status()

            # Se lo stato richiesto è uguale a quello attuale, non fare nulla
            if (is_open and current_status == "open") or (
                not is_open and current_status == "closed"
            ):
                logger.info(
                    "Traffico %s già %s, nessuna azione necessaria",
                    self.dt_name,
                    "aperto" if is_open else "chiuso",
                )
                return True

            try:
                # Modifica la regola del firewall
                success = firewall_manager.toggle_rule_by_dt(is_open, self.dt_id)

                if not success:
                    logger.error(
                        "Errore nella modifica della regola del firewall per %s",
                        self.dt_name,
                    )
                    return False

                # Aggiorna il file di stato
                status_list = []
                try:
                    with open(self._status_file, "r") as f:
                        fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                        try:
                            status_list = json.load(f)
                            if not isinstance(status_list, list):
                                status_list = []
                        finally:
                            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
                except (FileNotFoundError, json.JSONDecodeError) as e:
                    logger.warning(
                        "File di stato non trovato o non valido: %s", e, exc_info=1
                    )
                    status_list = []

                # Aggiungi il nuovo stato
                current_status = {
                    "timestamp": int(time.time()),
                    "status": "open" if is_open else "closed",
                }

                status_list.append(current_status)

                # Limita la cronologia a 100 voci
                if len(status_list) > 100:
                    status_list = status_list[-100:]

                # Scrivi il nuovo stato
                with open(self._status_file, "w") as f:
                    fcntl.flock(f.fileno(), fcntl.LOCK_EX)
                    try:
                        json.dump(status_list, f, indent=2)
                    finally:
                        fcntl.flock(f.fileno(), fcntl.LOCK_UN)

                logger.info(
                    "Traffico %s %s con successo",
                    self.dt_name,
                    "aperto" if is_open else "chiuso",
                )

                # Se il traffico è stato aperto e auto_close è abilitato, imposta il timer
                if is_open and self._auto_close_enabled:
                    self._schedule_auto_close()
                # Se il traffico è stato chiuso e c'è un timer attivo, cancellalo
                elif not is_open and self._auto_close_timer:
                    self._auto_close_timer.cancel()
                    self._auto_close_timer = None

                return True
            except Exception as e:
                logger.error(
                    "Errore nell'impostazione dello stato del traffico: %s",
                    e,
                    exc_info=1,
                )
                return False

    @contextmanager
    def managed_traffic(self, force_open: bool = False):
        """
        Context manager per gestire l'apertura e chiusura del traffico in modo sicuro.
        Garantisce che il traffico venga chiuso anche in caso di errori.

        Args:
            force_open (bool): Se True, apre il traffico anche se è già aperto

        Yields:
            None
        """
        traffic_opened = False

        with TrafficManager._global_lock:
            try:
                # Controlla lo stato corrente del traffico
                current_status = self.get_current_status()

                # Se il traffico è già aperto e non dobbiamo forzare l'apertura, continua senza aprirlo di nuovo
                if current_status == "open" and not force_open:
                    logger.debug("Traffico già aperto per %s, continuo", self.dt_name)
                    yield
                    return

                # Se chiuso o dobbiamo forzare l'apertura, apri traffico
                logger.debug("Tentativo di apertura traffico per %s", self.dt_name)
                if self.set_traffic_status(True):
                    traffic_opened = True
                    logger.debug("Traffico aperto per %s", self.dt_name)

                    yield
                else:
                    logger.error("Impossibile aprire il traffico per %s", self.dt_name)
                    raise RuntimeError(
                        f"Impossibile aprire il traffico per {self.dt_name}"
                    )
            except Exception as e:
                logger.error(
                    "Errore durante l'utilizzo del traffico per %s: %s",
                    self.dt_name,
                    e,
                    exc_info=1,
                )
                raise
            finally:
                # Chiudi il traffico solo se l'abbiamo aperto noi
                if traffic_opened:
                    try:
                        # Annulla eventuali timer in sospeso
                        if self._auto_close_timer:
                            self._auto_close_timer.cancel()
                            self._auto_close_timer = None

                        self.set_traffic_status(False)
                        logger.debug("Traffico chiuso per %s", self.dt_name)
                    except Exception as e:
                        logger.error(
                            "Errore nella chiusura del traffico per %s: %s",
                            self.dt_name,
                            e,
                            exc_info=1,
                        )
