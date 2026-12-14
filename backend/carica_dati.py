"""Svuota il database e lo riempie con i dati di prova.

Funziona uguale con MySQL e con SQLite, perche' passa dall'ORM: per questo
e' un programma Python e non un file .sql. E le password degli utenti di
prova le trasforma in hash al momento, con lo stesso metodo del login.

ATTENZIONE: CANCELLA TUTTO quello che c'e' nel database del ricettario.

Si lancia con:   uv run python carica_dati.py

Gli utenti di prova (password uguale per tutti: password123):
    mario, anna            utenti normali
    amministratore         l'amministratore
"""
from datetime import datetime

from app import app
from models import (IN_ATTESA, RESPINTA, Categoria, Ingrediente, Recensione,
                    Ricetta, RicettaSalvata, Utente, db)

PASSWORD_DI_PROVA = "password123"

CATEGORIE = ["Antipasti", "Primi", "Secondi", "Contorni", "Dolci"]

UTENTI = [
    ("mario", "utente"),
    ("anna", "utente"),
    ("amministratore", "amministratore"),
]

# Le ricette di prova. Categoria e autore sono scritti per NOME: diventano
# oggetti collegati in carica_ricette().
# Le foto sono di Wikimedia Commons, con licenze libere: autori e licenze sono
# in README.md, sezione "Crediti". Si usa la versione larga 960 pixel.
# Ogni ingrediente e' una tupla (nome, quantita, unita):
#   ("spaghetti", 320, "g")      320 g di spaghetti
#   ("uova", 4, None)            4 uova: nessuna unita'
#   ("sale", None, "q.b.")       sale quanto basta: nessuna quantita'
RICETTE = [
    {
        "titolo": "Bruschette al pomodoro",
        "categoria": "Antipasti",
        "autore": "mario",
        "minuti": 15,
        "difficolta": "facile",
        "ingredienti": [
            ("pane casereccio", 4, "fette"),
            ("pomodori maturi", 3, None),
            ("aglio", 1, "spicchi"),
            ("basilico", None, "q.b."),
            ("olio extravergine", 2, "cucchiai"),
            ("sale", 1, "pizzico"),
        ],
        "procedimento": "Tostate il pane, strofinatelo con l'aglio e conditelo "
                        "con i pomodori a cubetti, il basilico, l'olio e il sale.",
        "immagine": "https://upload.wikimedia.org/wikipedia/commons/thumb/1/1f/2014_Bruschetta_The_Larder_Chiang_Mai.jpg/960px-2014_Bruschetta_The_Larder_Chiang_Mai.jpg",
    },
    {
        "titolo": "Spaghetti alla carbonara",
        "categoria": "Primi",
        "autore": "mario",
        "minuti": 25,
        "difficolta": "media",
        "ingredienti": [
            ("spaghetti", 320, "g"),
            ("guanciale", 150, "g"),
            ("tuorli", 4, None),
            ("pecorino romano", 50, "g"),
            ("pepe nero", None, "q.b."),
        ],
        "procedimento": "Rosolate il guanciale senza olio. Sbattete i tuorli con "
                        "il pecorino e il pepe. Scolate la pasta al dente, "
                        "mescolatela al guanciale fuori dal fuoco e poi alle uova, "
                        "con un goccio di acqua di cottura.",
        "immagine": "https://upload.wikimedia.org/wikipedia/commons/thumb/3/33/Espaguetis_carbonara.jpg/960px-Espaguetis_carbonara.jpg",
    },
    {
        "titolo": "Pasta con le sarde",
        "categoria": "Primi",
        "autore": "anna",
        "minuti": 60,
        "difficolta": "difficile",
        "ingredienti": [
            ("bucatini", 350, "g"),
            ("sarde fresche", 400, "g"),
            ("finocchietto selvatico", 150, "g"),
            ("uvetta", 30, "g"),
            ("pinoli", 30, "g"),
            ("filetti di acciuga", 4, None),
            ("cipolla", 1, None),
            ("pangrattato tostato", 3, "cucchiai"),
            ("zafferano", 1, "pizzico"),
        ],
        "procedimento": "Lessate il finocchietto e tenete l'acqua per la pasta. "
                        "Soffriggete la cipolla con le acciughe, aggiungete le "
                        "sarde pulite, l'uvetta, i pinoli, il finocchietto tritato "
                        "e lo zafferano. Condite i bucatini e finite con il "
                        "pangrattato tostato.",
        "immagine": "https://upload.wikimedia.org/wikipedia/commons/thumb/c/c5/Pasta_con_le_sarde_2.jpg/960px-Pasta_con_le_sarde_2.jpg",
    },
    {
        "titolo": "Pollo al limone",
        "categoria": "Secondi",
        "autore": "anna",
        "minuti": 35,
        "difficolta": "facile",
        "ingredienti": [
            ("petto di pollo", 4, "fette"),
            ("limoni", 2, None),
            ("farina", 2, "cucchiai"),
            ("burro", 30, "g"),
            ("prezzemolo", None, "q.b."),
            ("sale e pepe", None, "q.b."),
        ],
        "procedimento": "Infarinate le fettine e rosolatele nel burro. Bagnate "
                        "con il succo dei limoni, lasciate addensare il sughetto "
                        "e finite con il prezzemolo.",
        "immagine": "https://upload.wikimedia.org/wikipedia/commons/thumb/6/69/Scaloppine_al_limone.jpg/960px-Scaloppine_al_limone.jpg",
    },
    {
        "titolo": "Caponata",
        "categoria": "Contorni",
        "autore": "anna",
        "minuti": 70,
        "difficolta": "media",
        "ingredienti": [
            ("melanzane", 2, None),
            ("cipolla", 1, None),
            ("sedano", 100, "g"),
            ("olive verdi", 100, "g"),
            ("capperi", 2, "cucchiai"),
            ("polpa di pomodoro", 300, "g"),
            ("aceto", 50, "ml"),
            ("zucchero", 1, "cucchiai"),
            ("olio per friggere", 0.5, "l"),
        ],
        "procedimento": "Friggete le melanzane a cubetti. In un'altra padella "
                        "stufate cipolla e sedano, aggiungete pomodoro, olive e "
                        "capperi, poi le melanzane. Finite con l'agrodolce di "
                        "aceto e zucchero e lasciate riposare.",
        "immagine": "https://upload.wikimedia.org/wikipedia/commons/thumb/5/5c/Caponata.jpg/960px-Caponata.jpg",
    },
    {
        "titolo": "Tiramisù",
        "categoria": "Dolci",
        "autore": "mario",
        "minuti": 40,
        "difficolta": "media",
        "ingredienti": [
            ("savoiardi", 300, "g"),
            ("mascarpone", 500, "g"),
            ("uova", 4, None),
            ("zucchero", 100, "g"),
            ("caffè", 300, "ml"),
            ("cacao amaro", None, "q.b."),
        ],
        "procedimento": "Montate i tuorli con lo zucchero e unite il mascarpone, "
                        "poi gli albumi montati a neve. Alternate strati di "
                        "savoiardi bagnati nel caffè e crema, e finite con il "
                        "cacao. Almeno 4 ore in frigorifero.",
        "immagine": "https://upload.wikimedia.org/wikipedia/commons/thumb/b/b5/Home-made_tiramisu%2C_november_2008.jpg/960px-Home-made_tiramisu%2C_november_2008.jpg",
    },
]

