import { Component, computed, inject, input, signal } from '@angular/core';
import { messaggioErrore } from '../errori';
import { Icona } from '../icona/icona';
import { NomeLista, TESTI_LISTE } from '../models/liste';
import { Autenticazione } from '../services/autenticazione';
import { Liste } from '../services/liste';

// Il bottone che mette e toglie una ricetta da una lista: il cuore dei
// preferiti o il segnalibro dei desideri. Lo stesso componente sta sulle
// card e nel dettaglio, cosi' la logica e' scritta una volta sola.
// Chi non e' entrato non lo vede: le liste sono solo per chi ha il login.
@Component({
    selector: 'app-bottone-lista',
    imports: [Icona],
    templateUrl: './bottone-lista.html',
})
export class BottoneLista {
    ricettaId = input.required<number>();
    lista = input.required<NomeLista>();
    // sulle card solo l'icona, nel dettaglio anche la scritta
    conTesto = input(false);

    autenticazione = inject(Autenticazione);
    private liste = inject(Liste);

    // mentre aspetta Flask il bottone si spegne: due clic veloci
    // manderebbero due richieste, e la seconda sarebbe un 400
    occupato = signal(false);

    testi = computed(() => TESTI_LISTE[this.lista()]);
    // la ricetta e' gia' nella lista? Si ricalcola da solo quando cambia
    // il signal delle liste, anche se il clic e' avvenuto su un'altra card
    salvata = computed(() => this.liste.contiene(this.lista(), this.ricettaId()));

    async cambia() {
        this.occupato.set(true);
        try {
            if (this.salvata()) {
                await this.liste.togli(this.lista(), this.ricettaId());
            } else {
                await this.liste.aggiungi(this.lista(), this.ricettaId());
            }
        } catch (err) {
            // succede se le liste sono cambiate da un'altra scheda del
            // browser: si dice il perche' e si rileggono quelle vere
            alert(messaggioErrore(err));
            this.liste.carica();
        } finally {
            this.occupato.set(false);
        }
    }
}
