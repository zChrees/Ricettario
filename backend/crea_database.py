"""Scrive crea_database.sql: il database MySQL del ricettario e i suoi due utenti.

Le password non si possono scrivere a mano in un file .sql che va su git:
questo programma le prende da segreti.py e scrive il file .sql al momento.
Il file .sql che ne esce e' nel .gitignore.

Si usa UNA VOLTA per PC, dalla cartella backend:

    uv run python crea_database.py
    & "C:\\Program Files\\MySQL\\MySQL Server 8.4\\bin\\mysql.exe" -u root -p -e "source crea_database.sql"

(il secondo comando chiede la password di root). Le tabelle NON si creano qui:
le crea Flask all'avvio, leggendo models.py.
"""
import os

from impostazioni import (CARTELLA, NOME_DATABASE, PASSWORD_FASTAPI,
                          PASSWORD_FLASK, UTENTE_FASTAPI, UTENTE_FLASK)

MODELLO = """-- ===================================================================
--  SCRITTO DA crea_database.py: non modificarlo e non metterlo su git.
--  Contiene le password di segreti.py.
-- ===================================================================

-- utf8mb4: l'UTF-8 completo, con gli accenti e le emoji
CREATE DATABASE IF NOT EXISTS {database} CHARACTER SET utf8mb4;

-- ---- L'UTENTE DI FLASK: scrive ------------------------------------
-- Tutti i permessi, ma SOLO sul database del ricettario: non sugli altri.
CREATE USER IF NOT EXISTS '{utente_flask}'@'localhost'
    IDENTIFIED BY '{password_flask}';
GRANT ALL PRIVILEGES ON {database}.* TO '{utente_flask}'@'localhost';

-- ---- L'UTENTE DI FASTAPI: legge e basta ---------------------------
-- Il principio del privilegio minimo: a chi legge si da' solo SELECT.
-- Se il servizio FastAPI venisse bucato, non potrebbe cancellare niente.
CREATE USER IF NOT EXISTS '{utente_fastapi}'@'localhost'
    IDENTIFIED BY '{password_fastapi}';
GRANT SELECT ON {database}.* TO '{utente_fastapi}'@'localhost';
"""


def controlla_password(nome: str, password: str) -> None:
    """Si ferma se la password e' ancora quella del modello o contiene un apice.

    L'apice ' chiuderebbe la stringa SQL a meta': meglio un errore chiaro."""
    if password == "cambiami":
        raise SystemExit(f"{nome} in segreti.py vale ancora 'cambiami': scegli una password vera.")
    if "'" in password:
        raise SystemExit(f"{nome} in segreti.py non puo' contenere l'apice '.")


def main() -> None:
    controlla_password("PASSWORD_FLASK", PASSWORD_FLASK)
    controlla_password("PASSWORD_FASTAPI", PASSWORD_FASTAPI)

    testo = MODELLO.format(
        database=NOME_DATABASE,
        utente_flask=UTENTE_FLASK,
        password_flask=PASSWORD_FLASK,
        utente_fastapi=UTENTE_FASTAPI,
        password_fastapi=PASSWORD_FASTAPI,
    )
    percorso = os.path.join(CARTELLA, "crea_database.sql")
    # newline="\r\n": fine riga di Windows, come tutti i file del progetto
    with open(percorso, "w", encoding="utf-8", newline="\r\n") as file:
        file.write(testo)
    print(f"Scritto {percorso}. Ora lancia mysql come spiegato in cima a crea_database.py.")


if __name__ == "__main__":
    main()
