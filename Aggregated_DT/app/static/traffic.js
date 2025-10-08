let activeCharts = {};
let trafficActionInProgress = false;
let trafficActions = {};

function updateTrafficStats() {
    fetch('/api/traffic_stats')
        .then(response => response.json())
        .then(data => {
            // Aggiorna statistiche SISMA
            document.getElementById('sisma-mean').textContent = data.sisma_mean.toFixed(2) + 's';
            document.getElementById('sisma-max').textContent = data.sisma_max.toFixed(2) + 's';
            document.getElementById('sisma-toggle-count').textContent = data.sisma_daily_toggles;
            // Aggiorna statistiche DMG
            document.getElementById('dmg-mean').textContent = data.dmg_mean.toFixed(2) + 's';
            document.getElementById('dmg-max').textContent = data.dmg_max.toFixed(2) + 's';
            document.getElementById('dmg-toggle-count').textContent = data.dmg_daily_toggles;
        })
        .catch(error => {
            console.error("Errore nell'aggiornamento delle statistiche:", error);
        });
}

function handleBlockedAccessError(message) {
    Swal.fire({
        title: 'Accesso bloccato',
        text: message || 'Il tuo accesso è stato temporaneamente bloccato per motivi di sicurezza. Riprova più tardi.',
        icon: 'error',
        confirmButtonText: 'Ho capito'
    });
}

