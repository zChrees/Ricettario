import { Component, inject, signal } from '@angular/core';
import { form, FormField, FormRoot, max, min, minLength } from '@angular/forms/signals';
import { CardRicetta } from '../../card-ricetta/card-ricetta';
import { Icona } from '../../icona/icona';
import { MessaggiErrore } from '../../messaggi-errore/messaggi-errore';
import { DIFFICOLTA, FILTRI_VUOTI, Filtri } from '../../models/ricetta';
import { Ricette } from '../../services/ricette';

@Component({
    selector: 'app-lista-ricette',
    imports: [CardRicetta, FormField, FormRoot, Icona, MessaggiErrore],
    templateUrl: './lista-ricette.html',
})
export class ListaRicette {
    ricette = inject(Ricette);
    difficolta = DIFFICOLTA;

    // Il form dei filtri parte dagli ultimi usati (stanno nel servizio)
    filtri = signal<Filtri>(this.ricette.filtri());

    // Le stesse regole che FastAPI ha nella firma di /ricette/cerca: cosi'
    // l'utente vede l'errore subito, invece di ricevere un 422 dal server
    modulo = form(
        this.filtri,
        (campo) => {
            minLength(campo.testo, 2, { message: 'Scrivi almeno 2 lettere' });
            min(campo.minutiMax, 1, { message: 'Almeno 1 minuto' });
            max(campo.minutiMax, 1440, { message: 'Al massimo 1440 minuti (un giorno)' });
        },
        {
            // "Cerca" (o Invio in una casella): la ricerca la fa il servizio
            submission: {
                action: async () => {
                    this.ricette.cerca(this.filtri());
                },
            },
        },
    );

    azzera() {
        this.filtri.set(FILTRI_VUOTI);
        this.ricette.cerca(FILTRI_VUOTI);
    }
}
