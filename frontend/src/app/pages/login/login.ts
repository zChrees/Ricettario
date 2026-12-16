import { Component, inject, input, signal } from '@angular/core';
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

    // La pagina da cui la guard ci ha mandato qui: /login?ritorno=%2Fpreferiti.
    // Arriva da sola come input, come l'id al giorno 6 (merito di
    // withComponentInputBinding). Se si apre il login dalla navbar non c'e'
    ritorno = input<string>();

    errore = signal('');
    // utente: lo username oppure l'email, come preferisce chi entra
    dati = signal({ utente: '', password: '' });

    modulo = form(
        this.dati,
        (campo) => {
            required(campo.utente, { message: "Scrivi lo username o l'email" });
            required(campo.password, { message: 'Scrivi la password' });
        },
        {
            submission: {
                action: async () => {
                    this.errore.set('');
                    try {
                        await this.autenticazione.entra(this.dati().utente, this.dati().password);
                        // navigateByUrl: ritorno e' un indirizzo intero, gia'
                        // scritto ("/ricette/3/modifica"), non una lista di pezzi
                        this.router.navigateByUrl(this.ritorno() ?? '/ricette');
                    } catch (err) {
                        // con password sbagliata Flask risponde 401 e
                        // "Username, email o password errati" (lo stesso
                        // messaggio in tutti i casi, per non dire troppo)
                        this.errore.set(messaggioErrore(err));
                    }
                },
            },
        },
    );
}
