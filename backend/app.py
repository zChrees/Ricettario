"""Il servizio Flask del ricettario: registrazione, login e TUTTE LE SCRITTURE.

Gira ACCANTO a FastAPI, non al posto suo:

    Flask     porta 5000    registrazione, login, aggiungere/modificare/eliminare
    FastAPI   porta 8000    tutte le letture, con la documentazione automatica

Tutti e due usano lo STESSO database (impostazioni.py) e verificano lo STESSO
token (autenticazione.py). Non si chiamano mai fra loro.

Qui ci sono solo API: rispondono JSON e niente pagine HTML, perche' le pagine
le fa Angular.

Si avvia con:   uv run python app.py
"""
import math
from collections.abc import Callable
from datetime import datetime
from functools import wraps

from flask import Flask, Response, jsonify, request
from flask_cors import CORS

from autenticazione import crea_token, id_utente_dal_token, token_dall_intestazione
from impostazioni import (ORIGINE_ANGULAR, PASSWORD_FLASK, UTENTE_FLASK,
                          indirizzo_database)
from models import (DIFFICOLTA, IN_ATTESA, LISTE, RESPINTA, UNITA, Categoria,
                    Ingrediente, Recensione, Ricetta, RicettaSalvata, Utente, db)

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = indirizzo_database(UTENTE_FLASK,
                                                           PASSWORD_FLASK)

# Una richiesta piu' grande di 1 MB viene rifiutata (413) prima ancora di
# leggerla: una ricetta sta in pochi KB (difesa della FALLA 1 dell'esercizio 4)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024

# CORS: Angular gira su :4200, noi su :5000. Per il browser sono due siti
# diversi, e senza questa riga butterebbe via le nostre risposte.
# Niente supports_credentials: il token viaggia in un'intestazione, non in un
# cookie, e non serve.
CORS(app, resources={r"/api/*": {"origins": ORIGINE_ANGULAR}})

db.init_app(app)

# Crea le tabelle che non esistono ancora, leggendo le classi di models.py
with app.app_context():
    db.create_all()


# ==================================================================
# FUNZIONI DI SERVIZIO — gli utenti
# ==================================================================
def cerca_utente(username: str) -> Utente | None:
    """Cerca un utente per nome. Torna l'Utente, oppure None."""
    domanda = db.select(Utente).where(Utente.username == username)
    return db.session.scalars(domanda).first()


def controlla_dati_registrazione(username: str, password: str) -> str | None:
    """Torna il messaggio d'errore, oppure None se va tutto bene."""
    if not 3 <= len(username) <= 40:
        return "Lo username deve avere da 3 a 40 caratteri"
    if len(password) < 8:
        return "La password deve avere almeno 8 caratteri"
    if cerca_utente(username) is not None:
        return "Username già usato"
    return None


def crea_utente(username: str, password: str) -> Utente:
    """Scrive un utente nuovo nel database e lo restituisce.

    Il ruolo non si sceglie: dal sito si diventa solo "utente"."""
    utente = Utente(username=username)
    utente.imposta_password(password)
    db.session.add(utente)
    db.session.commit()
    return utente


# ==================================================================
# FUNZIONI DI SERVIZIO — chi e' entrato
# ==================================================================
def utente_dal_token() -> Utente | None:
    """Chi sta facendo questa richiesta? Se il token manca o non vale, None.

    Al posto di session["utente_id"] del laboratorio, qui si legge il token
    dall'intestazione Authorization."""
    token = token_dall_intestazione(request.headers.get("Authorization"))
    if token is None:
        return None

    utente_id = id_utente_dal_token(token)
    if utente_id is None:
        return None

    # il token e' buono, ma l'utente potrebbe essere stato cancellato dopo
    return db.session.get(Utente, utente_id)


