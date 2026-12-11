import { Component, inject } from '@angular/core';
import { Router, RouterLink, RouterLinkActive } from '@angular/router';
import { Autenticazione } from '../services/autenticazione';
import { TEMI, TemaScelto } from '../services/tema';
import { Icona } from '../icona/icona';

@Component({
    selector: 'app-navbar',
    imports: [RouterLink, RouterLinkActive, Icona],
    templateUrl: './navbar.html',
})
export class Navbar {
    autenticazione = inject(Autenticazione);
    tema = inject(TemaScelto);
    private router = inject(Router);

    temi = TEMI;

    esci() {
        this.autenticazione.esci();
        this.router.navigate(['/ricette']);
    }
}
