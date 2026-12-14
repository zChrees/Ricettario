"""Le API di lettura del ricettario, servite da FastAPI.

Gira ACCANTO a Flask, non al posto suo:

    Flask     porta 5000    registrazione, login, tutte le scritture
    FastAPI   porta 8000    tutte le letture, con la documentazione automatica

Tutti e due usano lo STESSO database, ma FastAPI ci entra con un utente
MySQL che puo' solo leggere (vedi crea_database.sql).

Si avvia con:   uv run uvicorn api_fastapi:app --reload --port 8000
La documentazione e' su:   http://localhost:8000/docs
"""
from datetime import datetime
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session

from autenticazione import id_utente_dal_token, token_dall_intestazione
from database import prendi_sessione
from impostazioni import ORIGINE_ANGULAR
from models import (IN_ATTESA, LISTE, Categoria, Ingrediente, Recensione,
                    Ricetta, RicettaSalvata, Utente)

app = FastAPI(
    title="API del ricettario",
    description="Le letture del ricettario, servite da FastAPI accanto a Flask.",
    version="1.0",
)

# CORS: come in Flask, l'unico sito che puo' leggerci dal browser e' Angular.
# Qui si leggono soltanto, quindi solo GET. "Authorization" serve perche'
# Angular allega il token a ogni richiesta, anche a quelle verso di noi.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[ORIGINE_ANGULAR],
    allow_methods=["GET"],
    allow_headers=["Authorization"],
)


# ==================================================================
# I MODELLI DI RISPOSTA
# Dicono che forma ha il JSON che ESCE. Sono un contratto con chi
# chiama (Angular), e FastAPI li usa anche per scrivere /docs.
# ==================================================================
class CategoriaInRisposta(BaseModel):
    """Cosa esce da /categorie, e la categoria dentro ogni ricetta."""
    id: int
    nome: str


class RicettaInBreve(BaseModel):
    """Una ricetta per la lista e per le card: senza ingredienti e procedimento,
    che nella lista non servono e sono la parte piu' lunga."""
    id: int
    titolo: str
    minuti: int = Field(description="Tempo di preparazione in minuti")
    difficolta: str = Field(description="facile, media o difficile")
    immagine: str | None = Field(
        default=None, description="L'indirizzo di una foto, oppure null")
    categoria: CategoriaInRisposta
    autore: str = Field(description="Lo username di chi l'ha scritta")
    media_voti: float | None = Field(
        description="La media dei voti, con un decimale; null senza recensioni")
    numero_recensioni: int


class IngredienteInRisposta(BaseModel):
    """Un ingrediente: "100 g di pasta", "2 uova", "sale q.b."."""
    nome: str
    quantita: float | None = Field(
        description="Il numero; null solo con l'unità q.b.")
    unita: str | None = Field(
        description="g, kg, ml, l, cucchiai, cucchiaini, spicchi, fette, "
                    "pizzico, q.b.; null se non c'è (2 uova)")


class RicettaCompleta(RicettaInBreve):
    """Cosa esce da /ricette/{id}: EREDITA tutti i campi di RicettaInBreve
    (e' una classe figlia, come nel modulo 4) e aggiunge i suoi."""
    ingredienti: list[IngredienteInRisposta] = Field(
        description="Nell'ordine in cui li ha scritti l'autore")
    procedimento: str
    data: datetime = Field(description="Quando e' stata scritta")


class RecensioneInRisposta(BaseModel):
    """Una recensione, come esce da /ricette/{id}/recensioni."""
    id: int
    voto: float = Field(description="Da 0.5 a 5, a mezze stelle")
    testo: str
    data: datetime
    autore: str = Field(description="Lo username di chi l'ha scritta")
    segnalazione: str | None = Field(
        description="null se nessuno l'ha segnalata, poi 'in attesa' o 'respinta'. "
                    "Il motivo no: lo vede solo l'amministratore")


