import { HttpClient } from '@angular/common/http';
import { Injectable, computed, effect, inject, signal } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import { API_SCRITTURE } from '../config';

// Quello che risponde Flask a POST /api/login (giorno 9: l'interfaccia si
// copia dalla risposta vera). E' il "se il login risponde in un altro modo"
// della slide 67: qui si chiama token, non accessToken
export interface Sessione {
    token: string;
    username: string;
}

// L'Auth del giorno 9: chi e' entrato. Un servizio perche' serve a tutti:
// navbar, login, guard, interceptor.
@Injectable({ providedIn: 'root' })
export class Autenticazione {
    private http = inject(HttpClient);

    // Chi e' entrato, oppure null. Si salva in localStorage come il carrello
    // del giorno 4: con F5 non si perde il login.
    // JSON.parse('null') da' null: il caso "nessuno e' entrato" funziona da solo
    sessione = signal<Sessione | null>(JSON.parse(localStorage.getItem('sessione') ?? 'null'));

    // Le cose che servono ai componenti, calcolate dalla sessione.
    // ?. : "se c'e' la sessione, prendi il token; se no undefined"
    entrato = computed(() => this.sessione() !== null);
    username = computed(() => this.sessione()?.username);
    token = computed(() => this.sessione()?.token);

    constructor() {
        effect(() => {
            localStorage.setItem('sessione', JSON.stringify(this.sessione()));
        });
    }

    // Il login del giorno 9: una post, e se va bene la risposta diventa la
    // sessione. Se va male (username o password errati) l'await lancia
    // l'errore, e lo riceve chi ha chiamato.
    // utente: lo username oppure l'email, decide Flask quale dei due e'
    async entra(utente: string, password: string) {
        const sessione = await firstValueFrom(
            this.http.post<Sessione>(`${API_SCRITTURE}/login`, { utente, password }),
        );
        this.sessione.set(sessione);
    }

    async registra(username: string, email: string, password: string) {
        await firstValueFrom(
            this.http.post(`${API_SCRITTURE}/register`, { username, email, password }),
        );
    }

    // Il logout: si butta via il braccialetto, nessuna richiesta al server.
    // Il token non sta in una sessione di Flask, quindi basta dimenticarlo
    esci() {
        this.sessione.set(null);
    }
}
