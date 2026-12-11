import { Component, input } from '@angular/core';
import { FieldState } from '@angular/forms/signals';

// I messaggi d'errore di UNA casella di un form (giorno 8, "Mostrare i
// messaggi"). Nelle slide lo stesso @if + @for si ricopia sotto ogni casella:
// qui sta in un posto solo, e sotto ogni casella basta
//     <app-messaggi-errore [stato]="modulo.titolo()" />
@Component({
    selector: 'app-messaggi-errore',
    templateUrl: './messaggi-errore.html',
})
export class MessaggiErrore {
    // lo stato della casella: touched(), errors()... (sono signal anche loro)
    stato = input.required<FieldState<unknown>>();
}
