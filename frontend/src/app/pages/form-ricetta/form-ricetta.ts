import { Component, computed, effect, inject, input, signal } from '@angular/core';
import {
    applyEach,
    applyWhenValue,
    disabled,
    form,
    FormField,
    FormRoot,
    max,
    maxLength,
    min,
    minLength,
    pattern,
    required,
} from '@angular/forms/signals';
import { Router, RouterLink } from '@angular/router';
import { messaggioErrore } from '../../errori';
import { Icona } from '../../icona/icona';
import { MessaggiErrore } from '../../messaggi-errore/messaggi-errore';
import { DIFFICOLTA, DatiRicetta, Ingrediente, RicettaCompleta } from '../../models/ricetta';
import { UNITA } from '../../models/unita';
import { Autenticazione } from '../../services/autenticazione';
import { Ricette } from '../../services/ricette';

// Una riga del form degli ingredienti. Non e' un Ingrediente: nel form
// "nessuna unita'" e' '' (la voce vuota del menu), nel JSON e' null.
interface RigaIngrediente {
    nome: string;
    quantita: number | null;
    unita: string;
}

// Il modello del form: una casella per campo (giorno 8, "Perche' non Prodotto?")
interface DatiForm {
    titolo: string;
    categoriaId: string;
    minuti: number | null;
    difficolta: string;
    immagine: string;
    procedimento: string;
    ingredienti: RigaIngrediente[];
}

// Funzioni e non costanti: ogni form nuovo deve avere oggetti NUOVI, non
// lo stesso oggetto condiviso (e' il default modificabile del modulo 3)
function rigaVuota(): RigaIngrediente {
    return { nome: '', quantita: null, unita: 'g' };
}

function formVuoto(): DatiForm {
    return {
        titolo: '',
        categoriaId: '',
        minuti: null,
        difficolta: '',
        immagine: '',
        procedimento: '',
        ingredienti: [rigaVuota()],
    };
}

// Dalla ricetta letta da FastAPI al form già compilato (la modifica)
function formDaRicetta(ricetta: RicettaCompleta): DatiForm {
    return {
        titolo: ricetta.titolo,
        categoriaId: String(ricetta.categoria.id),
        minuti: ricetta.minuti,
        difficolta: ricetta.difficolta,
        immagine: ricetta.immagine ?? '',
        procedimento: ricetta.procedimento,
        ingredienti: ricetta.ingredienti.map((i) => ({
            nome: i.nome,
            quantita: i.quantita,
            unita: i.unita ?? '',
        })),
    };
}

// Dalla riga del form all'ingrediente per Flask
function ingredientePerIlServer(riga: RigaIngrediente): Ingrediente {
    // con q.b. la quantita' non si manda, anche se nella casella spenta
    // era rimasto un numero
    if (riga.unita === 'q.b.') {
        return { nome: riga.nome, quantita: null, unita: 'q.b.' };
    }
    return { nome: riga.nome, quantita: riga.quantita, unita: riga.unita };
}

// Dal form ai dati per Flask: i nomi dei campi diventano quelli del backend
function datiPerIlServer(dati: DatiForm): DatiRicetta {
    return {
        titolo: dati.titolo,
        categoria_id: Number(dati.categoriaId),
        // le regole del form garantiscono che qui i minuti ci sono
        minuti: dati.minuti ?? 0,
        difficolta: dati.difficolta,
        immagine: dati.immagine,
        procedimento: dati.procedimento,
        ingredienti: dati.ingredienti.map(ingredientePerIlServer),
    };
}

@Component({
    selector: 'app-form-ricetta',
    imports: [FormField, FormRoot, RouterLink, Icona, MessaggiErrore],
    templateUrl: './form-ricetta.html',
})
export class FormRicetta {
    // Un componente, due rotte (giorno 8): su /ricette/nuova l'id non c'e'
    id = input<string>();
    modifica = computed(() => this.id() !== undefined);

    ricette = inject(Ricette);
    private autenticazione = inject(Autenticazione);
    private router = inject(Router);

    unita = UNITA;
    difficolta = DIFFICOLTA;
    // quanti ingredienti al massimo: lo stesso limite di Flask
    massimoIngredienti = 50;

    errore = signal('');
    // in modifica: la ricetta sta arrivando da FastAPI
    caricamento = signal(false);

    dati = signal<DatiForm>(formVuoto());

