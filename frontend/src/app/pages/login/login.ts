import { Component, inject, signal } from '@angular/core';
import { form, FormField, FormRoot, required } from '@angular/forms/signals';
import { Router, RouterLink } from '@angular/router';
import { messaggioErrore } from '../../errori';
import { MessaggiErrore } from '../../messaggi-errore/messaggi-errore';
import { Autenticazione } from '../../services/autenticazione';

@Component({
    selector: 'app-login',
    imports: [FormField, FormRoot, RouterLink, MessaggiErrore],
    templateUrl: './login.html',
})
export class Login {
    private autenticazione = inject(Autenticazione);
    private router = inject(Router);

    errore = signal('');
    dati = signal({ username: '', password: '' });

    modulo = form(
        this.dati,
        (campo) => {
            required(campo.username, { message: 'Scrivi lo username' });
            required(campo.password, { message: 'Scrivi la password' });
        },
        {
            submission: {
                action: async () => {
                    this.errore.set('');
                    try {
                        await this.autenticazione.entra(this.dati().username, this.dati().password);
                        this.router.navigate(['/ricette']);
                    } catch (err) {
                        // con password sbagliata Flask risponde 401 e
                        // "Username o password errati": arriva qui
                        this.errore.set(messaggioErrore(err));
                    }
                },
            },
        },
    );
}
