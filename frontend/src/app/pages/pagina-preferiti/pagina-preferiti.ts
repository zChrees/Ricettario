import { Component, inject } from '@angular/core';
import { RouterLink } from '@angular/router';
import { CardRicetta } from '../../card-ricetta/card-ricetta';
import { Icona } from '../../icona/icona';
import { Preferiti } from '../../services/preferiti';

// /preferiti: le ricette salvate con il cuore. I dati li tiene il servizio
// (come la lista delle ricette, giorno 7): la pagina li mostra e basta.
// Togliendo un cuore da una card di questa pagina, il servizio rilegge
// l'elenco e la card sparisce da sola.
@Component({
    selector: 'app-pagina-preferiti',
    imports: [RouterLink, CardRicetta, Icona],
    templateUrl: './pagina-preferiti.html',
})
export class PaginaPreferiti {
    preferiti = inject(Preferiti);

    constructor() {
        // si rileggono a ogni apertura: potrebbero essere cambiati da
        // un'altra scheda, o una ricetta potrebbe essere stata eliminata
        this.preferiti.carica();
    }
}