# Le recensioni di prova: (titolo della ricetta, autore, voto, testo).
# Nessuno recensisce una sua ricetta (regola 2): le ricette di mario le
# recensiscono anna e l'amministratore, quelle di anna le recensisce mario.
# Bruschette e pollo restano senza recensioni, per vedere anche quel caso.
RECENSIONI = [
    ("Spaghetti alla carbonara", "anna", 4.5,
     "Cremosa al punto giusto. Io aggiungo un tuorlo in più."),
    ("Spaghetti alla carbonara", "amministratore", 5,
     "La carbonara come deve essere: niente panna!"),
    ("Tiramisù", "anna", 3.5,
     "Buono, ma per me troppo dolce: la prossima volta meno zucchero."),
    ("Pasta con le sarde", "mario", 5,
     "Come quella di mia nonna. Lunga da fare, ma ne vale la pena."),
    ("Caponata", "mario", 4,
     "Ancora più buona il giorno dopo, fredda."),
    ("Pasta con le sarde", "amministratore", 1,
     "Non la provo nemmeno: le sarde non mi piacciono."),
]

# Le segnalazioni di prova: (titolo della ricetta, autore della recensione,
# stato, motivo). Le fa anna, che e' l'autrice di sarde e caponata (regola 4):
# una in attesa, da decidere nella pagina admin, e una gia' respinta, che non
# si puo' segnalare di nuovo.
SEGNALAZIONI = [
    ("Pasta con le sarde", "amministratore", IN_ATTESA,
     "Ha dato 1 stella senza provarla: non parla della ricetta."),
    ("Caponata", "mario", RESPINTA,
     "Ha messo 4 stelle senza dire cosa non va."),
]

# Le ricette salvate nelle liste: (titolo della ricetta, utente, lista).
# Il tiramisù sta in tutte e due le liste di anna: sono indipendenti
# (regola 7). mario ha i desideri vuoti e l'amministratore non ha niente,
# per vedere anche le liste vuote.
SALVATAGGI = [
    ("Spaghetti alla carbonara", "anna", "preferiti"),
    ("Tiramisù", "anna", "preferiti"),
    ("Tiramisù", "anna", "desideri"),
    ("Bruschette al pomodoro", "anna", "desideri"),
    ("Caponata", "mario", "preferiti"),
]


