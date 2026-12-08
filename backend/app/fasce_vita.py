"""**Le fasce della vita** (D506, revisione 0121): come chi non vede la vita di un altro in cifre la legge a parole
(D371), e la barra che ne vede.

Sono dati che il Master scrive dalla scheda «Bilanciamento» delle regole: ogni fascia ha un nome e una soglia in %
del massimo. Una fascia vale **sopra** la sua soglia; quella a 100 vale a vita piena, quella a 0 fino a 1 HP; a 0 HP
si è «a terra» (lo stato del motore, D399). Il controllo quando si scrivono: le soglie non si ripetono (le fasce non
si sovrappongono), stanno fra 0 e 100, e ci sono sempre 0 e 100 (le fasce coprono tutta la vita).
Il motore riceve le fasce come [[soglia, nome]] (`engine.stato_vita`).

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import math

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from . import memo
from .models import FasciaVita

NOME_MAX = 60
FASCE_MAX = 12


class FasceNonValide(ValueError):
    pass


def _revisione_0121():
    import importlib.util
    from pathlib import Path
    percorso = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0121_scontro_dopo_tavolo.py"
    spec = importlib.util.spec_from_file_location("statisfy_revisione_0121", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def assicura_seed(db: Session) -> dict:
    """Lo status «Privo di sensi» e le fasce della vita (revisione 0121) su un DB che non li ha."""
    db.flush()
    out = _revisione_0121().semina(db.connection())
    memo.dimentica(db)
    return out


def tutte(db: Session) -> list[dict]:
    """[{id, nome, soglia}] dalla più alta. Senza righe (un DB prima del seed), quelle di partenza."""
    righe = list(db.scalars(select(FasciaVita).order_by(FasciaVita.soglia.desc())))
    if not righe:
        return [{"id": None, **f} for f in _revisione_0121().fasce_seme(None)]
    return [{"id": r.id, "nome": r.nome, "soglia": float(r.soglia)} for r in righe]


def per_motore(db: Session) -> list[list]:
    """Le fasce come le legge il motore: [[soglia, nome]] dalla più alta."""
    return [[f["soglia"], f["nome"]] for f in tutte(db)]


def controlla(fasce) -> list[dict]:
    """Le fasce scritte dal Master, controllate: [{nome, soglia}] dalla più alta. Le soglie non si ripetono e coprono
    tutta la vita (0 e 100 ci sono)."""
    if not isinstance(fasce, list) or not 2 <= len(fasce) <= FASCE_MAX:
        raise FasceNonValide(f"Le fasce sono da 2 a {FASCE_MAX}.")
    out, viste = [], set()
    for f in fasce:
        if not isinstance(f, dict):
            raise FasceNonValide("Ogni fascia è {nome, soglia}.")
        nome = str(f.get("nome") or "").strip()
        if not nome or len(nome) > NOME_MAX:
            raise FasceNonValide(f"Ogni fascia ha un nome, al più {NOME_MAX} caratteri.")
        s = f.get("soglia")
        if isinstance(s, bool) or not isinstance(s, (int, float)) or not math.isfinite(s) or not 0 <= s <= 100:
            raise FasceNonValide(f"{nome}: la soglia è un numero da 0 a 100.")
        if float(s) in viste:
            raise FasceNonValide(f"Due fasce con la soglia {s:g}: le fasce non si sovrappongono.")
        viste.add(float(s))
        out.append({"nome": nome, "soglia": float(s)})
    if 0.0 not in viste or 100.0 not in viste:
        raise FasceNonValide("Le fasce coprono tutta la vita: serve una fascia a 100 (vita piena) e una a 0.")
    return sorted(out, key=lambda x: -x["soglia"])


def imposta(db: Session, fasce) -> list[dict]:
    """Il Master riscrive le fasce (tutte insieme, D506). Ritorna le fasce come `tutte`."""
    nuove = controlla(fasce)
    db.execute(delete(FasciaVita))
    db.flush()
    db.add_all(FasciaVita(nome=f["nome"], soglia=f["soglia"]) for f in nuove)
    db.flush()
    memo.dimentica(db)
    return tutte(db)
