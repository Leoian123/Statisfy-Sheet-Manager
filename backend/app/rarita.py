"""**La scala delle rarità come catalogo** (D413, revisione 0101; scelte tecniche 5320–5325).

Una rarità è una riga di `rarita` (app/models.py `Rarita`): chiave stabile, nome, ordine nella scala e i numeri che
porta (danno base delle armi, moltiplicatore delle creature, ultimo livello per cui è la rarità tipica dell'arma). Le
colonne `rarita` delle altre tabelle la indicano per chiave (foreign key). Il Master la cambia scrivendo il catalogo
(l'import JSON, D355); il programma la legge dal quadro della richiesta (app/quadro.py, `rules.scala_rarita`).
**È il solo modulo che scrive `rarita`.** La crescita delle specie per rarità resta una regola (`crescita_<chiave>`,
D345): una rarità nuova senza la sua regola cresce come scritto nel bestiario (1).
"""
from __future__ import annotations

import math
import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import quadro
from .models import Rarita

COLONNE = ("nome", "ordine", "arma_base_min", "arma_base_max", "molt_creatura", "fino_al_livello", "valore_oggetto")
CHIAVE_RE = re.compile(r"^[a-z][a-z0-9_]{0,19}$")


class RaritaNonValida(ValueError):
    pass


