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

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from database import prendi_sessione
from impostazioni import ORIGINE_ANGULAR
from models import Categoria, Ingrediente, Ricetta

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


# ==================================================================
# DA OGGETTO DEL DATABASE A MODELLO DI RISPOSTA
# Scritte una volta sola, usate da tutte le rotte che le servono.
# ==================================================================
def categoria_in_risposta(categoria: Categoria) -> CategoriaInRisposta:
    return CategoriaInRisposta(id=categoria.id, nome=categoria.nome)


def ricetta_in_breve(ricetta: Ricetta) -> RicettaInBreve:
    return RicettaInBreve(
        id=ricetta.id,
        titolo=ricetta.titolo,
        minuti=ricetta.minuti,
        difficolta=ricetta.difficolta,
        immagine=ricetta.immagine,
        # categoria e autore arrivano dalle relationship: sono il JOIN
        categoria=categoria_in_risposta(ricetta.categoria),
        autore=ricetta.autore.username,
    )


def ricetta_completa(ricetta: Ricetta) -> RicettaCompleta:
    # model_dump() trasforma la ricetta in breve in un dizionario, e ** lo
    # apre: cosi' i campi comuni non si riscrivono una seconda volta
    in_breve = ricetta_in_breve(ricetta).model_dump()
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
    domanda = select(Ricetta)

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
    return [ricetta_in_breve(r) for r in sessione.scalars(domanda).all()]


@app.get("/ricette/{ricetta_id}", response_model=RicettaCompleta,
         summary="Una ricetta, completa di ingredienti e procedimento")
def leggi_ricetta(ricetta_id: int,
                  sessione: Session = Depends(prendi_sessione)) -> RicettaCompleta:
    ricetta = sessione.get(Ricetta, ricetta_id)
    if ricetta is None:
        # raise, non return: HTTPException interrompe la rotta e FastAPI
        # risponde 404 con {"detail": "Ricetta non trovata"}
        raise HTTPException(status_code=404, detail="Ricetta non trovata")
    return ricetta_completa(ricetta)
