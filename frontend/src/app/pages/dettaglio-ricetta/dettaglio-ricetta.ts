import { HttpErrorResponse } from '@angular/common/http';
import { DatePipe } from '@angular/common';
import { Component, computed, effect, inject, input, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { messaggioErrore } from '../../errori';
import { Icona } from '../../icona/icona';
import { RicettaCompleta } from '../../models/ricetta';
import { quantitaInTesto } from '../../models/unita';
import { Autenticazione } from '../../services/autenticazione';
import { Ricette } from '../../services/ricette';

@Component({
    selector: 'app-dettaglio-ricetta',
    imports: [DatePipe, RouterLink, Icona],
    templateUrl: './dettaglio-ricetta.html',
})
export class DettaglioRicetta {
    // il :id dell'indirizzo, riempito dal router (giorno 6). Arriva come testo
    id = input.required<string>();

    private ricette = inject(Ricette);
    private autenticazione = inject(Autenticazione);
    private router = inject(Router);

    ricetta = signal<RicettaCompleta | null>(null);
    caricamento = signal(false);
    errore = signal('');

    // la ricetta e' di chi e' entrato? Solo allora si vedono Modifica ed Elimina.
    // (E' solo l'interfaccia: chi prova lo stesso, da Flask riceve un 404.)
    tua = computed(() => {
        const ricetta = this.ricetta();
        if (ricetta === null) {
            return false;
        }
        return ricetta.autore === this.autenticazione.username();
    });

    // per poterla chiamare nel template: il template vede solo la classe
    quantitaInTesto = quantitaInTesto;

    constructor() {
        // Riparte ogni volta che cambia l'id: da /ricette/3 a /ricette/4 la
        // pagina e' la stessa, cambia solo l'input (come il computed del giorno 6)
        effect(() => {
            this.carica(Number(this.id()));
        });
    }

    // Nel giorno 6 il dettaglio cercava il prodotto nella lista gia' caricata.
    // Qui no: la lista ha le ricette "in breve", senza ingredienti e
    // procedimento, quindi la ricetta completa si chiede a FastAPI.
    async carica(id: number) {
        this.caricamento.set(true);
        this.errore.set('');
        try {
            this.ricetta.set(await this.ricette.leggi(id));
        } catch (err) {
            this.ricetta.set(null);
            if (err instanceof HttpErrorResponse && err.status === 404) {
                this.errore.set('Questa ricetta non esiste.');
            } else {
                this.errore.set(messaggioErrore(err));
            }
        } finally {
            // finally: in tutti e due i casi la rotellina si deve fermare
            this.caricamento.set(false);
        }
    }

    // Cancellare non si annulla: prima si chiede (giorno 8)
    async elimina(ricetta: RicettaCompleta) {
        if (!confirm(`Eliminare davvero "${ricetta.titolo}"?`)) {
            return;
        }
        try {
            await this.ricette.elimina(ricetta.id);
            this.router.navigate(['/ricette']);
        } catch (err) {
            this.errore.set(messaggioErrore(err));
        }
    }
}
