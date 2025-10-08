(function() {
    console.log("Inizializzazione modulo ZTA Animation");
    
    // Definisci le variabili globali solo se non esistono già
    if (typeof window.ztaAnimationInProgress === 'undefined') {
        window.ztaAnimationInProgress = false;
    }
    if (typeof window.ztaOperationCompleted === 'undefined') {
        window.ztaOperationCompleted = false;
    }
    if (typeof window.blockAllAlerts === 'undefined') {
        window.blockAllAlerts = false;
    }
    
    // Definisci la funzione showZTAAnimation esplicitamente come proprietà globale di window
    window.showZTAAnimation = function(operation, ruleData) {
        console.log("ZTA Animation chiamata per:", operation, ruleData);
        
        // Previene animazioni multiple contemporanee
        if (window.ztaAnimationInProgress) {
            console.log("Animazione ZTA già in corso, ignorando la richiesta");
            return;
        }
        
        window.ztaAnimationInProgress = true;
        window.ztaOperationCompleted = false;
        
        // BLOCCA TUTTI I POPUP
        window.blockAllAlerts = true;
        
        // Crea il contenuto dell'animazione con i prefissi zta-
        const animationContent = `
            <div class="zta-animation-container">
                <div class="zta-animation-title">
                    <h4>Zero Trust Just-in-Time Access</h4>
                    <p class="zta-operation-type">${operation} regola firewall</p>
                </div>
                
                <div class="zta-animation-stage">
                    <div class="zta-device zta-client">
                        <i class="fas fa-laptop"></i>
                        <span>Client</span>
                    </div>
                    
                    <div class="zta-flow">
                        <div class="zta-firewall">
                            <div class="zta-firewall-top"></div>
                            <div class="zta-firewall-rule">${ruleData.name || 'Regola Firewall'}</div>
                            <div class="zta-firewall-bottom"></div>
                            <div class="zta-firewall-port zta-closed">
                                <i class="fas fa-lock"></i>
                            </div>
                        </div>
                    </div>
                    
                    <div class="zta-device zta-target">
                        <i class="fas fa-server"></i>
                        <span>${ruleData.dt || 'Risorsa Protetta'}</span>
                    </div>
                </div>
                
                <div class="zta-animation-status">
                    <div class="zta-status-indicator">
                        <div class="zta-status-circle"></div>
                        <span class="zta-status-text">Inizializzazione in corso...</span>
                    </div>
                </div>
            </div>
        `;
        
        // Mostra l'animazione con SweetAlert2
        // Usiamo la versione originale di Swal.fire per evitare ricorsioni infinite
        (window.originalFireFunc || Swal.fire).call(Swal, {
            title: 'Accesso Zero Trust in corso',
            html: animationContent,
            showConfirmButton: false,
            allowOutsideClick: false,
            width: '600px',
            padding: '2em',
            backdrop: 'rgba(0,0,30,0.8)',
            didOpen: () => {
                // Avvia l'animazione
                runZTAAnimation(operation);
                
                // Aggiungi l'icona informativa
                addZTAInfoIcon();
            }
        }).then(() => {
            window.ztaAnimationInProgress = false;
            // RIABILITA I POPUP DOPO LA FINE DELL'ANIMAZIONE
            window.blockAllAlerts = false;
            console.log("Animazione ZTA completata");
        });
    };
    
    // Funzione per eseguire l'animazione ZTA
    function runZTAAnimation(operation) {
        const steps = [
            { text: "Inizializzazione richiesta di accesso...", delay: 800 },
            { text: "Verifica identità e contesto...", delay: 1200 },
            { text: "Autenticazione completata", delay: 1000 },
            { text: "Valutazione politiche di accesso...", delay: 1300 },
            { text: "Autorizzazione concessa per operazione temporanea", delay: 1000 },
            { text: "Apertura accesso just-in-time...", delay: 800, action: "openPort" },
            { text: `Esecuzione operazione: ${operation}...`, delay: 1500, action: "sendData" },
            { text: "Operazione completata con successo", delay: 1000, action: "receiveData" },
            { text: "Chiusura dell'accesso temporaneo...", delay: 800, action: "closePort" },
            { text: "Sessione terminata, accesso revocato", delay: 1000, action: "complete" }
        ];
        
        let currentStep = 0;
        const statusText = document.querySelector('.zta-status-text');
        const statusCircle = document.querySelector('.zta-status-circle');
        const firewallPort = document.querySelector('.zta-firewall-port');
        const firewall = document.querySelector('.zta-firewall');
        const animationStage = document.querySelector('.zta-animation-stage');
        
        // Aggiungi l'elemento dell'omino
        const person = document.createElement('div');
        person.className = 'zta-person';
        animationStage.appendChild(person);
        
        // Funzione per eseguire ogni step dell'animazione
        function processStep() {
            if (currentStep >= steps.length) {
                // Animazione completata, chiudi il popup dopo un breve ritardo
                setTimeout(() => {
                    window.ztaOperationCompleted = true;
                    Swal.close();
                }, 1000);
                return;
            }
            
            const step = steps[currentStep];
            
            // Aggiorna il testo di stato
            if (statusText) {
                statusText.textContent = step.text;
            }
            if (statusCircle) {
                statusCircle.className = "zta-status-circle zta-processing";
            }
            
            // Esegui l'azione specifica dello step se presente
            if (step.action) {
                switch(step.action) {
                    case "openPort":
                        // Aggiungi l'animazione dell'omino che entra
                        person.className = 'zta-person zta-entering';
                        if (firewallPort) firewallPort.className = "zta-firewall-port zta-opening";
                        if (firewall) firewall.className = "zta-firewall zta-opening";
                        setTimeout(() => {
                            if (firewallPort) {
                                firewallPort.className = "zta-firewall-port zta-open";
                                firewallPort.innerHTML = '<i class="fas fa-lock-open"></i>';
                            }
                        }, 500);
                        break;
                        
                    case "sendData":
                        // Crea pacchetti dati animati dal client al server
                        for (let i = 0; i < 3; i++) {
                            setTimeout(() => {
                                const packet = document.createElement('div');
                                packet.className = 'zta-data-packet zta-right';
                                if (animationStage) animationStage.appendChild(packet);
                                
                                // Rimuovi il pacchetto dopo l'animazione
                                setTimeout(() => {
                                    packet.remove();
                                }, 3000);
                            }, i * 500);
                        }
                        break;
                        
                    case "receiveData":
                        // Crea pacchetti dati animati dal server al client
                        for (let i = 0; i < 3; i++) {
                            setTimeout(() => {
                                const packet = document.createElement('div');
                                packet.className = 'zta-data-packet zta-left';
                                if (animationStage) animationStage.appendChild(packet);
                                
                                // Rimuovi il pacchetto dopo l'animazione
                                setTimeout(() => {
                                    packet.remove();
                                }, 3000);
                            }, i * 500);
                        }
                        break;
                        
                    case "closePort":
                        // Aggiungi l'animazione dell'omino che esce
                        person.className = 'zta-person zta-exiting';
                        if (firewallPort) firewallPort.className = "zta-firewall-port zta-closing";
                        if (firewall) firewall.className = "zta-firewall zta-closing";
                        setTimeout(() => {
                            if (firewallPort) {
                                firewallPort.className = "zta-firewall-port zta-closed";
                                firewallPort.innerHTML = '<i class="fas fa-lock"></i>';
                            }
                        }, 500);
                        break;
                        
                    case "complete":
                        if (statusCircle) statusCircle.className = "zta-status-circle zta-completed";
                        // Rimuovi l'omino alla fine
                        setTimeout(() => {
                            person.remove();
                        }, 500);
                        break;
                }
            }
            
            // Passa al prossimo step dopo il ritardo specificato
            currentStep++;
            setTimeout(processStep, step.delay);
        }
        
        // Avvia il primo step
        processStep();
    }
    
    // Funzione per aggiungere l'icona informativa
    function addZTAInfoIcon() {
        const titleContainer = document.querySelector('.zta-animation-title');
        if (!titleContainer) return;
        
        const infoIcon = document.createElement('div');
        infoIcon.className = 'zta-info-icon';
        infoIcon.innerHTML = '<i class="fas fa-info-circle"></i>';
        titleContainer.appendChild(infoIcon);
        
        // Aggiungi evento click per mostrare le info
        infoIcon.addEventListener('click', showZTAInfoTooltip);
    }
    
    // Funzione per mostrare il tooltip informativo
    function showZTAInfoTooltip() {
        const infoContent = `
            <div class="zta-info-tooltip">
                <h5>Principi Zero Trust in azione</h5>
                <ul>
                    <li><strong>Accesso temporaneo (Just-in-Time)</strong>: Nessuna porta rimane costantemente aperta</li>
                    <li><strong>Verifica e autorizzazione esplicita</strong>: Ogni richiesta viene verificata prima dell'accesso</li>
                    <li><strong>Accesso minimo privilegio</strong>: Solo la porta necessaria viene aperta temporaneamente</li>
                    <li><strong>Monitoraggio continuo</strong>: L'attività viene monitorata durante tutto il processo</li>
                </ul>
                <p class="mt-2 text-muted">L'accesso viene automaticamente revocato al termine dell'operazione.</p>
            </div>
        `;
        
        Swal.fire({
            title: 'Zero Trust Architecture',
            html: infoContent,
            icon: 'info',
            confirmButtonText: 'Capito'
        });
    }
    
    // Salva la funzione originale di SweetAlert2
    if (typeof window.originalFireFunc === 'undefined' && typeof Swal !== 'undefined' && Swal.fire) {
        window.originalFireFunc = Swal.fire;
        console.log("Funzione originale Swal.fire salvata");
    }
    
    // Override di alert e SweetAlert2
    const originalAlert = window.alert;
    window.alert = function(message) {
        if (!window.blockAllAlerts) {
            originalAlert(message);
        } else {
            console.log("Alert bloccato durante animazione ZTA:", message);
        }
    };
    
    // Override di Swal.fire
    if (typeof Swal !== 'undefined') {
        Swal.fire = function() {
            // Se stiamo bloccando gli alert durante l'animazione ZTA
            if (window.blockAllAlerts) {
                // Controlla se è una chiamata di errore
                const args = arguments[0];
                if (args && args.icon === 'error') {
                    console.log('Errore bloccato durante animazione ZTA:', args.text || args.title);
                }
                // Restituisci una promise vuota
                return new Promise(resolve => {
                    setTimeout(() => resolve({}), 10);
                });
            }
            
            // Se è una richiesta di elaborazione, intercettala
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
                window.showZTAAnimation(operation, ruleData);
                return new Promise(resolve => setTimeout(() => resolve({}), 10));
            }
            
            // Altrimenti, comportamento normale
            return window.originalFireFunc.apply(this, arguments);
        };
        console.log("Swal.fire override configurato");
    } else {
        console.warn("SweetAlert2 non trovato, impossibile configurare l'override");
    }
    
    console.log("Modulo ZTA Animation inizializzato con successo");
})();