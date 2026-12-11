"""I token di accesso (JWT), comuni ai due servizi.

Flask CREA il token quando l'utente fa il login. Angular lo allega a ogni
richiesta, nell'intestazione:

    Authorization: Bearer eyJhbGciOi...

Flask e FastAPI lo VERIFICANO ognuno per conto suo, con la stessa chiave:
per sapere chi e' l'utente non hanno bisogno di chiamarsi.

Un JWT e' un testo in tre pezzi separati da punti: l'intestazione, il
contenuto (chi sei, quando scade) e la FIRMA. Il contenuto si legge senza
chiave, quindi dentro non va mai niente di segreto. La firma invece si puo'
fare solo con la chiave: se qualcuno cambia anche una lettera del contenuto
(per esempio il proprio id), la firma non torna piu' e il token e' rifiutato.
"""
from datetime import datetime, timedelta, timezone

import jwt

from impostazioni import CHIAVE_SEGRETA, ORE_VALIDITA_TOKEN

# L'algoritmo della firma: HS256 usa una chiave sola, per firmare e per
# verificare. Va bene perche' i due servizi sono nostri e la chiave la
# conoscono solo loro.
ALGORITMO = "HS256"


def crea_token(utente_id: int) -> str:
    """Il token per un utente appena entrato. Lo chiama api_login() in app.py."""
    scadenza = datetime.now(timezone.utc) + timedelta(hours=ORE_VALIDITA_TOKEN)
    contenuto = {
        # "sub" (subject, di chi parla il token) e "exp" (expiration, la
        # scadenza) sono nomi fissati dallo standard: PyJWT controlla "exp" da
        # solo. "sub" deve essere un testo, per questo str().
        "sub": str(utente_id),
        "exp": scadenza,
    }
    return jwt.encode(contenuto, CHIAVE_SEGRETA, algorithm=ALGORITMO)


def id_utente_dal_token(token: str) -> int | None:
    """L'id dell'utente scritto nel token, oppure None se il token non vale.

    Non vale se e' scaduto, se la firma non torna (qualcuno l'ha toccato) o se
    non e' proprio un token. Il ruolo NON lo leggiamo da qui: lo legge chi
    chiama, dal database, cosi' un amministratore declassato smette subito di
    esserlo, senza aspettare che il suo token scada."""
    try:
        contenuto = jwt.decode(token, CHIAVE_SEGRETA, algorithms=[ALGORITMO])
    except jwt.InvalidTokenError:
        # InvalidTokenError raccoglie tutti i casi: scaduto, firma
        # sbagliata, testo che non e' un token
        return None
    return int(contenuto["sub"])


def token_dall_intestazione(intestazione: str | None) -> str | None:
    """Da "Bearer eyJhbGciOi..." tira fuori solo il token.

    Torna None se l'intestazione manca o non comincia con "Bearer "."""
    if intestazione is None:
        return None
    if not intestazione.startswith("Bearer "):
        return None
    return intestazione.removeprefix("Bearer ")