def login_richiesto(funzione: Callable) -> Callable:
    """Il DECORATORE che protegge una rotta.

    Nel laboratorio ogni rotta protetta cominciava con le stesse tre righe:
    cerca l'utente, se non c'e' rispondi 401. Qui le scriviamo una volta sola
    e le "incolliamo" sopra la rotta con @login_richiesto.

    La rotta protetta riceve l'utente come PRIMO argomento: non deve cercarlo."""
    # wraps copia il nome della funzione: Flask riconosce le rotte dal nome,
    # e senza questa riga tutte si chiamerebbero "rotta_protetta"
    @wraps(funzione)
    def rotta_protetta(*args, **kwargs) -> tuple[Response, int]:
        utente = utente_dal_token()
        if utente is None:
            return jsonify({"errore": "Devi fare il login"}), 401
        return funzione(utente, *args, **kwargs)

    return rotta_protetta


def solo_amministratori(funzione: Callable) -> Callable:
    """Il DECORATORE delle rotte dell'amministratore.

    Non ricontrolla il token: si appoggia a login_richiesto, che lo fa gia'.
    E' la stessa catena delle dipendenze di FastAPI (solo_amministratori
    dipende da utente_corrente): prima "chi sei?" (401), poi "puoi?" (403).

    Il ruolo si legge dal database (l'utente arriva da li'), non dal token."""
    @wraps(funzione)
    def rotta_per_amministratori(utente: Utente, *args, **kwargs) -> tuple[Response, int]:
        if utente.ruolo != "amministratore":
            # 403 e non 401: chi sei lo sappiamo, ma non puoi
            return jsonify({"errore": "Solo l'amministratore può farlo"}), 403
        return funzione(utente, *args, **kwargs)

    # login_richiesto(...) e' lo stesso che scrivere @login_richiesto sopra
    # rotta_per_amministratori: la avvolge, e chi non e' entrato si ferma prima
    return login_richiesto(rotta_per_amministratori)


def corpo_json() -> dict | None:
    """Il corpo della richiesta come dizionario, oppure None.

    silent=True: con un JSON scritto male torna None invece di far
    esplodere la rotta. E controlliamo che sia proprio un oggetto { }:
    una lista [ ] o un numero sono JSON validi, ma non hanno .get()."""
    dati = request.get_json(silent=True)
    if not isinstance(dati, dict):
        return None
    return dati


# ==================================================================
# LE RICETTE
# ==================================================================
def testo_pulito(valore) -> str:
    """Il valore come testo, senza spazi ai lati. "" se non e' un testo.

    Dal JSON puo' arrivare qualunque cosa al posto di un testo: un numero,
    una lista, null. Invece di esplodere, lo trattiamo come un campo vuoto."""
    if not isinstance(valore, str):
        return ""
    return valore.strip()


def intero_oppure_none(valore) -> int | None:
    """Il valore come numero intero, oppure None se non lo e'.

    Accetta un numero intero (15) o un testo fatto solo di cifre ("15")."""
    # ATTENZIONE: in Python True e False sono anche numeri (True == 1),
    # quindi isinstance(True, int) e' vero. Li escludiamo prima.
    if isinstance(valore, bool):
        return None
    if isinstance(valore, int):
        return valore
    if isinstance(valore, str) and valore.strip().isdecimal():
        return int(valore)
    return None


def numero_oppure_none(valore) -> float | None:
    """Il valore come numero, anche con la virgola, oppure None se non lo e'.

    Accetta un numero (0.5) o un testo ("0.5", e anche "0,5" all'italiana)."""
    # come in intero_oppure_none: True e False non sono quantita'
    if isinstance(valore, bool):
        return None
    if isinstance(valore, (int, float)):
        numero = float(valore)
    elif isinstance(valore, str):
        try:
            numero = float(valore.replace(",", "."))
        except ValueError:
            return None
    else:
        return None

    # float("nan") e float("inf") per Python sono numeri, ma non quantita':
    # e' l'idea che avevi avuto tu nell'esercizio 3, con math.isfinite
    if not math.isfinite(numero):
        return None
    return numero


