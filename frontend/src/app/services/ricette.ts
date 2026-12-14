import { HttpClient } from '@angular/common/http';
import { Injectable, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { API_LETTURE, API_SCRITTURE } from '../config';
import { messaggioErrore } from '../errori';
import {
    Categoria,
    DatiRecensione,
    DatiRicetta,
    FILTRI_VUOTI,
    Filtri,
    Recensione,
    RicettaCompleta,
    RicettaInBreve,
} from '../models/ricetta';

// Il "cameriere" del giorno 7: le chiamate HTTP le fa solo lui.
// Le LETTURE vanno a FastAPI (API_LETTURE), le SCRITTURE a Flask (API_SCRITTURE).
@Injectable({ providedIn: 'root' })
export class Ricette {
    private http = inject(HttpClient);

    categorie = signal<Categoria[]>([]);
    elenco = signal<RicettaInBreve[]>([]);
    caricamento = signal(false);
    errore = signal('');
    // gli ultimi filtri usati: tornando alla lista la ricerca e' ancora li'
    filtri = signal<Filtri>(FILTRI_VUOTI);

    constructor() {
        this.caricaCategorie();
        this.cerca(FILTRI_VUOTI);
    }

    caricaCategorie() {
        this.http.get<Categoria[]>(`${API_LETTURE}/categorie`).subscribe({
            next: (dati) => this.categorie.set(dati),
            error: (err) => console.error(err),
        });
    }

    cerca(filtri: Filtri) {
        this.filtri.set(filtri);
        this.caricamento.set(true);
        this.errore.set('');

        // Solo i filtri che ci sono: FastAPI li riceve dopo il ?
        //   /ricette/cerca?testo=pasta&difficolta=facile
        // HttpClient li scrive da solo a partire da questo oggetto (params)
        const parametri: Record<string, string | number> = {};
        // FastAPI vuole almeno 2 lettere (min_length=2): " a" con lo spazio
        // passerebbe il form ma, senza spazi, sarebbe un 422
        const testo = filtri.testo.trim();
        if (testo.length >= 2) {
            parametri['testo'] = testo;
        }
        if (filtri.categoriaId !== '') {
            parametri['categoria_id'] = filtri.categoriaId;
        }
        if (filtri.difficolta !== '') {
            parametri['difficolta'] = filtri.difficolta;
        }
        if (filtri.minutiMax !== null) {
            parametri['minuti_max'] = filtri.minutiMax;
        }

        this.http
            .get<RicettaInBreve[]>(`${API_LETTURE}/ricette/cerca`, { params: parametri })
            .subscribe({
                next: (dati) => {
                    this.elenco.set(dati);
                    this.caricamento.set(false);
                },
                error: (err) => {
                    this.errore.set(messaggioErrore(err));
                    this.caricamento.set(false);
                },
            });
    }

    // Una ricetta completa. Restituisce una Promise (firstValueFrom, giorno 8):
    // il dettaglio la aspetta con await e decide lui cosa mostrare.
    leggi(id: number): Promise<RicettaCompleta> {
        return firstValueFrom(this.http.get<RicettaCompleta>(`${API_LETTURE}/ricette/${id}`));
    }

    // Le scritture rispondono solo con l'id: la ricetta vera si rilegge da
    // FastAPI. Per questo dopo ogni scrittura si rifa' la ricerca.
    async aggiungi(dati: DatiRicetta): Promise<number> {
        const risposta = await firstValueFrom(
            this.http.post<{ id: number }>(`${API_SCRITTURE}/ricette`, dati),
        );
        this.cerca(this.filtri());
        return risposta.id;
    }

    async modifica(id: number, dati: DatiRicetta) {
        await firstValueFrom(this.http.put(`${API_SCRITTURE}/ricette/${id}`, dati));
        this.cerca(this.filtri());
    }

    async elimina(id: number) {
        await firstValueFrom(this.http.delete(`${API_SCRITTURE}/ricette/${id}`));
        this.cerca(this.filtri());
    }

    // LE RECENSIONI. Come leggi(): Promise, cosi' il dettaglio le aspetta.
    leggiRecensioni(ricettaId: number): Promise<Recensione[]> {
        return firstValueFrom(
            this.http.get<Recensione[]>(`${API_LETTURE}/ricette/${ricettaId}/recensioni`),
        );
    }

    // Dopo una recensione nuova o eliminata la media sulle card cambia:
    // per questo anche qui si rifa' la ricerca
    async aggiungiRecensione(ricettaId: number, dati: DatiRecensione) {
        await firstValueFrom(
            this.http.post(`${API_SCRITTURE}/ricette/${ricettaId}/recensioni`, dati),
        );
        this.cerca(this.filtri());
    }

    async eliminaRecensione(id: number) {
        await firstValueFrom(this.http.delete(`${API_SCRITTURE}/recensioni/${id}`));
        this.cerca(this.filtri());
    }

    // La segnalazione non cambia la media: niente ricerca da rifare
    async segnalaRecensione(id: number, motivo: string) {
        await firstValueFrom(
            this.http.post(`${API_SCRITTURE}/recensioni/${id}/segnala`, { motivo }),
        );
    }
}
