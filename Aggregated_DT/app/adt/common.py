import json
import logging
import time

import requests
from app.config import config_dict

logger = logging.getLogger(__name__)


def get_JWT_token(auth_url: str):
    credentials = {
        "username": config_dict["username"],
        "password": config_dict["password"],
    }
    try:
        logger.debug("Richiesta token JWT a %s", auth_url)
        response = requests.post(
            auth_url,
            json=credentials,
            timeout=10,
            verify=config_dict["dts_verify_ssl"],
        )

        if response.status_code != 200:
            logger.error(
                "Errore HTTP %d durante la richiesta del token JWT: %s",
                response.status_code,
                response.text,
            )
            return None

        access_token = response.json().get("access_token")

        if not access_token:
            logger.error("Token JWT non ricevuto dalla risposta")
            return None

        return access_token

    except requests.exceptions.RequestException as e:
        logger.error("Errore nella richiesta del token JWT: %s", str(e))
        return None


def authenticate(host: str, port: int):
    auth_url = f"https://{host}:{port}/login"
    token = get_JWT_token(auth_url)
    if token:
        logger.info("Autenticazione riuscita, token JWT ottenuto: %s", token)
        return token
    else:
        logger.error("Autenticazione fallita, nessun token JWT ottenuto")
        return None


def fetch_with_retry(url: str, token: str, max_retries: int = 3, delay: float = 1.0):
    """
    Fa una GET sull'endpoint e riprova fino a "max_retries" volte.
    Restituisce None se tutti i tentativi falliscono.
    """
    for attempt in range(1, max_retries + 1):
        try:
            logger.debug(
                "Tentativo %d/%d di connessione a: %s", attempt, max_retries, url
            )

            headers = {"Authorization": f"Bearer {token}"}

            response = requests.get(
                url,
                headers=headers,
                timeout=10,
                verify=config_dict["dts_verify_ssl"],
            )

            if response.status_code == 401:
                logger.error("Autenticazione fallita (401 Unauthorized) per %s", url)
                return {}
            elif response.status_code != 200:
                logger.error(
                    "Errore HTTP %d (tentativo %d/%d)",
                    response.status_code,
                    attempt,
                    max_retries,
                )
                continue

            # Parsing JSON
            try:
                data = response.json()
            except json.JSONDecodeError:
                try:
                    data = json.loads(response.text)
                    logger.debug("Risposta convertita da stringa a JSON")
                except json.JSONDecodeError:
                    logger.error(
                        "Risposta non valida (non JSON): %s...", response.text[:100]
                    )
                    continue

            if not data or "error" in data:
                logger.warning("Dati non validi ricevuti da %s: %s", url, data)
                continue

            # Aggiorna timestamp se mancante o troppo vecchio
            now = int(time.time())
            if "timestamp" not in data or (
                isinstance(data["timestamp"], int) and (now - data["timestamp"]) > 86400
            ):
                data["timestamp"] = now

            return data

        except requests.exceptions.RequestException as e:
            logger.warning(
                "Errore di connessione (tentativo %d/%d) a %s: %s",
                attempt,
                max_retries,
                url,
                type(e).__name__,
            )

        # Se non è l'ultimo tentativo, aspetta prima di riprovare
        if attempt < max_retries:
            time.sleep(delay * attempt)  # backoff lineare

    # Tutti i tentativi sono falliti
    logger.error("Tentativi esauriti (%d) per l'endpoint %s", max_retries, url)
    return None


def is_dt_online(url: str, healtcheck_port: int, timeout: float = 2) -> bool:
    # Lasciamo la richiesta in HTTP, è sostanzialmente un ping.
    try:
        response = requests.head(f"http://{url}:{healtcheck_port}", timeout=timeout)
        response.raise_for_status()
        return True
    except Exception:
        return False
