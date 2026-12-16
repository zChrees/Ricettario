import { HttpClient } from '@angular/common/http';
import { Injectable, computed, effect, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { API_LETTURE, API_SCRITTURE } from '../config';
import { messaggioErrore } from '../errori';
import { RicettaInBreve } from '../models/ricetta';
import { Autenticazione } from './autenticazione';

// I preferiti di chi e' entrato. Li usano la pagina dei preferiti (le
// ricette) e il cuore su ogni card (gli id): per questo stanno in un
// servizio, come il carrello del giorno 4.
@Injectable({ providedIn: 'root' })
export class Preferiti {
    private http = inject(HttpClient);
    private autenticazione = inject(Autenticazione);

    elenco = signal<RicettaInBreve[]>([]);
    caricamento = signal(false);
    errore = signal('');

    // solo gli id: bastano al cuore per sapere se essere pieno
    ids = computed(() => this.elenco().map((r) => r.id));

    constructor() {
        // Il token cambia quando si entra, si esce o entra un altro utente:
        // ogni volta i preferiti si rileggono (o si svuotano). E' l'effect del
        // carrello (giorno 4), ma al contrario: li' salvava, qui legge.
        effect(() => {
            if (this.autenticazione.token()) {
                this.carica();
            } else {
                this.elenco.set([]);
            }
        });
    }

    // All'apertura e con "Riprova": con la rotellina
    async carica() {
        this.caricamento.set(true);
        this.errore.set('');
        try {
            await this.rileggi();
        } catch (err) {
            this.errore.set(messaggioErrore(err));
        } finally {
            this.caricamento.set(false);
        }
    }

    // Dopo un clic sul cuore: senza rotellina, che farebbe sparire la pagina
    // per un attimo (come aggiornaMedia() nel dettaglio)
    private async rileggi() {
        this.elenco.set(
            await firstValueFrom(this.http.get<RicettaInBreve[]>(`${API_LETTURE}/preferiti`)),
        );
    }

    // includes() legge ids(): chiamata dentro un computed o un template, si
    // ricalcola da sola quando i preferiti cambiano
    contiene(ricettaId: number): boolean {
        return this.ids().includes(ricettaId);
    }

    // Prima Flask, poi si rilegge da FastAPI (giorno 8: dopo ogni scrittura
    // si rilegge). Se Flask risponde con un errore, l'await lo lancia e
    // l'elenco resta com'era: il cuore non si accende per finta
    async aggiungi(ricettaId: number) {
        await firstValueFrom(this.http.post(`${API_SCRITTURE}/preferiti/${ricettaId}`, null));
        await this.rileggi();
    }

    async togli(ricettaId: number) {
        await firstValueFrom(this.http.delete(`${API_SCRITTURE}/preferiti/${ricettaId}`));
        await this.rileggi();
    }
}
