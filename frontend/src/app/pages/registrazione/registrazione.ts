import { Component, inject, signal } from '@angular/core';
import {
    email,
    form,
    FormField,
    FormRoot,
    maxLength,
    minLength,
    pattern,
    required,
    validate,
} from '@angular/forms/signals';
import { Router, RouterLink } from '@angular/router';
import { messaggioErrore } from '../../errori';
import { MessaggiErrore } from '../../messaggi-errore/messaggi-errore';
import { Autenticazione } from '../../services/autenticazione';

@Component({
    selector: 'app-registrazione',
    imports: [FormField, FormRoot, RouterLink, MessaggiErrore],
    templateUrl: './registrazione.html',
})
export class Registrazione {
    private autenticazione = inject(Autenticazione);
    private router = inject(Router);

    errore = signal('');
    dati = signal({ username: '', email: '', password: '', conferma: '' });

    // Le stesse regole di controlla_dati_registrazione() in Flask
    modulo = form(
        this.dati,
        (campo) => {
            required(campo.username, { message: 'Scrivi uno username' });
            minLength(campo.username, 3, { message: 'Almeno 3 caratteri' });
            maxLength(campo.username, 40, { message: 'Al massimo 40 caratteri' });
            // [^@]* = "qualunque carattere tranne la @": con una @ lo username si
            // confonderebbe con un'email nel login
            pattern(campo.username, /^[^@]*$/, { message: 'Lo username non può contenere la @' });
            // email(): la regola nuova del giorno 9, controlla che sembri un'email
            required(campo.email, { message: 'Scrivi la tua email' });
            email(campo.email, { message: 'Email non valida' });
            maxLength(campo.email, 120, { message: 'Al massimo 120 caratteri' });
            required(campo.password, { message: 'Scrivi una password' });
            minLength(campo.password, 8, { message: 'Almeno 8 caratteri' });
            // Una regola SCRITTA DA NOI, che le slide non hanno: validate riceve
            // la casella e restituisce un errore, oppure null se va bene.
            // valueOf legge il valore di un'ALTRA casella dello stesso form.
            validate(campo.conferma, ({ value, valueOf }) => {
                if (value() !== valueOf(campo.password)) {
                    return { kind: 'password-diverse', message: 'Le due password non coincidono' };
                }
                return null;
            });
        },
        {
            submission: {
                action: async () => {
                    this.errore.set('');
                    // d.email e non una variabile "email": quel nome e' gia' la
                    // regola email() importata qui sopra
                    const d = this.dati();
                    try {
                        // registrato, entra subito: non deve riscrivere tutto nel login
                        await this.autenticazione.registra(d.username, d.email, d.password);
                        await this.autenticazione.entra(d.username, d.password);
                        this.router.navigate(['/ricette']);
                    } catch (err) {
                        // per esempio "Username già usato" o "Email già usata",
                        // scritti da Flask
                        this.errore.set(messaggioErrore(err));
                    }
                },
            },
        },
    );
}
