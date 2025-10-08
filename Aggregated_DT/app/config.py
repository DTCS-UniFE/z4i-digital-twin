import json
import logging
import os

logger = logging.getLogger(__name__)


def load_config():
    config_dict = {
        "flask_port": int(os.getenv("FLASK_PORT", 5000)),
        "flask_host": os.getenv("FLASK_HOST", "0.0.0.0"),
        "flask_debug": os.getenv("FLASK_DEBUG", "false").lower() in ["true", "1"],
        "api_url": os.getenv("FIREWALL_API_URL", "https://10.10.10.123"),
        "api_key": os.getenv(
            "FIREWALL_API_KEY",
            "wrCqf4Nwy5M/OgaicJebbY0vNjhzQafG2n3Ke73I8+tGr9hQJyKPpMEJt+7c0Ow9Znl/EB9xoHaIlIaR",
        ),
        "api_secret": os.getenv(
            "FIREWALL_API_SECRET",
            "1jxDtzB4E/oHMnSSvjsXlKLQb2HxtQL03AwTYzuV6ZE/QKAdA8kqCfKExwaEWpyzsmB8hhIWR0j0oygc",
        ),
        "firewall_verify_ssl": os.getenv("FIREWALL_VERIFY_SSL", "false").lower()
        in ["true", "1"],
        "dts_verify_ssl": os.getenv("DTS_VERIFY_SSL", "false").lower() in ["true", "1"],
        "rule_uuids": {
            "1": os.getenv("SISMA_RULE_UUID", "b37bc96e-eb0c-46d5-ad0c-2cf929fa2e6a"),
            "2": os.getenv("DMG_RULE_UUID", "33ee5c7d-bd49-4819-8dc1-b99a90bf881a"),
        },
        "dt_names": {
            "1": os.getenv("DT_1_NAME", "SISMA"),
            "2": os.getenv("DT_2_NAME", "DMG"),
        },
        "database_url": os.getenv("DATABASE_URL", "sqlite:///users.db"),
        "dt_sisma_host": os.getenv("DT_SISMA_HOST", "10.10.10.123"),
        "dt_sisma_port": int(os.getenv("DT_SISMA_PORT", 5001)),
        "dt_sisma_healthcheck_port": int(os.getenv("DT_SISMA_HEALTHCHECK_PORT", 6001)),
        "dt_dmg_host": os.getenv("DT_DMG_HOST", "10.10.10.123"),
        "dt_dmg_port": int(os.getenv("DT_DMG_PORT", 5000)),
        "dt_dmg_healthcheck_port": int(os.getenv("DT_DMG_HEALTHCHECK_PORT", 6000)),
        "adt_open_ports_jit": os.getenv("ADT_OPEN_PORTS_JIT", "false").lower()
        in ["true", "1"],
        "username": os.getenv("USERNAME", "aggregated_dt"),
        "password": os.getenv("PASSWORD", "adt_psw"),
    }

    ports_are_open_on_startup = os.getenv("PORTS_ARE_OPEN_ON_STARTUP")
    if not ports_are_open_on_startup:
        config_dict["ports_are_open_on_startup"] = not config_dict["adt_open_ports_jit"]
    else:
        config_dict["ports_are_open_on_startup"] = ports_are_open_on_startup in [
            "true",
            "1",
        ]

    # Questi possono rimanere hardcoded, è per definirli una volta sola
    config_dict["sisma_base_dir"] = "test_sisma"
    config_dict["dmg_base_dir"] = "test_dmg"

    config_dict["sisma_stats_dir"] = os.path.join(
        config_dict["sisma_base_dir"], "stats"
    )
    config_dict["dmg_stats_dir"] = os.path.join(config_dict["dmg_base_dir"], "stats")

    config_dict["sisma_stats_file"] = os.path.join(
        config_dict["sisma_stats_dir"], "stats.json"
    )
    config_dict["dmg_stats_file"] = os.path.join(
        config_dict["dmg_stats_dir"], "stats.json"
    )

    config_dict["sisma_traffic_file"] = os.path.join(
        config_dict["sisma_stats_dir"], "traffic_status.json"
    )
    config_dict["dmg_traffic_file"] = os.path.join(
        config_dict["dmg_stats_dir"], "traffic_status.json"
    )

    logger.info(
        "Configurazione globale caricata: %s", json.dumps(config_dict, indent=4)
    )

    return config_dict


config_dict = load_config()

if not config_dict["firewall_verify_ssl"] or not config_dict["dts_verify_ssl"]:
    import requests
    from urllib3.exceptions import InsecureRequestWarning

    # Suppress the warnings from urllib3
    requests.packages.urllib3.disable_warnings(category=InsecureRequestWarning)