function handleTrafficAction(target, action) {
    // Verifica se è già in corso un'operazione sul traffico
    if (trafficActionInProgress) {
        showNotification("Un'operazione sul traffico è già in corso, attendere...", "warning");
        return;
    }

    // Se il traffico è già nello stato richiesto, non fare nulla
    const currentState = document.getElementById(`${target}-traffic-open`).value === 'true';
    if ((action === 'open' && currentState) || (action === 'close' && !currentState)) {
        showNotification(`Il traffico ${target.toUpperCase()} è già ${action === 'open' ? 'aperto' : 'chiuso'}.`, "info");
        return;
    }

    // Verifica se il DT è connesso
    const isConnected = document.getElementById(`${target}-connected-status`).value === 'true';
    if (!isConnected) {
        showNotification(`Impossibile ${action === 'open' ? 'aprire' : 'chiudere'} il traffico: il Digital Twin ${target.toUpperCase()} non è connesso.`, "error");
        return;
    }

    // Verifica se è possibile modificare lo stato del traffico (cooldown)
    const canChange = document.getElementById(`can-change-${target}`).value === 'true';
    if (!canChange) {
        showNotification(`Impossibile modificare lo stato del traffico per ${target.toUpperCase()} in questo momento. Attendere qualche secondo.`, "warning");
        return;
    }

    trafficActionInProgress = true;

    // Salva che l'azione è in corso
    trafficActions[target] = action;

    // Mostra un popup durante l'operazione
    Swal.fire({
        title: `${action === 'open' ? 'Apertura' : 'Chiusura'} traffico in corso...`,
        text: `Operazione su ${target.toUpperCase()} in elaborazione`,
        icon: 'info',
        allowOutsideClick: false,
        showConfirmButton: false,
        didOpen: () => {
            Swal.showLoading();
        }
    });

    // Cambia l'indicatore di stato durante l'elaborazione
    const statusIndicator = document.getElementById(`${target}-status-indicator`);
    if (statusIndicator) {
        statusIndicator.className = 'status-indicator-large mx-auto processing';
    }

    // Disabilita i pulsanti di azione durante l'elaborazione
    document.querySelectorAll(`.traffic-action[data-target="${target}"]`).forEach(button => {
        button.disabled = true;
    });

    // Invia la richiesta al server
    const formData = new FormData();
    formData.append('target', target);
    formData.append('action', action);

    fetch(window.location.href, {
        method: 'POST',
        body: formData
    })
        .then(response => {
            if (!response.ok) {
                if (response.status === 403) {
                    // Errore di accesso bloccato
                    throw new Error('blocked_access');
                }
                throw new Error('Errore di rete');
            }
            return response.text();
        })
        .then(html => {
            // Aggiornamento immediato dell'interfaccia senza reload
            const statusIndicator = document.getElementById(`${target}-status-indicator`);
            const statusText = document.getElementById(`${target}-status`);
            const statusBadge = document.getElementById(`${target}-status-badge`);

            // Aggiorna lo stato nascosto
            document.getElementById(`${target}-traffic-open`).value = action === 'open' ? 'true' : 'false';

            // Aggiorna l'indicatore visivo immediatamente
            if (statusIndicator) {
                statusIndicator.className = `status-indicator-large mx-auto ${action === 'open' ? 'online' : 'offline'}`;
            }

            // Aggiorna il testo di stato
            if (statusText) {
                statusText.innerHTML = `
                Stato connessione: <strong>Connesso</strong><br>
                Stato traffico: <strong>${action === 'open' ? 'Aperto' : 'Chiuso'}</strong>
                <!-- Timestamp verrà aggiornato al prossimo refresh -->
            `;
            }

            // Aggiorna il badge
            if (statusBadge) {
                statusBadge.className = `badge badge-pill ${action === 'open' ? 'badge-success' : 'badge-danger'}`;
                statusBadge.textContent = action === 'open' ? 'Aperto' : 'Chiuso';
            }

            // Chiudi il popup con successo
            Swal.fire({
                title: 'Operazione completata!',
                text: `Traffico ${target.toUpperCase()} ${action === 'open' ? 'aperto' : 'chiuso'} con successo`,
                icon: 'success',
                timer: 2000,
                showConfirmButton: false
            });

            // Avvia un aggiornamento dei dati dopo 2 secondi
            setTimeout(() => {
                refreshTrafficStatus();
            }, 2000);
        })
        .catch(error => {
            console.error('Errore:', error);

            if (error.message === 'blocked_access') {
                handleBlockedAccessError();
            } else {
                Swal.fire({
                    title: 'Errore!',
                    text: `Impossibile ${action === 'open' ? 'aprire' : 'chiudere'} il traffico per ${target.toUpperCase()}`,
                    icon: 'error',
                    confirmButtonText: 'Riprova'
                });

                // Ripristina lo stato dell'indicatore
                if (statusIndicator) {
                    const currentState = document.getElementById(`${target}-traffic-open`).value === 'true';
                    statusIndicator.className = `status-indicator-large mx-auto ${currentState ? 'online' : 'offline'}`;
                }

                // Riabilita i pulsanti
                document.querySelectorAll(`.traffic-action[data-target="${target}"]`).forEach(button => {
                    // Riabilita solo se il DT è connesso
                    if (document.getElementById(`${target}-connected-status`).value === 'true') {
                        button.disabled = false;
                    }
                });
            }
        })
        .finally(() => {
            trafficActionInProgress = false;
        });
}

// Function to initialize traffic page charts
function initTrafficCharts() {
    if (window.location.pathname.includes('/traffic')) {
        const sismaData = JSON.parse(document.getElementById('sisma-data-json')?.textContent || '[]');
        const dmgData = JSON.parse(document.getElementById('dmg-data-json')?.textContent || '[]');
        const sismaTraffic = JSON.parse(document.getElementById('sisma-traffic-json')?.textContent || '[]');
        const dmgTraffic = JSON.parse(document.getElementById('dmg-traffic-json')?.textContent || '[]');

        // Create SISMA chart
        if (sismaData && sismaData.length > 0) {
            createResponseTimeChart('sismaChart', sismaData, sismaTraffic, 'SISMA');
        }

        // Create DMG chart
        if (dmgData && dmgData.length > 0) {
            createResponseTimeChart('dmgChart', dmgData, dmgTraffic, 'DMG');
        }

        // Create activity chart
        createTrafficActivityChart();

        // Create daily stats chart
        createDailyTrafficStatsChart();

        // Setup auto-refresh
        setInterval(() => {
            refreshTrafficStatus();
            updateTrafficStats();
        }, 30000);

        // Aggiungi listener ai pulsanti di traffico
        document.querySelectorAll('.traffic-action').forEach(button => {
            button.addEventListener('click', function () {
                const target = this.dataset.target;
                const action = this.dataset.action;
                handleTrafficAction(target, action);
            });
        });
    }
}

