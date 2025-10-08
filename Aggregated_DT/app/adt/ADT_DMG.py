import logging
import time

from app.adt.common import authenticate, fetch_with_retry, is_dt_online
from app.config import config_dict
from app.services.stats_manager import StatsManager
from app.services.traffic_manager import TrafficManager
from app.utility.data_processing import calc_access_time, calc_stats

logger = logging.getLogger(__name__)

traffic_manager = TrafficManager(dt_id=2).get_instance(dt_id=2)

base_dir = config_dict["dmg_base_dir"]


class DMGMonitor:
    def __init__(self):
        self.stats_manager = StatsManager(base_dir)
        self.endpoints = [
            # "all",
            "get_status",
            "get_spindle",
            "get_axes",
            "get_alarm",
            "get_voltage",
            "get_active_power",
            "get_reactive_power",
            "get_total_energy",
        ]
        self.stats_manager.initialize_machine_files(self.endpoints)

        # Carica la configurazione degli endpoint
        self.host = config_dict["dt_dmg_host"]
        self.port = config_dict["dt_dmg_port"]
        self.health_port = config_dict["dt_dmg_healthcheck_port"]
        logger.info(
            "Configurazione DMG caricata da modulo config: %s:%s [health: %s]",
            self.host,
            self.port,
            self.health_port,
        )

        # All'avvio, viene fatta di default l'autenticazione presso il SDT e ottenuto il JWT
        self.auth_token = authenticate(self.host, self.port)

    def process_endpoint(self, endpoint: str):
        accesses = []
        try:
            # Verifica se il traffico è aperto
            if traffic_manager.get_current_status() == "closed":
                logger.info("Traffico chiuso per DMG, verifica solo connessione")
                start_time = time.time()
                if is_dt_online(self.host, self.health_port):
                    logger.info("Traffico chiuso, ma DMG online")
                    accesses.append(
                        {
                            "timestamp": int(time.time()),
                            "access_time": calc_access_time(start_time),
                            "status": "connection_check",  # Status speciale che non verrà conteggiato come successo/errore
                            "traffic_open": False,
                        }
                    )
                else:
                    # Se non riusciamo a connetterci, il DT è effettivamente offline
                    logger.info("Traffico chiuso e DMG offline")
                    accesses.append(
                        {
                            "timestamp": int(time.time()),
                            "access_time": 0,
                            "status": "error",
                            "traffic_open": False,
                        }
                    )
                # Se il traffico è chiuso non facciamo altre richieste
                return accesses

            # Se il traffico è aperto, procediamo con le "vere" richieste
            logger.debug("Elaborazione endpoint %s", endpoint)

            start_time = time.time()
            url = f"https://{self.host}:{self.port}/api/{endpoint}"
            logger.debug("Richiesta a %s", url)

            if config_dict["adt_open_ports_jit"]:
                with traffic_manager.managed_traffic():
                    response_data = fetch_with_retry(url, self.auth_token)
            else:
                response_data = fetch_with_retry(url, self.auth_token)

            while not response_data:
                logger.warning("Not authenticated, need to re-authenticate")
                self.auth_token = authenticate(self.host, self.port)
                if not self.auth_token:
                    time.sleep(3)
                    continue
                if config_dict["adt_open_ports_jit"]:
                    with traffic_manager.managed_traffic():
                        response_data = fetch_with_retry(url, self.auth_token)
                else:
                    response_data = fetch_with_retry(url, self.auth_token)

            access_time = calc_access_time(start_time)

            if response_data and isinstance(response_data, dict):
                # Se c'è un timestamp in formato stringa, lo manteniamo, altrimenti aggiorniamo
                ts = response_data.get("timestamp")
                now = int(time.time())

                # Se il timestamp non c'è, oppure
                # se il timestamp è un intero ma più vecchio di 24 ore,
                # lo aggiorniamo ad adesso
                if not ts or (isinstance(ts, int) and (now - ts > 86400)):
                    response_data["timestamp"] = now
                # Se è una stringa, lo manteniamo convertendolo a int
                elif isinstance(ts, str):
                    try:
                        response_data["timestamp"] = int(ts)
                    except ValueError:
                        response_data["timestamp"] = now

                logger.debug("Dati ricevuti per %s, salvataggio del file...", endpoint)
                self.stats_manager.save_json_file(endpoint, response_data, 10)
                logger.debug("File salvato per %s", endpoint)

            accesses.append(
                {
                    "timestamp": int(time.time()),
                    "access_time": access_time if access_time else 0,
                    "status": "success" if response_data else "error",
                    "traffic_open": True,
                }
            )

        except Exception as e:
            logger.error(
                "Errore nell'elaborazione dell'endpoint %s: %s",
                endpoint,
                e,
                exc_info=1,
            )
            accesses.append(
                {
                    "timestamp": int(time.time()),
                    "access_time": 0,
                    "status": "error",
                    "traffic_open": False,
                }
            )

        return accesses

    def run(self, stop_event):
        update_time = 10
        n_stats = 20

        logger.info("DMG Monitor inizializzato - endpoint: %s", self.endpoints)
        logger.info("Connessione a %s:%s", self.host, self.port)

        while not stop_event.is_set():
            all_accesses = []
            # Flag per tracciare se almeno una connessione ha successo
            connection_success = False
            # Flag per indicare se il traffico è aperto o chiuso
            traffic_open = traffic_manager.get_current_status() == "open"

            for endpoint in self.endpoints:
                accesses = self.process_endpoint(endpoint)
                all_accesses.extend(accesses)

                # Se almeno un accesso ha successo o è un check di connessione riuscito, imposta il flag
                connection_checks = [
                    a for a in accesses if a["status"] == "connection_check"
                ]
                if (
                    any(a["status"] == "success" for a in accesses)
                    or len(connection_checks) > 0
                ):
                    connection_success = True

            try:
                self.stats_manager.save_access_data(all_accesses)

                # Filtra gli accessi per calcolare le statistiche (escludi i connection_check)
                stats_accesses = [
                    a for a in all_accesses if a["status"] != "connection_check"
                ]
                new_stats = calc_stats(stats_accesses)
                new_stats["timestamp"] = int(time.time())
                new_stats["connection_status"] = "ok" if connection_success else "error"
                new_stats["traffic_open"] = traffic_open

                self.stats_manager.update_stats_file(new_stats, n_stats)
                logger.info(
                    "Statistiche DMG aggiornate - Stato connessione: %s - Traffico aperto: %s",
                    new_stats["connection_status"],
                    traffic_open,
                )

            except Exception as e:
                logger.error(
                    "Errore nell'aggiornamento delle statistiche: %s",
                    e,
                    exc_info=1,
                )

            stop_event.wait(update_time)


def run(stop_event):
    monitor = DMGMonitor()
    monitor.run(stop_event)
