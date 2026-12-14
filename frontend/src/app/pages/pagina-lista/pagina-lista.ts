import { Component, computed, effect, inject, input, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { CardRicetta } from '../../card-ricetta/card-ricetta';
import { messaggioErrore } from '../../errori';
import { Icona } from '../../icona/icona';
import { NomeLista, TESTI_LISTE, nomeLista } from '../../models/liste';
import { RicettaInBreve } from '../../models/ricetta';
import { Liste } from '../../services/liste';

// /liste/preferiti e /liste/desideri: una pagina sola per le due liste,
// cambia solo il :lista dell'indirizzo (come :id nel dettaglio)
@Component({
    selector: 'app-pagina-lista',
    imports: [RouterLink, CardRicetta, Icona],
    templateUrl: './pagina-lista.html',
})
export class PaginaLista {
    // il :lista dell'indirizzo: un testo qualsiasi, anche /liste/pippo
    lista = input.required<string>();

    private liste = inject(Liste);

    // il nome controllato: null se la lista non esiste
    nome = computed(() => nomeLista(this.lista()));
    testi = computed(() => {
        const nome = this.nome();
        if (nome === null) {
            return null;
        }
        return TESTI_LISTE[nome];
    });

    ricette = signal<RicettaInBreve[]>([]);
    caricamento = signal(false);
    errore = signal('');

    // Le ricette da mostrare: quelle arrivate da FastAPI, MENO quelle tolte
    // dalla lista dopo, con il bottone su una card di questa pagina. Cosi'
    // la card sparisce subito, senza rileggere tutto dal server.
    // Finche' le liste non sono caricate (appena aperta la pagina con F5)
    // non si toglie niente: sembrerebbero vuote.
    visibili = computed(() => {
        const nome = this.nome();
        if (nome === null || !this.liste.caricate()) {
            return this.ricette();
        }
        return this.ricette().filter((r) => this.liste.contiene(nome, r.id));
    });

    constructor() {
        // da /liste/preferiti a /liste/desideri la pagina e' la stessa:
        // l'effect riparte perche' cambia l'input (come nel dettaglio)
        effect(() => {
            this.riprova();
        });
    }

    // carica la lista dell'indirizzo, se esiste. La usano l'effect e il
    // bottone "Riprova"
    riprova() {
        const nome = this.nome();
        if (nome !== null) {
            this.carica(nome);
        }
    }

    async carica(nome: NomeLista) {
        this.caricamento.set(true);
        this.errore.set('');
        try {
            this.ricette.set(await this.liste.leggiLista(nome));
        } catch (err) {
            this.errore.set(messaggioErrore(err));
        } finally {
            this.caricamento.set(false);
        }
    }
}
