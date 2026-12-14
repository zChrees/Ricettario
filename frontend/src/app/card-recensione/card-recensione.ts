import { DatePipe } from '@angular/common';
import { Component, input, output, signal } from '@angular/core';
import { FormSegnalazione } from '../form-segnalazione/form-segnalazione';
import { Icona } from '../icona/icona';
import { Recensione } from '../models/ricetta';
import { Stelle } from '../stelle/stelle';

// Una recensione nel dettaglio di una ricetta. Come CardRicetta: riceve i
// dati dal padre e li mostra, non sa niente di HTTP ne' di login.
// Se il padre dice che si puo' eliminare, mostra il bottone; il click lo
// manda su al padre con l'output "elimina" (giorno 4), e l'eliminazione
// vera la fa lui.
// Se il padre dice che la ricetta e' di chi guarda (tuaRicetta), mostra
// "Segnala" (regola 4) oppure com'e' andata la segnalazione. Il form del
// motivo e' un componente a parte, che fa lui la richiesta.
@Component({
    selector: 'app-card-recensione',
    imports: [DatePipe, FormSegnalazione, Icona, Stelle],
    templateUrl: './card-recensione.html',
})
export class CardRecensione {
    recensione = input.required<Recensione>();
    eliminabile = input(false);
    tuaRicetta = input(false);

    elimina = output();
    // la segnalazione e' partita: il padre rilegge le recensioni
    segnalata = output();

    // il form del motivo si apre solo dopo il clic su "Segnala"
    segnalando = signal(false);

    finitaSegnalazione() {
        this.segnalando.set(false);
        this.segnalata.emit();
    }
}
