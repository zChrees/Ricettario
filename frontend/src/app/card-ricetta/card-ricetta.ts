import { DecimalPipe } from '@angular/common';
import { Component, input } from '@angular/core';
import { RouterLink } from '@angular/router';
import { BottoneLista } from '../bottone-lista/bottone-lista';
import { Icona } from '../icona/icona';
import { RicettaInBreve } from '../models/ricetta';
import { Stelle } from '../stelle/stelle';

// Una ricetta nella griglia della lista. Riceve la ricetta dal padre
// (input, giorno 4) e la mostra: non sa niente di HTTP ne' di login.
// I bottoni delle liste sono un componente a parte: il login e le
// richieste a Flask sono affar loro.
@Component({
    selector: 'app-card-ricetta',
    imports: [DecimalPipe, RouterLink, BottoneLista, Icona, Stelle],
    templateUrl: './card-ricetta.html',
})
export class CardRicetta {
    ricetta = input.required<RicettaInBreve>();
}
