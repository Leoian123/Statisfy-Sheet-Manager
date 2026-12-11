"""**Gli elenchi del mondo** (D535, revisione 0135): voci del catalogo fatte di nome, descrizione e posto nell'elenco, che
il Master cura e il resto del programma indica per id.

- `ambiente`: dove si svolge un incontro (wizard Incontro della Forgia);
- `categoria_bottino`: ciò che il profilo di drop pesca (`rules.make_drop_profile`), nell'ordine dell'elenco;
- `modo_acquisizione`: come si acquisisce una skill (wizard Skill). La descrizione è il testo esteso dell'opzione;
- `rapporto_razze`: il rapporto di una razza con un'altra (wizard Razza).

I valori di partenza sono nel file del seme (`app/seme/catalogo.json`). Nessuna voce è speciale (D112). Una voce non si
cancella: archiviata, non si propone più e chi la indica la conserva.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from typing import Mapping

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import catalogo
from .models import Ambiente, CategoriaBottino, ModoAcquisizione, RapportoRazze, Voce

TABELLE = {"ambiente": Ambiente, "categoria_bottino": CategoriaBottino, "modo_acquisizione": ModoAcquisizione,
           "rapporto_razze": RapportoRazze}
TIPI = tuple(TABELLE)
DESCRIZIONE_MAX = 4000
_MANCA = object()


class ElencoNonValido(ValueError):
    pass


def voci(db: Session, tipo: str | None = None) -> list[dict]:
    """Le voci degli elenchi (di uno, con `tipo`), archiviate comprese, nel loro ordine: [{id, tipo, nome,
    descrizione, abbozzo, archiviata}]."""
    out = []
    for t in TIPI if tipo is None else (tipo,):
        m = TABELLE[t]
        out += [{"id": r.voce_id, "tipo": t, "nome": r.voce.nome, "descrizione": r.voce.descrizione or "",
                 "abbozzo": r.voce.stato == "abbozzo", "archiviata": r.voce.stato == "archiviata"}
                for r in db.scalars(select(m).order_by(m.ordine, m.voce_id))]
    return out


def attive(db: Session, tipo: str) -> list[dict]:
    """Le voci non archiviate di un elenco, nel suo ordine: ciò che si propone."""
    return [v for v in voci(db, tipo) if not v["archiviata"]]


def trova(elenco: list[dict], vid=None, nome=None) -> dict | None:
    """Fra le voci di un elenco (`voci`), quella con quell'id; altrimenti quella con quel nome (le bozze di prima di
    D535 scrivevano il nome). None se non c'è."""
    if vid not in (None, ""):
        v = next((x for x in elenco if str(x["id"]) == str(vid)), None)
        if v is not None:
            return v
    n = catalogo.norm(str(nome or ""))
    return next((x for x in elenco if catalogo.norm(x["nome"]) == n), None) if n else None


def nomi(db: Session) -> dict[int, str]:
    """{id: nome} di ogni voce di questi elenchi, per mostrare ciò che è salvato per id."""
    return dict(db.execute(select(Voce.id, Voce.nome).where(Voce.tipo.in_(TIPI))).all())


def _descrizione(testo) -> str | None:
    t = str(testo or "").strip()
    if len(t) > DESCRIZIONE_MAX:
        raise ElencoNonValido(f"Descrizione: massimo {DESCRIZIONE_MAX} caratteri.")
    return t or None


def _tabella(tipo: str):
    if tipo not in TABELLE:
        raise ElencoNonValido(f"Elenco sconosciuto: uno fra {', '.join(TIPI)}.")
    return TABELLE[tipo]


def crea(db: Session, tipo: str, nome: str, *, descrizione: str | None = None, creata_da: int | None = None) -> Voce:
    """Una voce nuova, in coda al suo elenco."""
    m = _tabella(tipo)
    try:
        v = catalogo.crea(db, tipo, nome, descrizione=_descrizione(descrizione), creata_da=creata_da, stato="definita")
    except catalogo.VoceNonValida as ex:
        raise ElencoNonValido(str(ex)) from None
    ultimo = db.scalar(select(func.max(m.ordine)))
    db.add(m(voce_id=v.id, ordine=0 if ultimo is None else ultimo + 1))
    db.flush()
    return v


def modifica(db: Session, voce_id: int, *, nome=_MANCA, descrizione=_MANCA, archiviata: bool | None = None,
             sposta: int | None = None) -> Voce:
    """Rinomina, descrive, archivia o riporta, sposta su (-1) o giù (+1) una voce. Chi la indica per id la segue."""
    v = db.get(Voce, voce_id)
    if v is None or v.tipo not in TABELLE:
        raise ElencoNonValido("Voce non trovata.")
    m = TABELLE[v.tipo]
    if nome is not _MANCA and nome is not None:
        try:
            catalogo.rinomina(db, v, nome)
        except catalogo.VoceNonValida as ex:
            raise ElencoNonValido(str(ex)) from None
    if descrizione is not _MANCA:
        catalogo.descrivi(db, v, _descrizione(descrizione))
    if archiviata is not None and archiviata != (v.stato == "archiviata"):
        catalogo.imposta_stato(db, v, archiviata)
    elif archiviata is None and (nome is not _MANCA or descrizione is not _MANCA):
        catalogo.definisci(db, v)
    if sposta:
        righe = list(db.scalars(select(m).order_by(m.ordine, m.voce_id)))
        i = next(k for k, r in enumerate(righe) if r.voce_id == v.id)
        j = i + sposta
        if 0 <= j < len(righe):
            righe[i], righe[j] = righe[j], righe[i]
        for k, r in enumerate(righe):
            r.ordine = k
    db.flush()
    return v


def per_forgia(db: Session) -> Mapping[str, list[dict]]:
    """Tutti gli elenchi per i wizard della Forgia: {tipo: [voce]}, archiviate comprese (una bozza o una voce di
    prima può indicarne una)."""
    out: dict[str, list[dict]] = {t: [] for t in TIPI}
    for v in voci(db):
        out[v["tipo"]].append(v)
    return out
