import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { tap } from 'rxjs';
import { Autenticazione } from '../services/autenticazione';

// L'INTERCEPTOR: una funzione che sta IN MEZZO fra il servizio e la rete.
// Ogni richiesta di HttpClient passa di qui prima di partire (e la sua
// risposta ripassa di qui prima di arrivare). E' l'equivalente Angular del
// middleware visto in FastAPI.
//
// Serve per non scrivere in ogni chiamata del servizio:
//     headers: { Authorization: 'Bearer ' + token }
export const aggiungiToken: HttpInterceptorFn = (richiesta, prossimo) => {
    const autenticazione = inject(Autenticazione);
    const token = autenticazione.token();

    // Una richiesta non si puo' cambiare: se ne fa una COPIA (clone) con
    // l'intestazione in piu'. Senza login parte cosi' com'e'.
    if (token !== null) {
        richiesta = richiesta.clone({
            setHeaders: { Authorization: `Bearer ${token}` },
        });
    }

    // tap: guarda passare la risposta senza cambiarla. Se il server dice 401
    // il token e' scaduto (o non vale piu'): lo buttiamo, e la navbar torna
    // a mostrare "Accedi".
    return prossimo(richiesta).pipe(
        tap({
            error: (err: HttpErrorResponse) => {
                if (err.status === 401) {
                    autenticazione.esci();
                }
            },
        }),
    );
};
