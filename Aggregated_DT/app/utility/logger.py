import logging
import os
import sys

# Mappa dei colori ANSI per livelli di log
COLORS = {
    "DEBUG": "\033[94m",  # Blu
    "INFO": "\033[97m",  # Bianco
    "WARNING": "\033[93m",  # Giallo
    "ERROR": "\033[91m",  # Rosso
    "CRITICAL": "\033[1;91;107m",  # Rosso brillante su sfondo bianco
    "RESET": "\033[0m",  # Reset colore
}


class ColoredFormatter(logging.Formatter):
    def format(self, record):
        color = COLORS.get(record.levelname, COLORS["RESET"])
        reset = COLORS["RESET"]
        message = super().format(record)
        return f"{color}{message}{reset}"


def setup_logging():
    # Prendi il livello dei log dalle variabili d'ambiente
    log_level_str = os.getenv("LOG_LEVEL", "INFO").strip()
    match log_level_str:
        case "DEBUG":
            log_level = logging.DEBUG
        case "INFO":
            log_level = logging.INFO
        case "WARNING":
            log_level = logging.WARNING
        case "ERROR":
            log_level = logging.ERROR
        case "CRITICAL":
            log_level = logging.CRITICAL
        case other:
            print(f"Livello di log '{other}' non riconosciuto, defaulto a INFO...")
            log_level = logging.INFO

    print(
        "Log level impostato a",
        log_level,
        "(10=DEBUG, 20=INFO, 30=WARNING, 40=ERROR, 50=CRITICAL)",
    )

    if log_level == logging.DEBUG:
        colored_formatter = ColoredFormatter(
            fmt="%(asctime)s - %(name)s - %(funcName)s [%(filename)s:%(lineno)d] - %(levelname)s - %(message)s"
        )
    else:
        colored_formatter = ColoredFormatter(
            fmt="%(asctime)s - %(name)s.%(funcName)s - %(levelname)s - %(message)s"
        )

    console_colored_handler = logging.StreamHandler(sys.stdout)
    console_colored_handler.setFormatter(colored_formatter)

    handlers = [
        logging.FileHandler("app.log"),
        console_colored_handler,
    ]

    logging.basicConfig(
        level=log_level,
        handlers=handlers,
        force=True,
    )
