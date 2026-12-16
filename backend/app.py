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
from impostazioni import (ORIGINI_ANGULAR, PASSWORD_FLASK, UTENTE_FLASK,
                          indirizzo_database)
from models import (DIFFICOLTA, UNITA, Categoria, Ingrediente, Preferito,
                    Ricetta, Utente, Voto, db)

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = indirizzo_database(UTENTE_FLASK,
                                                           PASSWORD_FLASK)

# Una richiesta piu' grande di 1 MB viene rifiutata (413) prima ancora di
# leggerla: una ricetta sta in pochi KB (difesa della FALLA 1 dell'esercizio 4)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024

# CORS: Angular gira su :4200 (o su Apache, dopo la build), noi su :5000.
# Per il browser sono siti diversi, e senza questa riga butterebbe via le
# nostre risposte.
# Niente supports_credentials: il token viaggia in un'intestazione, non in un
# cookie, e non serve.
CORS(app, resources={r"/api/*": {"origins": ORIGINI_ANGULAR}})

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


def email_valida(email: str) -> bool:
    """Sembra un'email? Un controllo semplice, della stessa idea di quello di
    Angular: niente spazi, una @ sola, qualcosa prima e un punto nel dominio
    ("anna@ricettario.it" si', "anna@ricettario" e "anna.it" no).

    Che l'email esista davvero non lo puo' sapere nessun controllo: servirebbe
    mandarle un messaggio."""
    if " " in email or email.count("@") != 1:
        return False
    # split("@") con una @ sola da' sempre due pezzi: prima e dopo
    nome, dominio = email.split("@")
    if nome == "" or "." not in dominio:
        return False
    # il punto non puo' stare ai bordi del dominio: "anna@.it", "anna@ricettario."
    return not dominio.startswith(".") and not dominio.endswith(".")


def cerca_utente_per_email(email: str) -> Utente | None:
    """Cerca un utente per email. Torna l'Utente, oppure None."""
    domanda = db.select(Utente).where(Utente.email == email)
    return db.session.scalars(domanda).first()


def cerca_per_username_o_email(testo: str) -> Utente | None:
    """Per il login: il testo puo' essere lo username oppure l'email.
    Con una @ e' un'email (uno username la @ non ce l'ha: lo vieta la
    registrazione), senza e' uno username."""
    if "@" in testo:
        return cerca_utente_per_email(testo.lower())
    return cerca_utente(testo)


def controlla_dati_registrazione(username: str, email: str, password: str) -> str | None:
    """Torna il messaggio d'errore, oppure None se va tutto bene."""
    if not 3 <= len(username) <= 40:
        return "Lo username deve avere da 3 a 40 caratteri"
    # senza questa regola "anna@ricettario.it" potrebbe essere lo username di
    # uno e l'email di un altro, e il login non saprebbe chi cercare
    if "@" in username:
        return "Lo username non può contenere la @"
    if len(email) > 120 or not email_valida(email):
        return "Scrivi un'email valida, per esempio nome@esempio.it"
    if len(password) < 8:
        return "La password deve avere almeno 8 caratteri"
    if cerca_utente(username) is not None:
        return "Username già usato"
    if cerca_utente_per_email(email) is not None:
        return "Email già usata"
    return None


def crea_utente(username: str, email: str, password: str) -> Utente:
    """Scrive un utente nuovo nel database e lo restituisce."""
    utente = Utente(username=username, email=email)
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
# I VOTI
# ==================================================================
def controlla_stelle(stelle: float | None) -> str | None:
    """Torna il messaggio d'errore, oppure None se va tutto bene."""
    if stelle is None or not 0.5 <= stelle <= 5:
        return "Il voto deve essere un numero da 0,5 a 5"
    # MEZZE STELLE: 4.5 * 2 = 9.0, un intero; 4.3 * 2 = 8.6, no.
    # is_integer() dice se un float non ha niente dopo la virgola
    if not (stelle * 2).is_integer():
        return "Il voto va a mezze stelle: 3, 3,5, 4..."
    return None


def cerca_voto(ricetta_id: int, utente: Utente) -> Voto | None:
    """Il voto di quell'utente su quella ricetta, oppure None se non l'ha votata.

    Si cerca per le due colonne del vincolo unico."""
    domanda = db.select(Voto).where(Voto.ricetta_id == ricetta_id,
                                    Voto.utente_id == utente.id)
    return db.session.scalars(domanda).first()


# ==================================================================
# I PREFERITI
# ==================================================================
def cerca_preferito(ricetta_id: int, utente: Utente) -> Preferito | None:
    """La riga che dice "questa ricetta sta nei preferiti di questo utente",
    oppure None se non ce l'ha messa.

    Si cerca per le due colonne del vincolo unico, come cerca_voto()."""
    domanda = db.select(Preferito).where(Preferito.utente_id == utente.id,
                                         Preferito.ricetta_id == ricetta_id)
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
    # lower(): le email non distinguono maiuscole e minuscole
    email = testo_pulito(dati.get("email")).lower()
    # la password NON si pulisce: uno spazio in fondo fa parte della password
    password = dati.get("password")
    if not isinstance(password, str):
        password = ""

    errore = controlla_dati_registrazione(username, email, password)
    if errore is not None:
        return jsonify({"errore": errore}), 400

    utente = crea_utente(username, email, password)
    return jsonify({"id": utente.id, "username": utente.username}), 201


