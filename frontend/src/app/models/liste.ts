// Le due liste in cui si salva una ricetta (regola 7: sono indipendenti,
// una ricetta puo' stare in una, nell'altra o in tutte e due).

// Un tipo fatto di due parole sole: TypeScript segna come errore
// qualunque altro testo, come il Literal di FastAPI
export type NomeLista = 'preferiti' | 'desideri';

// Quello che risponde FastAPI a GET /liste: solo gli id
export interface LeTueListe {
    preferiti: number[];
    desideri: number[];
}

export const LISTE_VUOTE: LeTueListe = { preferiti: [], desideri: [] };

// I testi e le icone di ogni lista, scritti una volta sola: li usano il
// bottone, la navbar e la pagina della lista
export const TESTI_LISTE: Record<
    NomeLista,
    { titolo: string; descrizione: string; icona: string; aggiungi: string; togli: string }
> = {
    preferiti: {
        titolo: 'I tuoi preferiti',
        descrizione: 'Le ricette che ti sono piaciute di più.',
        icona: 'cuore',
        aggiungi: 'Aggiungi ai preferiti',
        togli: 'Togli dai preferiti',
    },
    desideri: {
        titolo: 'La tua lista dei desideri',
        descrizione: 'Le ricette che vuoi provare.',
        icona: 'segnalibro',
        aggiungi: 'Aggiungi ai desideri',
        togli: 'Togli dai desideri',
    },
};

// Dall'indirizzo (/liste/preferiti) arriva un testo qualsiasi: questa
// funzione dice se e' il nome di una lista. Dopo il controllo TypeScript sa
// che il testo e' una delle due parole, e lo accetta come NomeLista
export function nomeLista(testo: string): NomeLista | null {
    if (testo === 'preferiti' || testo === 'desideri') {
        return testo;
    }
    return null;
}
