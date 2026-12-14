import { HttpClient } from '@angular/common/http';
import { Injectable, effect, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { API_LETTURE, API_SCRITTURE } from '../config';
import { LISTE_VUOTE, LeTueListe, NomeLista } from '../models/liste';
import { RicettaInBreve } from '../models/ricetta';
import { Autenticazione } from './autenticazione';

// Le liste di chi e' entrato. Tiene SOLO gli id (GET /liste): bastano per
// sapere quali bottoni accendere su ogni card, senza scaricare le ricette.
// Le ricette di una lista le chiede la sua pagina, quando si apre.
@Injectable({ providedIn: 'root' })
export class Liste {
    private http = inject(HttpClient);
    private autenticazione = inject(Autenticazione);

    ids = signal<LeTueListe>(LISTE_VUOTE);
    // false finche' la prima risposta di /liste non e' arrivata
    caricate = signal(false);

    constructor() {
        // Il token cambia quando si entra, si esce o entra un altro utente:
        // ogni volta le liste si rileggono (o si svuotano). E' l'effect del
        // carrello (giorno 4), ma al contrario: li' salvava, qui legge.
        effect(() => {
            const token = this.autenticazione.token();
            this.caricate.set(false);
            if (token === null) {
                this.ids.set(LISTE_VUOTE);
            } else {
                this.carica();
            }
        });
    }

    carica() {
        this.http.get<LeTueListe>(`${API_LETTURE}/liste`).subscribe({
            next: (dati) => {
                this.ids.set(dati);
                this.caricate.set(true);
            },
            error: (err) => console.error(err),
        });
    }

    // includes() legge ids(): chiamata dentro un computed o un template, li
    // ricalcola da sola quando le liste cambiano
    contiene(lista: NomeLista, ricettaId: number): boolean {
        return this.ids()[lista].includes(ricettaId);
    }

    // Le ricette di una lista, complete di media dei voti (come la ricerca)
    leggiLista(lista: NomeLista): Promise<RicettaInBreve[]> {
        return firstValueFrom(this.http.get<RicettaInBreve[]>(`${API_LETTURE}/liste/${lista}`));
    }

    // Prima Flask, poi il signal: se Flask risponde con un errore, l'await
    // lo lancia e il signal resta com'era (il bottone non si accende per finta).
    // [lista]: la chiave dell'oggetto e' il VALORE di lista, non la parola "lista"
    async aggiungi(lista: NomeLista, ricettaId: number) {
        await firstValueFrom(this.http.post(`${API_SCRITTURE}/liste/${lista}/${ricettaId}`, null));
        this.ids.update((liste) => ({ ...liste, [lista]: [...liste[lista], ricettaId] }));
    }

    async togli(lista: NomeLista, ricettaId: number) {
        await firstValueFrom(this.http.delete(`${API_SCRITTURE}/liste/${lista}/${ricettaId}`));
        this.ids.update((liste) => ({
            ...liste,
            [lista]: liste[lista].filter((id) => id !== ricettaId),
        }));
    }
}
