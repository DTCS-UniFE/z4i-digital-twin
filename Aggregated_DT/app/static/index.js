// Funzione per mostrare i dettagli dei dati
function showDataDetails(title, data) {
    document.getElementById('dataDetailTitle').textContent = title;

    let content = '<table class="table table-striped">';
    content += '<thead><tr><th>Proprietà</th><th>Valore</th></tr></thead><tbody>';

    for (const [key, value] of Object.entries(data)) {
        let displayValue = value;

        // Formatta i valori specifici
        if (key === 'timestamp') {
            // Se è già una stringa formattata (formato DMG reale)
            if (typeof value === 'string' && value.includes('-')) {
                displayValue = value;
            } else {
                // Formato SISMA (timestamp UNIX)
                const date = new Date(value * 1000);
                displayValue = date.toLocaleString();
            }
        } else if (typeof value === 'number') {
            displayValue = value.toFixed(2);
        } else if (typeof value === 'object') {
            displayValue = `<pre>${JSON.stringify(value, null, 2)}</pre>`;
        }

        content += `
            <tr>
                <td><strong>${key}</strong></td>
                <td>${displayValue}</td>
            </tr>
        `;
    }

    content += '</tbody></table>';

    document.getElementById('dataDetailContent').innerHTML = content;
    $('#dataDetailModal').modal('show');
}

// Funzione per aggiornare il timestamp dell'ultimo aggiornamento
function updateLastUpdateTime() {
    const lastUpdateElement = document.getElementById('last-update');
    if (lastUpdateElement) {
        lastUpdateElement.textContent = `Ultimo aggiornamento: ${new Date().toLocaleString()}`;
    }
}

function populateTable(data, parent, containerId) {
    // Controlla se "data" contiene un attributo "dt_data"
    if (data.hasOwnProperty('dt_data')) {
        data = data.dt_data;
    }

    let tableRows = '';

    // Supporta sia gli array che gli oggetti
    const entries = Object.entries(data);

    entries.forEach(([filename, content]) => {
        // Pulisci il nome del file per la visualizzazione
        const displayName = filename.replace('.json', '').replace(/^get_/, '');

        // Estrai informazioni di base dal contenuto
        let statusText, deviceInfo, timestamp;

        if (containerId.includes('dmg')) {
            // Per DMG, usa le chiavi in italiano
            statusText = content.Stato || 'N/A';

            // Adatta in base al tipo di endpoint
            if (filename.includes('spindle')) {
                deviceInfo = 'Mandrino';
            } else if (filename.includes('axes')) {
                deviceInfo = 'Assi';
            } else if (filename.includes('status')) {
                deviceInfo = content.stato || 'Macchina';
            } else if (filename.includes('alarm')) {
                deviceInfo = 'Allarmi';
            } else {
                deviceInfo = content.device_id || 'DMG';
            }

            // Timestamp è in formato stringa "2025-05-07 15:15:27"
            timestamp = content.timestamp || 'N/A';
            if (typeof timestamp === 'string') {
                // Estrai solo l'ora dal timestamp
                const parts = timestamp.split(' ');
                if (parts.length > 1) {
                    timestamp = parts[1];
                }
            } else if (typeof timestamp === 'number') {
                // Converte il timestamp numerico in formato ora
                const date = new Date(timestamp * 1000);
                timestamp = date.toLocaleTimeString();
            }
        } else {
            // Per SISMA, mantieni il formato originale
            statusText = content.status || content.machine_status || 'N/A';
            deviceInfo = content.device_id || content.machine_status || content.operator_id || 'N/A';

            if (content.timestamp) {
                const date = new Date(content.timestamp * 1000);
                timestamp = date.toLocaleTimeString();
            } else {
                timestamp = 'N/A';
            }
        }

        // Determina la classe di stato
        let statusClass = '';
        if (statusText === 'normal' || statusText === 'RUNNING' || statusText === 'Mandrino' || statusText === 'Macchina' || statusText === 'Assi') {
            statusClass = 'text-success';
        } else if (statusText === 'warning' || statusText === 'SETUP') {
            statusClass = 'text-warning';
        } else if (statusText === 'alert' || statusText === 'ERROR' || statusText === 'Allarmi') {
            statusClass = 'text-danger';
        }

        // Crea la riga
        tableRows += `
            <tr data-details='${JSON.stringify(content)}' data-title="${displayName}" style="cursor: pointer;">
                <td>${displayName}</td>
                <td><span class="${statusClass}">${statusText}</span></td>
                <td>${deviceInfo}</td>
                <td>${timestamp}</td>
            </tr>
        `;
    });

    // Inserisci le righe nella tabella
    parent.innerHTML += tableRows;

    // Aggiungi event listener per visualizzare i dettagli
    document.querySelectorAll(`#${containerId} tr[data-details]`).forEach(row => {
        row.addEventListener('click', function () {
            showDataDetails(this.dataset.title, JSON.parse(this.dataset.details));
        });
    });
}

