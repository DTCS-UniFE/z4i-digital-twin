// Sistema i problemi di eventi nella pagina firewall
document.addEventListener('DOMContentLoaded', function() {
    // Controlla se siamo nella pagina del firewall
    if (!window.location.pathname.includes('/firewall_dashboard')) {
        return;
    }
    
    console.log("Applicazione fix pulsanti firewall...");
    
    // Verifica che la funzione showZTAAnimation sia disponibile
    if (typeof window.showZTAAnimation !== 'function') {
        console.error("La funzione showZTAAnimation non è disponibile! Caricamento animazione fallito.");
        
        // Definisci una versione di emergenza della funzione
        window.showZTAAnimation = function(operation, ruleData) {
            console.log("Funzione showZTAAnimation di emergenza chiamata per:", operation, ruleData);
            
            // Uso diretto di SweetAlert2 originale per mostrare un'animazione semplificata
            Swal.fire({
                title: 'Accesso Zero Trust in corso',
                html: `<div style="text-align:center">
                    <h4>Operazione: ${operation}</h4>
                    <p>Risorsa: ${ruleData.dt || 'Risorsa Protetta'}</p>
                    <div class="spinner-border text-primary" role="status">
                        <span class="sr-only">Loading...</span>
                    </div>
                    <p class="mt-3">Elaborazione della richiesta in corso...</p>
                </div>`,
                showConfirmButton: false,
                allowOutsideClick: false,
                timer: 6000,
                timerProgressBar: true
            });
            
            // Imposta lo stato per tracciare l'operazione
            window.ztaAnimationInProgress = true;
            window.ztaOperationCompleted = false;
            
            // Simula il completamento dell'animazione dopo 6 secondi
            setTimeout(() => {
                window.ztaAnimationInProgress = false;
            }, 6000);
        };
        
        console.warn("Creata funzione showZTAAnimation di emergenza");
    } else {
        console.log("Funzione showZTAAnimation trovata e disponibile.");
    }
    
    // Rimuovi tutti gli eventi esistenti e ricrea i pulsanti
    // Questo è necessario per evitare duplicazione dei gestori di eventi
    function resetElementEvents(selector) {
        document.querySelectorAll(selector).forEach(function(button) {
            const newButton = button.cloneNode(true);
            button.parentNode.replaceChild(newButton, button);
        });
    }
    
    // Reset tutti i pulsanti
    resetElementEvents('.toggle-rule');
    resetElementEvents('.delete-rule');
    
    // Aggiungi gli event listener ai pulsanti toggle
    document.querySelectorAll('.toggle-rule').forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            e.stopPropagation();
            
            const uuid = this.getAttribute('data-uuid');
            const currentState = this.getAttribute('data-state');
            
            try {
                // Ottieni i dati della regola
                const row = this.closest('tr');
                const ruleName = row.querySelector('td:nth-child(2)').textContent.trim();
                const dtBadge = row.querySelector('td:nth-child(1) .badge').textContent.trim();
                
                // Dati per l'animazione
                const ruleData = {
                    name: ruleName,
                    dt: dtBadge !== 'Generico' ? dtBadge : 'Risorsa',
                    action: currentState !== 'Attiva' ? 'Attivazione' : 'Disattivazione'
                };
                
                console.log("Avvio animazione ZTA per:", ruleData);
                
                // Mostra l'animazione ZTA
                window.showZTAAnimation(currentState !== 'Attiva' ? 'Attivazione' : 'Disattivazione', ruleData);
                
                // Esegui l'operazione AJAX dopo un ritardo
                setTimeout(() => {
                    // Invia la richiesta al server
                    fetch('/config/firewall', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/x-www-form-urlencoded'
                        },
                        body: new URLSearchParams({
                            'action': 'toggle',
                            'rule_uuid': uuid,
                            'enable': currentState !== 'Attiva'
                        })
                    })
                    .then(response => response.json())
                    .then(data => {
                        if (data.success) {
                            // Marca l'operazione come completata
                            window.ztaOperationCompleted = true;
                            
                            // Ricarica la pagina dopo che l'animazione è completa
                            setTimeout(() => {
                                window.location.reload();
                            }, 8000);
                        } else {
                            // Gestisci errore
                            if (!window.ztaOperationCompleted) {
                                Swal.close();
                                Swal.fire({
                                    title: 'Errore',
                                    text: data.error || 'Errore durante l\'aggiornamento dello stato',
                                    icon: 'error'
                                });
                            }
                        }
                    })
                    .catch(error => {
                        console.error('Errore nella richiesta:', error);
                        if (!window.ztaOperationCompleted) {
                            Swal.close();
                            Swal.fire({
                                title: 'Errore di comunicazione',
                                text: 'Impossibile comunicare con il server',
                                icon: 'error'
                            });
                        }
                    });
                }, 3000);
            } catch (error) {
                console.error("Errore nell'elaborazione del pulsante:", error);
                Swal.fire({
                    title: 'Errore',
                    text: 'Errore durante l\'elaborazione della richiesta',
                    icon: 'error'
                });
            }
            
            return false;
        });
    });
    
    // Aggiungi event listener ai pulsanti delete
    document.querySelectorAll('.delete-rule').forEach(button => {
        button.addEventListener('click', function(e) {
            e.preventDefault();
            
            const uuid = this.getAttribute('data-uuid');
            
            Swal.fire({
                title: 'Sei sicuro?',
                text: "Non potrai recuperare questa regola!",
                icon: 'warning',
                showCancelButton: true,
                confirmButtonColor: '#d33',
                cancelButtonColor: '#3085d6',
                confirmButtonText: 'Sì, elimina!',
                cancelButtonText: 'Annulla'
            }).then((result) => {
                if (result.isConfirmed) {
                    try {
                        // Ottieni informazioni sulla regola
                        const row = this.closest('tr');
                        const ruleName = row.querySelector('td:nth-child(2)').textContent.trim();
                        const dtBadge = row.querySelector('td:nth-child(1) .badge').textContent.trim();
                        
                        // Dati per l'animazione
                        const ruleData = {
                            name: ruleName,
                            dt: dtBadge !== 'Generico' ? dtBadge : 'Risorsa',
                            action: 'Eliminazione'
                        };
                        
                        console.log("Avvio animazione ZTA per eliminazione:", ruleData);
                        
                        // Mostra l'animazione ZTA
                        window.showZTAAnimation('Eliminazione', ruleData);
                        
                        // Esegui l'operazione AJAX dopo un ritardo
                        setTimeout(() => {
                            fetch('/config/firewall', {
                                method: 'POST',
                                headers: {
                                    'Content-Type': 'application/x-www-form-urlencoded'
                                },
                                body: new URLSearchParams({
                                    'action': 'delete',
                                    'rule_uuid': uuid
                                })
                            })
                            .then(response => response.json())
                            .then(data => {
                                if (data.success) {
                                    // Marca l'operazione come completata
                                    window.ztaOperationCompleted = true;
                                    
                                    // Ricarica la pagina dopo che l'animazione è completa
                                    setTimeout(() => {
                                        window.location.reload();
                                    }, 8000);
                                } else {
                                    // Gestisci errore
                                    if (!window.ztaOperationCompleted) {
                                        Swal.close();
                                        Swal.fire({
                                            title: 'Errore',
                                            text: data.error || 'Errore durante l\'eliminazione',
                                            icon: 'error'
                                        });
                                    }
                                }
                            })
                            .catch(error => {
                                console.error('Errore nella richiesta:', error);
                                if (!window.ztaOperationCompleted) {
                                    Swal.close();
                                    Swal.fire({
                                        title: 'Errore di comunicazione',
                                        text: 'Impossibile comunicare con il server',
                                        icon: 'error'
                                    });
                                }
                            });
                        }, 3000);
                    } catch (error) {
                        console.error("Errore nell'elaborazione del pulsante:", error);
                        Swal.fire({
                            title: 'Errore',
                            text: 'Errore durante l\'elaborazione della richiesta',
                            icon: 'error'
                        });
                    }
                }
            });
        });
    });
    
    // Gestione del form di creazione/modifica
    const ruleForm = document.getElementById('ruleForm');
    if (ruleForm) {
        ruleForm.addEventListener('submit', function(e) {
            e.preventDefault();
            
            // Raccogli dati del form
            const formData = {
                action: document.getElementById('formAction').value,
                rule_uuid: document.getElementById('ruleUUID').value,
                name: document.getElementById('ruleName').value,
                source: document.getElementById('ruleSource').value,
                destination: document.getElementById('ruleDestination').value,
                protocol: document.getElementById('ruleProtocol').value,
                port: document.getElementById('rulePort').value || '',
                dt_id: document.getElementById('dt_id').value || '',
                rule_action: document.getElementById('ruleAction').value
            };
            
            // Tipo di operazione e nome DT
            const operationType = formData.action === 'create' ? 'Creazione' : 'Modifica';
            let dtName = 'Generico';
            if (formData.dt_id === '1') dtName = 'SISMA';
            else if (formData.dt_id === '2') dtName = 'DMG';
            
            // Dati per l'animazione
            const ruleData = {
                name: formData.name,
                dt: dtName,
                action: operationType
            };
            
            // Chiudi il modal
            $('#ruleModal').modal('hide');
            
            // Mostra l'animazione ZTA
            console.log("Avvio animazione ZTA per form:", ruleData);
            window.showZTAAnimation(operationType, ruleData);
            
            // Esegui l'operazione effettiva dopo un ritardo
            setTimeout(() => {
                fetch(ruleForm.getAttribute('action'), {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/x-www-form-urlencoded'
                    },
                    body: new URLSearchParams(formData)
                })
                .then(response => response.json())
                .then(data => {
                    if (data.success) {
                        // Marca l'operazione come completata
                        window.ztaOperationCompleted = true;
                        
                        // Ricarica la pagina dopo che l'animazione è completa
                        setTimeout(() => {
                            window.location.reload();
                        }, 8000);
                    } else {
                        // Gestisci errore
                        if (!window.ztaOperationCompleted) {
                            Swal.close();
                            Swal.fire({
                                title: 'Errore',
                                text: data.error || 'Errore durante il salvataggio',
                                icon: 'error'
                            });
                        }
                    }
                })
                .catch(error => {
                    console.error('Errore nella richiesta:', error);
                    if (!window.ztaOperationCompleted) {
                        Swal.close();
                        Swal.fire({
                            title: 'Errore di comunicazione',
                            text: 'Impossibile comunicare con il server',
                            icon: 'error'
                        });
                    }
                });
            }, 3000);
        });
    }
    
    console.log("Fix pulsanti firewall applicato");
});