def leggi_dati_ingrediente(valore) -> dict:
    """Da un elemento della lista "ingredienti" prende nome, quantita e unita.

    Se l'elemento non e' nemmeno un oggetto { } diventa un ingrediente
    vuoto: sara' controlla_ingrediente() a dire che manca il nome."""
    if not isinstance(valore, dict):
        valore = {}

    # nessuna unita' ("2 uova"): nel database va NULL, non ""
    unita = testo_pulito(valore.get("unita"))
    if unita == "":
        unita = None

    return {
        "nome": testo_pulito(valore.get("nome")),
        "quantita": numero_oppure_none(valore.get("quantita")),
        "unita": unita,
    }


def leggi_dati_ricetta(dati: dict) -> dict:
    """Dal JSON arrivato prende SOLO i campi di una ricetta, uno per uno.

    Tutto il resto (un "id", un "utente_id" aggiunto dal furbo) resta fuori:
    e' la difesa della FALLA 5 dell'esercizio 4. Qui i dati vengono solo
    puliti; se sono giusti lo decide controlla_dati_ricetta()."""
    # gli ingredienti arrivano come una lista di oggetti:
    # [{"nome": "pasta", "quantita": 100, "unita": "g"}, ...]
    elenco = dati.get("ingredienti")
    if not isinstance(elenco, list):
        elenco = []

    # l'immagine e' facoltativa: se e' vuota nel database va NULL, non ""
    immagine = testo_pulito(dati.get("immagine"))
    if immagine == "":
        immagine = None

    return {
        "titolo": testo_pulito(dati.get("titolo")),
        "ingredienti": [leggi_dati_ingrediente(i) for i in elenco],
        "procedimento": testo_pulito(dati.get("procedimento")),
        "minuti": intero_oppure_none(dati.get("minuti")),
        "difficolta": testo_pulito(dati.get("difficolta")),
        "categoria_id": intero_oppure_none(dati.get("categoria_id")),
        "immagine": immagine,
    }


def controlla_ingrediente(ingrediente: dict, numero: int) -> str | None:
    """Torna il messaggio d'errore di UN ingrediente, oppure None.

    numero e' la sua posizione contata da 1, per dire all'utente quale riga
    del form deve correggere."""
    nome = ingrediente["nome"]
    quantita = ingrediente["quantita"]
    unita = ingrediente["unita"]

    if not 1 <= len(nome) <= 80:
        return f"Ingrediente {numero}: il nome deve avere da 1 a 80 caratteri"
    if unita is not None and unita not in UNITA:
        return f"Ingrediente {numero}: unità di misura sconosciuta"

    # "quanto basta" e' l'unico caso in cui la quantita' non si scrive
    if unita == "q.b.":
        if quantita is not None:
            return f"Ingrediente {numero}: con q.b. non si scrive la quantità"
        return None

    if quantita is None or quantita <= 0:
        return f"Ingrediente {numero}: la quantità deve essere un numero maggiore di zero"
    if quantita > 100000:
        return f"Ingrediente {numero}: la quantità è troppo grande"
    return None


