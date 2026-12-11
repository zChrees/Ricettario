"""La connessione al database, per FastAPI.

Flask-SQLAlchemy faceva questo lavoro di nascosto: creava il motore,
apriva una sessione per ogni richiesta e la chiudeva alla fine.
Fuori da Flask lo scriviamo noi (e' il database.py della lezione del prof).
"""
from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from impostazioni import (DATABASE, PASSWORD_FASTAPI, UTENTE_FASTAPI,
                          indirizzo_database)

# Con SQLite, FastAPI puo' aprire la connessione in un thread e chiuderla in
# un altro: SQLite di suo lo vieta, e questa opzione glielo permette.
# Con MySQL non serve niente.
opzioni = {}
if DATABASE == "sqlite":
    opzioni = {"check_same_thread": False}

# IL MOTORE: sa come parlare con il database. Se ne crea UNO SOLO,
# all'avvio, e si tiene da parte un gruppetto di connessioni da riusare.
# Entra con l'utente di FastAPI, quello che puo' solo leggere.
motore = create_engine(indirizzo_database(UTENTE_FASTAPI, PASSWORD_FASTAPI),
                       connect_args=opzioni)


def prendi_sessione() -> Iterator[Session]:
    """La DIPENDENZA di FastAPI: apre una sessione prima della rotta e la
    chiude dopo, anche se la rotta va in errore.

    Il 'yield' e' la riga di mezzo: quello che sta sopra succede prima
    della rotta, quello che sta sotto succede dopo. Il 'finally' serve
    perche' la chiusura deve avvenire comunque."""
    sessione = Session(motore)
    try:
        yield sessione
    finally:
        sessione.close()
