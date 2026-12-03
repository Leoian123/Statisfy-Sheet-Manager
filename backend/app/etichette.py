"""Le etichette del catalogo (D368; scelte tecniche 4850–4899).

Un'**etichetta** («Proiettile», «Arma», «Fuoco») è una voce del catalogo di tipo `etichetta`: id, nome, altri nomi,
descrizione e stato (`abbozzo`, `definita`, `archiviata`), come ogni voce (D6). Non ha una tabella propria: è solo
`voce`. Una meccanica la indica per riferimento, `voce:<id>`, come ogni altra entità (D1, D41): fra le etichette
dell'abilità (`mech.etichette`), nel rider (`rider[].etichetta`) e citata con `#voce:<id>` («dopo un'abilità con
#etichetta», combo, fusione). Rinominarla non rompe nulla: il nome di prima resta un altro nome.

Un'etichetta che è una **sfera** o un **dio** resta quella voce (`voce:<id>` della sfera o del dio, come prima): qui
stanno solo le etichette che non sono altro.

È il solo modulo che crea, cerca e cura le voci di tipo `etichetta`:
- `trova_o_crea` è **l'unico punto** in cui il nome di un'etichetta scritto in una meccanica diventa un id: la trova
  per nome o altro nome (`catalogo.trova`), altrimenti nasce **abbozzo** (D6), come una specie evocata
  (`creature.trova_o_crea`). La usa `abilita.mech_da_nomi`;
- `per_editor` è il vocabolario dell'editor delle meccaniche (chiave = il riferimento, come si scrive nella meccanica);
- `per_scontro` dà al motore il nome di ogni etichetta (anche archiviata), per riconoscere le etichette che il motore
  scrive da sé con il nome (l'«Arma» dell'attacco base, `engine.basic_attack`).
"""
from __future__ import annotations

from typing import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo
from .models import Voce, VoceAlias

TIPO = "etichetta"
PREFISSO = "voce:"
DESCRIZIONE_MAX = 4000


class EtichettaNonValida(ValueError):
    pass


def _rif(voce_id: int) -> str:
    return f"{PREFISSO}{int(voce_id)}"