def controlla_dati_ricetta(campi: dict) -> str | None:
    """Torna il messaggio d'errore, oppure None se va tutto bene.

    Il form di Angular controlla le stesse cose, ma quello serve all'utente:
    chiunque puo' mandarci una richiesta con curl, saltando il form."""
    if not 3 <= len(campi["titolo"]) <= 120:
        return "Il titolo deve avere da 3 a 120 caratteri"
    if len(campi["ingredienti"]) == 0:
        return "Scrivi almeno un ingrediente"
    if len(campi["ingredienti"]) > 50:
        return "Al massimo 50 ingredienti"
    for numero, ingrediente in enumerate(campi["ingredienti"], start=1):
        errore = controlla_ingrediente(ingrediente, numero)
        if errore is not None:
            return errore
    if not 10 <= len(campi["procedimento"]) <= 5000:
        return "Il procedimento deve avere da 10 a 5000 caratteri"
    if campi["minuti"] is None or not 1 <= campi["minuti"] <= 1440:
        return "I minuti devono essere un numero intero da 1 a 1440"
    if campi["difficolta"] not in DIFFICOLTA:
        return "La difficoltà deve essere facile, media o difficile"
    if campi["categoria_id"] is None:
        return "Scegli una categoria"
    if db.session.get(Categoria, campi["categoria_id"]) is None:
        return "La categoria scelta non esiste"

    immagine = campi["immagine"]
    if immagine is not None:
        if len(immagine) > 300:
            return "L'indirizzo dell'immagine è troppo lungo"
        # solo indirizzi web: niente "javascript:..." o "file://..."
        if not immagine.startswith(("http://", "https://")):
            return "L'immagine deve essere un indirizzo che comincia con http:// o https://"
    return None


def applica_campi(ricetta: Ricetta, campi: dict) -> None:
    """Copia i campi gia' controllati dentro la ricetta, sostituendo tutto
    (come una PUT: tutto, non un pezzo). La usano sia la creazione sia la modifica.

    Le chiavi di campi le ha scelte leggi_dati_ricetta(), non chi ha mandato
    la richiesta: per questo qui si possono copiare tutte senza paura."""
    for nome, valore in campi.items():
        if nome == "ingredienti":
            # i dizionari diventano righe della tabella ingredienti, con la loro
            # posizione. Gli ingredienti vecchi spariscono da soli: e' il
            # "delete-orphan" della relationship in models.py
            valore = [Ingrediente(**dati, posizione=posizione)
                      for posizione, dati in enumerate(valore)]
        # setattr(ricetta, "titolo", valore) e' come ricetta.titolo = valore,
        # ma con il nome del campo scritto in una variabile
        setattr(ricetta, nome, valore)


def crea_ricetta(campi: dict, utente: Utente) -> Ricetta:
    """Scrive una ricetta nuova nel database e la restituisce.

    L'autore e' sempre chi e' entrato, mai un campo del JSON."""
    ricetta = Ricetta(utente_id=utente.id)
    applica_campi(ricetta, campi)
    db.session.add(ricetta)
    db.session.commit()
    return ricetta


def aggiorna_ricetta(ricetta: Ricetta, campi: dict) -> None:
    """Sostituisce tutti i campi di una ricetta che esiste gia'."""
    applica_campi(ricetta, campi)
    db.session.commit()


def ricetta_dell_utente(ricetta_id: int, utente: Utente) -> Ricetta | None:
    """La ricetta, se esiste E se e' di quell'utente. Altrimenti None.

    Le due cose si controllano insieme apposta: a chi non e' l'autore si
    risponde 404, come se la ricetta non esistesse, e non 403 ("esiste ma non
    puoi"), per non fargli sapere che c'e'. E' la difesa della FALLA 6."""
    ricetta = db.session.get(Ricetta, ricetta_id)
    if ricetta is None:
        return None
    if ricetta.utente_id != utente.id:
        return None
    return ricetta


# ==================================================================
# LE RECENSIONI
# ==================================================================
def leggi_dati_recensione(dati: dict) -> dict:
    """Dal JSON arrivato prende SOLO voto e testo, come leggi_dati_ricetta().

    La ricetta arriva dall'indirizzo e l'autore dal token: non dal JSON."""
    return {
        "voto": numero_oppure_none(dati.get("voto")),
        "testo": testo_pulito(dati.get("testo")),
    }


