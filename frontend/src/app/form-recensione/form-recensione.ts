import { DecimalPipe } from '@angular/common';
import { Component, inject, input, output, signal } from '@angular/core';
import {
    form,
    FormField,
    FormRoot,
    maxLength,
    min,
    minLength,
    required,
} from '@angular/forms/signals';
import { messaggioErrore } from '../errori';
import { MessaggiErrore } from '../messaggi-errore/messaggi-errore';
import { Ricette } from '../services/ricette';
import { Stelle } from '../stelle/stelle';

// Il form per scrivere una recensione, sotto la ricetta.
// Quando la recensione e' salvata lo dice al padre con l'output "pubblicata":
// il dettaglio allora rilegge le recensioni e la media.
@Component({
    selector: 'app-form-recensione',
    imports: [DecimalPipe, FormField, FormRoot, MessaggiErrore, Stelle],
    templateUrl: './form-recensione.html',
})
export class FormRecensione {
    ricettaId = input.required<number>();
    pubblicata = output();

    private ricette = inject(Ricette);

    errore = signal('');
    // voto 0 = "non ancora scelto": il voto piu' basso e' mezza stella
    dati = signal({ voto: 0, testo: '' });

    // Le stesse regole di controlla_dati_recensione() in Flask
    modulo = form(
        this.dati,
        (campo) => {
            min(campo.voto, 0.5, { message: 'Scegli un voto cliccando sulle stelle' });
            required(campo.testo, { message: 'Scrivi un commento' });
            minLength(campo.testo, 3, { message: 'Almeno 3 caratteri' });
            maxLength(campo.testo, 1000, { message: 'Al massimo 1000 caratteri' });
        },
        {
            submission: {
                action: async () => {
                    this.errore.set('');
                    try {
                        await this.ricette.aggiungiRecensione(this.ricettaId(), this.dati());
                        this.pubblicata.emit();
                    } catch (err) {
                        // per esempio "Hai già recensito questa ricetta", da Flask
                        this.errore.set(messaggioErrore(err));
                    }
                },
            },
        },
    );

    // Le stelle non sono una casella del form (non hanno [formField]): il
    // valore nel form lo scriviamo noi, quando arriva l'output "scelto".
    // markAsTouched: da qui in poi gli eventuali errori del voto si vedono
    scegliVoto(voto: number) {
        this.modulo.voto().value.set(voto);
        this.modulo.voto().markAsTouched();
    }
}