// Function to create response time charts
function createResponseTimeChart(canvasId, data, trafficData, label) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;

    const ctx = canvas.getContext('2d');

    // Prepare data
    const timestamps = data.map(item => new Date(item.timestamp * 1000).toLocaleTimeString());
    const responseData = data.map(item => item.mean || 0);

    // Prepare traffic status annotations
    const annotations = [];
    trafficData.forEach(status => {
        annotations.push({
            type: 'line',
            mode: 'vertical',
            scaleID: 'x',
            value: timestamps.findIndex(t => new Date(status.timestamp * 1000).toLocaleTimeString() === t),
            borderColor: status.status === 'closed' ? 'rgba(220, 53, 69, 0.7)' : 'rgba(40, 167, 69, 0.7)',
            borderWidth: 2,
            label: {
                content: status.status === 'closed' ? 'Traffico Chiuso' : 'Traffico Aperto',
                enabled: true,
                position: 'top',
                backgroundColor: status.status === 'closed' ? 'rgba(220, 53, 69, 0.7)' : 'rgba(40, 167, 69, 0.7)'
            }
        });
    });

    // Create chart
    if (activeCharts[canvasId]) {
        activeCharts[canvasId].destroy();
    }

    activeCharts[canvasId] = new Chart(ctx, {
        type: 'line',
        data: {
            labels: timestamps,
            datasets: [{
                label: `${label} Tempo Risposta (s)`,
                data: responseData,
                borderColor: label === 'SISMA' ? 'rgba(75, 192, 192, 1)' : 'rgba(54, 162, 235, 1)',
                backgroundColor: label === 'SISMA' ? 'rgba(75, 192, 192, 0.2)' : 'rgba(54, 162, 235, 0.2)',
                borderWidth: 2,
                fill: true,
                tension: 0.3
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Tempo (s)'
                    }
                },
                x: {
                    title: {
                        display: true,
                        text: 'Orario'
                    }
                }
            },
            plugins: {
                annotation: {
                    annotations: annotations
                },
                tooltip: {
                    callbacks: {
                        title: function (tooltipItems) {
                            return tooltipItems[0].label;
                        },
                        label: function (context) {
                            return `Tempo medio: ${context.raw.toFixed(2)}s`;
                        }
                    }
                }
            }
        }
    });
}

// Function to create the traffic activity chart
function createTrafficActivityChart() {
    const sismaTraffic = JSON.parse(document.getElementById('sisma-traffic-json')?.textContent || '[]');
    const dmgTraffic = JSON.parse(document.getElementById('dmg-traffic-json')?.textContent || '[]');

    if (!sismaTraffic.length && !dmgTraffic.length) return;

    // Count open and close actions
    const sismaOpen = sismaTraffic.filter(item => item.status === 'open').length;
    const sismaClosed = sismaTraffic.filter(item => item.status === 'closed').length;
    const dmgOpen = dmgTraffic.filter(item => item.status === 'open').length;
    const dmgClosed = dmgTraffic.filter(item => item.status === 'closed').length;

    const canvas = document.getElementById('trafficActivityChart');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');

    if (activeCharts.trafficActivity) {
        activeCharts.trafficActivity.destroy();
    }

    activeCharts.trafficActivity = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: ['SISMA', 'DMG'],
            datasets: [
                {
                    label: 'Aperture',
                    data: [sismaOpen, dmgOpen],
                    backgroundColor: 'rgba(40, 167, 69, 0.7)',
                    borderColor: 'rgba(40, 167, 69, 1)',
                    borderWidth: 1
                },
                {
                    label: 'Chiusure',
                    data: [sismaClosed, dmgClosed],
                    backgroundColor: 'rgba(220, 53, 69, 0.7)',
                    borderColor: 'rgba(220, 53, 69, 1)',
                    borderWidth: 1
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true,
                    title: {
                        display: true,
                        text: 'Numero di operazioni'
                    }
                }
            },
            plugins: {
                title: {
                    display: true,
                    text: 'Attività Traffico per Digital Twin'
                }
            }
        }
    });
}

