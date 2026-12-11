import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

// La pagina per gli indirizzi che non esistono: rotta '**', per ultima (giorno 6)
@Component({
    selector: 'app-non-trovata',
    imports: [RouterLink],
    templateUrl: './non-trovata.html',
})
export class NonTrovata {}