def controlla_dati_recensione(campi: dict) -> str | None:
    """Torna il messaggio d'errore, oppure None se va tutto bene."""
    voto = campi["voto"]
    if voto is None or not 0.5 <= voto <= 5:
        return "Il voto deve essere un numero da 0,5 a 5"
    # MEZZE STELLE: 4.5 * 2 = 9.0, un intero; 4.3 * 2 = 8.6, no.
    # is_integer() dice se un float non ha niente dopo la virgola
    if not (voto * 2).is_integer():
        return "Il voto va a mezze stelle: 3, 3,5, 4..."
    if not 3 <= len(campi["testo"]) <= 1000:
        return "Il testo deve avere da 3 a 1000 caratteri"
    return None


def cerca_recensione(ricetta: Ricetta, utente: Utente) -> Recensione | None:
    """La recensione di quell'utente su quella ricetta, oppure None."""
    domanda = db.select(Recensione).where(Recensione.ricetta_id == ricetta.id,
                                          Recensione.utente_id == utente.id)
    return db.session.scalars(domanda).first()


def controlla_permesso_di_recensire(ricetta: Ricetta, utente: Utente) -> str | None:
    """Torna il messaggio d'errore se l'utente NON puo' recensire quella
    ricetta, oppure None se puo'. Sono le regole 1 e 2 di PROGETTO.md."""
    if ricetta.utente_id == utente.id:
        return "Non puoi recensire una tua ricetta"
    if cerca_recensione(ricetta, utente) is not None:
        return "Hai già recensito questa ricetta"
    return None


def crea_recensione(campi: dict, ricetta: Ricetta, utente: Utente) -> Recensione:
    """Scrive una recensione nuova nel database e la restituisce."""
    recensione = Recensione(voto=campi["voto"], testo=campi["testo"],
                            ricetta_id=ricetta.id, utente_id=utente.id)
    db.session.add(recensione)
    db.session.commit()
    return recensione


def recensione_dell_utente(recensione_id: int, utente: Utente) -> Recensione | None:
    """La recensione, se esiste E se l'ha scritta quell'utente. Altrimenti None.

    E' la stessa idea di ricetta_dell_utente(): a chi non e' l'autore si
    risponde 404, come se non esistesse."""
    recensione = db.session.get(Recensione, recensione_id)
    if recensione is None:
        return None
    if recensione.utente_id != utente.id:
        return None
    return recensione


# ==================================================================
# LE SEGNALAZIONI
# ==================================================================
def controlla_permesso_di_segnalare(recensione: Recensione,
                                    utente: Utente) -> str | None:
    """Torna il messaggio d'errore se l'utente NON puo' segnalare quella
    recensione, oppure None se puo'. E' la regola 4 di PROGETTO.md."""
    # la recensione non sa di chi e' la ricetta: si cerca la ricetta
    ricetta = db.session.get(Ricetta, recensione.ricetta_id)
    if ricetta.utente_id != utente.id:
        return "Puoi segnalare solo le recensioni delle tue ricette"
    if recensione.stato_segnalazione == IN_ATTESA:
        return "Hai già segnalato questa recensione"
    if recensione.stato_segnalazione == RESPINTA:
        return "L'amministratore ha già respinto la segnalazione di questa recensione"
    return None


def controlla_motivo(motivo: str) -> str | None:
    """Torna il messaggio d'errore, oppure None se va tutto bene."""
    if not 5 <= len(motivo) <= 300:
        return "Il motivo deve avere da 5 a 300 caratteri"
    return None


def segnala_recensione(recensione: Recensione, motivo: str) -> None:
    """Riempie le tre colonne della segnalazione: ora la vede l'amministratore."""
    recensione.stato_segnalazione = IN_ATTESA
    recensione.motivo_segnalazione = motivo
    recensione.data_segnalazione = datetime.now()
    db.session.commit()


def recensione_segnalata(recensione_id: int) -> Recensione | None:
    """La recensione, se esiste E se e' segnalata in attesa. Altrimenti None.

    L'amministratore decide solo sulle segnalazioni in attesa (regola 8):
    non elimina recensioni qualsiasi, e non decide due volte."""
    recensione = db.session.get(Recensione, recensione_id)
    if recensione is None:
        return None
    if recensione.stato_segnalazione != IN_ATTESA:
        return None
    return recensione


