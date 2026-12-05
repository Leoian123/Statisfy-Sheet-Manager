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


# ---------------------------------------------------------------- le etichette portate (D477)

def portate(db: Session, voce_ids: Iterable[int] | None = None) -> dict[int, list[int]]:
    """{id della voce: [id delle etichette che porta]} (`voce_etichetta`), per id; `voce_ids` vuoto = tutte."""
    from .models import VoceEtichetta
    q = select(VoceEtichetta.voce_id, VoceEtichetta.etichetta_id).order_by(VoceEtichetta.voce_id,
                                                                            VoceEtichetta.etichetta_id)
    if voce_ids is not None:
        ids = [i for i in voce_ids if i is not None]
        if not ids:
            return {}
        q = q.where(VoceEtichetta.voce_id.in_(ids))
    out: dict[int, list[int]] = {}
    for vid, eid in db.execute(q):
        out.setdefault(vid, []).append(eid)
    return out


def imposta_portate(db: Session, voce_id: int, etichette_ids: Iterable) -> list[int]:
    """**Le etichette che una voce porta diventano queste** (D477): una specie, una razza, uno status (o ogni altra
    voce del catalogo). Ogni etichetta per id; un'etichetta che non è nel catalogo è rifiutata. Ritorna gli id."""
    from .models import VoceEtichetta
    if db.get(Voce, voce_id) is None:
        raise EtichettaNonValida("La voce non è nel catalogo.")
    voluti: list[int] = []
    for e in etichette_ids or []:
        if per_id(db, e) is None:
            raise EtichettaNonValida(f"Etichetta {e} non trovata.")
        if e not in voluti:
            voluti.append(e)
    for r in list(db.scalars(select(VoceEtichetta).where(VoceEtichetta.voce_id == voce_id))):
        if r.etichetta_id not in voluti:
            db.delete(r)
    gia = set(portate(db, [voce_id]).get(voce_id, []))
    for e in voluti:
        if e not in gia:
            db.add(VoceEtichetta(voce_id=voce_id, etichetta_id=e))
    db.flush()
    return voluti


def di_status_per_scontro(db: Session) -> dict[str, list[int]]:
    """{id dello status (testo): [etichette]} con quelle ereditate dai genitori (D122: ogni linea): ciò che il
    motore legge per sapere che etichette porta chi ha addosso uno status (D477)."""
    from . import status as ST  # import locale: status usa questo modulo
    tutti = ST.genitori(db)
    proprie = portate(db, list(tutti))
    out: dict[str, list[int]] = {}
    for sid in tutti:
        es = sorted({e for a in ST.catena_di(tutti, sid) for e in proprie.get(a, [])})
        if es:
            out[str(sid)] = es
    return out


def del_portatore(db: Session, p) -> list[int]:
    """**Le etichette di un portatore** (D477), fuori dagli status: quelle della sua specie (un esemplare) e della sua
    razza (un PG o un PNG). Gli status che ha addosso le aggiungono nello scontro, dal vivo
    (`di_status_per_scontro`)."""
    from .models import CreaturaIstanza
    fonte = p.creatura_id if isinstance(p, CreaturaIstanza) else getattr(p, "razza_id", None)
    return list(portate(db, [fonte]).get(fonte, [])) if fonte is not None else []


def _revisione_0109():
    import importlib.util
    from pathlib import Path
    percorso = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0109_dopo_blocchi_3_4.py"
    spec = importlib.util.spec_from_file_location("statisfy_revisione_0109", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def assicura_seed(db: Session) -> dict:
    """L'etichetta «Non-morto» con le specie che la portano e ciò che «Vesti di Stoffa» e «Mazza Benedetta» danno
    (D476, D477; revisione 0109) su un DB che non li ha. Ritorna gli id."""
    from . import memo
    db.flush()
    ids = _revisione_0109().semina(db.connection())
    memo.dimentica(db)
    return ids
