from datetime import datetime

from app.services.secure_access_manager import get_sec_acc_man_instance

# Recupera l'istanza globale
secure_access = get_sec_acc_man_instance()


def register_filters(app):
    @app.template_filter("timestamp_to_datetime")
    def timestamp_to_datetime(timestamp):
        """Converte un timestamp Unix in una stringa datetime leggibile."""
        return datetime.fromtimestamp(timestamp).strftime("%d/%m/%Y %H:%M:%S")


def register_context_processors(app):
    @app.context_processor
    def inject_active_accesses():
        """Inietta il numero di accessi attivi in tutte le pagine"""
        access_history = secure_access.get_access_history()
        active_accesses = len(
            [a for a in access_history if a.get("status") == "active"]
        )
        return {"active_accesses": active_accesses}
