import json
import logging
import os
import time
from typing import Dict, List

logger = logging.getLogger(__name__)


class StatsManager:
    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        self.stats_dir = os.path.join(base_dir, "stats")
        self.ensure_directories()
        self.ensure_files()

    def ensure_directories(self) -> None:
        """Crea le directory necessarie se non esistono"""
        os.makedirs(self.stats_dir, exist_ok=True)
        os.makedirs(self.base_dir, exist_ok=True)

    def ensure_files(self) -> None:
        """Inizializza i file JSON se non esistono"""
        files = {"accesses.json": [], "stats.json": [], "traffic_status.json": []}

        for filename, default_content in files.items():
            file_path = os.path.join(self.stats_dir, filename)
            if not os.path.exists(file_path):
                with open(file_path, "w") as f:
                    json.dump(default_content, f)

    def initialize_machine_files(self, file_list: List[str]) -> None:
        """Inizializza i file JSON per ogni endpoint/topic del macchinario"""
        for filename in file_list:
            file_path = os.path.join(self.base_dir, f"{filename}.json")
            if not os.path.exists(file_path):
                with open(file_path, "w") as f:
                    json.dump([], f, indent=2)

    def update_stats_file(self, new_stats: Dict, n_stats: int) -> None:
        """Aggiorna il file stats.json con gestione degli errori"""
        stats_file = os.path.join(self.stats_dir, "stats.json")
        try:
            stats_list = self.read_stats(stats_file)
            stats_list.append(new_stats)

            if len(stats_list) > n_stats:
                stats_list = stats_list[-n_stats:]

            with open(stats_file, "w") as f:
                json.dump(stats_list, f, indent=2)

        except Exception as e:
            logger.error(
                "Errore nell'aggiornamento delle statistiche: %s", e, exc_info=1
            )
            with open(stats_file, "w") as f:
                json.dump([], f)
            raise

    def read_stats(self, stats_file: str) -> List:
        """Legge le statistiche esistenti con gestione degli errori"""
        if os.path.exists(stats_file):
            try:
                with open(stats_file, "r") as f:
                    stats_list = json.load(f)
                    return stats_list if isinstance(stats_list, list) else []
            except json.JSONDecodeError as e:
                logger.error("Errore nel parsing del file JSON: %s", e, exc_info=1)
                return []
            except Exception as e:
                logger.error("Errore nella lettura del file: %s", e, exc_info=1)
                return []
        return []

    def save_access_data(self, accesses: List[Dict]) -> None:
        """Salva i dati di accesso con gestione degli errori"""
        access_file = os.path.join(self.stats_dir, "accesses.json")
        try:
            with open(access_file, "w") as f:
                json.dump(accesses, f, indent=2)
        except Exception as e:
            logger.error(
                "Errore nel salvataggio dei dati di accesso: %s", e, exc_info=1
            )
            with open(access_file, "w") as f:
                json.dump([], f)
            raise

    def save_json_file(self, filename: str, data, indent: int = 2) -> None:
        """
        Salva i dati in formato JSON in un file.

        :param filename: Il nome del file (senza percorso) in cui salvare i dati.
        :param data: I dati da salvare (può essere qualsiasi oggetto serializzabile in JSON).
        :param indent: Il livello di indentazione per il dump JSON (default=2).
        """
        # DEBUG: aggiungi log del formato dati
        logger.debug("Salvataggio dati per %s, tipo: %s", filename, type(data))

        # Costruisci il percorso completo del file: ad esempio, nella directory base
        file_path = os.path.join(self.base_dir, f"{filename}.json")
        try:
            # Se i dati sono già una stringa JSON, convertili in dict
            if isinstance(data, str):
                try:
                    data = json.loads(data)
                    logger.debug("Dati convertiti da stringa a dict per %s", filename)
                except Exception as e:
                    logger.warning(
                        "Impossibile convertire la stringa in JSON per %s",
                        filename,
                        exc_info=1,
                    )

            # Assicura che il timestamp sia aggiornato
            if isinstance(data, dict):
                # Aggiorna il timestamp con l'ora corrente
                data["timestamp"] = int(time.time())

            with open(file_path, "w") as f:
                json.dump(data, f, indent=indent)
            logger.debug("Dati salvati correttamente in %s", file_path)
        except Exception as e:
            logger.error(
                "Errore nel salvataggio dei dati in %s: %s", file_path, e, exc_info=1
            )
