import { Component, input } from '@angular/core';
import { RouterLink } from '@angular/router';
import { Icona } from '../icona/icona';
import { RicettaInBreve } from '../models/ricetta';

// Una ricetta nella griglia della lista. Riceve la ricetta dal padre
// (input, giorno 4) e la mostra: non sa niente di HTTP ne' di login.
@Component({
    selector: 'app-card-ricetta',
    imports: [RouterLink, Icona],
    templateUrl: './card-ricetta.html',
})
export class CardRicetta {
    ricetta = input.required<RicettaInBreve>();
}