// Funzione per recuperare e visualizzare i dati
function fetchAndRenderData(endpoint, containerId) {
    fetch(endpoint)
        .then(response => response.json())
        .then(data => {
            console.log(`Dati ricevuti da ${endpoint}:`, data);

            // Controlla se i timestamp sono aggiornati
            const currentTime = Math.floor(Date.now() / 1000);
            let hasOldData = false;
            let oldestTimestamp = 0;

            // Controlla i timestamp nei dati
            if (typeof data === 'object' && data !== null) {
                Object.entries(data).forEach(([filename, content]) => {
                    if (content && content.timestamp) {
                        // Se è un timestamp numerico
                        let timestamp = content.timestamp;
                        if (typeof timestamp === 'string' && timestamp.includes('-')) {
                            // Converte il timestamp in formato stringa (es. "2025-05-07 15:15:26") in unix timestamp
                            timestamp = new Date(timestamp).getTime() / 1000;
                        }

                        // Mantieni traccia del timestamp più vecchio
                        if (oldestTimestamp === 0 || timestamp < oldestTimestamp) {
                            oldestTimestamp = timestamp;
                        }

                        if ((currentTime - timestamp) > 300) { // 5 minuti
                            console.warn(`Dati obsoleti rilevati in ${filename}, timestamp: ${timestamp}`);
                            hasOldData = true;
                        }
                    }
                });
            }

            const parent = document.getElementById(containerId);
            if (!parent) return;  // Se l'elemento non esiste, esci

            // Verifica se c'è un errore di connessione
            if (data.error) {
                parent.innerHTML = `
                <tr>
                    <td colspan="4" class="text-center text-danger">
                        <i class="fas fa-exclamation-circle"></i> ${data.error.message}
                    </td>
                </tr>
            `;
                // Aggiorna lo stato del DT a offline
                const dtName = containerId.includes('sisma') ? 'sisma' : 'dmg';
                updateDTStatus(dtName, 'offline', false);
                return;
            }

            // Se il traffico è chiuso ma abbiamo comunque dei dati
            if (data.traffic_closed === true && data.dt_connected === true) {
                parent.innerHTML = `
                <tr>
                    <td colspan="4" class="text-center text-warning">
                        <i class="fas fa-lock"></i> Traffico chiuso. Sono mostrati gli ultimi dati disponibili.
                    </td>
                </tr>
            `;
                // Aggiorna lo stato del DT come connesso ma con traffico chiuso
                const dtName = containerId.includes('sisma') ? 'sisma' : 'dmg';
                updateDTStatus(dtName, 'online', false);
                populateTable(data, parent, containerId);
                return;
            }

            // Aggiorna il contatore di dati
            document.getElementById(`${containerId.replace('-data-table', '')}-data-count`).textContent = Object.keys(data).length;

            // Verifica se ci sono dati
            const isDataEmpty = Object.keys(data).length === 0;

            if (isDataEmpty) {
                parent.innerHTML = `
                <tr>
                    <td colspan="4" class="text-center text-warning">
                        <i class="fas fa-exclamation-triangle"></i> Nessun dato disponibile.
                    </td>
                </tr>
            `;
                // Ma il DT è comunque connesso se arriviamo qui
                const dtName = containerId.includes('sisma') ? 'sisma' : 'dmg';
                updateDTStatus(dtName, 'online', true);
                return;
            }

            // Se siamo qui, abbiamo dati e il DT è connesso (anche se con dati obsoleti)
            const dtName = containerId.includes('sisma') ? 'sisma' : 'dmg';
            updateDTStatus(dtName, hasOldData ? 'degraded' : 'online', true);

            // Qui il codice per visualizzare i dati
            parent.innerHTML = "";

            // Se i dati sono obsoleti, mostra un avviso
            if (hasOldData) {
                const lastUpdateDate = new Date(oldestTimestamp * 1000);
                const formattedDate = lastUpdateDate.toLocaleString();

                parent.innerHTML += `
                <tr>
                    <td colspan="4" class="text-center text-warning bg-light">
                        <i class="fas fa-clock"></i> Dati dell'ultimo momento di connessione (${formattedDate})
                    </td>
                </tr>
            `;
            }

            populateTable(data, parent, containerId);
        })
        .catch(error => {
            console.error(`Errore durante il fetch dei dati ${containerId}:`, error);
            const parent = document.getElementById(containerId);
            if (parent) {
                parent.innerHTML = `
                <tr>
                    <td colspan="4" class="text-center text-danger">
                        <i class="fas fa-exclamation-circle"></i> Errore nel caricamento dei dati
                    </td>
                </tr>
            `;
            }
            // Aggiorna lo stato del DT a offline
            const dtName = containerId.includes('sisma') ? 'sisma' : 'dmg';
            updateDTStatus(dtName, 'offline', false);
        });
}

