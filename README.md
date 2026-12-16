# Ricettario

Un ricettario web: chiunque cerca e legge le ricette; chi è registrato scrive le sue (e le modifica o le
elimina), vota quelle degli altri con le stelle e salva le sue preferite. Progetto d'esame del corso Angular.

Il backend è diviso in **due servizi** che non si parlano tra loro e usano lo stesso database:

```
                ┌──> Flask    :5000   registrazione, login (token JWT), tutte le scritture
Angular :4200 ──┤
                └──> FastAPI  :8000   tutte le letture, documentazione automatica su /docs
                           │
                         MySQL   (oppure SQLite, cambiando una riga in backend/impostazioni.py)
```


---

## Preparare un PC Windows (una volta per PC)

Servono: **Git**, **uv** (Python), **fnm** (Node), **MySQL 8.4**. Tutti con `winget`, da PowerShell.

### 1. MySQL

```powershell
winget install --id Oracle.MySQL -e
& "C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql_configurator.exe"
```

Nel configuratore: *Development Computer*, porta **3306**, una **password per `root`** (conservala),
*Configure MySQL Server as a Windows Service* con *Start at System Startup*, nessun database di esempio,
poi *Execute*.

### 2. Il backend (Python)

```powershell
cd ricettario\backend
uv venv --python 3.14
uv pip install --python .venv\Scripts\python.exe -r requirements.txt
copy segreti_esempio.py segreti.py
```

Apri `segreti.py` e al posto di ogni `cambiami` scrivi un valore lungo e a caso. Per generarne uno:

```powershell
uv run python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Poi il database, i suoi due utenti e i dati di prova:

```powershell
uv run python crea_database.py
& "C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql.exe" -u root -p -e "source crea_database.sql"
uv run python carica_dati.py
```

L'ultimo comando deve stampare `Caricati: 5 categorie, 3 utenti, 6 ricette, 6 voti, 3 preferiti.`

### 3. Il frontend (Angular)

```powershell
cd ricettario\frontend
fnm use          # la versione di Node scritta in .node-version
npm ci
```

---

## Avviare (tre terminali)

```powershell
cd ricettario\backend;  uv run python app.py                                  # Flask   :5000
cd ricettario\backend;  uv run uvicorn api_fastapi:app --reload --port 8000   # FastAPI :8000
cd ricettario\frontend; npx ng serve                                          # Angular :4200
```

Poi: http://localhost:4200 (il sito) e http://localhost:8000/docs (la documentazione delle letture).

**Utenti di prova** (password `password123`): `mario`, `anna`, `luca`; nel login va bene anche l'email
(`mario@ricettario.it` e così via).
Per ripartire da dati puliti: `uv run python carica_dati.py` nella cartella `backend` (cancella tutto).

---

## Il sito su Apache (XAMPP)

Il frontend si può servire da Apache, senza Node: dopo la build è fatto solo di file statici. Flask e FastAPI
restano accesi come sopra. In **PowerShell** (Git Bash trasformerebbe `/ricettario/` in un percorso di Windows),
dalla cartella `frontend`:

```powershell
npx ng build --base-href /ricettario/
mkdir C:\xampp\htdocs\ricettario
Copy-Item dist\ricettario\browser\* C:\xampp\htdocs\ricettario -Recurse -Force
```

Poi Apache acceso dal pannello di XAMPP e http://localhost/ricettario.

- Gli indirizzi delle API dopo la build sono in `src/environments/environment.ts` (con `ng serve` vale
  `environment.development.ts`).
- `public/.htaccess` finisce nella build da solo: con F5 su `/ricettario/ricette/3` Apache risponde con
  `index.html` invece che con un 404.
- Flask e FastAPI accettano le richieste del browser da `http://localhost:4200` e da `http://localhost`
  (`ORIGINI_ANGULAR` in `backend/impostazioni.py`).

---

## Crediti

Le foto delle ricette di prova sono di **Wikimedia Commons** (`https://commons.wikimedia.org/wiki/File:` seguito
dal nome del file), con licenze Creative Commons:

| Ricetta | File | Autore | Licenza |
|---|---|---|---|
| Bruschette al pomodoro | `2014 Bruschetta The Larder Chiang Mai.jpg` | Takeaway | CC BY-SA 4.0 |
| Spaghetti alla carbonara | `Espaguetis carbonara.jpg` | Javier Somoza | CC BY-SA 4.0 |
| Pasta con le sarde | `Pasta con le sarde 2.jpg` | Joy | CC BY 2.0 |
| Pollo al limone | `Scaloppine al limone.jpg` | Xocolatl | CC BY-SA 3.0 |
| Caponata | `Caponata.jpg` | El Mono Español | CC BY-SA 4.0 |
| Tiramisù | `Home-made tiramisu, november 2008.jpg` | procristination | CC BY 2.0 |

Le icone sono di [Heroicons](https://heroicons.com) (licenza MIT).