# ==================================================================
# LE LISTE (preferiti e desideri)
# ==================================================================
def cerca_salvataggio(lista: str, ricetta_id: int,
                      utente: Utente) -> RicettaSalvata | None:
    """La riga che dice "questa ricetta sta in questa lista di questo
    utente", oppure None se non ce l'ha messa.

    Si cerca per tutte e tre le colonne del vincolo unico: con la lista
    diversa e' un'altra riga (le due liste sono indipendenti, regola 7)."""
    domanda = db.select(RicettaSalvata).where(
        RicettaSalvata.utente_id == utente.id,
        RicettaSalvata.ricetta_id == ricetta_id,
        RicettaSalvata.lista == lista)
    return db.session.scalars(domanda).first()


# ==================================================================
# LE API — registrazione e login (aperte a tutti)
# ==================================================================
@app.route("/api/register", methods=["POST"])
def api_register() -> tuple[Response, int]:
    dati = corpo_json()
    if dati is None:
        return jsonify({"errore": "Serve un corpo JSON"}), 400

    username = testo_pulito(dati.get("username"))
    # la password NON si pulisce: uno spazio in fondo fa parte della password
    password = dati.get("password")
    if not isinstance(password, str):
        password = ""

    errore = controlla_dati_registrazione(username, password)
    if errore is not None:
        return jsonify({"errore": errore}), 400

    utente = crea_utente(username, password)
    return jsonify({"id": utente.id, "username": utente.username}), 201


@app.route("/api/login", methods=["POST"])
def api_login() -> tuple[Response, int]:
    dati = corpo_json()
    if dati is None:
        return jsonify({"errore": "Serve un corpo JSON"}), 400

    username = testo_pulito(dati.get("username"))
    password = dati.get("password")
    if not isinstance(password, str):
        password = ""

    # Lo stesso messaggio nei due casi: chi prova a entrare non deve capire
    # se ha sbagliato lo username (che quindi non esiste) o la password
    utente = cerca_utente(username)
    if utente is None:
        return jsonify({"errore": "Username o password errati"}), 401
    if not utente.controlla_password(password):
        return jsonify({"errore": "Username o password errati"}), 401

    # Questa riga e' il login: al posto del cookie di sessione del
    # laboratorio, un token che Angular allega a ogni richiesta.
    # Username e ruolo servono ad Angular per la navbar e per la pagina admin;
    # i servizi invece il ruolo lo rileggono sempre dal database.
    return jsonify({
        "token": crea_token(utente.id),
        "username": utente.username,
        "ruolo": utente.ruolo,
    }), 200

# Niente /api/logout: il token non sta in una sessione del server, quindi
# "uscire" vuol dire che Angular lo butta via. Scade comunque da solo.


# ==================================================================
# LE API — le ricette (solo per chi e' entrato)
# L'ordine dei decoratori conta: prima @app.route registra la rotta, poi
# @login_richiesto la protegge. Si leggono dal basso verso l'alto.
# ==================================================================
@app.route("/api/ricette", methods=["POST"])
@login_richiesto
def api_nuova_ricetta(utente: Utente) -> tuple[Response, int]:
    dati = corpo_json()
    if dati is None:
        return jsonify({"errore": "Serve un corpo JSON"}), 400

    campi = leggi_dati_ricetta(dati)
    errore = controlla_dati_ricetta(campi)
    if errore is not None:
        return jsonify({"errore": errore}), 400

    ricetta = crea_ricetta(campi, utente)
    # Rispondiamo solo con l'id: la ricetta completa la legge Angular da
    # FastAPI. Le letture sono sue, anche quella di una ricetta appena scritta.
    return jsonify({"id": ricetta.id}), 201


