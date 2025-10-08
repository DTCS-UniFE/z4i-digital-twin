// Function to refresh firewall status
function refreshFirewallStatus() {
    fetch('/firewall_status')
        .then(response => response.json())
        .then(data => {
            Object.entries(data).forEach(([uuid, info]) => {
                const row = document.querySelector(`tr[data-uuid="${uuid}"]`);
                if (row) {
                    const stateCell = row.querySelector('.rule-state');
                    if (stateCell) {
                        stateCell.textContent = info.state;
                        stateCell.className = `badge ${info.state === 'Attiva' ? 'badge-success' : 'badge-danger'} rule-state`;
                    }

                    const toggleBtn = row.querySelector('.toggle-rule');
                    if (toggleBtn) {
                        toggleBtn.dataset.state = info.state;
                        toggleBtn.className = `btn btn-sm ${info.state === 'Attiva' ? 'btn-warning' : 'btn-success'} toggle-rule`;
                    }
                }
            });
        })
        .catch(error => console.error('Error refreshing firewall status:', error));
}

// Function to initialize firewall dashboard
function initFirewallDashboard() {
    if (window.location.pathname.includes('/firewall_dashboard')) {
        // Event handlers for rule management are already defined in the HTML

        // Setup auto-refresh for rule status
        setInterval(() => {
            refreshFirewallStatus();
        }, 30000);
    }
}