// Function to create daily traffic stats chart
function createDailyTrafficStatsChart() {
    const sismaData = JSON.parse(document.getElementById('sisma-data-json')?.textContent || '[]');
    const dmgData = JSON.parse(document.getElementById('dmg-data-json')?.textContent || '[]');

    if (!sismaData.length && !dmgData.length) return;

    // Calculate average response times
    const sismaMean = sismaData.length > 0 ?
        sismaData.reduce((sum, item) => sum + (item.mean || 0), 0) / sismaData.length : 0;
    const dmgMean = dmgData.length > 0 ?
        dmgData.reduce((sum, item) => sum + (item.mean || 0), 0) / dmgData.length : 0;

    // Calculate maximum response times
    const sismaMax = sismaData.length > 0 ?
        Math.max(...sismaData.map(item => item.maximum_time || 0)) : 0;
    const dmgMax = dmgData.length > 0 ?
        Math.max(...dmgData.map(item => item.maximum_time || 0)) : 0;

    // Calculate success rates
    const sismaSuccessRate = sismaData.length > 0 &&
        sismaData[sismaData.length - 1] &&
        sismaData[sismaData.length - 1].total_count &&
        sismaData[sismaData.length - 1].total_count > 0 ?
        (sismaData[sismaData.length - 1].success_count / sismaData[sismaData.length - 1].total_count * 100) : 0;

    const dmgSuccessRate = dmgData.length > 0 &&
        dmgData[dmgData.length - 1] &&
        dmgData[dmgData.length - 1].total_count &&
        dmgData[dmgData.length - 1].total_count > 0 ?
        (dmgData[dmgData.length - 1].success_count / dmgData[dmgData.length - 1].total_count * 100) : 0;

    const canvas = document.getElementById('dailyTrafficStatsChart');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');

    if (activeCharts.dailyTrafficStats) {
        activeCharts.dailyTrafficStats.destroy();
    }

    activeCharts.dailyTrafficStats = new Chart(ctx, {
        type: 'radar',
        data: {
            labels: ['Tempo Medio (s)', 'Tempo Massimo (s)', 'Tasso Successo (%)', 'Richieste'],
            datasets: [
                {
                    label: 'SISMA',
                    data: [
                        sismaMean,
                        sismaMax,
                        sismaSuccessRate,
                        sismaData.length
                    ],
                    backgroundColor: 'rgba(75, 192, 192, 0.2)',
                    borderColor: 'rgba(75, 192, 192, 1)',
                    borderWidth: 2,
                    pointBackgroundColor: 'rgba(75, 192, 192, 1)'
                },
                {
                    label: 'DMG',
                    data: [
                        dmgMean,
                        dmgMax,
                        dmgSuccessRate,
                        dmgData.length
                    ],
                    backgroundColor: 'rgba(54, 162, 235, 0.2)',
                    borderColor: 'rgba(54, 162, 235, 1)',
                    borderWidth: 2,
                    pointBackgroundColor: 'rgba(54, 162, 235, 1)'
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                r: {
                    angleLines: {
                        display: true
                    },
                    suggestedMin: 0
                }
            },
            plugins: {
                title: {
                    display: true,
                    text: 'Comparazione Statistica Digital Twin'
                }
            }
        }
    });
}

// Function to refresh traffic status
function refreshTrafficStatus() {
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 15000); // Timeout di 15 secondi

    fetch(window.location.href, {
        signal: controller.signal
    })
        .then(response => response.text())
        .then(html => {
            clearTimeout(timeoutId);
            const parser = new DOMParser();
            const doc = parser.parseFromString(html, 'text/html');

            // Ottieni lo stato attuale di traffico e connessione dall'HTML
            const sismaTrafficOpen = doc.getElementById('sisma-traffic-open')?.value === 'true';
            const dmgTrafficOpen = doc.getElementById('dmg-traffic-open')?.value === 'true';
            const sismaConnected = doc.getElementById('sisma-connected-status')?.value === 'true';
            const dmgConnected = doc.getElementById('dmg-connected-status')?.value === 'true';

            // Aggiorna gli stati visivi
            updateDTStatus('sisma', sismaConnected ? 'online' : 'offline', sismaTrafficOpen);
            updateDTStatus('dmg', dmgConnected ? 'online' : 'offline', dmgTrafficOpen);

            // Verifica se i pulsanti possono essere usati
            const canChangeSisma = doc.getElementById('can-change-sisma')?.value === 'true';
            const canChangeDmg = doc.getElementById('can-change-dmg')?.value === 'true';

            // Aggiorna lo stato dei pulsanti
            const sismaOpenBtn = document.querySelector('.traffic-action[data-target="sisma"][data-action="open"]');
            const sismaCloseBtn = document.querySelector('.traffic-action[data-target="sisma"][data-action="close"]');
            const dmgOpenBtn = document.querySelector('.traffic-action[data-target="dmg"][data-action="open"]');
            const dmgCloseBtn = document.querySelector('.traffic-action[data-target="dmg"][data-action="close"]');

            if (sismaOpenBtn && sismaCloseBtn) {
                sismaOpenBtn.disabled = !sismaConnected || !canChangeSisma || sismaTrafficOpen;
                sismaCloseBtn.disabled = !sismaConnected || !canChangeSisma || !sismaTrafficOpen;
            }

            if (dmgOpenBtn && dmgCloseBtn) {
                dmgOpenBtn.disabled = !dmgConnected || !canChangeDmg || dmgTrafficOpen;
                dmgCloseBtn.disabled = !dmgConnected || !canChangeDmg || !dmgTrafficOpen;
            }

            // Aggiorna le statistiche
            const sismaMean = doc.getElementById('sisma-mean');
            const dmgMean = doc.getElementById('dmg-mean');
            const sismaMax = doc.getElementById('sisma-max');
            const dmgMax = doc.getElementById('dmg-max');

            if (sismaMean) document.getElementById('sisma-mean').textContent = sismaMean.textContent;
            if (dmgMean) document.getElementById('dmg-mean').textContent = dmgMean.textContent;
            if (sismaMax) document.getElementById('sisma-max').textContent = sismaMax.textContent;
            if (dmgMax) document.getElementById('dmg-max').textContent = dmgMax.textContent;

            // Aggiorna la cronologia del traffico
            const trafficTable = doc.querySelector('.table-responsive table tbody');
            const currentTrafficTable = document.querySelector('.table-responsive table tbody');
            if (trafficTable && currentTrafficTable) {
                currentTrafficTable.innerHTML = trafficTable.innerHTML;

                // Riapplica il filtro se attivo
                const activeFilter = document.querySelector('.filter-traffic.active');
                if (activeFilter && activeFilter.dataset.filter !== 'all') {
                    const filter = activeFilter.dataset.filter;
                    document.querySelectorAll('.traffic-row').forEach(row => {
                        if (row.classList.contains(filter)) {
                            row.style.display = '';
                        } else {
                            row.style.display = 'none';
                        }
                    });
                }
            }

            // Aggiorna i conteggi di toggle
            const sismaToggleCount = doc.getElementById('sisma-toggle-count');
            const dmgToggleCount = doc.getElementById('dmg-toggle-count');

            if (sismaToggleCount) document.getElementById('sisma-toggle-count').textContent = sismaToggleCount.textContent;
            if (dmgToggleCount) document.getElementById('dmg-toggle-count').textContent = dmgToggleCount.textContent;

            console.log('Dati traffico aggiornati con successo');
        })
        .catch(error => {
            clearTimeout(timeoutId);
            console.error("Errore nell'aggiornamento dello stato del traffico:", error);
        });
}