def _voce(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except catalogo.VoceNonValida as ex:
        raise EtichettaNonValida(str(ex)) from None


def per_id(db: Session, voce_id) -> Voce | None:
    """La voce dell'etichetta con quell'id; None se l'id manca o non è di un'etichetta."""
    if not isinstance(voce_id, int) or isinstance(voce_id, bool):
        return None
    v = db.get(Voce, voce_id)
    return v if v is not None and v.tipo == TIPO else None


def trova(db: Session, nome: str) -> Voce | None:
    """L'etichetta con quel nome o altro nome (maiuscole, accenti e spazi doppi non contano), archiviate comprese."""
    return catalogo.trova(db, TIPO, nome) if str(nome or "").strip() else None


def trova_o_crea(db: Session, nome: str, *, creata_da: int | None = None) -> Voce:
    """L'etichetta con quel nome (o altro nome); se non c'è nasce **abbozzo** con il solo nome (D6, D368)."""
    v = trova(db, nome)
    if v is not None:
        return v
    return _voce(catalogo.crea, db, TIPO, nome, creata_da=creata_da, stato="abbozzo")


def definizioni(db: Session) -> list[dict]:
    """Tutte le etichette del catalogo, archiviate comprese, per nome: [{id, nome, alias, descrizione, stato, abbozzo,
    archiviata}]."""
    voci = list(db.scalars(select(Voce).where(Voce.tipo == TIPO).order_by(Voce.nome_norm, Voce.id)))
    alias = catalogo.alias_di(db, [v.id for v in voci])
    return [{"id": v.id, "nome": v.nome, "alias": alias.get(v.id, []), "descrizione": v.descrizione or "",
             "stato": v.stato, "abbozzo": v.stato == "abbozzo", "archiviata": v.stato == "archiviata"} for v in voci]


def _esiste(db: Session, etichetta_id) -> Voce:
    v = per_id(db, etichetta_id)
    if v is None:
        raise EtichettaNonValida("Etichetta non trovata.")
    return v


def _descrizione(testo) -> str | None:
    t = str(testo or "").strip()
    if len(t) > DESCRIZIONE_MAX:
        raise EtichettaNonValida(f"Descrizione: massimo {DESCRIZIONE_MAX} caratteri.")
    return t or None


def crea(db: Session, nome: str, *, descrizione: str | None = None, alias: Iterable[str] = (),
         creata_da: int | None = None, abbozzo: bool = False) -> Voce:
    """Nuova etichetta: nasce definita, oppure abbozzo se nasce al volo (`abbozzo`, D6). Basta il nome."""
    v = _voce(catalogo.crea, db, TIPO, nome, descrizione=_descrizione(descrizione), creata_da=creata_da,
              stato="abbozzo" if abbozzo else "definita")
    _voce(catalogo.imposta_alias, db, v, list(alias or ()))
    return v


_MANCA = object()


def modifica(db: Session, etichetta_id: int, *, nome=_MANCA, descrizione=_MANCA, alias=_MANCA) -> Voce:
    """Cambia nome, descrizione o altri nomi. L'id resta: ogni meccanica che la indica la segue. Qualunque modifica
    del Master rende definito un abbozzo (come status, titoli, specie)."""
    v = _esiste(db, etichetta_id)
    if nome is not _MANCA and nome is not None:
        vecchio = v.nome
        _voce(catalogo.rinomina, db, v, nome)
        if catalogo.norm(vecchio) != v.nome_norm and alias is _MANCA:
            # il nome di prima resta un altro nome: chi lo scrive ancora (un modello, una richiesta a mano) la trova
            presenti = {a.testo_norm for a in db.scalars(select(VoceAlias).where(VoceAlias.voce_id == v.id))}
            if catalogo.norm(vecchio) not in presenti and trova(db, vecchio) is None:
                _voce(catalogo.aggiungi_alias, db, v, vecchio)
    if descrizione is not _MANCA:
        catalogo.descrivi(db, v, _descrizione(descrizione))
    if alias is not _MANCA:
        _voce(catalogo.imposta_alias, db, v, list(alias or ()))
    catalogo.definisci(db, v)
    return v


def archivia(db: Session, etichetta_id: int, archiviata: bool = True) -> Voce:
    """Archiviata non si propone più nell'editor; le meccaniche che la indicano la conservano."""
    return catalogo.imposta_stato(db, _esiste(db, etichetta_id), archiviata)


def per_editor(db: Session) -> dict[str, dict]:
    """Il vocabolario dell'editor delle meccaniche: {"voce:<id>": {nome, alias?, abbozzo?, desc?}}, le archiviate
    escluse. La chiave è il riferimento come si scrive nella meccanica."""
    out: dict[str, dict] = {}
    for d in definizioni(db):
        if d["archiviata"]:
            continue
        e: dict = {"nome": d["nome"]}
        if d["alias"]:
            e["alias"] = list(d["alias"])
        if d["abbozzo"]:
            e["abbozzo"] = True
        if d["descrizione"]:
            e["desc"] = d["descrizione"]
        out[_rif(d["id"])] = e
    return out


def nomi(db: Session) -> dict[int, str]:
    """{id: nome} di ogni etichetta (archiviate comprese): per mostrare una meccanica con i nomi."""
    return dict(db.execute(select(Voce.id, Voce.nome).where(Voce.tipo == TIPO)).all())


def per_scontro(db: Session) -> dict[str, int]:
    """{nome o altro nome in forma di confronto: id} di ogni etichetta, archiviate comprese (un riferimento non si
    perde). Il motore la riceve con gli status e riconosce così un'etichetta scritta per nome (l'«Arma» dell'attacco
    base, uno scontro salvato prima di D368) come quella del catalogo."""
    out: dict[str, int] = {}
    ids = []
    for vid, n in db.execute(select(Voce.id, Voce.nome_norm).where(Voce.tipo == TIPO).order_by(Voce.id)):
        out.setdefault(n, vid)
        ids.append(vid)
    for vid, testi in catalogo.alias_di(db, ids).items():
        for t in testi:
            out.setdefault(catalogo.norm(t), vid)
    return out