@app.route("/api/ricette/<int:ricetta_id>", methods=["PUT"])
@login_richiesto
def api_modifica_ricetta(utente: Utente, ricetta_id: int) -> tuple[Response, int]:
    ricetta = ricetta_dell_utente(ricetta_id, utente)
    if ricetta is None:
        return jsonify({"errore": "Ricetta non trovata"}), 404

    dati = corpo_json()
    if dati is None:
        return jsonify({"errore": "Serve un corpo JSON"}), 400

    campi = leggi_dati_ricetta(dati)
    errore = controlla_dati_ricetta(campi)
    if errore is not None:
        return jsonify({"errore": errore}), 400

    aggiorna_ricetta(ricetta, campi)
    return jsonify({"id": ricetta.id}), 200


@app.route("/api/ricette/<int:ricetta_id>", methods=["DELETE"])
@login_richiesto
def api_elimina_ricetta(utente: Utente, ricetta_id: int) -> tuple[Response, int]:
    ricetta = ricetta_dell_utente(ricetta_id, utente)
    if ricetta is None:
        return jsonify({"errore": "Ricetta non trovata"}), 404

    # con la ricetta se ne vanno anche ingredienti, recensioni e salvataggi
    # nelle liste: e' il cascade delle relationship in models.py
    db.session.delete(ricetta)
    db.session.commit()
    return jsonify({"eliminata": ricetta_id}), 200


# ==================================================================
# LE API — le recensioni (solo per chi e' entrato)
# Le recensioni non si modificano (regola 3): niente PUT.
# ==================================================================
@app.route("/api/ricette/<int:ricetta_id>/recensioni", methods=["POST"])
@login_richiesto
def api_nuova_recensione(utente: Utente, ricetta_id: int) -> tuple[Response, int]:
    # qui la ricetta puo' essere di chiunque: si cerca e basta
    ricetta = db.session.get(Ricetta, ricetta_id)
    if ricetta is None:
        return jsonify({"errore": "Ricetta non trovata"}), 404

    errore = controlla_permesso_di_recensire(ricetta, utente)
    if errore is not None:
        return jsonify({"errore": errore}), 400

    dati = corpo_json()
    if dati is None:
        return jsonify({"errore": "Serve un corpo JSON"}), 400

    campi = leggi_dati_recensione(dati)
    errore = controlla_dati_recensione(campi)
    if errore is not None:
        return jsonify({"errore": errore}), 400

    recensione = crea_recensione(campi, ricetta, utente)
    return jsonify({"id": recensione.id}), 201


@app.route("/api/recensioni/<int:recensione_id>", methods=["DELETE"])
@login_richiesto
def api_elimina_recensione(utente: Utente, recensione_id: int) -> tuple[Response, int]:
    recensione = recensione_dell_utente(recensione_id, utente)
    if recensione is None:
        return jsonify({"errore": "Recensione non trovata"}), 404

    db.session.delete(recensione)
    db.session.commit()
    return jsonify({"eliminata": recensione_id}), 200


@app.route("/api/recensioni/<int:recensione_id>/segnala", methods=["POST"])
@login_richiesto
def api_segnala_recensione(utente: Utente, recensione_id: int) -> tuple[Response, int]:
    # le recensioni sono pubbliche: qui un 404 vuol dire solo "non c'e'"
    recensione = db.session.get(Recensione, recensione_id)
    if recensione is None:
        return jsonify({"errore": "Recensione non trovata"}), 404

    errore = controlla_permesso_di_segnalare(recensione, utente)
    if errore is not None:
        return jsonify({"errore": errore}), 400

    dati = corpo_json()
    if dati is None:
        return jsonify({"errore": "Serve un corpo JSON"}), 400

    # dal JSON solo il motivo: la recensione sta nell'indirizzo, chi segnala
    # nel token, lo stato e la data li decide il server
    motivo = testo_pulito(dati.get("motivo"))
    errore = controlla_motivo(motivo)
    if errore is not None:
        return jsonify({"errore": errore}), 400

    segnala_recensione(recensione, motivo)
    return jsonify({"segnalata": recensione_id}), 200