@app.route("/api/login", methods=["POST"])
def api_login() -> tuple[Response, int]:
    dati = corpo_json()
    if dati is None:
        return jsonify({"errore": "Serve un corpo JSON"}), 400

    # "utente": lo username oppure l'email, come preferisce chi entra
    username_o_email = testo_pulito(dati.get("utente"))
    password = dati.get("password")
    if not isinstance(password, str):
        password = ""

    # Lo stesso messaggio in tutti i casi: chi prova a entrare non deve capire
    # se ha sbagliato lo username o l'email (che quindi non esistono) o la
    # password
    utente = cerca_per_username_o_email(username_o_email)
    if utente is None:
        return jsonify({"errore": "Username, email o password errati"}), 401
    if not utente.controlla_password(password):
        return jsonify({"errore": "Username, email o password errati"}), 401

    # Questa riga e' il login: al posto del cookie di sessione del
    # laboratorio, un token che Angular allega a ogni richiesta.
    # Lo username serve ad Angular per la navbar e per sapere quali ricette
    # sono di chi e' entrato.
    return jsonify({
        "token": crea_token(utente.id),
        "username": utente.username,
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

    # con la ricetta se ne vanno anche ingredienti, voti e preferiti:
    # e' il cascade delle relationship in models.py
    db.session.delete(ricetta)
    db.session.commit()
    return jsonify({"eliminata": ricetta_id}), 200


# ==================================================================
# LE API — il voto (solo per chi e' entrato)
# Un indirizzo solo, /api/ricette/<id>/voto: "il MIO voto su quella
# ricetta". Chi sono io lo dice il token, quindi l'id del voto non serve.
# ==================================================================
@app.route("/api/ricette/<int:ricetta_id>/voto", methods=["PUT"])
@login_richiesto
def api_vota(utente: Utente, ricetta_id: int) -> tuple[Response, int]:
    """PUT e non POST: "metti il mio voto a 4,5". La prima volta il voto si
    crea, le volte dopo si sostituisce; mandata due volte, la richiesta da'
    lo stesso risultato (regole 1 e 3)."""
    # qui la ricetta puo' essere di chiunque: si cerca e basta
    ricetta = db.session.get(Ricetta, ricetta_id)
    if ricetta is None:
        return jsonify({"errore": "Ricetta non trovata"}), 404
    # regola 2: la ricetta e' pubblica, non c'e' niente da nascondere, quindi
    # un 400 con un messaggio chiaro (non un 404)
    if ricetta.utente_id == utente.id:
        return jsonify({"errore": "Non puoi votare una tua ricetta"}), 400

    dati = corpo_json()
    if dati is None:
        return jsonify({"errore": "Serve un corpo JSON"}), 400

    # dal JSON solo le stelle: la ricetta sta nell'indirizzo, chi vota nel token
    stelle = numero_oppure_none(dati.get("stelle"))
    errore = controlla_stelle(stelle)
    if errore is not None:
        return jsonify({"errore": errore}), 400

    voto = cerca_voto(ricetta_id, utente)
    if voto is None:
        voto = Voto(ricetta_id=ricetta_id, utente_id=utente.id)
        db.session.add(voto)
    voto.stelle = stelle
    voto.data = datetime.now()
    db.session.commit()
    return jsonify({"stelle": stelle}), 200


@app.route("/api/ricette/<int:ricetta_id>/voto", methods=["DELETE"])
@login_richiesto
def api_togli_voto(utente: Utente, ricetta_id: int) -> tuple[Response, int]:
    # si cerca solo il voto di chi e' entrato: quelli degli altri, per lui,
    # non esistono
    voto = cerca_voto(ricetta_id, utente)
    if voto is None:
        return jsonify({"errore": "Non hai votato questa ricetta"}), 404

    db.session.delete(voto)
    db.session.commit()
    return jsonify({"tolto": ricetta_id}), 200


# ==================================================================
# LE API — i preferiti (solo per chi e' entrato)
# Nessun corpo JSON: tutto quello che serve sta nell'indirizzo (la
# ricetta) e nel token (chi e' entrato).
# ==================================================================
@app.route("/api/preferiti/<int:ricetta_id>", methods=["POST"])
@login_richiesto
def api_aggiungi_preferito(utente: Utente, ricetta_id: int) -> tuple[Response, int]:
    # qualunque ricetta, anche una propria: si salva quello che si vuole
    if db.session.get(Ricetta, ricetta_id) is None:
        return jsonify({"errore": "Ricetta non trovata"}), 404
    if cerca_preferito(ricetta_id, utente) is not None:
        return jsonify({"errore": "La ricetta è già nei preferiti"}), 400

    preferito = Preferito(utente_id=utente.id, ricetta_id=ricetta_id)
    db.session.add(preferito)
    db.session.commit()
    return jsonify({"ricetta_id": ricetta_id}), 201


@app.route("/api/preferiti/<int:ricetta_id>", methods=["DELETE"])
@login_richiesto
def api_togli_preferito(utente: Utente, ricetta_id: int) -> tuple[Response, int]:
    # si cerca solo nei preferiti di chi e' entrato: quelli degli altri, per
    # lui, non esistono
    preferito = cerca_preferito(ricetta_id, utente)
    if preferito is None:
        return jsonify({"errore": "La ricetta non è nei preferiti"}), 404

    db.session.delete(preferito)
    db.session.commit()
    return jsonify({"tolta": ricetta_id}), 200


# si avvia con: uv run python app.py
if __name__ == "__main__":
    # niente host="0.0.0.0": risponde solo a questo PC, non alla rete
    app.run(port=5000, debug=True)