def svuota_e_ricrea_tabelle() -> None:
    """Cancella tutte le tabelle e le ricrea vuote, leggendo models.py."""
    db.drop_all()
    db.create_all()


def carica_categorie() -> dict[str, Categoria]:
    """Scrive le categorie e restituisce un dizionario nome -> Categoria."""
    categorie = {nome: Categoria(nome=nome) for nome in CATEGORIE}
    db.session.add_all(categorie.values())
    return categorie


def carica_utenti() -> dict[str, Utente]:
    """Scrive gli utenti e restituisce un dizionario username -> Utente."""
    utenti = {}
    for username, ruolo in UTENTI:
        utente = Utente(username=username, ruolo=ruolo)
        utente.imposta_password(PASSWORD_DI_PROVA)
        utenti[username] = utente
    db.session.add_all(utenti.values())
    return utenti


def crea_ingredienti(tuple_ingredienti: list[tuple]) -> list[Ingrediente]:
    """Dalle tuple (nome, quantita, unita) agli oggetti Ingrediente, con la
    posizione presa dall'ordine della lista."""
    return [Ingrediente(nome=nome, quantita=quantita, unita=unita,
                        posizione=posizione)
            for posizione, (nome, quantita, unita) in enumerate(tuple_ingredienti)]


def carica_ricette(categorie: dict[str, Categoria],
                   utenti: dict[str, Utente]) -> dict[str, Ricetta]:
    """Scrive le ricette, collegandole a categoria, autore e ingredienti.
    Restituisce un dizionario titolo -> Ricetta, per le recensioni."""
    ricette = {}
    for dati in RICETTE:
        ricetta = Ricetta(
            titolo=dati["titolo"],
            procedimento=dati["procedimento"],
            minuti=dati["minuti"],
            difficolta=dati["difficolta"],
            immagine=dati["immagine"],
            # si passa l'OGGETTO collegato, non l'id: l'id lo calcola il
            # database solo al commit, e l'ORM lo mette al posto giusto
            categoria=categorie[dati["categoria"]],
            autore=utenti[dati["autore"]],
            ingredienti=crea_ingredienti(dati["ingredienti"]),
        )
        db.session.add(ricetta)
        ricette[dati["titolo"]] = ricetta
    return ricette


def carica_recensioni(ricette: dict[str, Ricetta],
                      utenti: dict[str, Utente]) -> None:
    """Scrive le recensioni, collegandole a ricetta e autore."""
    for titolo, username, voto, testo in RECENSIONI:
        # anche qui gli oggetti collegati, non gli id: Recensione non ha la
        # scorciatoia "ricetta", quindi la recensione si aggiunge alla lista
        # ricetta.recensioni (la relationship del cascade)
        recensione = Recensione(voto=voto, testo=testo, autore=utenti[username])
        ricette[titolo].recensioni.append(recensione)


def carica_salvataggi(ricette: dict[str, Ricetta],
                      utenti: dict[str, Utente]) -> None:
    """Mette le ricette nelle liste, come carica_recensioni(): la riga si
    aggiunge a ricetta.salvataggi, e gli id li mette SQLAlchemy."""
    for titolo, username, lista in SALVATAGGI:
        salvataggio = RicettaSalvata(lista=lista, utente=utenti[username])
        ricette[titolo].salvataggi.append(salvataggio)


def carica_segnalazioni(ricette: dict[str, Ricetta]) -> None:
    """Segna le recensioni di SEGNALAZIONI. La recensione si trova fra quelle
    della sua ricetta, dal nome dell'autore (una sola per autore: regola 1)."""
    for titolo, username, stato, motivo in SEGNALAZIONI:
        recensione = next(r for r in ricette[titolo].recensioni
                          if r.autore.username == username)
        recensione.stato_segnalazione = stato
        recensione.motivo_segnalazione = motivo
        recensione.data_segnalazione = datetime.now()


def main() -> None:
    with app.app_context():
        svuota_e_ricrea_tabelle()
        categorie = carica_categorie()
        utenti = carica_utenti()
        ricette = carica_ricette(categorie, utenti)
        carica_recensioni(ricette, utenti)
        carica_salvataggi(ricette, utenti)
        carica_segnalazioni(ricette)
        # un commit solo alla fine: o entra tutto, o non entra niente
        db.session.commit()
        print(f"Caricati: {len(CATEGORIE)} categorie, {len(UTENTI)} utenti, "
              f"{len(RICETTE)} ricette, {len(RECENSIONI)} recensioni "
              f"({len(SEGNALAZIONI)} segnalate), {len(SALVATAGGI)} ricette salvate.")


if __name__ == "__main__":
    main()
