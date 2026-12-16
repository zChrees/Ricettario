import { Component, computed, inject, input, signal } from '@angular/core';
import { messaggioErrore } from '../errori';
import { Icona } from '../icona/icona';
import { Autenticazione } from '../services/autenticazione';
import { Preferiti } from '../services/preferiti';

// Il cuore che mette e toglie una ricetta dai preferiti. Lo stesso
// componente sta sulle card e nel dettaglio, cosi' la logica e' scritta una
// volta sola. Chi non e' entrato non lo vede: i preferiti sono solo per chi
// ha il login.
@Component({
    selector: 'app-bottone-preferito',
    imports: [Icona],
    templateUrl: './bottone-preferito.html',
})
export class BottonePreferito {
    ricettaId = input.required<number>();
    // sulle card solo l'icona, nel dettaglio anche la scritta
    conTesto = input(false);

    autenticazione = inject(Autenticazione);
    private preferiti = inject(Preferiti);

    // mentre aspetta Flask il bottone si spegne: due clic veloci
    // manderebbero due richieste, e la seconda sarebbe un 400
    occupato = signal(false);

    // la ricetta e' gia' nei preferiti? Si ricalcola da solo quando cambia
    // l'elenco del servizio, anche se il clic e' avvenuto su un'altra card
    salvata = computed(() => this.preferiti.contiene(this.ricettaId()));
    scritta = computed(() => (this.salvata() ? 'Togli dai preferiti' : 'Aggiungi ai preferiti'));

    async cambia() {
        this.occupato.set(true);
        try {
            if (this.salvata()) {
                await this.preferiti.togli(this.ricettaId());
            } else {
                await this.preferiti.aggiungi(this.ricettaId());
            }
        } catch (err) {
            // succede se i preferiti sono cambiati da un'altra scheda del
            // browser: si dice il perche' e si rileggono quelli veri
            alert(messaggioErrore(err));
            this.preferiti.carica();
        } finally {
            this.occupato.set(false);
        }
    }
}
