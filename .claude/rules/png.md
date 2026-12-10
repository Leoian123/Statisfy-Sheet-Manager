---
paths:
  - "backend/app/png/**"
  - "backend/app/preset.py"
---

# Generatore dei PNG

- I preset dei PNG sono voci del catalogo (tipi `preset` e `spunto`, D515): niente file YAML. `app/preset.py` è il
  solo modulo che li scrive (più l'import del catalogo); il motore li legge da `preset.per_motore`.
- Il PNG nato riceve per id (razza, preset, spunti, abilità del mestiere): non aggiungere riferimenti per nome.
- I numeri del generatore sono le regole `png_…` (`regole.NUMERI_PNG`): si cambiano come dati, non nel codice.
