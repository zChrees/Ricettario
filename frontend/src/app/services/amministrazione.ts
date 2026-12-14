import { HttpClient } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { API_LETTURE, API_SCRITTURE } from '../config';
import { messaggioErrore } from '../errori';
import { Segnalazione } from '../models/ricetta';
import { Ricette } from './ricette';

// Le segnalazioni, per la pagina dell'amministratore. Come Ricette: legge
// da FastAPI, scrive su Flask, e tiene caricamento ed errore (giorno 7).
// Non carica niente da solo nel costruttore: per chi non e' amministratore
// sarebbe un 403. Le chiede la pagina admin quando si apre.
@Injectable({ providedIn: 'root' })
export class Amministrazione {
    private http = inject(HttpClient);
    private ricette = inject(Ricette);

    segnalazioni = signal<Segnalazione[]>([]);
    caricamento = signal(false);
    errore = signal('');

    carica() {
        this.caricamento.set(true);
        this.errore.set('');
        this.http.get<Segnalazione[]>(`${API_LETTURE}/admin/segnalazioni`).subscribe({
            next: (dati) => {
                this.segnalazioni.set(dati);
                this.caricamento.set(false);
            },
            error: (err) => {
                this.errore.set(messaggioErrore(err));
                this.caricamento.set(false);
            },
        });
    }

    // Dai ragione all'autore della ricetta: la recensione se ne va.
    // La media di quella ricetta cambia, quindi si rifa' la ricerca
    async elimina(recensioneId: number) {
        await firstValueFrom(this.http.delete(`${API_SCRITTURE}/admin/recensioni/${recensioneId}`));
        this.togliDallElenco(recensioneId);
        this.ricette.cerca(this.ricette.filtri());
    }

    // La recensione resta, e non si potra' segnalare di nuovo
    async respingi(recensioneId: number) {
        await firstValueFrom(
            this.http.post(`${API_SCRITTURE}/admin/recensioni/${recensioneId}/respingi`, null),
        );
        this.togliDallElenco(recensioneId);
    }

    // Decisa una segnalazione, sparisce dalla pagina senza rileggere tutto
    private togliDallElenco(recensioneId: number) {
        this.segnalazioni.update((elenco) =>
            elenco.filter((s) => s.recensione.id !== recensioneId),
        );
    }
}