class SegnalazioneInRisposta(BaseModel):
    """Una segnalazione in attesa, come la vede l'amministratore: la
    recensione intera (lo stesso modello di sopra, messo DENTRO questo) e in
    piu' di che ricetta e', chi l'ha segnalata e perche'."""
    recensione: RecensioneInRisposta
    ricetta_id: int
    ricetta_titolo: str
    segnalata_da: str = Field(description="Lo username dell'autore della ricetta")
    motivo: str
    data_segnalazione: datetime


class LeTueListe(BaseModel):
    """Cosa esce da /liste: solo gli id, divisi per lista. Bastano ad Angular
    per sapere quali bottoni accendere, senza scaricare le ricette."""
    preferiti: list[int] = Field(description="Gli id delle ricette nei preferiti")
    desideri: list[int] = Field(description="Gli id delle ricette nei desideri")


# ==================================================================
# CHI E' ENTRATO: LA DIPENDENZA DEL LOGIN
# ==================================================================
def utente_corrente(authorization: str | None = Header(None),
                    sessione: Session = Depends(prendi_sessione)) -> Utente:
    """La DIPENDENZA delle letture protette, come nella lezione: chi la mette
    nella firma riceve l'utente gia' trovato, oppure la rotta non parte
    nemmeno e FastAPI risponde 401.

    Header(None): il parametro si chiama come l'intestazione, Authorization
    (FastAPI non guarda maiuscole e minuscole), e se manca vale None.
    Il token si controlla con le stesse funzioni di Flask (autenticazione.py):
    stessa chiave, stesso risultato.

    E' una dipendenza che dipende da un'altra (prendi_sessione): FastAPI
    apre la sessione una volta sola e la da' sia a lei sia alla rotta."""
    token = token_dall_intestazione(authorization)
    if token is None:
        raise HTTPException(status_code=401, detail="Devi fare il login")

    utente_id = id_utente_dal_token(token)
    if utente_id is None:
        raise HTTPException(status_code=401, detail="Il login è scaduto o non vale")

    # il token e' buono, ma l'utente potrebbe essere stato cancellato dopo
    utente = sessione.get(Utente, utente_id)
    if utente is None:
        raise HTTPException(status_code=401, detail="Devi fare il login")
    return utente


def solo_amministratori(utente: Utente = Depends(utente_corrente)) -> Utente:
    """La CATENA della lezione: questa dipendenza dipende da utente_corrente.
    Se non c'e' il login si ferma prima (401); se c'e' ma non e'
    l'amministratore, si ferma qui (403)."""
    if utente.ruolo != "amministratore":
        raise HTTPException(status_code=403, detail="Solo per l'amministratore")
    return utente


# ==================================================================
# LA MEDIA DEI VOTI, CALCOLATA DAL DATABASE
# ==================================================================
def ricette_con_i_voti() -> Select:
    """La domanda di partenza per leggere le ricette: ogni riga che esce e'
    (ricetta, media dei voti, numero di recensioni).

    In SQL sarebbe, piu' o meno:

        SELECT ricette.*, voti.media, voti.numero
        FROM ricette LEFT JOIN (
            SELECT ricetta_id, AVG(voto) AS media, COUNT(id) AS numero
            FROM recensioni GROUP BY ricetta_id
        ) AS voti ON voti.ricetta_id = ricette.id

    La domanda di dentro (la SUBQUERY) raggruppa le recensioni per ricetta e
    calcola media e conteggio: una riga per ogni ricetta recensita.
    Il LEFT JOIN (outerjoin) attacca quella riga alla sua ricetta, e tiene
    ANCHE le ricette senza recensioni: per loro media e numero sono NULL.
    Con un join normale quelle ricette sparirebbero dalla ricerca.

    Si poteva fare in Python, con una query per ogni ricetta: con 50 ricette
    sarebbero 50 domande in piu' al database invece di nessuna."""
    voti = (select(Recensione.ricetta_id,
                   func.avg(Recensione.voto).label("media"),
                   func.count(Recensione.id).label("numero"))
            .group_by(Recensione.ricetta_id)
            .subquery())
    return (select(Ricetta, voti.c.media, voti.c.numero)
            .outerjoin(voti, voti.c.ricetta_id == Ricetta.id))


