import { Component, inject, input, output, signal } from '@angular/core';
import { form, FormField, FormRoot, maxLength, minLength, required } from '@angular/forms/signals';
import { messaggioErrore } from '../errori';
import { MessaggiErrore } from '../messaggi-errore/messaggi-errore';
import { Ricette } from '../services/ricette';

// Il form per segnalare una recensione all'amministratore: solo il motivo.
// Sta dentro la card della recensione, e lo vede solo l'autore della
// ricetta. E' fatto come FormRecensione: la richiesta la fa lui, e al padre
// dice solo com'e' finita, con due output senza dati.
@Component({
    selector: 'app-form-segnalazione',
    imports: [FormField, FormRoot, MessaggiErrore],
    templateUrl: './form-segnalazione.html',
})
export class FormSegnalazione {
    recensioneId = input.required<number>();
    inviata = output();
    annullata = output();

    private ricette = inject(Ricette);

    errore = signal('');
    dati = signal({ motivo: '' });

    // Le stesse regole di controlla_motivo() in Flask
    modulo = form(
        this.dati,
        (campo) => {
            required(campo.motivo, { message: 'Scrivi il motivo' });
            minLength(campo.motivo, 5, { message: 'Almeno 5 caratteri' });
            maxLength(campo.motivo, 300, { message: 'Al massimo 300 caratteri' });
        },
        {
            submission: {
                action: async () => {
                    this.errore.set('');
                    try {
                        await this.ricette.segnalaRecensione(
                            this.recensioneId(),
                            this.dati().motivo,
                        );
                        this.inviata.emit();
                    } catch (err) {
                        this.errore.set(messaggioErrore(err));
                    }
                },
            },
        },
    );
}
