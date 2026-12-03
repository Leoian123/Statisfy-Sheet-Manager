"""D112: le parole che non si usano più, nel backend (PIANO_D112.md §9.2, «Unione»).

D112 lascia tre parole sole: «abilità passiva», «abilità attiva», «specializzazione». In `backend/app` (codice,
messaggi, documentazione nel codice) non devono comparire «passiva generale», «passiva di nodo» e «passiva di fine
ciclo». È lo stesso controllo che `frontend/tests/d112.test.ts` fa sui sorgenti dell'interfaccia (scelta 2399), con la
stessa regola: singolare e plurale, e «del nodo», «di questo nodo» come «di nodo». Nessun file è escluso.

D113 §2 aggiunge quattro parole: per un modificatore non si dice «effetto attivo», «effetto passivo», «fonte attiva»,
«fonte passiva» (singolare e plurale), ma **effetto in corso** ed **effetto permanente**. Le abilità «attive» e
«passive» restano parole valide.
"""
import re
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"

VIETATE = re.compile(r"passiv[ae]\s+general[ei]|passiv[ae]\s+d(?:i|el|i\s+questo)\s+nod[oi]|passiv[ae]\s+di\s+fine\s+ciclo"
                     r"|effett[oi]\s+(?:attiv|passiv)[oi]|font[ei]\s+(?:attiv|passiv)[ae]", re.IGNORECASE)


def trovate(testo: str) -> list[tuple[int, str]]:
    """(riga, parole) per ogni comparsa. Cerca nel testo intero: una frase spezzata fra due righe si trova lo stesso."""
    return [(testo.count("\n", 0, m.start()) + 1, " ".join(m.group(0).split())) for m in VIETATE.finditer(testo)]


def test_the_rule_finds_the_three_phrases():
    for frase in ("crea una passiva generale", "Passive generali", "la passiva di nodo", "passive del nodo",
                  "passiva di questo nodo", "una PASSIVA DI FINE CICLO", "passiva di\n    fine ciclo", "passiva\ngenerale",
                  "un effetto attivo prevale su uno passivo", "Effetti passivi", "fonte attiva", "le fonti passive",
                  "effetto\n    attivo"):
        assert trovate(frase), frase
    for frase in ("abilità passiva", "abilità attiva", "specializzazione di fine ciclo", "passiva: vale sempre",
                  "la passiva concessa dal nodo", "in generale la passiva", "effetto in corso", "effetto permanente",
                  "un'abilità attiva", "la fonte, attiva"):
        assert not trovate(frase), frase


def test_no_backend_source_uses_the_old_words():
    file = [f for f in sorted(APP.rglob("*")) if f.is_file() and "__pycache__" not in f.parts and f.suffix != ".pyc"]
    assert len([f for f in file if f.suffix == ".py"]) > 40          # ha letto davvero la cartella dell'app
    trovati = []
    for f in file:
        try:
            testo = f.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue                                                 # un file che non è testo non ha parole
        trovati += [f"{f.relative_to(APP).as_posix()}:{riga}: «{parole}»" for riga, parole in trovate(testo)]
    assert not trovati, "Parole che D112 e D113 non usano più:\n" + "\n".join(trovati)
