
// Variabile globale per tracciare stati connessione e azioni traffico
let knownConnectionStates = {
    'sisma': false,
    'dmg': false
};
let pageInitializing = true;

// Assicurati che queste variabili globali siano definite solo se non esistono già
if (typeof window.ztaAnimationInProgress === 'undefined') {
    window.ztaAnimationInProgress = false;
}
if (typeof window.ztaOperationCompleted === 'undefined') {
    window.ztaOperationCompleted = false;
}
if (typeof window.blockAllAlerts === 'undefined') {
    window.blockAllAlerts = false;
}
// Salva temporaneamente la funzione originale
const originalFireFunc = Swal.fire;

// Ridefinisci Swal.fire
Swal.fire = function () {
    const args = arguments[0];
    if (args && args.title === "Elaborazione in corso...") {
        console.log("Intercettato popup di elaborazione, mostro animazione ZTA");

        // Estrai il tipo di operazione dal testo
        const actionText = args.text || "";
        let operation = "Modifica";

        if (actionText.includes("stato")) {
            operation = actionText.includes("attiv") ? "Attivazione" : "Disattivazione";
        } else if (actionText.includes("elimina")) {
            operation = "Eliminazione";
        } else if (actionText.includes("crea")) {
            operation = "Creazione";
        }

        // Dati per l'animazione
        const ruleData = {
            name: "Regola Firewall",
            dt: "Risorsa",
            action: operation
        };

        // Mostra l'animazione ZTA
        if (typeof showZTAAnimation === 'function') {
            showZTAAnimation(operation, ruleData);
            return new Promise(resolve => setTimeout(() => resolve({}), 10));
        }
    }

    // Comportamento normale
    return originalFireFunc.apply(this, arguments);
};

// Inizializzazione della pagina
document.addEventListener('DOMContentLoaded', function () {
    // All'inizio della pagina, mostra indicatori di caricamento
    if (document.querySelector('.status-indicator-large')) {
        document.querySelectorAll('.status-indicator-large').forEach(indicator => {
            indicator.className = 'status-indicator-large loading';
        });
    }

    // Dopo 1 secondo, fine del periodo di inizializzazione
    setTimeout(() => {
        pageInitializing = false;
    }, 1000);

    // Gestione del bottone "Mostra tutto lo storico"
    const showAllButton = document.getElementById('show-all-traffic');
    if (showAllButton) {
        showAllButton.addEventListener('click', function () {
            $('#fullHistoryModal').modal('show');
        });
    }

    // Applica i filtri anche nella modal dello storico completo
    document.querySelectorAll('.filter-traffic').forEach(button => {
        button.addEventListener('click', function () {
            const filter = this.dataset.filter;
            const rows = document.querySelectorAll('.traffic-row');

            // Rimuovi la classe active da tutti i pulsanti
            document.querySelectorAll('.filter-traffic').forEach(btn => {
                btn.classList.remove('active');
            });

            // Aggiungi la classe active al pulsante cliccato
            this.classList.add('active');

            // Filtra le righe sia nella tabella principale che nella modal
            rows.forEach(row => {
                if (filter === 'all') {
                    row.style.display = '';
                } else if (row.classList.contains(filter)) {
                    row.style.display = '';
                } else {
                    row.style.display = 'none';
                }
            });
        });
    });
});

// Funzione per aggiornare lo stato del Digital Twin
function updateDTStatus(dt, connectionStatus, trafficOpen) {
    // Questa funzione deve considerare due stati separati:
    // 1. Lo stato della connessione (online/offline/degraded)
    // 2. Lo stato del traffico (aperto/chiuso)

    const statusIndicator = document.getElementById(`${dt}-status-indicator`);
    const statusText = document.getElementById(`${dt}-status`);
    const statusBadge = document.getElementById(`${dt}-status-badge`);

    if (!statusIndicator && !statusText && !statusBadge) return;

    // Se siamo ancora in fase di inizializzazione, non mostrare "offline"
    if (pageInitializing && connectionStatus !== 'online') {
        if (statusIndicator) statusIndicator.className = 'status-indicator-large loading';
        if (statusText) statusText.textContent = 'Stato: Caricamento...';
        if (statusBadge) {
            statusBadge.className = 'badge badge-pill badge-info';
            statusBadge.textContent = 'Caricamento...';
        }
        return;
    }

    // Aggiorna l'indicatore visivo
    if (statusIndicator) {
        if (connectionStatus === 'online') {
            // Il DT è connesso con dati recenti, lo stato visivo dipende dal traffico
            statusIndicator.className = 'status-indicator-large ' + (trafficOpen ? 'online' : 'offline');
        } else if (connectionStatus === 'degraded') {
            // Il DT è connesso ma con dati obsoleti
            statusIndicator.className = 'status-indicator-large degraded';
        } else {
            // Il DT non è connesso
            statusIndicator.className = 'status-indicator-large disconnected';
        }
    }

    // Aggiorna il testo di stato
    if (statusText) {
        if (connectionStatus === 'online') {
            statusText.innerHTML = `
                Stato connessione: <strong>Connesso</strong><br>
                Stato traffico: <strong>${trafficOpen ? 'Aperto' : 'Chiuso'}</strong>
            `;
            statusText.className = 'text-muted';
        } else if (connectionStatus === 'degraded') {
            statusText.innerHTML = `
                <i class="fas fa-exclamation-triangle"></i> <strong>Connessione degradata</strong><br>
                Dati non aggiornati in tempo reale
            `;
            statusText.className = 'text-warning';
        } else {
            statusText.textContent = 'Stato: Digital Twin non connesso';
            statusText.className = 'text-danger';
        }
    }

    // Aggiorna il badge
    if (statusBadge) {
        if (connectionStatus === 'online') {
            // Se è connesso, il badge mostra lo stato del traffico
            statusBadge.className = 'badge badge-pill ' + (trafficOpen ? 'badge-success' : 'badge-danger');
            statusBadge.textContent = trafficOpen ? 'Aperto' : 'Chiuso';
        } else if (connectionStatus === 'degraded') {
            // Se è degradato, badge giallo
            statusBadge.className = 'badge badge-pill badge-warning';
            statusBadge.textContent = 'Degradato';
        } else {
            // Se non è connesso, badge grigio
            statusBadge.className = 'badge badge-pill badge-secondary';
            statusBadge.textContent = 'Non Connesso';
        }
    }
}

// Funzione per mostrare notifiche
function showNotification(message, type = 'info') {
    if (typeof Swal !== 'undefined') {
        // Usa SweetAlert2 se disponibile
        Swal.fire({
            title: type.charAt(0).toUpperCase() + type.slice(1),
            text: message,
            icon: type,
            toast: true,
            position: 'top-end',
            showConfirmButton: false,
            timer: 3000
        });
    } else {
        // Fallback alla funzione di notifica standard
        const container = document.getElementById('notification-container');
        if (!container) {
            const newContainer = document.createElement('div');
            newContainer.id = 'notification-container';
            newContainer.style = 'position: fixed; top: 20px; right: 20px; z-index: 9999;';
            document.body.appendChild(newContainer);
        }

        const alert = document.createElement('div');
        alert.className = `alert alert-${type} alert-dismissible fade show`;
        alert.role = 'alert';
        alert.innerHTML = `
            ${message}
            <button type="button" class="close" data-dismiss="alert" aria-label="Close">
                <span aria-hidden="true">&times;</span>
            </button>
        `;

        document.getElementById('notification-container').appendChild(alert);

        // Rimuovi automaticamente dopo 5 secondi
        setTimeout(() => {
            alert.remove();
        }, 5000);
    }
}
