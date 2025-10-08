import logging
import statistics
import time

logger = logging.getLogger(__name__)


def calc_access_time(start_time):
    """
    Calcola il tempo di accesso tra l'inizio della richiesta e il momento attuale.

    Args:
        start_time: Il timestamp di inizio della richiesta

    Returns:
        float: Il tempo trascorso in secondi
    """
    try:
        end_time = time.time()
        elapsed_time = end_time - start_time
        return elapsed_time
    except Exception as e:
        logger.error("Errore nel calcolo del tempo di accesso: %s", e, exc_info=1)
        return 0.0


def calc_stats(accesses):
    """
    Calcola le statistiche sui tempi di accesso.

    Args:
        accesses: Lista di dizionari contenenti i dati di accesso

    Returns:
        dict: Un dizionario con le statistiche calcolate
    """
    try:
        access_times = [
            access["access_time"]
            for access in accesses
            if access.get("status") == "success"
        ]

        if not access_times:
            return {
                "mean": 0,
                "median": 0,
                "standard_deviation": 0,
                "minimum_time": 0,
                "maximum_time": 0,
            }

        mean = sum(access_times) / len(access_times)
        median = statistics.median(access_times)
        standard_deviation = (
            statistics.stdev(access_times) if len(access_times) > 1 else 0
        )
        minimum_time = min(access_times)
        maximum_time = max(access_times)

        return {
            "mean": mean,
            "median": median,
            "standard_deviation": standard_deviation,
            "minimum_time": minimum_time,
            "maximum_time": maximum_time,
        }
    except Exception as e:
        logger.error("Errore nel calcolo delle statistiche: %s", e, exc_info=1)
        return {
            "mean": 0,
            "median": 0,
            "standard_deviation": 0,
            "minimum_time": 0,
            "maximum_time": 0,
        }


def analyze_traffic_patterns(stats_history, window_size=5):
    """
    Analizza i pattern di traffico per rilevare anomalie.

    Args:
        stats_history: Lista delle statistiche storiche
        window_size: Dimensione della finestra di analisi

    Returns:
        dict: Risultati dell'analisi
    """
    try:
        if len(stats_history) < window_size:
            return {"anomalies_detected": False, "pattern": "insufficient_data"}

        # Ottieni gli ultimi 'window_size' dati
        recent_stats = stats_history[-window_size:]

        # Calcola le medie mobili
        mean_values = [stat.get("mean", 0) for stat in recent_stats]
        avg_mean = sum(mean_values) / len(mean_values)

        # Rileva anomalie (tempi di risposta superiori di 3 volte la media)
        anomalies = [val for val in mean_values if val > 3 * avg_mean]

        # Determina il pattern
        if mean_values[-1] > mean_values[0] * 1.5:
            pattern = "degrading"
        elif mean_values[-1] < mean_values[0] * 0.75:
            pattern = "improving"
        else:
            pattern = "stable"

        return {
            "anomalies_detected": len(anomalies) > 0,
            "pattern": pattern,
            "avg_response_time": avg_mean,
            "trend": "up" if mean_values[-1] > mean_values[0] else "down",
        }
    except Exception as e:
        logger.error(f"Errore nell'analisi dei pattern di traffico: {str(e)}")
        return {"anomalies_detected": False, "pattern": "error", "error": str(e)}
