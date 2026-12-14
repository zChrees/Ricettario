import { HttpClient } from '@angular/common/http';
import { Injectable, computed, effect, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { API_SCRITTURE } from '../config';

// Quello che risponde Flask a POST /api/login
export interface Sessione {
    token: string;
    username: string;
    ruolo: string;
}

@Injectable({ providedIn: 'root' })
export class Autenticazione {
    private http = inject(HttpClient);

    // Chi e' entrato, oppure null. Si salva in localStorage come il carrello
    // del giorno 4: con F5 non si perde il login.
    // JSON.parse('null') da' null: il caso "nessuno e' entrato" funziona da solo
    sessione = signal<Sessione | null>(JSON.parse(localStorage.getItem('sessione') ?? 'null'));

    // Le cose che servono ai componenti, calcolate dalla sessione
    entrato = computed(() => this.sessione() !== null);
    username = computed(() => this.sessione()?.username ?? null);
    token = computed(() => this.sessione()?.token ?? null);
    // Solo per l'interfaccia (il link e la guard della pagina admin): chi
    // cambia il ruolo nel localStorage vede la pagina, ma i dati no, perche'
    // FastAPI e Flask il ruolo lo leggono dal database
    amministratore = computed(() => this.sessione()?.ruolo === 'amministratore');

    constructor() {
        effect(() => {
            localStorage.setItem('sessione', JSON.stringify(this.sessione()));
        });
    }

    // async e await come il salvataggio del giorno 8: chi chiama aspetta e,
    // se va male, riceve l'errore (username o password errati)
    async entra(username: string, password: string) {
        const sessione = await firstValueFrom(
            this.http.post<Sessione>(`${API_SCRITTURE}/login`, { username, password }),
        );
        this.sessione.set(sessione);
    }

    async registra(username: string, password: string) {
        await firstValueFrom(this.http.post(`${API_SCRITTURE}/register`, { username, password }));
    }

    // Niente richiesta al server: il token non sta in una sessione di Flask,
    // quindi per uscire basta dimenticarlo
    esci() {
        this.sessione.set(null);
    }
}
