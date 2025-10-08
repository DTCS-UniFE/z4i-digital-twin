// Function to initialize ZTA access status page
function initAccessStatus() {
    if (window.location.pathname.includes('/access_status')) {
        // Filter buttons for access history table
        document.querySelectorAll('.filter-btn').forEach(button => {
            button.addEventListener('click', function () {
                const filter = this.dataset.filter;
                const rows = document.querySelectorAll('.access-row');

                document.querySelectorAll('.filter-btn').forEach(btn => {
                    btn.classList.remove('active');
                });

                this.classList.add('active');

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

        // Access details modal
        document.querySelectorAll('.view-details').forEach(button => {
            button.addEventListener('click', function () {
                const accessData = JSON.parse(this.dataset.access);
                let html = '<div class="table-responsive"><table class="table table-sm">';

                for (const [key, value] of Object.entries(accessData)) {
                    html += '<tr>';
                    html += `<th>${key}</th>`;

                    if (key === 'timestamp') {
                        const date = new Date(value * 1000);
                        html += `<td>${date.toLocaleString()}</td>`;
                    } else {
                        html += `<td>${value}</td>`;
                    }

                    html += '</tr>';
                }

                html += '</table></div>';

                document.getElementById('access-details-content').innerHTML = html;
            });
        });

        // Aggiorna lo stato degli accessi ogni secondo
        setInterval(function () {
            updateAccessStatus();
        }, 1000);
    }
}

function updateAccessStatus() {
    fetch('/api/active_accesses')
        .then(response => response.json())
        .then(data => {
            // Aggiorna lo stato delle porte
            const sismaPort = document.getElementById('sisma-port');
            const dmgPort = document.getElementById('dmg-port');
            const sismaStatus = document.getElementById('sisma-status-text');
            const dmgStatus = document.getElementById('dmg-status-text');

            if (!sismaPort || !dmgPort) return;

            // Reset delle porte
            let sismaActive = false;
            let dmgActive = false;

            // Controlla accessi attivi
            data.active_accesses.forEach(access => {
                if (access.dt_name === 'SISMA' || access.resource_id === '1') {
                    sismaActive = true;
                } else if (access.dt_name === 'DMG' || access.resource_id === '2') {
                    dmgActive = true;
                }
            });

            // Aggiorna visualizzazione SISMA
            if (sismaActive) {
                sismaPort.className = 'port open';
                sismaPort.innerHTML = '<i class="fas fa-door-open fa-5x"></i>';
                if (sismaStatus) {
                    sismaStatus.className = 'badge badge-success';
                    sismaStatus.textContent = 'APERTO';
                }
                sismaPort.style.animation = 'doorOpening 0.5s ease forwards';
            } else {
                sismaPort.className = 'port closed';
                sismaPort.innerHTML = '<i class="fas fa-door-closed fa-5x"></i>';
                if (sismaStatus) {
                    sismaStatus.className = 'badge badge-danger';
                    sismaStatus.textContent = 'CHIUSO';
                }
            }

            // Aggiorna visualizzazione DMG
            if (dmgActive) {
                dmgPort.className = 'port open';
                dmgPort.innerHTML = '<i class="fas fa-door-open fa-5x"></i>';
                if (dmgStatus) {
                    dmgStatus.className = 'badge badge-success';
                    dmgStatus.textContent = 'APERTO';
                }
                dmgPort.style.animation = 'doorOpening 0.5s ease forwards';
            } else {
                dmgPort.className = 'port closed';
                dmgPort.innerHTML = '<i class="fas fa-door-closed fa-5x"></i>';
                if (dmgStatus) {
                    dmgStatus.className = 'badge badge-danger';
                    dmgStatus.textContent = 'CHIUSO';
                }
            }

            // Aggiorna la timeline degli accessi
            const accessTimeline = document.getElementById('access-timeline');
            if (accessTimeline) {
                // Ottieni la cronologia completa degli accessi
                fetch('/api/access_stats?limit=10')
                    .then(response => {
                        console.log('Risposta API timeline:', response.status);
                        return response.json();
                    })
                    .then(statsData => {
                        console.log('Dati timeline ricevuti:', statsData);
                        if (statsData.access_history && statsData.access_history.length > 0) {
                            let timelineHtml = '';
                            statsData.access_history.forEach(access => {
                                const date = new Date(access.timestamp * 1000);
                                const statusClass = access.status === 'active' ? 'active' :
                                    (access.status === 'completed' ? 'success' : '');

                                timelineHtml += `
                                    <div class="timeline-item ${statusClass}">
                                        <div class="timeline-item-content">
                                            <span class="timeline-date">${date.toLocaleString()}</span>
                                            <h4>${access.dt_name || 'Risorsa'} - ${access.action}</h4>
                                            <p>Utente: ${access.user_id} | Durata: ${access.duration?.toFixed(2) || '-'}s</p>
                                            <span class="badge ${access.status === 'active' ? 'badge-warning' : 'badge-success'}">${access.status === 'active' ? 'Attivo' : 'Completato'
                                    }</span>
                                        </div>
                                    </div>
                                `;
                            });

                            accessTimeline.innerHTML = timelineHtml;
                        } else {
                            accessTimeline.innerHTML = '<p class="text-center text-muted">Nessun accesso registrato</p>';
                        }
                    })
                    .catch(error => {
                        console.error('Errore nel caricamento della timeline:', error);
                        accessTimeline.innerHTML = '<p class="text-center text-danger">Errore nel caricamento della timeline</p>';
                    });
            }

            // Aggiorna la sezione degli accessi attivi
            const activeAccessesDiv = document.getElementById('active-accesses');
            if (activeAccessesDiv) {
                if (data.active_accesses.length > 0) {
                    let html = '';
                    data.active_accesses.forEach(access => {
                        html += `
                            <div class="alert alert-success" role="alert">
                                <div class="d-flex justify-content-between align-items-center">
                                    <div>
                                        <i class="fas fa-lock-open mr-2"></i>
                                        <strong>${access.dt_name}</strong> - ${access.action}
                                        <br>
                                        <small>Utente: User ${access.user_id} | Iniziato: ${new Date(access.timestamp * 1000).toLocaleString()}</small>
                                    </div>
                                    <div>
                                        <span class="badge badge-success">ATTIVO</span>
                                        <div class="spinner-border spinner-border-sm text-success ml-2" role="status">
                                            <span class="sr-only">Loading...</span>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        `;
                    });
                    activeAccessesDiv.innerHTML = html;
                } else {
                    activeAccessesDiv.innerHTML = '<p class="text-muted text-center">Nessun accesso attivo al momento</p>';
                }

                // Aggiorna il contatore degli accessi attivi
                const activeAccessesCount = document.getElementById('active-accesses-count');
                if (activeAccessesCount) {
                    activeAccessesCount.textContent = data.active_accesses.length;
                }
            }
        })
        .catch(error => console.error('Errore aggiornamento stato accessi:', error));
}

// Funzione per caricare i grafici
function loadCharts() {
    fetch('/api/access_stats')
        .then(response => response.json())
        .then(data => {
            // Grafico Orario
            const hourlyCtx = document.getElementById('hourlyChart').getContext('2d');
            new Chart(hourlyCtx, {
                type: 'bar',
                data: {
                    labels: Object.keys(data.hourly_stats),
                    datasets: [{
                        label: 'Accessi per Ora',
                        data: Object.values(data.hourly_stats),
                        backgroundColor: 'rgba(52, 152, 219, 0.5)',
                        borderColor: 'rgba(52, 152, 219, 1)',
                        borderWidth: 1
                    }]
                },
                options: {
                    responsive: true,
                    scales: {
                        y: {
                            beginAtZero: true
                        }
                    }
                }
            });

            // Grafico Risorse
            const resourceCtx = document.getElementById('resourceChart').getContext('2d');
            new Chart(resourceCtx, {
                type: 'doughnut',
                data: {
                    labels: Object.keys(data.resource_stats),
                    datasets: [{
                        data: Object.values(data.resource_stats),
                        backgroundColor: [
                            'rgba(52, 152, 219, 0.5)',
                            'rgba(39, 174, 96, 0.5)',
                            'rgba(241, 196, 15, 0.5)',
                            'rgba(231, 76, 60, 0.5)'
                        ]
                    }]
                }
            });
        })
        .catch(error => console.error('Error loading charts:', error));
}

// Inizializza e aggiorna periodicamente
document.addEventListener('DOMContentLoaded', function () {
    // Verifica che gli elementi necessari esistano prima di inizializzare
    if (document.getElementById('access-timeline')) {
        console.log('Inizializzando timeline accessi...');
    } else {
        console.error('Elemento access-timeline non trovato!');
    }

    initAccessStatus();
    updateAccessStatus();
    loadCharts();

    // Aggiorna i grafici ogni 30 secondi
    setInterval(loadCharts, 30000);

    // Gestione del bottone "Mostra tutto lo storico"
    const showAllButton = document.getElementById('show-all-access');
    if (showAllButton) {
        showAllButton.addEventListener('click', function () {
            $('#fullAccessHistoryModal').modal('show');
        });
    }

    // Filtri per la cronologia accessi
    document.querySelectorAll('.filter-access').forEach(button => {
        button.addEventListener('click', function () {
            const filter = this.dataset.filter;
            const rows = document.querySelectorAll('.access-row');

            // Rimuovi la classe active da tutti i pulsanti
            document.querySelectorAll('.filter-access').forEach(btn => {
                btn.classList.remove('active');
            });

            // Aggiungi la classe active al pulsante cliccato
            this.classList.add('active');

            // Filtra le righe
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
