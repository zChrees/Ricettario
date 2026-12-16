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
    // con un decimale (4.8); null se non ha ancora voti
    media_voti: number | null;
    numero_voti: number;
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

// Il voto di chi e' entrato su una ricetta, come arriva da FastAPI
// (GET /ricette/{id}/voto): da 0.5 a 5, a mezze stelle; null se non l'ha votata
export interface IlTuoVoto {
    stelle: number | null;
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