# ==================================================================
# LE API — l'amministratore
# @solo_amministratori: 401 a chi non e' entrato, 403 a chi non e'
# l'amministratore. Le segnalazioni da leggere le da' FastAPI.
# ==================================================================
@app.route("/api/admin/recensioni/<int:recensione_id>", methods=["DELETE"])
@solo_amministratori
def api_admin_elimina_recensione(utente: Utente,
                                 recensione_id: int) -> tuple[Response, int]:
    recensione = recensione_segnalata(recensione_id)
    if recensione is None:
        return jsonify({"errore": "Segnalazione non trovata"}), 404

    # l'amministratore da' ragione all'autore della ricetta: la recensione se
    # ne va, e con lei la media della ricetta cambia da sola
    db.session.delete(recensione)
    db.session.commit()
    return jsonify({"eliminata": recensione_id}), 200


@app.route("/api/admin/recensioni/<int:recensione_id>/respingi", methods=["POST"])
@solo_amministratori
def api_admin_respingi_segnalazione(utente: Utente,
                                    recensione_id: int) -> tuple[Response, int]:
    recensione = recensione_segnalata(recensione_id)
    if recensione is None:
        return jsonify({"errore": "Segnalazione non trovata"}), 404

    # la recensione resta; lo stato "respinta" impedisce di segnalarla di
    # nuovo (regola 4). Il motivo resta scritto, per memoria
    recensione.stato_segnalazione = RESPINTA
    db.session.commit()
    return jsonify({"respinta": recensione_id}), 200


# ==================================================================
# LE API — le liste (solo per chi e' entrato)
# La lista arriva dall'indirizzo come testo qualsiasi: /api/liste/pippo/3
# e' una richiesta valida per Flask, quindi il nome si controlla a mano.
# Una lista che non esiste e' un 404, come una ricetta che non esiste.
# Nessun corpo JSON: tutto quello che serve sta nell'indirizzo e nel token.
# ==================================================================
@app.route("/api/liste/<lista>/<int:ricetta_id>", methods=["POST"])
@login_richiesto
def api_aggiungi_alla_lista(utente: Utente, lista: str,
                            ricetta_id: int) -> tuple[Response, int]:
    if lista not in LISTE:
        return jsonify({"errore": "Lista non trovata"}), 404
    # qualunque ricetta, anche una propria: si salva quello che si vuole
    if db.session.get(Ricetta, ricetta_id) is None:
        return jsonify({"errore": "Ricetta non trovata"}), 404
    if cerca_salvataggio(lista, ricetta_id, utente) is not None:
        return jsonify({"errore": f"La ricetta è già nei {lista}"}), 400

    salvataggio = RicettaSalvata(utente_id=utente.id, ricetta_id=ricetta_id,
                                 lista=lista)
    db.session.add(salvataggio)
    db.session.commit()
    return jsonify({"lista": lista, "ricetta_id": ricetta_id}), 201


@app.route("/api/liste/<lista>/<int:ricetta_id>", methods=["DELETE"])
@login_richiesto
def api_togli_dalla_lista(utente: Utente, lista: str,
                          ricetta_id: int) -> tuple[Response, int]:
    if lista not in LISTE:
        return jsonify({"errore": "Lista non trovata"}), 404
    # si cerca solo nelle liste di chi e' entrato: quelle degli altri, per
    # lui, non esistono
    salvataggio = cerca_salvataggio(lista, ricetta_id, utente)
    if salvataggio is None:
        return jsonify({"errore": f"La ricetta non è nei {lista}"}), 404

    db.session.delete(salvataggio)
    db.session.commit()
    return jsonify({"lista": lista, "tolta": ricetta_id}), 200


# si avvia con: uv run python app.py
if __name__ == "__main__":
    # niente host="0.0.0.0": risponde solo a questo PC, non alla rete
    app.run(port=5000, debug=True)
