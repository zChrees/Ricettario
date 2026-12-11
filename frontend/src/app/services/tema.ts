import { Injectable, effect, signal } from '@angular/core';

export interface Tema {
    id: string;
    nome: string;
}

// L'id e' quello che finisce in data-tema="..." sul tag <html>: deve
// coincidere con i blocchi :root[data-tema='...'] di styles.css
export const TEMI: Tema[] = [
    { id: 'calda', nome: 'Cucina calda' },
    { id: 'verde', nome: 'Fresco e verde' },
    { id: 'minimal', nome: 'Minimal' },
    { id: 'scuro', nome: 'Scuro' },
];

@Injectable({ providedIn: 'root' })
export class TemaScelto {
    // il tema si ricorda tra una visita e l'altra, come il carrello del giorno 4
    attuale = signal(localStorage.getItem('tema') ?? 'calda');

    constructor() {
        // ogni volta che cambia il tema: lo salva e lo scrive su <html>.
        // document.documentElement e' proprio il tag <html> della pagina
        effect(() => {
            localStorage.setItem('tema', this.attuale());
            document.documentElement.dataset['tema'] = this.attuale();
        });
    }

    scegli(id: string) {
        this.attuale.set(id);
    }
}
