import { inject } from '@angular/core';
import { CanActivateFn, Router } from '@angular/router';
import { Autenticazione } from '../services/autenticazione';

// LA GUARD (giorno 9): il router la chiama PRIMA di aprire una pagina protetta.
//   true            "prego, entri": la pagina si apre
//   createUrlTree   "si accomodi al login": l'indirizzo dove andare. La guard
//                   risponde e basta, e' il router a spostarci (niente navigate)
//
// ritorno: la pagina chiesta viaggia nell'indirizzo, /login?ritorno=%2Fpreferiti,
// cosi' dopo il login si torna li' e non alla lista.
//
// Attenzione: protegge solo l'interfaccia. Chi non e' entrato non vede il
// form, ma i dati li proteggono Flask e FastAPI, che controllano il token a
// ogni richiesta.
export const loginRichiesto: CanActivateFn = (route, state) => {
    const autenticazione = inject(Autenticazione);
    const router = inject(Router);

    if (autenticazione.entrato()) {
        return true;
    }
    return router.createUrlTree(['/login'], {
        queryParams: { ritorno: state.url },
    });
};
