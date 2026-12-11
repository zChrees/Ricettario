import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { Autenticazione } from '../services/autenticazione';

// LA GUARD: il router la chiama PRIMA di mostrare una pagina protetta.
//   true            la pagina si apre
//   un UrlTree      il router va da un'altra parte (qui al login)
//
// Attenzione: protegge solo l'interfaccia. Chi non e' entrato non vede il
// form, ma i dati li protegge Flask, che controlla il token a ogni richiesta.
export const loginRichiesto: CanActivateFn = () => {
    const autenticazione = inject(Autenticazione);
    const router = inject(Router);

    if (autenticazione.entrato()) {
        return true;
    }
    return router.createUrlTree(['/login']);
};