// Function to update system status
function updateSystemStatus() {
    fetch('/system/status')
        .then(response => response.json())
        .then(data => {
            // Estrai gli stati di connessione e traffico
            const sismaConnectionStatus = data.digital_twins.sisma;
            const dmgConnectionStatus = data.digital_twins.dmg;
            const sismaTrafficOpen = data.traffic_status.sisma === 'open';
            const dmgTrafficOpen = data.traffic_status.dmg === 'open';

            // Aggiorna lo stato visivo dei Digital Twin
            if (!pageInitializing) {
                updateDTStatus('sisma', sismaConnectionStatus, sismaTrafficOpen);
                updateDTStatus('dmg', dmgConnectionStatus, dmgTrafficOpen);

                // Mostra/nascondi messaggi di stato
                const sismaStatusMessage = document.getElementById('sisma-status-message');
                const dmgStatusMessage = document.getElementById('dmg-status-message');

                if (sismaStatusMessage) {
                    sismaStatusMessage.classList.toggle('d-none', sismaConnectionStatus !== 'degraded');
                }

                if (dmgStatusMessage) {
                    dmgStatusMessage.classList.toggle('d-none', dmgConnectionStatus !== 'degraded');
                }
            }

            // Calcola dinamicamente il numero di DT connessi
            const connectedDTCount =
                (data.digital_twins.sisma === 'online' ? 1 : 0) +
                (data.digital_twins.dmg === 'online' ? 1 : 0);

            // Aggiorna il contatore dei DT connessi, se l'elemento esiste
            const dt_count = document.getElementById('digital-twin-count');
            if (dt_count) {
                dt_count.textContent = connectedDTCount;
            }

            // Aggiorna lo stato conosciuto dei DT (per usi futuri)
            knownConnectionStates['sisma'] = sismaConnectionStatus === 'online';
            knownConnectionStates['dmg'] = dmgConnectionStatus === 'online';

            // Aggiorna lo stato del firewall
            const firewallCounter = document.getElementById('firewall-rules-count');
            if (firewallCounter) {
                firewallCounter.textContent = data.firewall.status === 'connected' ? 'Connesso' : 'Disconnesso';
            }

            // Aggiorna la barra di salute
            let healthPercentage = 0;
            if (data.digital_twins.sisma === 'online') healthPercentage += 25;
            if (data.digital_twins.dmg === 'online') healthPercentage += 25;
            if (data.traffic_status.sisma === 'open') healthPercentage += 15;
            if (data.traffic_status.dmg === 'open') healthPercentage += 15;
            if (data.firewall.status === 'connected') healthPercentage += 20;

            const healthBar = document.getElementById('system-health-bar');
            if (healthBar) {
                healthBar.style.width = healthPercentage + '%';

                if (healthPercentage < 50) {
                    healthBar.className = 'progress-bar bg-danger';
                } else if (healthPercentage < 75) {
                    healthBar.className = 'progress-bar bg-warning';
                } else {
                    healthBar.className = 'progress-bar bg-success';
                }
            }

            // Aggiorna l'ultimo aggiornamento del sistema
            const lastUpdateEl = document.getElementById('system-last-update');
            if (lastUpdateEl) {
                lastUpdateEl.textContent = new Date().toLocaleString();
            }
        })
        .catch(error => {
            console.error("Errore nell'aggiornamento dello stato del sistema:", error);
        });
}