# ==================================================================
# DA OGGETTO DEL DATABASE A MODELLO DI RISPOSTA
# Scritte una volta sola, usate da tutte le rotte che le servono.
# ==================================================================
def categoria_in_risposta(categoria: Categoria) -> CategoriaInRisposta:
    return CategoriaInRisposta(id=categoria.id, nome=categoria.nome)


def ricetta_in_breve(ricetta: Ricetta, media: float | None,
                     numero: int | None) -> RicettaInBreve:
    """media e numero sono le due colonne in piu' di ricette_con_i_voti():
    per una ricetta senza recensioni arrivano tutti e due None."""
    if media is not None:
        # 3.6666... diventa 3.7: piu' decimali non servono a nessuno
        media = round(media, 1)
    if numero is None:
        numero = 0

    return RicettaInBreve(
        id=ricetta.id,
        titolo=ricetta.titolo,
        minuti=ricetta.minuti,
        difficolta=ricetta.difficolta,
        immagine=ricetta.immagine,
        # categoria e autore arrivano dalle relationship: sono il JOIN
        categoria=categoria_in_risposta(ricetta.categoria),
        autore=ricetta.autore.username,
        media_voti=media,
        numero_recensioni=numero,
    )


def ricetta_completa(ricetta: Ricetta, media: float | None,
                     numero: int | None) -> RicettaCompleta:
    # model_dump() trasforma la ricetta in breve in un dizionario, e ** lo
    # apre: cosi' i campi comuni non si riscrivono una seconda volta
    in_breve = ricetta_in_breve(ricetta, media, numero).model_dump()
    return RicettaCompleta(
        **in_breve,
        # ricetta.ingredienti e' gia' una lista, in ordine di posizione
        # (l'order_by della relationship in models.py)
        ingredienti=[IngredienteInRisposta(nome=i.nome, quantita=i.quantita,
                                           unita=i.unita)
                     for i in ricetta.ingredienti],
        procedimento=ricetta.procedimento,
        data=ricetta.data,
    )


def recensione_in_risposta(recensione: Recensione) -> RecensioneInRisposta:
    return RecensioneInRisposta(
        id=recensione.id,
        voto=recensione.voto,
        testo=recensione.testo,
        data=recensione.data,
        autore=recensione.autore.username,
        segnalazione=recensione.stato_segnalazione,
    )


# ==================================================================
# LE API — aperte a tutti
# ==================================================================
@app.get("/", summary="Dice solo che il servizio risponde")
def benvenuto() -> dict:
    return {"servizio": "API del ricettario",
            "documentazione": "http://localhost:8000/docs"}


@app.get("/categorie", response_model=list[CategoriaInRisposta],
         summary="Tutte le categorie")
def elenco_categorie(
        sessione: Session = Depends(prendi_sessione)) -> list[CategoriaInRisposta]:
    domanda = select(Categoria).order_by(Categoria.id)
    return [categoria_in_risposta(c) for c in sessione.scalars(domanda).all()]


# ATTENZIONE all'ordine: /ricette/cerca va scritta PRIMA di /ricette/{ricetta_id},
# perche' le rotte si provano dall'alto. Al contrario, "cerca" verrebbe preso
# per un id (e sarebbe un 422: non e' un numero). E' la stessa regola di
# 'ricette/nuova' prima di 'ricette/:id' in Angular (giorno 8).
@app.get("/ricette/cerca", response_model=list[RicettaInBreve],
         summary="Cerca le ricette, con i filtri che si vogliono")
