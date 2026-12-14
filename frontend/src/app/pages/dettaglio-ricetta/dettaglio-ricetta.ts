import { HttpErrorResponse } from '@angular/common/http';
import { DatePipe, DecimalPipe } from '@angular/common';
import { Component, computed, effect, inject, input, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { BottoneLista } from '../../bottone-lista/bottone-lista';
import { CardRecensione } from '../../card-recensione/card-recensione';
import { messaggioErrore } from '../../errori';
import { FormRecensione } from '../../form-recensione/form-recensione';
import { Icona } from '../../icona/icona';
import { Recensione, RicettaCompleta } from '../../models/ricetta';
import { quantitaInTesto } from '../../models/unita';
import { Autenticazione } from '../../services/autenticazione';
import { Ricette } from '../../services/ricette';
import { Stelle } from '../../stelle/stelle';

@Component({
    selector: 'app-dettaglio-ricetta',
    imports: [
        DatePipe,
        DecimalPipe,
        RouterLink,
        BottoneLista,
        CardRecensione,
        FormRecensione,
        Icona,
        Stelle,
    ],
    templateUrl: './dettaglio-ricetta.html',
})
export class DettaglioRicetta {
    // il :id dell'indirizzo, riempito dal router (giorno 6). Arriva come testo
    id = input.required<string>();

    private ricette = inject(Ricette);
    // pubblico: il template lo usa per sapere chi e' entrato (come la navbar)
    autenticazione = inject(Autenticazione);
    private router = inject(Router);

    ricetta = signal<RicettaCompleta | null>(null);
    recensioni = signal<Recensione[]>([]);
    caricamento = signal(false);
    errore = signal('');
    // un errore di una recensione non deve nascondere tutta la ricetta:
    // ha il suo signal, e si vede solo nella sezione delle recensioni
    erroreRecensioni = signal('');

    // la ricetta e' di chi e' entrato? Solo allora si vedono Modifica ed Elimina.
    // (E' solo l'interfaccia: chi prova lo stesso, da Flask riceve un 404.)
    tua = computed(() => {
        const ricetta = this.ricetta();
        if (ricetta === null) {
            return false;
        }
        return ricetta.autore === this.autenticazione.username();
    });

    // chi e' entrato ha gia' recensito questa ricetta? (regola 1)
    giaRecensita = computed(() =>
        this.recensioni().some((r) => r.autore === this.autenticazione.username()),
    );

    // Il form della recensione si vede solo a chi puo' usarlo: entrato, non
    // autore della ricetta (regola 2), senza una recensione gia' scritta.
    // Come per Modifica: e' solo l'interfaccia, Flask controlla lo stesso
    puoiRecensire = computed(
        () => this.autenticazione.entrato() && !this.tua() && !this.giaRecensita(),
    );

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
        this.erroreRecensioni.set('');
        try {
            await this.leggiRicettaERecensioni(id);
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

    // Le due letture, scritte una volta sola: le usa carica() all'apertura e
    // aggiornaRecensioni() dopo ogni recensione nuova o eliminata
    async leggiRicettaERecensioni(id: number) {
        this.ricetta.set(await this.ricette.leggi(id));
        this.recensioni.set(await this.ricette.leggiRecensioni(id));
    }

    // Dopo una recensione nuova o eliminata cambiano la lista e anche la
    // media (che sta nella ricetta): si rilegge tutto, ma senza la
    // rotellina, che farebbe sparire la pagina per un attimo
    async aggiornaRecensioni() {
        try {
            await this.leggiRicettaERecensioni(Number(this.id()));
        } catch (err) {
            this.erroreRecensioni.set(messaggioErrore(err));
        }
    }

    async eliminaRecensione(recensione: Recensione) {
        if (!confirm('Eliminare davvero la tua recensione?')) {
            return;
        }
        this.erroreRecensioni.set('');
        try {
            await this.ricette.eliminaRecensione(recensione.id);
            await this.aggiornaRecensioni();
        } catch (err) {
            this.erroreRecensioni.set(messaggioErrore(err));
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
