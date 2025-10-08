(function() {
    // Attendi che il documento sia caricato
    document.addEventListener('DOMContentLoaded', function() {
        // Verifica che siamo nella dashboard del firewall
        if (!window.location.pathname.includes('/firewall_dashboard')) {
            return;
        }
        
        console.log("=== Diagnosi Animazione ZTA ===");
        
        // Verifica se SweetAlert2 è disponibile
        if (typeof Swal === 'undefined') {
            console.error("SweetAlert2 non è caricato! Necessario per le animazioni.");
        } else {
            console.log("SweetAlert2 disponibile ✓");
            
            // Verifica se l'override di Swal.fire è stato configurato
            if (typeof window.originalFireFunc === 'undefined') {
                console.warn("originalFireFunc non trovata. L'override di Swal.fire potrebbe non funzionare correttamente.");
            } else {
                console.log("Override di Swal.fire configurato ✓");
            }
        }
        
        // Verifica se la funzione showZTAAnimation è disponibile
        if (typeof window.showZTAAnimation !== 'function') {
            console.error("La funzione showZTAAnimation non è disponibile! Controlla l'ordine di caricamento degli script.");
            
            // Tentativo di inizializzazione manuale
            console.log("Tentativo di configurazione manuale di showZTAAnimation...");
            
            window.showZTAAnimation = function(operation, ruleData) {
                console.log("Funzione showZTAAnimation di emergenza chiamata per:", operation, ruleData);
                
                // Usa direttamente SweetAlert2 per un'animazione semplificata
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
            
            console.log("Funzione showZTAAnimation di emergenza configurata ✓");
        } else {
            console.log("Funzione showZTAAnimation disponibile ✓");
            
            // Test della funzione
            console.log("Test della funzione showZTAAnimation:");
            try {
                // Aggiungi un pulsante di test all'interfaccia
                const testButton = document.createElement('button');
                testButton.className = 'btn btn-sm btn-info';
                testButton.innerText = 'Test ZTA Animation';
                testButton.style.position = 'fixed';
                testButton.style.bottom = '10px';
                testButton.style.right = '10px';
                testButton.style.zIndex = '9999';
                
                testButton.addEventListener('click', function() {
                    console.log("Avvio test animazione ZTA...");
                    window.showZTAAnimation('Test', {name: 'Test Rule', dt: 'Test DT'});
                });
                
                document.body.appendChild(testButton);
                console.log("Pulsante di test aggiunto all'interfaccia ✓");
            } catch (e) {
                console.error("Errore nel test della funzione showZTAAnimation:", e);
            }
        }
        
        // Verifica gli event listener sui pulsanti
        console.log("Verifica event listener sui pulsanti...");
        
        // Controlla se i pulsanti toggle hanno gli event listener corretti
        const toggleButtons = document.querySelectorAll('.toggle-rule');
        if (toggleButtons.length === 0) {
            console.warn("Nessun pulsante toggle trovato nella pagina!");
        } else {
            console.log(`Trovati ${toggleButtons.length} pulsanti toggle ✓`);
            
            // Aggiungi log all'evento click del primo pulsante toggle
            const firstToggle = toggleButtons[0];
            const originalOnClick = firstToggle.onclick;
            
            firstToggle.onclick = function(e) {
                console.log("Click su pulsante toggle intercettato");
                if (originalOnClick) {
                    return originalOnClick.call(this, e);
                }
            };
            
            console.log("Diagnostica evento click configurata sul primo pulsante toggle ✓");
        }
        
        // Controlla gli script caricati per zta-animation.js e zta-fix.js
        const scripts = Array.from(document.getElementsByTagName('script'));
        const ztaAnimationLoaded = scripts.some(s => s.src.includes('zta-animation.js'));
        const ztaFixLoaded = scripts.some(s => s.src.includes('zta-fix.js'));
        
        console.log(`Script zta-animation.js caricato: ${ztaAnimationLoaded ? '✓' : '❌'}`);
        console.log(`Script zta-fix.js caricato: ${ztaFixLoaded ? '✓' : '❌'}`);
        
        if (!ztaAnimationLoaded || !ztaFixLoaded) {
            console.warn("Alcuni script ZTA mancanti! Verifica l'inclusione in base.html");
        }
        
        console.log("=== Fine diagnosi ZTA ===");
    });
})();