import { DecimalPipe } from '@angular/common';
import { Component, input } from '@angular/core';
import { RouterLink } from '@angular/router';
import { BottonePreferito } from '../bottone-preferito/bottone-preferito';
import { Icona } from '../icona/icona';
import { RicettaInBreve } from '../models/ricetta';
import { Stelle } from '../stelle/stelle';

// Una ricetta nella griglia della lista. Riceve la ricetta dal padre
// (input, giorno 4) e la mostra: non sa niente di HTTP ne' di login.
// Il cuore dei preferiti e' un componente a parte: il login e le
// richieste a Flask sono affar suo.
@Component({
    selector: 'app-card-ricetta',
    imports: [DecimalPipe, RouterLink, BottonePreferito, Icona, Stelle],
    templateUrl: './card-ricetta.html',
})
export class CardRicetta {
    ricetta = input.required<RicettaInBreve>();
}
