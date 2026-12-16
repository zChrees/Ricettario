"""Le impostazioni comuni ai due servizi del ricettario.

Le legge Flask (app.py) e le legge FastAPI (database.py, api_fastapi.py).
Nelle lezioni l'interruttore del database era scritto due volte, una in
app.py e una in database.py: qui sta in un posto solo, cosi' se cambia,
cambia per tutti e due.
"""
import os

# I SEGRETI (password e chiave) stanno in segreti.py, che NON va su git.
# Su un PC nuovo il file non c'e': si crea copiando segreti_esempio.py.
# Non lo creiamo da soli, apposta: con valori inventati il login e MySQL
# non funzionerebbero, e senza capire perche'.
try:
    from segreti import CHIAVE_SEGRETA, PASSWORD_FASTAPI, PASSWORD_FLASK
except ModuleNotFoundError:
    raise SystemExit("Manca backend/segreti.py: copia segreti_esempio.py in segreti.py "
                     "e scrivi le tue password (vedi README.md).")

# Cambia solo questa riga: "mysql" (il server installato sul PC) o "sqlite"
# (un file accanto a questo, niente da installare: per provare al volo)
DATABASE = "mysql"

SERVER_MYSQL = "localhost"
NOME_DATABASE = "ricettario"

# DUE UTENTI MYSQL, UNO PER SERVIZIO (li crea crea_database.py, con le
# password di segreti.py).
# Flask scrive: ha tutti i permessi, ma solo sul database del ricettario.
UTENTE_FLASK = "ricettario_flask"
# FastAPI legge soltanto: il suo utente ha solo SELECT. Se il servizio
# venisse bucato, con quell'utente non potrebbe cancellare niente.
UTENTE_FASTAPI = "ricettario_fastapi"

# CHIAVE_SEGRETA (in segreti.py) e' la chiave con cui Flask FIRMA i token e
# con cui tutti e due i servizi li VERIFICANO.

# Dopo quante ore un token scade e bisogna rifare il login
ORE_VALIDITA_TOKEN = 8

# I siti che possono chiamare le API dal browser (CORS): Angular con ng serve
# e Angular dopo la build, servito da Apache di XAMPP (giorno 9: "l'origine
# cambia"). L'origine e' protocollo + nome + porta, senza il percorso: per
# http://localhost/ricettario/ e' http://localhost
ORIGINI_ANGULAR = ["http://localhost:4200", "http://localhost"]

CARTELLA = os.path.dirname(os.path.abspath(__file__))


def indirizzo_database(utente: str, password: str) -> str:
    """L'indirizzo del database per SQLAlchemy.

    Con MySQL ogni servizio entra con il suo utente; con SQLite il file e'
    uno solo e gli utenti non esistono, quindi utente e password non servono."""
    if DATABASE == "sqlite":
        return "sqlite:///" + os.path.join(CARTELLA, "ricettario.db")

    # charset=utf8mb4: senza, gli accenti e le emoji arrivano rovinati
    return (f"mysql+pymysql://{utente}:{password}@{SERVER_MYSQL}:3306/"
            f"{NOME_DATABASE}?charset=utf8mb4")