document.addEventListener('DOMContentLoaded', function () {
    // Contatori regole
    const totalRules = document.querySelectorAll('.rule-row').length;
    const activeRules = document.querySelectorAll('.rule-state:not(.badge-danger)').length;

    document.getElementById('total-rules-count').textContent = totalRules;
    document.getElementById('active-rules-count').textContent = activeRules;

    // Imposta lo stato API
    // Verifica se ci sono errori (utilizzato come proxy per lo stato API)
    if (document.querySelector('.alert-danger')) {
        document.getElementById('firewall-api-indicator').className = 'status-indicator bg-danger';
        document.getElementById('firewall-api-status').textContent = 'Disconnesso';
    } else {
        document.getElementById('firewall-api-indicator').className = 'status-indicator bg-success';
        document.getElementById('firewall-api-status').textContent = 'Connesso';
    }

    // Click handler per il pulsante "Crea Nuova Regola"
    $('#ruleModal').on('show.bs.modal', function (e) {
        console.log('Modal show event triggered');
        if (!$(e.relatedTarget).hasClass('edit-rule')) {
            $('#formAction').val('create');
            $('#ruleUUID').val('');
            $('#modalTitle').text('Crea Nuova Regola');
            $('#ruleForm')[0].reset();
        }
    });

    // Click handler per il pulsante modifica
    $(document).on('click', '.edit-rule', function () {
        const uuid = $(this).attr('data-uuid');
        console.log('Edit clicked, UUID:', uuid);

        $.get(`/firewall/rule/${uuid}`)
            .done(function (data) {
                $('#formAction').val('update');
                $('#ruleUUID').val(uuid);
                $('#modalTitle').text('Modifica Regola');
                $('#dt_id').val(data.dt_id || '');
                $('#ruleName').val(data.description || '');
                $('#ruleSource').val(data.source_net || '');
                $('#ruleDestination').val(data.destination_net || '');
                $('#ruleProtocol').val(data.protocol || 'any');
                $('#rulePort').val(data.destination_port || '');
                $('#ruleAction').val(data.action || 'pass');
                $('#ruleModal').modal('show');
            })
            .fail(function (xhr) {
                Swal.fire({
                    title: 'Errore',
                    text: 'Errore nel caricamento dei dati della regola',
                    icon: 'error',
                    draggable: true
                });
            });
    });

    // Click handler per il pulsante elimina
    $(document).on('click', '.delete-rule', function (e) {
        e.preventDefault();
        const uuid = $(this).attr('data-uuid');
        console.log('Delete clicked, UUID:', uuid);

        Swal.fire({
            title: 'Sei sicuro?',
            text: "Non potrai recuperare questa regola!",
            icon: 'warning',
            showCancelButton: true,
            confirmButtonColor: '#d33',
            cancelButtonColor: '#3085d6',
            confirmButtonText: 'Sì, elimina!',
            cancelButtonText: 'Annulla',
            draggable: true
        }).then((result) => {
            if (result.isConfirmed) {
                $.ajax({
                    url: '/config/firewall',
                    type: 'POST',
                    data: {
                        action: 'delete',
                        rule_uuid: uuid
                    },
                    success: function (response) {
                        if (response.success) {
                            Swal.fire({
                                title: 'Eliminata!',
                                text: 'La regola è stata eliminata con successo',
                                icon: 'success',
                                draggable: true,
                                timer: 2000
                            }).then(() => {
                                window.location.reload();
                            });
                        } else {
                            Swal.fire({
                                title: 'Errore',
                                text: response.error || 'Errore durante l\'eliminazione',
                                icon: 'error',
                                draggable: true
                            });
                        }
                    },
                    error: function (xhr) {
                        Swal.fire({
                            title: 'Errore',
                            text: 'Errore durante l\'eliminazione della regola',
                            icon: 'error',
                            draggable: true
                        });
                    }
                });
            }
        });
    });

    // Click handler per il toggle dello stato
    $(document).on('click', '.toggle-rule', function (e) {
        e.preventDefault();
        const uuid = $(this).attr('data-uuid');
        const currentState = $(this).attr('data-state');
        console.log('Toggle clicked, UUID:', uuid, 'Current state:', currentState);

        // Mostra un popup durante l'operazione
        Swal.fire({
            title: 'Elaborazione in corso...',
            text: 'Modifica dello stato della regola',
            allowOutsideClick: false,
            didOpen: () => {
                Swal.showLoading();
            }
        });

        $.ajax({
            url: '/config/firewall',
            type: 'POST',
            data: {
                action: 'toggle',
                rule_uuid: uuid,
                enable: currentState !== 'Attiva'
            },
            success: function (response) {
                Swal.close();
                if (response.success) {
                    Swal.fire({
                        title: 'Stato Aggiornato!',
                        text: `Regola ${currentState !== 'Attiva' ? 'attivata' : 'disattivata'} con successo`,
                        icon: 'success',
                        timer: 2000
                    }).then(() => {
                        window.location.reload();
                    });
                } else {
                    Swal.fire({
                        title: 'Errore',
                        text: response.error || 'Errore durante l\'aggiornamento dello stato',
                        icon: 'error'
                    });
                }
            },
            error: function (xhr) {
                Swal.close();
                console.error("Errore Ajax:", xhr.responseText);
                Swal.fire({
                    title: 'Errore di comunicazione',
                    text: 'Impossibile comunicare con il server. Riprova tra qualche istante.',
                    icon: 'error'
                });
            }
        });
    });

    // Handler per il form
    $('#ruleForm').on('submit', function (e) {
        e.preventDefault();
        // Il submit di questo form è gestito con accesso sicuro, vedere zta-fix.js
    });

    // Implementa il sistema di filtri e ricerca
    const dtFilter = document.getElementById('dt-filter');
    const stateFilter = document.getElementById('state-filter');
    const ruleSearch = document.getElementById('rule-search');

    function applyFilters() {
        const dtValue = dtFilter.value;
        const stateValue = stateFilter.value;
        const searchValue = ruleSearch.value.toLowerCase();

        document.querySelectorAll('.rule-row').forEach(row => {
            let show = true;

            // Filtra per DT
            if (dtValue !== 'all') {
                const dtCell = row.querySelector('[data-dt]');
                const dtCellValue = dtCell ? dtCell.getAttribute('data-dt') : '';

                if (dtValue === 'none' && dtCellValue) {
                    show = false;
                } else if (dtValue !== 'none' && dtCellValue !== dtValue) {
                    show = false;
                }
            }

            // Filtra per stato
            if (show && stateValue !== 'all') {
                const stateCell = row.querySelector('.rule-state');
                const stateCellValue = stateCell ? stateCell.textContent.trim() : '';

                if (stateCellValue !== stateValue) {
                    show = false;
                }
            }

            // Filtra per ricerca
            if (show && searchValue) {
                const rowText = row.textContent.toLowerCase();
                if (!rowText.includes(searchValue)) {
                    show = false;
                }
            }

            // Applica visibilità
            row.style.display = show ? '' : 'none';
        });

        // Aggiorna i contatori
        const visibleRows = document.querySelectorAll('.rule-row:not([style*="display: none"])').length;
        document.getElementById('total-rules-count').textContent = visibleRows;

        const visibleActiveRows = document.querySelectorAll('.rule-row:not([style*="display: none"]) .rule-state:not(.badge-danger)').length;
        document.getElementById('active-rules-count').textContent = visibleActiveRows;
    }

    dtFilter.addEventListener('change', applyFilters);
    stateFilter.addEventListener('change', applyFilters);
    ruleSearch.addEventListener('input', applyFilters);

    initFirewallDashboard();
});