def _numero(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def riga_valida(chiave: Any, dati: Any) -> dict:
    """Una riga di `rarita` controllata: {colonna: valore}. Solleva RaritaNonValida."""
    if not isinstance(chiave, str) or not CHIAVE_RE.match(chiave):
        raise RaritaNonValida(f"Chiave di una rarità non valida: «{chiave}» (minuscole, cifre e _).")
    if not isinstance(dati, dict):
        raise RaritaNonValida(f"Rarità «{chiave}»: i dati sono un oggetto.")
    out = {k: dati[k] for k in COLONNE if k in dati}
    if not isinstance(out.get("nome"), str) or not out["nome"].strip():
        raise RaritaNonValida(f"Rarità «{chiave}»: manca il nome.")
    if not isinstance(out.get("ordine"), int) or isinstance(out.get("ordine"), bool) or out["ordine"] < 1:
        raise RaritaNonValida(f"Rarità «{chiave}»: l'ordine è un intero da 1 in su.")
    for k in ("arma_base_min", "molt_creatura"):
        if not _numero(out.get(k)) or out[k] < 0:
            raise RaritaNonValida(f"Rarità «{chiave}»: {k} è un numero da 0 in su.")
    if out.get("arma_base_max") is not None and (not _numero(out["arma_base_max"])
                                                 or out["arma_base_max"] < out["arma_base_min"]):
        raise RaritaNonValida(f"Rarità «{chiave}»: arma_base_max è vuoto o almeno arma_base_min.")
    vo = out.get("valore_oggetto")  # D457: il valore di partenza di un oggetto della rarità, vuoto = nessuno
    if vo is not None and (not _numero(vo) or vo < 0):
        raise RaritaNonValida(f"Rarità «{chiave}»: valore_oggetto è vuoto o un numero da 0 in su.")
    f = out.get("fino_al_livello")
    if f is not None and (not isinstance(f, int) or isinstance(f, bool) or f < 0):
        raise RaritaNonValida(f"Rarità «{chiave}»: fino_al_livello è vuoto o un intero da 0 in su.")
    return out


def semina(db: Session) -> int:
    """Le rarità del seme che mancano (per chiave). Ritorna quante ne ha scritte."""
    presenti = set(db.scalars(select(Rarita.chiave)))
    nuove = [Rarita(chiave=r["chiave"], **riga_valida(r["chiave"], r)) for r in quadro.sezione("rarita")
             if r["chiave"] not in presenti]
    db.add_all(nuove)
    db.flush()
    return len(nuove)


def imposta(db: Session, chiave: str, dati: dict) -> str:
    """Crea o aggiorna la rarità `chiave` (solo le colonne date). Ritorna «crea», «aggiorna» o «uguale»."""
    r = db.scalar(select(Rarita).where(Rarita.chiave == chiave))
    pieni = {**({k: getattr(r, k) for k in COLONNE} if r is not None else {}), **dati}
    riga = riga_valida(chiave, pieni)
    if r is None:
        db.add(Rarita(chiave=chiave, **riga))
        db.flush()
        return "crea"
    if all(getattr(r, k) == v for k, v in riga.items()):
        return "uguale"
    for k, v in riga.items():
        setattr(r, k, v)
    db.flush()
    return "aggiorna"


def chiave_da_nome(nome: str, lunghezza: int = 20) -> str:
    """Una chiave stabile proposta dal nome («Mitico Antico» → «mitico_antico»): minuscole senza accenti, cifre e _.
    La usano le voci del catalogo che hanno una chiave al posto di un id (rarità, derivate) quando il Master non la
    scrive (D426)."""
    from .catalogo import norm  # import locale: questo modulo non dipende dal catalogo per il resto
    k = re.sub(r"[^a-z0-9]+", "_", norm(nome)).strip("_")
    if not k or not k[0].isalpha():
        k = "r_" + k
    return k[:lunghezza].rstrip("_")


# D466: i numeri che una rarità nuova copia dalla precedente quando il Master non li scrive. Non `fino_al_livello`:
# è il posto della rarità nella scala dei livelli delle armi, non un numero che porta (copiato, due rarità
# avrebbero lo stesso ultimo livello e la nuova non sarebbe mai quella tipica di un livello)
NUMERI_COPIATI = ("arma_base_min", "arma_base_max", "molt_creatura", "valore_oggetto")


def precedente(db: Session, ordine: int | None) -> Rarita | None:
    """La rarità che viene subito prima di `ordine` nella scala (a pari ordine, l'ultima scritta); con `ordine` vuoto,
    l'ultima della scala. None se la scala è vuota o la nuova sta prima di tutte."""
    q = select(Rarita).order_by(Rarita.ordine.desc(), Rarita.id.desc())
    if ordine is not None:
        q = q.where(Rarita.ordine < ordine)
    return db.scalars(q.limit(1)).first()


def crea(db: Session, nome: str, dati: dict, chiave: str | None = None) -> dict:
    """D426, D427, D466: una rarità nuova dal nome. Ciò che non si scrive viene dalla regola (app/derivabili.py): la
    chiave dal nome, l'ordine subito dopo l'ultima della scala, e i numeri che porta (danno base delle armi,
    moltiplicatore delle creature, valore degli oggetti) **copiati dalla rarità precedente** nell'ordine, che il
    Master corregge quando vuole. **D478** (rivede D420 e D466): anche la crescita delle sue specie (la regola
    `crescita_<chiave>`) si copia dalla precedente, se non scritta in `dati["crescita"]`; senza precedente resta il
    valore neutro di D420. Ritorna la riga, con `dalla_regola`."""
    from . import derivabili, regole
    dati = dict(dati)
    crescita = dati.pop("crescita", None)
    ultimo = max((r for r in db.scalars(select(Rarita.ordine))), default=0)
    d = derivabili.completa({"chiave": chiave, "ordine": dati.get("ordine")},
                            {"chiave": lambda: chiave_da_nome(nome), "ordine": lambda: ultimo + 1})
    k = d["valori"]["chiave"]
    if db.scalar(select(Rarita).where(Rarita.chiave == k)) is not None:
        raise RaritaNonValida(f"Esiste già una rarità con chiave «{k}».")
    prima = precedente(db, d["valori"]["ordine"])
    # `arma_base_max` vuoto ha un senso suo («da lì in su»): si copia solo se non è nel corpo. Il danno base è una
    # coppia: scritto il minimo, il massimo non si copia (resterebbe sotto il minimo), resta aperto in alto
    da_copiare = [c for c in NUMERI_COPIATI if c not in dati
                  and not (c == "arma_base_max" and dati.get("arma_base_min") is not None)]
    numeri = derivabili.completa({c: dati.get(c) for c in NUMERI_COPIATI},
                                 {c: (lambda c=c: getattr(prima, c) if prima is not None else None)
                                  for c in da_copiare})
    copiati = [c for c in numeri["dalla_regola"] if prima is not None]
    valori = {c: v for c, v in numeri["valori"].items() if v is not None or c in dati}
    imposta(db, k, {**dati, **valori, "nome": nome, "ordine": d["valori"]["ordine"]})
    if crescita is not None:
        regole.imposta(db, regole.PREFISSO_CRESCITA + k, crescita)
    elif prima is not None:  # D478: la crescita della precedente, come i numeri
        regole.imposta(db, regole.PREFISSO_CRESCITA + k, regole.crescita(db, prima.chiave))
        copiati = copiati + ["crescita"]
    riga = next(r for r in esporta(db) if r["chiave"] == k)
    return {**riga, "dalla_regola": d["dalla_regola"] + copiati,
            "copiata_da": prima.chiave if prima is not None and copiati else None}


def esporta(db: Session) -> list[dict]:
    return [{"chiave": r.chiave, **{k: getattr(r, k) for k in COLONNE}}
            for r in db.scalars(select(Rarita).order_by(Rarita.ordine, Rarita.chiave))]


def applica_esponente(db: Session, esponente: float) -> int:
    """**D506: l'esponente della rarità** (regola `esponente_rarita`, seme 3): il moltiplicatore delle creature di ogni
    rarità diventa grado ^ esponente, con il grado = la posizione nella scala (1 la più comune). È il punto solo da cui
    il Master cambia vita, danno ed EXP delle creature di tutta la scala. Ritorna quante rarità ha cambiato."""
    n = 0
    for i, r in enumerate(db.scalars(select(Rarita).order_by(Rarita.ordine, Rarita.id)), start=1):
        molt = float(i) ** esponente
        if r.molt_creatura != molt:
            r.molt_creatura = molt
            n += 1
    db.flush()
    return n
