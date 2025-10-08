def extract_dt_type_and_name(name: str) -> tuple[str, str]:
    """
    Estrae il DT dal nome se presente nel formato "DT_X_..."
    """
    dt_type = ""
    if name.startswith("DT_"):
        parts = name.split("_")
        if len(parts) >= 2:
            if parts[1] == "1":
                dt_type = "SISMA"
            elif parts[1] == "2":
                dt_type = "DMG"
            name = "_".join(parts[2:])  # Prendi il resto come nome

    return dt_type, name


def is_valid_data_file(filename: str) -> bool:
    return (
        filename.endswith(".json")
        and not filename.startswith("stats")
        and not filename.startswith("traffic_status")
    )
