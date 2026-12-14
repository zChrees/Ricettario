import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { Autenticazione } from '../services/autenticazione';

// La seconda guard: la pagina admin si apre solo all'amministratore.
//   non entrato           al login, come loginRichiesto
//   entrato, ma utente    alla lista delle ricette: la pagina per lui non c'e'
//
// Come l'altra, protegge solo l'interfaccia: le segnalazioni le protegge
// FastAPI (403), le decisioni le protegge Flask (403).
export const soloAmministratori: CanActivateFn = () => {
    const autenticazione = inject(Autenticazione);
    const router = inject(Router);

    if (!autenticazione.entrato()) {
        return router.createUrlTree(['/login']);
    }
    if (!autenticazione.amministratore()) {
        return router.createUrlTree(['/ricette']);
    }
    return true;
};