def cerca_ricette(
        testo: str | None = Query(None, min_length=2, max_length=60,
                                  description="Parola nel titolo o negli ingredienti"),
        categoria_id: int | None = Query(None, ge=1,
                                         description="Solo questa categoria"),
        # Literal: accetta SOLO queste tre parole, le altre sono un 422.
        # Sono le stesse di DIFFICOLTA in models.py
        difficolta: Literal["facile", "media", "difficile"] | None = Query(
            None, description="Solo questa difficoltà"),
        minuti_max: int | None = Query(None, ge=1, le=1440,
                                       description="Pronte in al massimo questi minuti"),
        limite: int = Query(50, ge=1, le=100, description="Quante al massimo"),
        sessione: Session = Depends(prendi_sessione)) -> list[RicettaInBreve]:
    """Tutti i filtri sono FACOLTATIVI e tutti CONTROLLATI.

    Non c'e' una riga di if per validarli: i limiti stanno scritti nella
    firma, e FastAPI risponde 422 da solo quando non tornano. Gli if qui sotto
    servono solo ad aggiungere un filtro quando e' arrivato.

    Senza nessun filtro restituisce le ricette piu' recenti."""
    # i filtri qui sotto si aggiungono alla domanda come prima: la media dei
    # voti viaggia accanto a ogni ricetta, i where non la toccano
    domanda = ricette_con_i_voti()

    if testo is not None:
        # contains() e' il LIKE '%testo%' del laboratorio; autoescape=True
        # tratta i % e i _ scritti dall'utente come lettere normali.
        # or_: basta che il testo sia nel titolo OPPURE nel nome di un
        # ingrediente. any(): "almeno uno dei suoi ingredienti" (in SQL e'
        # un EXISTS, una domanda dentro la domanda)
        domanda = domanda.where(or_(
            Ricetta.titolo.contains(testo, autoescape=True),
            Ricetta.ingredienti.any(
                Ingrediente.nome.contains(testo, autoescape=True))))
    if categoria_id is not None:
        domanda = domanda.where(Ricetta.categoria_id == categoria_id)
    if difficolta is not None:
        domanda = domanda.where(Ricetta.difficolta == difficolta)
    if minuti_max is not None:
        domanda = domanda.where(Ricetta.minuti <= minuti_max)

    # Dalla piu' recente. L'id e' il secondo criterio: MySQL salva la data
    # senza le frazioni di secondo, e due ricette dello stesso secondo
    # uscirebbero in ordine casuale (come la key con la tupla del modulo 3)
    domanda = domanda.order_by(Ricetta.data.desc(), Ricetta.id.desc())
    domanda = domanda.limit(limite)
    # execute() e non scalars(): ogni riga ha TRE colonne (ricetta, media,
    # numero), e scalars() terrebbe solo la prima. Le tre si spacchettano
    # nel for, come una tupla
    righe = sessione.execute(domanda).all()
    return [ricetta_in_breve(ricetta, media, numero)
            for ricetta, media, numero in righe]


@app.get("/ricette/{ricetta_id}", response_model=RicettaCompleta,
         summary="Una ricetta, completa di ingredienti e procedimento")
def leggi_ricetta(ricetta_id: int,
                  sessione: Session = Depends(prendi_sessione)) -> RicettaCompleta:
    domanda = ricette_con_i_voti().where(Ricetta.id == ricetta_id)
    riga = sessione.execute(domanda).first()
    if riga is None:
        # raise, non return: HTTPException interrompe la rotta e FastAPI
        # risponde 404 con {"detail": "Ricetta non trovata"}
        raise HTTPException(status_code=404, detail="Ricetta non trovata")

    ricetta, media, numero = riga
    return ricetta_completa(ricetta, media, numero)


@app.get("/ricette/{ricetta_id}/recensioni",
         response_model=list[RecensioneInRisposta],
         summary="Le recensioni di una ricetta, dalla piu' recente")
def recensioni_della_ricetta(
        ricetta_id: int,
        sessione: Session = Depends(prendi_sessione)) -> list[RecensioneInRisposta]:
    # una ricetta che non esiste e' un 404, non una lista vuota: "nessuna
    # recensione" e "nessuna ricetta" sono due cose diverse
    if sessione.get(Ricetta, ricetta_id) is None:
        raise HTTPException(status_code=404, detail="Ricetta non trovata")

    domanda = (select(Recensione)
               .where(Recensione.ricetta_id == ricetta_id)
               .order_by(Recensione.data.desc(), Recensione.id.desc()))
    return [recensione_in_risposta(r) for r in sessione.scalars(domanda).all()]


