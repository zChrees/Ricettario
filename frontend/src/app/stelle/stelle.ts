import { Component, computed, input, output, signal } from '@angular/core';
import { Icona } from '../icona/icona';

// Cinque stelle per un voto da 0 a 5, anche a mezze stelle. Due modi:
//
// SOLO DA GUARDARE (la media su una card, il voto di una recensione):
//     <app-stelle [voto]="4.5" />
//
// DA SCEGLIERE (il form della recensione): ogni stella ha due meta'
// cliccabili, e il voto scelto esce con l'output "scelto" (giorno 4):
//     <app-stelle [voto]="..." [modificabile]="true" (scelto)="scegliVoto($event)" />
@Component({
    selector: 'app-stelle',
    imports: [Icona],
    templateUrl: './stelle.html',
})
export class Stelle {
    voto = input.required<number>();
    modificabile = input(false);
    // stelle piu' grandi, per il form e per la media nel dettaglio
    grande = input(false);

    scelto = output<number>();

    // Il voto su cui sta passando il mouse: le stelle lo mostrano in anteprima,
    // prima del click. null = il mouse non e' sulle stelle
    anteprima = signal<number | null>(null);

    // una posizione per stella, per l'@for
    posizioni = [0, 1, 2, 3, 4];

    // Il voto da disegnare: l'anteprima se c'e', se no il voto vero,
    // arrotondato alla mezza stella (una media di 3,7 si disegna 3,5)
    mostrato = computed(() => {
        const voto = this.anteprima() ?? this.voto();
        return Math.round(voto * 2) / 2;
    });

    // La grandezza di una stella, come classe Tailwind
    misura = computed(() => {
        if (this.grande()) {
            return 'size-8';
        }
        return 'size-5';
    });

    // Quanta parte della stella numero i (contando da 0) va colorata, in %.
    // Con 3,5: le stelle 0, 1 e 2 al 100%, la 3 al 50%, la 4 allo 0%
    riempimento(i: number): number {
        const resto = this.mostrato() - i;
        if (resto >= 1) {
            return 100;
        }
        if (resto <= 0) {
            return 0;
        }
        return 50;
    }
}
