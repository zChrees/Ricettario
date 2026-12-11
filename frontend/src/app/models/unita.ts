import { Ingrediente } from './ricetta';

// Le unita' di misura, le stesse di UNITA in models.py del backend.
// "nessuna" ('' nel form, null nel JSON) serve per "2 uova".
export const UNITA = [
    'g',
    'kg',
    'ml',
    'l',
    'cucchiai',
    'cucchiaini',
    'spicchi',
    'fette',
    'pizzico',
    'q.b.',
];

// Nel database ogni unita' ha un nome solo; per scriverla bene servono il
// singolare e il plurale: "1 cucchiaio", "2 cucchiai". Ci sono solo quelle
// che cambiano: g, kg, ml e l restano uguali.
const NOMI: Record<string, { uno: string; tanti: string }> = {
    cucchiai: { uno: 'cucchiaio', tanti: 'cucchiai' },
    cucchiaini: { uno: 'cucchiaino', tanti: 'cucchiaini' },
    spicchi: { uno: 'spicchio', tanti: 'spicchi' },
    fette: { uno: 'fetta', tanti: 'fette' },
    pizzico: { uno: 'pizzico', tanti: 'pizzichi' },
};

// La quantita' di un ingrediente come la legge una persona:
// "320 g", "0,5 l", "4", "1 cucchiaio", "q.b."
export function quantitaInTesto(ingrediente: Ingrediente): string {
    if (ingrediente.unita === 'q.b.' || ingrediente.quantita === null) {
        return 'q.b.';
    }

    // toLocaleString('it-IT'): la virgola all'italiana, 0.5 diventa "0,5"
    const numero = ingrediente.quantita.toLocaleString('it-IT');
    if (ingrediente.unita === null) {
        return numero;
    }

    const nomi = NOMI[ingrediente.unita];
    if (nomi === undefined) {
        return `${numero} ${ingrediente.unita}`;
    }
    if (ingrediente.quantita <= 1) {
        return `${numero} ${nomi.uno}`;
    }
    return `${numero} ${nomi.tanti}`;
}