// Inizializzazione al caricamento della pagina
document.addEventListener('DOMContentLoaded', function () {
    document.getElementById('fetch-sisma-data').addEventListener('click', function () {
        fetchAndRenderData('/data/SISMA', 'sisma');
        updateLastUpdateTime();
    });

    document.getElementById('fetch-dmg-data').addEventListener('click', function () {
        fetchAndRenderData('/data/DMG', 'dmg');
        updateLastUpdateTime();
    });

    fetchAndRenderData('/data/SISMA', 'sisma-data-table');
    fetchAndRenderData('/data/DMG', 'dmg-data-table');
    updateSystemStatus();
    updateLastUpdateTime();

    // Configura il refresh automatico ogni 30 secondi
    const refreshInterval = 30000;

    // Inizializza il timer di refresh
    let refreshTimer = setInterval(() => {
        console.log("Auto-refresh dei dati...");
        fetchAndRenderData('/data/SISMA', 'sisma-data-table');
        fetchAndRenderData('/data/DMG', 'dmg-data-table');
        updateSystemStatus();
        updateLastUpdateTime();
    }, refreshInterval);

    // Configura i listener degli eventi
    document.getElementById('refresh-data')?.addEventListener('click', function () {
        // Interrompi il timer corrente
        clearInterval(refreshTimer);

        // Esegui l'aggiornamento immediato
        fetchAndRenderData('/data/SISMA', 'sisma-data-table');
        fetchAndRenderData('/data/DMG', 'dmg-data-table');
        updateSystemStatus();
        updateLastUpdateTime();

        // Ripristina il timer
        refreshTimer = setInterval(() => {
            fetchAndRenderData('/data/SISMA', 'sisma-data-table');
            fetchAndRenderData('/data/DMG', 'dmg-data-table');
            updateSystemStatus();
            updateLastUpdateTime();
        }, refreshInterval);

        // Aggiorna l'ultimo orario di aggiornamento
        // (Aggiunto da listener creato a inizio file e ora disattivato)
        document.getElementById('last-update').textContent = `Ultimo aggiornamento: ${new Date().toLocaleString()}`;

        // Feedback all'utente
        showNotification("Dati aggiornati con successo!", "success");
    });

    // Aggiungi un gestore per pulire il timer quando si lascia la pagina
    window.addEventListener('beforeunload', function () {
        clearInterval(refreshTimer);
    });
});
