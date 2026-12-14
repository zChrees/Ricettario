import { HttpErrorResponse } from '@angular/common/http';

// Da un errore a una frase per l'utente (giorno 7: "all'utente una frase che
// capisce, a voi l'oggetto intero in console"). La usano tutti i servizi e
// tutte le pagine, per questo sta in un file suo e non dentro una classe.
//
// err e' "unknown" perche' in un catch puo' arrivare di tutto: prima si
// controlla che sia davvero un errore HTTP.
export function messaggioErrore(err: unknown): string {
    console.error(err);
    if (!(err instanceof HttpErrorResponse)) {
        return 'Qualcosa è andato storto. Riprova.';
    }

    if (err.status === 0) {
        return 'Il server non risponde. Riprova tra poco.';
    }
    // Flask scrive il suo messaggio in {"errore": "..."}: e' gia' pronto da mostrare
    if (typeof err.error?.errore === 'string') {
        return err.error.errore;
    }
    if (err.status === 401) {
        return 'Devi fare il login.';
    }
    // il 403 di FastAPI (che scrive "detail", non "errore"): non hai il permesso
    if (err.status === 403) {
        return 'Non hai il permesso di farlo.';
    }
    if (err.status === 404) {
        return 'Non trovato.';
    }
    return `Errore del server (${err.status}).`;
}
