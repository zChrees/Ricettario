"""Le tabelle del ricettario.

Le usano tutti e due i servizi: Flask per scrivere, FastAPI per leggere.
Una classe = una tabella, una colonna = un attributo, come nel laboratorio.
"""
from datetime import datetime

from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import check_password_hash, generate_password_hash

db = SQLAlchemy()

# Le uniche difficolta' ammesse. Le controlla Flask quando arriva una
# ricetta; FastAPI le riscrive nel suo filtro di ricerca.
DIFFICOLTA = ("facile", "media", "difficile")

# Le uniche unita' di misura ammesse per un ingrediente. In piu' c'e' "nessuna
# unita'" (None nel database, null nel JSON): "2 uova", "3 pomodori".
# Con "q.b." (quanto basta) la quantita' non si scrive: "sale q.b.".
UNITA = ("g", "kg", "ml", "l", "cucchiai", "cucchiaini", "spicchi", "fette",
         "pizzico", "q.b.")


class Utente(db.Model):
    __tablename__ = "utenti"
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(40), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    # "utente" oppure "amministratore". Dal sito ci si registra solo come
    # "utente": l'amministratore lo crea carica_dati.py
    ruolo = db.Column(db.String(20), nullable=False, default="utente")

    def imposta_password(self, password: str) -> None:
        # salva l'hash, mai la password. La chiama crea_utente() in app.py
        self.password_hash = generate_password_hash(password)

    def controlla_password(self, password: str) -> bool:
        # rifa' l'hash e lo confronta. La chiama api_login() in app.py
        return check_password_hash(self.password_hash, password)


class Categoria(db.Model):
    __tablename__ = "categorie"
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(40), unique=True, nullable=False)


class Ricetta(db.Model):
    __tablename__ = "ricette"
    id = db.Column(db.Integer, primary_key=True)
    titolo = db.Column(db.String(120), nullable=False)
    # Text e non String: un testo lungo, senza un massimo fissato dal database
    procedimento = db.Column(db.Text, nullable=False)
    minuti = db.Column(db.Integer, nullable=False)
    difficolta = db.Column(db.String(10), nullable=False)
    # ATTENZIONE: e' l'INDIRIZZO di una foto, non la foto
    immagine = db.Column(db.String(300), nullable=True)
    # se non la scriviamo, la data la mette Python al momento
    data = db.Column(db.DateTime, nullable=False, default=datetime.now)
    # LE CHIAVI ESTERNE: dentro va il nome della TABELLA
    categoria_id = db.Column(db.Integer, db.ForeignKey("categorie.id"),
                             nullable=False)
    utente_id = db.Column(db.Integer, db.ForeignKey("utenti.id"),
                          nullable=False)
    # LE SCORCIATOIE: dentro va il nome della CLASSE.
    # ricetta.categoria.nome, ricetta.autore.username
    categoria = db.relationship("Categoria")
    autore = db.relationship("Utente")
    # UNO A MOLTI: una ricetta ha tanti ingredienti, ognuno nella sua riga
    # della tabella ingredienti. ricetta.ingredienti e' una lista.
    #   order_by     li restituisce nell'ordine in cui li ha scritti l'autore
    #   cascade      "all": quando si salva la ricetta si salvano anche loro;
    #                "delete-orphan": un ingrediente tolto dalla lista (o la
    #                ricetta eliminata) sparisce anche dal database
    ingredienti = db.relationship("Ingrediente", order_by="Ingrediente.posizione",
                                  cascade="all, delete-orphan")


class Ingrediente(db.Model):
    __tablename__ = "ingredienti"
    id = db.Column(db.Integer, primary_key=True)
    ricetta_id = db.Column(db.Integer, db.ForeignKey("ricette.id"),
                           nullable=False)
    nome = db.Column(db.String(80), nullable=False)
    # Float perche' le quantita' possono avere la virgola (0,5 l).
    # Vuota (NULL) solo con l'unita' "q.b."
    quantita = db.Column(db.Float, nullable=True)
    # una delle UNITA qui sopra, oppure NULL per "nessuna unita'"
    unita = db.Column(db.String(20), nullable=True)
    # 0, 1, 2...: l'ordine in cui l'autore li ha scritti
    posizione = db.Column(db.Integer, nullable=False)
