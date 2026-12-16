"""IL MODELLO dei segreti: questo file va su git, i valori veri no.

Su un PC nuovo:
  1. copia questo file in segreti.py (stessa cartella);
  2. al posto di ogni "cambiami" scrivi un valore lungo e a caso. Per generarne uno:
         uv run python -c "import secrets; print(secrets.token_urlsafe(32))"
  3. poi lancia crea_database.py (vedi README.md): crea gli utenti MySQL con
     QUESTE password.

segreti.py e' nel .gitignore: le password e la chiave non finiscono mai su
GitHub. Chi conoscesse CHIAVE_SEGRETA potrebbe fabbricarsi il token di
qualunque utente.
"""

# Le password dei due utenti MySQL (crea_database.py le usa per crearli)
PASSWORD_FLASK = "cambiami"
PASSWORD_FASTAPI = "cambiami"

# La chiave che firma e verifica i token
CHIAVE_SEGRETA = "cambiami"
