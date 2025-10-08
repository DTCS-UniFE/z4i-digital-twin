import logging
import time

from app.adt.common import authenticate, fetch_with_retry, is_dt_online
from app.config import config_dict
from app.services.stats_manager import StatsManager
from app.services.traffic_manager import TrafficManager
from app.utility.data_processing import calc_access_time, calc_stats

logger = logging.getLogger(__name__)

traffic_manager = TrafficManager(dt_id=1).get_instance(dt_id=1)

base_dir = config_dict["sisma_base_dir"]


class SISMAMonitor:
    def __init__(self):
        self.stats_manager = StatsManager(base_dir)
        # Utilizza get_instance invece della costruzione diretta
        self.topics = [
            # "all",
            "IODIAG_ENV",
            "IODIAG_SENSORS",
            "IODIAG_AIR",
            "IODIAG_GAS",
            "IODIAG_O2MANAGER",
            "IODIAG_FILTER",
            "IODIAG_PREHEATING",
            "MOTORDIAG_WORK_CHAMBER",
            "MOTORDIAG_SUPPLY1_CHAMBER",
            "MOTORDIAG_SUPPLY2_CHAMBER",
            "MOTORDIAG_COATER",
            "MEM_USAGE",
            "IODIAG_OVERFLOWBIN",
            "IODIAG_LASER",
        ]
        self.stats_manager.initialize_machine_files(self.topics)

        # Carica la configurazione degli endpoint
        self.host = config_dict["dt_sisma_host"]
        self.port = config_dict["dt_sisma_port"]
        self.health_port = config_dict["dt_sisma_healthcheck_port"]
        logger.info(
            "Configurazione SISMA caricata da modulo config: %s:%s [health: %s]",
            self.host,
            self.port,
            self.health_port,
        )

        # All'avvio, viene fatta di default l'autenticazione presso il SDT e ottenuto il JWT
        self.auth_token = authenticate(self.host, self.port)

    def process_topic(self, topic: str):
        accesses = []
        try:
            # Verifica se il traffico è aperto
            if traffic_manager.get_current_status() == "closed":
                logger.info("Traffico chiuso per DMG, verifica solo connessione")
                start_time = time.time()
                if is_dt_online(self.host, self.health_port):
                    logger.info("Traffico chiuso, ma SISMA online")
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
                    logger.info("Traffico chiuso e SISMA offline")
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

            # Se il traffico è aperto, procedi normalmente con le richieste dati
            start_time = time.time()
            url = f"https://{self.host}:{self.port}/{topic}"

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
            self.stats_manager.save_json_file(topic, response_data, 10)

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
                "Errore nell'elaborazione del topic %s: %s", topic, e, exc_info=1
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

        logger.info("SISMA Monitor inizializzato - topics: %s", self.topics)
        logger.info("Connessione a %s:%s", self.host, self.port)

        while not stop_event.is_set():
            all_accesses = []
            # Flag per tracciare se almeno una connessione ha successo
            connection_success = False
            # Flag per indicare se il traffico è aperto o chiuso
            traffic_open = traffic_manager.get_current_status() == "open"

            for topic in self.topics:
                accesses = self.process_topic(topic)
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
                    "Statistiche SISMA aggiornate - Stato connessione: %s - Traffico aperto: %s",
                    new_stats["connection_status"],
                    traffic_open,
                )

            except Exception as e:
                logger.error(
                    "Errore nell'aggiornamento delle statistiche: %s", e, exc_info=1
                )

            stop_event.wait(update_time)


def run(stop_event):
    monitor = SISMAMonitor()
    monitor.run(stop_event)
