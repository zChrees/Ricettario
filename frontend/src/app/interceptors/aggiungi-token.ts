import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { Router } from '@angular/router';
import { catchError, throwError } from 'rxjs';
import { API_LETTURE, API_SCRITTURE } from '../config';
import { Autenticazione } from '../services/autenticazione';

// L'INTERCEPTOR (giorno 9): una funzione da cui passano TUTTE le richieste
// di HttpClient prima di partire. Allega il token una volta sola, invece di
// scriverlo in ogni chiamata dei servizi (che non sanno nemmeno che esiste).
export const aggiungiToken: HttpInterceptorFn = (richiesta, prossimo) => {
    const autenticazione = inject(Autenticazione);
    const router = inject(Router);
    const token = autenticazione.token();

    // Il token va SOLO alle nostre due API, mai ad altri siti: regalarlo a
    // un altro sito e' come regalare la password
    const versoLeNostreApi =
        richiesta.url.startsWith(API_LETTURE) || richiesta.url.startsWith(API_SCRITTURE);

    // Una richiesta non si puo' cambiare: se ne fa una COPIA (clone) con
    // l'intestazione in piu'. Bearer = "al portatore", poi uno spazio
    if (token && versoLeNostreApi) {
        richiesta = richiesta.clone({
            setHeaders: { Authorization: `Bearer ${token}` },
        });
    }

    // .pipe(...) = "prima di consegnare la risposta, passa di qui".
    // 401 CON un token: il token e' scaduto (o non vale piu'), si esce e si
    // va al login. Senza token un 401 e' solo la password sbagliata del login:
    // li' si resta, e il ?ritorno= dell'indirizzo non si perde.
    // throwError: l'errore prosegue fino al catch di chi ha fatto la
    // richiesta, non sparisce
    return prossimo(richiesta).pipe(
        catchError((err: HttpErrorResponse) => {
            if (err.status === 401 && token) {
                autenticazione.esci();
                router.navigate(['/login']);
            }
            return throwError(() => err);
        }),
    );
};
