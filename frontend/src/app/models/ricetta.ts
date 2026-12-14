// Le interfacce copiate dalle risposte vere di FastAPI (giorno 7: "guardate
// sempre la risposta vera prima di scrivere il tipo"). Su
// http://localhost:8000/docs c'e' la forma esatta di ognuna.

export interface Categoria {
    id: number;
    nome: string;
}

export interface Ingrediente {
    nome: string;
    // null solo con l'unita' "q.b."
    quantita: number | null;
    // null se l'ingrediente non ha unita' ("2 uova")
    unita: string | null;
}

// Una ricetta nella lista: senza ingredienti e procedimento
export interface RicettaInBreve {
    id: number;
    titolo: string;
    minuti: number;
    difficolta: string;
    immagine: string | null;
    categoria: Categoria;
    autore: string;
    // con un decimale (4.8); null se non ha ancora recensioni
    media_voti: number | null;
    numero_recensioni: number;
}

// La ricetta completa: tutti i campi di RicettaInBreve, piu' i suoi.
// extends funziona come tra le classi: e' la stessa idea di FastAPI.
export interface RicettaCompleta extends RicettaInBreve {
    ingredienti: Ingrediente[];
    procedimento: string;
    data: string;
}

// Quello che si MANDA a Flask per creare o modificare una ricetta.
// Non e' una RicettaCompleta: l'id e l'autore li decide il server, e la
// categoria si manda come id, non come oggetto.
export interface DatiRicetta {
    titolo: string;
    categoria_id: number;
    minuti: number;
    difficolta: string;
    immagine: string;
    procedimento: string;
    ingredienti: Ingrediente[];
}

// Una recensione, come arriva da FastAPI
export interface Recensione {
    id: number;
    // da 0.5 a 5, a mezze stelle
    voto: number;
    testo: string;
    data: string;
    autore: string;
    // null se nessuno l'ha segnalata; poi 'in attesa' o 'respinta'
    segnalazione: string | null;
}

// Una segnalazione in attesa, come la vede l'amministratore: la recensione
// intera, DENTRO, e in piu' ricetta, chi l'ha segnalata e perche'
export interface Segnalazione {
    recensione: Recensione;
    ricetta_id: number;
    ricetta_titolo: string;
    segnalata_da: string;
    motivo: string;
    data_segnalazione: string;
}

// Quello che si MANDA a Flask per una recensione nuova: la ricetta sta
// nell'indirizzo e l'autore nel token
export interface DatiRecensione {
    voto: number;
    testo: string;
}

// I filtri della ricerca, cosi' come li tiene il form della lista.
// '' e null vogliono dire "questo filtro non c'e'".
export interface Filtri {
    testo: string;
    categoriaId: string;
    difficolta: string;
    minutiMax: number | null;
}

export const FILTRI_VUOTI: Filtri = {
    testo: '',
    categoriaId: '',
    difficolta: '',
    minutiMax: null,
};

export const DIFFICOLTA = ['facile', 'media', 'difficile'];