// Funzione per caricare i dati filtrati
function fetchFilteredStats(period) {
    fetch(`/api/traffic_stats?period=${period}`)
        .then(response => response.json())
        .then(data => {
            // Aggiorna le statistiche con i dati filtrati
            document.getElementById('sisma-mean').textContent = data.sisma_mean.toFixed(2) + 's';
            document.getElementById('sisma-max').textContent = data.sisma_max.toFixed(2) + 's';
            document.getElementById('sisma-toggle-count').textContent = data.sisma_daily_toggles;

            document.getElementById('dmg-mean').textContent = data.dmg_mean.toFixed(2) + 's';
            document.getElementById('dmg-max').textContent = data.dmg_max.toFixed(2) + 's';
            document.getElementById('dmg-toggle-count').textContent = data.dmg_daily_toggles;

            // Aggiorna l'etichetta del periodo
            let periodLabel;
            switch (period) {
                case 'day': periodLabel = 'Oggi'; break;
                case 'week': periodLabel = 'Questa Settimana'; break;
                case 'month': periodLabel = 'Questo Mese'; break;
                default: periodLabel = 'Totale'; break;
            }

            document.querySelectorAll('.text-muted').forEach(label => {
                if (label.textContent.includes('(')) {
                    label.textContent = `(${periodLabel})`;
                }
            });

            // Ricarica i grafici con i dati filtrati, se necessario
            createTrafficActivityChart(period);
            createDailyTrafficStatsChart(period);
        })
        .catch(error => {
            console.error('Errore nel caricamento delle statistiche filtrate:', error);
        });
}