# ==================================================================
# LE API — solo per chi e' entrato
# Depends(utente_corrente) nella firma: senza un token valido la rotta non
# parte e la risposta e' 401. E ognuno legge solo le SUE liste: l'utente
# arriva dal token, non dall'indirizzo, quindi non si puo' chiedere la
# lista di un altro.
# ==================================================================
@app.get("/liste", response_model=LeTueListe,
         summary="Gli id delle ricette nelle tue liste")
def le_tue_liste(utente: Utente = Depends(utente_corrente),
                 sessione: Session = Depends(prendi_sessione)) -> LeTueListe:
    domanda = (select(RicettaSalvata.lista, RicettaSalvata.ricetta_id)
               .where(RicettaSalvata.utente_id == utente.id)
               .order_by(RicettaSalvata.id))
    # si parte con tutte le liste vuote, cosi' una lista senza ricette esce
    # come [] e non manca: {"preferiti": [], "desideri": []}
    liste = {nome: [] for nome in LISTE}
    for lista, ricetta_id in sessione.execute(domanda).all():
        liste[lista].append(ricetta_id)
    # ** apre il dizionario: e' come scrivere preferiti=..., desideri=...
    return LeTueListe(**liste)


@app.get("/liste/{lista}", response_model=list[RicettaInBreve],
         summary="Le ricette di una tua lista, dall'ultima salvata")
def ricette_della_lista(
        # Literal anche qui: /liste/pippo e' un 422 senza scrivere un if.
        # Sono le stesse parole di LISTE in models.py
        lista: Literal["preferiti", "desideri"],
        utente: Utente = Depends(utente_corrente),
        sessione: Session = Depends(prendi_sessione)) -> list[RicettaInBreve]:
    # La stessa domanda della ricerca (con la media dei voti), con in piu' un
    # JOIN normale (non LEFT) con ricette_salvate: restano solo le ricette che
    # hanno una riga in quella lista di quell'utente
    domanda = (ricette_con_i_voti()
               .join(RicettaSalvata, RicettaSalvata.ricetta_id == Ricetta.id)
               .where(RicettaSalvata.utente_id == utente.id,
                      RicettaSalvata.lista == lista)
               .order_by(RicettaSalvata.data.desc(), RicettaSalvata.id.desc()))
    righe = sessione.execute(domanda).all()
    return [ricetta_in_breve(ricetta, media, numero)
            for ricetta, media, numero in righe]


# ==================================================================
# LE API — solo per l'amministratore
# ==================================================================
@app.get("/admin/segnalazioni", response_model=list[SegnalazioneInRisposta],
         summary="Le segnalazioni in attesa, dalla piu' vecchia")
def segnalazioni_in_attesa(
        amministratore: Utente = Depends(solo_amministratori),
        sessione: Session = Depends(prendi_sessione)) -> list[SegnalazioneInRisposta]:
    # amministratore non si usa nella rotta: sta nella firma solo perche'
    # la dipendenza faccia il suo controllo (401 o 403) prima di partire.
    #
    # Ogni riga e' (recensione, ricetta): il JOIN attacca a ogni recensione
    # la sua ricetta, che serve per il titolo e per sapere chi ha segnalato
    # (l'autore della ricetta, regola 4).
    # Dalla piu' vecchia: chi aspetta da piu' tempo passa per primo
    domanda = (select(Recensione, Ricetta)
               .join(Ricetta, Ricetta.id == Recensione.ricetta_id)
               .where(Recensione.stato_segnalazione == IN_ATTESA)
               .order_by(Recensione.data_segnalazione, Recensione.id))
    return [SegnalazioneInRisposta(
                recensione=recensione_in_risposta(recensione),
                ricetta_id=ricetta.id,
                ricetta_titolo=ricetta.titolo,
                segnalata_da=ricetta.autore.username,
                motivo=recensione.motivo_segnalazione,
                data_segnalazione=recensione.data_segnalazione)
            for recensione, ricetta in sessione.execute(domanda).all()]
