import { Component, inject, signal } from '@angular/core';
import { Router, RouterLink, RouterLinkActive } from '@angular/router';
import { Icona } from '../icona/icona';
import { Autenticazione } from '../services/autenticazione';

@Component({
    selector: 'app-navbar',
    imports: [RouterLink, RouterLinkActive, Icona],
    templateUrl: './navbar.html',
})
export class Navbar {
    autenticazione = inject(Autenticazione);
    private router = inject(Router);

    // il menu del profilo: aperto o chiuso. Un signal e un @if, come il
    // carrello che si apre e si chiude
    menuAperto = signal(false);

    apriChiudi() {
        this.menuAperto.update((aperto) => !aperto);
    }

    chiudi() {
        this.menuAperto.set(false);
    }

    // la slide "La navbar cambia" del giorno 9: si butta via il token e si
    // torna alla lista
    esci() {
        this.chiudi();
        this.autenticazione.esci();
        this.router.navigate(['/ricette']);
    }
}