    // Le regole: le stesse di controlla_dati_ricetta() in Flask
    modulo = form(
        this.dati,
        (campo) => {
            required(campo.titolo, { message: 'Il titolo è obbligatorio' });
            minLength(campo.titolo, 3, { message: 'Almeno 3 caratteri' });
            maxLength(campo.titolo, 120, { message: 'Al massimo 120 caratteri' });
            required(campo.categoriaId, { message: 'Scegli una categoria' });
            required(campo.minuti, { message: 'Scrivi quanti minuti servono' });
            min(campo.minuti, 1, { message: 'Almeno 1 minuto' });
            max(campo.minuti, 1440, { message: 'Al massimo 1440 minuti (un giorno)' });
            required(campo.difficolta, { message: 'Scegli la difficoltà' });
            // l'immagine e' facoltativa: pattern controlla solo se c'e' qualcosa
            pattern(campo.immagine, /^https?:\/\//, {
                message: "L'indirizzo deve cominciare con http:// o https://",
            });
            maxLength(campo.immagine, 300, { message: 'Indirizzo troppo lungo' });
            required(campo.procedimento, { message: 'Scrivi il procedimento' });
            minLength(campo.procedimento, 10, { message: 'Almeno 10 caratteri' });
            maxLength(campo.procedimento, 5000, { message: 'Al massimo 5000 caratteri' });

            // applyEach: le stesse regole per OGNI riga degli ingredienti,
            // quante che siano. riga e' la riga di turno.
            applyEach(campo.ingredienti, (riga) => {
                required(riga.nome, { message: 'Scrivi il nome' });
                maxLength(riga.nome, 80, { message: 'Al massimo 80 caratteri' });

                // con q.b. ("quanto basta") la quantita' non si scrive:
                // la casella si spegne...
                disabled(riga.quantita, { when: ({ valueOf }) => valueOf(riga.unita) === 'q.b.' });
                // ...e le sue regole valgono solo quando l'unita' NON e' q.b.
                applyWhenValue(
                    riga,
                    (valore) => valore.unita !== 'q.b.',
                    (conQuantita) => {
                        required(conQuantita.quantita, { message: 'Scrivi la quantità' });
                        min(conQuantita.quantita, 0.01, { message: 'Deve essere più di zero' });
                        max(conQuantita.quantita, 100000, { message: 'Troppo grande' });
                    },
                );
            });
        },
        {
            submission: {
                action: async () => {
                    this.errore.set('');
                    try {
                        const id = await this.salva();
                        this.router.navigate(['/ricette', id]);
                    } catch (err) {
                        this.errore.set(messaggioErrore(err));
                    }
                },
            },
        },
    );

    constructor() {
        // In modifica il form si riempie con la ricetta (giorno 8, "Riempire
        // il form"); su "nuova" l'id e' undefined e il form resta vuoto
        effect(() => {
            const id = this.id();
            if (id !== undefined) {
                this.caricaRicetta(Number(id));
            }
        });
    }

    async caricaRicetta(id: number) {
        this.caricamento.set(true);
        try {
            const ricetta = await this.ricette.leggi(id);
            if (ricetta.autore !== this.autenticazione.username()) {
                this.errore.set('Puoi modificare solo le tue ricette.');
            } else {
                this.dati.set(formDaRicetta(ricetta));
            }
        } catch (err) {
            this.errore.set(messaggioErrore(err));
        } finally {
            this.caricamento.set(false);
        }
    }

    // Nuova: POST, e l'id lo decide il server. Modifica: PUT sull'id che c'e'.
    // Tutte e due restituiscono l'id, per andare al dettaglio.
    private async salva(): Promise<number> {
        const dati = datiPerIlServer(this.dati());
        if (this.modifica()) {
            const id = Number(this.id());
            await this.ricette.modifica(id, dati);
            return id;
        }
        return this.ricette.aggiungi(dati);
    }

    // Le righe si aggiungono e si tolgono cambiando il signal, con una lista
    // NUOVA ([...lista], filter), come il carrello del giorno 4: il form si
    // aggiorna da solo
    aggiungiRiga() {
        this.dati.update((d) => ({ ...d, ingredienti: [...d.ingredienti, rigaVuota()] }));
    }

    togliRiga(indice: number) {
        this.dati.update((d) => ({
            ...d,
            ingredienti: d.ingredienti.filter((_, i) => i !== indice),
        }));
    }
}