document.addEventListener('DOMContentLoaded', function () {
    setTimeout(() => {
        const sismaTrafficOpen = document.getElementById('sisma-traffic-open')?.value === 'true';
        const dmgTrafficOpen = document.getElementById('dmg-traffic-open')?.value === 'true';
        const sismaConnected = document.getElementById('sisma-connected-status')?.value === 'true';
        const dmgConnected = document.getElementById('dmg-connected-status')?.value === 'true';

        if (sismaConnected) {
            updateDTStatus('sisma', 'online', sismaTrafficOpen);
        }
        if (dmgConnected) {
            updateDTStatus('dmg', 'online', dmgTrafficOpen);
        }
    }, 1000); // Ridotto a 1 secondo

    // Inizializza e crea i grafici
    initTrafficCharts();

    // Configura il pulsante di aggiornamento
    document.getElementById('refresh-traffic').addEventListener('click', function () {
        window.location.reload();
    });

    // Configura il filtraggio della cronologia del traffico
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

    // Aggiungi gestori eventi per i selettori di periodo
    document.querySelectorAll('.period-selector').forEach(button => {
        button.addEventListener('click', function () {
            const period = this.dataset.period;
            console.log('Periodo selezionato:', period);

            // Rimuove la classe active da tutti i pulsanti
            document.querySelectorAll('.period-selector').forEach(btn => {
                btn.classList.remove('active');
            });

            // Aggiunge la classe active al pulsante cliccato
            this.classList.add('active');

            // Carica i dati filtrati
            fetchFilteredStats(period);
        });
    });
});

document.getElementById('show-all-traffic')?.addEventListener('click', function () {
    $('#fullHistoryModal').modal('show');
});
