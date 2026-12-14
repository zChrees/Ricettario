import { DatePipe } from '@angular/common';
import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { CardRecensione } from '../../card-recensione/card-recensione';
import { messaggioErrore } from '../../errori';
import { Icona } from '../../icona/icona';
import { Segnalazione } from '../../models/ricetta';
import { Amministrazione } from '../../services/amministrazione';

// /admin: le segnalazioni in attesa, e per ognuna le due decisioni
// dell'amministratore (regola 8). La apre solo lui: guard soloAmministratori.
@Component({
    selector: 'app-pagina-admin',
    imports: [DatePipe, RouterLink, CardRecensione, Icona],
    templateUrl: './pagina-admin.html',
})
export class PaginaAdmin {
    amministrazione = inject(Amministrazione);

    // l'esito dell'ultima decisione, sopra l'elenco: la card sparisce, e
    // senza una frase non si capirebbe se e' andata a buon fine
    esito = signal('');
    erroreDecisione = signal('');

    constructor() {
        // si rilegge a ogni apertura: nel frattempo possono essere arrivate
        // segnalazioni nuove
        this.amministrazione.carica();
    }

    async elimina(segnalazione: Segnalazione) {
        // eliminare non si annulla: prima si chiede (giorno 8)
        if (!confirm(`Eliminare la recensione di ${segnalazione.recensione.autore}?`)) {
            return;
        }
        await this.decidi(
            () => this.amministrazione.elimina(segnalazione.recensione.id),
            `Recensione di ${segnalazione.recensione.autore} eliminata.`,
        );
    }

    async respingi(segnalazione: Segnalazione) {
        await this.decidi(
            () => this.amministrazione.respingi(segnalazione.recensione.id),
            `Segnalazione respinta: la recensione di ${segnalazione.recensione.autore} resta.`,
        );
    }

    // Le due decisioni fanno le stesse cose intorno alla richiesta: azzerare i
    // messaggi, aspettare, scrivere com'e' andata. La richiesta arriva come
    // FUNZIONE (una lambda, come la key del modulo 3), cosi' il resto si
    // scrive una volta sola
    private async decidi(richiesta: () => Promise<void>, messaggio: string) {
        this.esito.set('');
        this.erroreDecisione.set('');
        try {
            await richiesta();
            this.esito.set(messaggio);
        } catch (err) {
            this.erroreDecisione.set(messaggioErrore(err));
        }
    }
}
