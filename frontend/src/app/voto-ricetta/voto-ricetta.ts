import { DecimalPipe } from '@angular/common';
import { Component, effect, inject, input, output, signal } from '@angular/core';
import { messaggioErrore } from '../errori';
import { Ricette } from '../services/ricette';
import { Stelle } from '../stelle/stelle';

// Il tuo voto su una ricetta, nel dettaglio: cinque stelle da cliccare,
// anche a meta'. Il clic salva SUBITO: niente form e niente bottone.
// Cliccando di nuovo il voto cambia; "Togli il voto" lo toglie.
// Quando il voto cambia lo dice al padre con l'output "cambiato" (un output
// senza dati, giorno 4): il dettaglio allora rilegge la media.
// Il padre lo mostra solo a chi e' entrato e non e' l'autore della ricetta.
@Component({
    selector: 'app-voto-ricetta',
    imports: [DecimalPipe, Stelle],
    templateUrl: './voto-ricetta.html',
})
export class VotoRicetta {
    ricettaId = input.required<number>();
    cambiato = output();

    private ricette = inject(Ricette);

    // il tuo voto, oppure null se non l'hai ancora votata
    stelle = signal<number | null>(null);
    // mentre aspetta Flask le stelle non si cliccano: contro i doppi clic
    occupato = signal(false);
    errore = signal('');

    constructor() {
        // come nel dettaglio: riparte se cambia la ricetta
        effect(() => {
            this.carica(this.ricettaId());
        });
    }

    async carica(ricettaId: number) {
        this.errore.set('');
        try {
            const risposta = await this.ricette.leggiIlTuoVoto(ricettaId);
            this.stelle.set(risposta.stelle);
        } catch (err) {
            this.errore.set(messaggioErrore(err));
        }
    }

    // arriva dall'output "scelto" delle stelle: il numero cliccato
    async vota(stelle: number) {
        this.occupato.set(true);
        this.errore.set('');
        try {
            await this.ricette.vota(this.ricettaId(), stelle);
            // prima Flask, poi il signal: se Flask dice di no, il voto
            // mostrato resta quello di prima
            this.stelle.set(stelle);
            this.cambiato.emit();
        } catch (err) {
            this.errore.set(messaggioErrore(err));
        } finally {
            this.occupato.set(false);
        }
    }

    async togli() {
        this.occupato.set(true);
        this.errore.set('');
        try {
            await this.ricette.togliVoto(this.ricettaId());
            this.stelle.set(null);
            this.cambiato.emit();
        } catch (err) {
            this.errore.set(messaggioErrore(err));
        } finally {
            this.occupato.set(false);
        }
    }
}
