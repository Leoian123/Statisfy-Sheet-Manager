"""Creature: tabelle `creatura` (la voce del bestiario) e `creatura_istanza` (il singolo esemplare), passo 6b della
migrazione a entità (docs/migrazione/SCHEMA.md §4.6b; D6, D19; scelta tecnica 14).

È il solo modulo che legge e scrive le due tabelle.
- Una **specie** è una voce del catalogo di tipo `creatura`: bastano id e nome (D6). Nasce quando il Master la nomina
  per la prima volta, cioè quando una creatura con quel nome entra in uno scontro: `trova_o_crea` è **l'unico punto**
  in cui il nome libero scritto nella riga di un incontro diventa un id. Prima di creare cerca fra nomi e alias.
- Un **esemplare** è un portatore come un PG: i suoi PV stanno in `pg_risorsa` (app/risorse.py) e i suoi status in
  `status_istanza` (app/status_istanze.py), con `creatura_id`. Nasce quando entra in uno scontro.
Le evocazioni non passano di qui: il loro nome viene dalla meccanica e diventano creature al passo 7.
"""
from __future__ import annotations

import re
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import catalogo
from .models import Creatura, CreaturaIstanza

NOME_PREDEFINITO = "Creatura"


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def specie(db: Session, voce_id) -> Creatura | None:
    """La specie con quell'id; None se l'id manca o non è di una creatura."""
    return db.get(Creatura, voce_id) if isinstance(voce_id, int) and not isinstance(voce_id, bool) else None


def trova_o_crea(db: Session, nome: str, *, creata_da: int | None = None) -> Creatura:
    """La specie con quel nome (o alias); se non c'è nasce come abbozzo, con un solo gesto (D6). Livello di base e
    rarità restano vuoti, cioè «non ancora definiti»: quelli scritti nella riga dell'incontro sono dell'esemplare."""
    nome = re.sub(r"\s+", " ", str(nome or "")).strip()[:catalogo.NOME_MAX] or NOME_PREDEFINITO
    voce = catalogo.trova(db, "creatura", nome)
    if voce is None:
        voce = catalogo.crea(db, "creatura", nome, creata_da=creata_da)
    c = db.get(Creatura, voce.id)
    if c is None:
        c = Creatura(voce_id=voce.id, voce=voce)
        db.add(c)
        db.flush()
    return c


# ---------------------------------------------------------------- editor del catalogo (Mondo → Bestiario)

LIVELLO_MAX = 9999
_MANCA = object()  # in `modifica`: campo non indicato


class CreaturaNonValida(ValueError):
    pass


def _voce(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except catalogo.VoceNonValida as e:
        raise CreaturaNonValida(str(e)) from None


def _esiste(db: Session, creatura_id) -> Creatura:
    c = db.get(Creatura, creatura_id) if isinstance(creatura_id, int) and not isinstance(creatura_id, bool) else None
    if c is None:
        raise CreaturaNonValida("Creatura non trovata.")
    return c


def _livello(v) -> int | None:
    if v is not None and (isinstance(v, bool) or not isinstance(v, int) or not 0 <= v <= LIVELLO_MAX):
        raise CreaturaNonValida(f"Il livello di base va da 0 a {LIVELLO_MAX}, oppure vuoto (non ancora definito).")
    return v


def _rarita(v) -> str | None:
    """La rarità della specie: la **chiave** di una rarità della scala chiusa (passo 9, SCHEMA §10), oppure vuota =
    non ancora definita. Si riconosce con `rules.rarita_chiave`, l'unico punto che legge una rarità."""
    from . import rules  # import locale: questo modulo non dipende dalle regole per il resto
    v = str(v or "").strip() or None
    if v is None:
        return None
    k = rules.rarita_chiave(v)
    if k is None:
        raise CreaturaNonValida(f"«{v}» non è una rarità. Valgono: {', '.join(rules.RARITA_CHIAVI)}.")
    return k


def _nome_rarita(k: str | None) -> str:
    from . import rules
    return rules.rarita_nome(k)


def definizioni(db: Session) -> list[dict]:
    """Le specie del bestiario in ordine alfabetico, archiviate comprese: [{id, nome, descrizione, livello_base,
    rarita (chiave), rarita_nome, alias, stato, abbozzo, archiviata, esemplari: quanti esemplari ne esistono}]. `abbozzo` = nata da un nome
    scritto in un incontro e non ancora curata dal Master (D6)."""
    tutte = sorted(db.scalars(select(Creatura)), key=lambda c: c.voce.nome_norm)
    alias = catalogo.alias_di(db, [c.voce_id for c in tutte])
    quanti: dict[int, int] = {}
    for cid in db.scalars(select(CreaturaIstanza.creatura_id)):
        quanti[cid] = quanti.get(cid, 0) + 1
    return [{"id": c.voce_id, "nome": c.voce.nome, "descrizione": c.voce.descrizione or "",
             "livello_base": c.livello_base, "rarita": c.rarita, "rarita_nome": _nome_rarita(c.rarita),
             "alias": alias.get(c.voce_id, []),
             "stato": c.voce.stato, "abbozzo": c.voce.stato == "abbozzo", "archiviata": c.voce.stato == "archiviata",
             "esemplari": quanti.get(c.voce_id, 0)} for c in tutte]


def crea(db: Session, nome: str, *, descrizione: str | None = None, livello_base: int | None = None,
         rarita: str | None = None, alias=(), creata_da: int | None = None) -> Creatura:
    """Nuova specie del bestiario, creata dall'editor: nasce definita. Livello di base e rarità possono restare vuoti."""
    livello_base, rarita = _livello(livello_base), _rarita(rarita)
    voce = _voce(catalogo.crea, db, "creatura", nome, descrizione=str(descrizione or "").strip() or None,
                 creata_da=creata_da, stato="definita")
    c = Creatura(voce_id=voce.id, livello_base=livello_base, rarita=rarita, voce=voce)
    db.add(c)
    db.flush()
    _voce(catalogo.imposta_alias, db, voce, alias or ())
    return c


def modifica(db: Session, creatura_id: int, *, nome=_MANCA, descrizione=_MANCA, livello_base=_MANCA, rarita=_MANCA,
             alias=_MANCA) -> Creatura:
    """Cambia una specie: gli esemplari la indicano per id e la seguono. Un abbozzo curato dal Master diventa una voce
    definita. Livello e rarità degli esemplari già nati restano i loro."""
    c = _esiste(db, creatura_id)
    if nome is not _MANCA:
        _voce(catalogo.rinomina, db, c.voce, nome)
    if descrizione is not _MANCA:
        catalogo.descrivi(db, c.voce, descrizione)
    if livello_base is not _MANCA:
        c.livello_base = _livello(livello_base)
    if rarita is not _MANCA:
        c.rarita = _rarita(rarita)
    if alias is not _MANCA:
        _voce(catalogo.imposta_alias, db, c.voce, alias or ())
    catalogo.definisci(db, c.voce)
    db.flush()
    return c


def archivia(db: Session, creatura_id: int, archiviata: bool = True) -> Creatura:
    """Una specie archiviata non si propone più nel bestiario; i suoi esemplari restano, con PV e status."""
    c = _esiste(db, creatura_id)
    catalogo.imposta_stato(db, c.voce, archiviata)
    return c


def nuovo_esemplare(db: Session, creatura: Creatura, *, nome: str | None = None, livello: int = 0,
                    scontro_id: int | None = None) -> CreaturaIstanza:
    """Un esemplare della specie. `nome` = come si mostra («Lupo A»); vuoto = il nome della specie."""
    e = CreaturaIstanza(creatura_id=creatura.voce_id, nome=(str(nome).strip()[:80] or None) if nome else None,
                        livello=max(0, int(livello or 0)), scontro_id=scontro_id, viva=True, created_at=_ora(),
                        creatura=creatura)
    db.add(e)
    db.flush()
    return e


def esemplare(db: Session, esemplare_id) -> CreaturaIstanza | None:
    return db.get(CreaturaIstanza, esemplare_id) if isinstance(esemplare_id, int) and not isinstance(esemplare_id, bool) else None


def nome_di(e: CreaturaIstanza) -> str:
    return e.nome or e.creatura.voce.nome


def dello_scontro(db: Session, scontro_id: int) -> list[CreaturaIstanza]:
    return list(db.scalars(select(CreaturaIstanza).where(CreaturaIstanza.scontro_id == scontro_id)
                           .order_by(CreaturaIstanza.id)))


def entra_in_scontro(db: Session, esemplare_ids: list[int], scontro_id: int) -> None:
    """Lega allo scontro gli esemplari nati prima che lo scontro avesse un id."""
    for i in esemplare_ids:
        e = esemplare(db, i)
        if e is not None and e.scontro_id is None:
            e.scontro_id = scontro_id
    db.flush()


def segna(e: CreaturaIstanza, viva: bool) -> None:
    if bool(e.viva) != bool(viva):
        e.viva = bool(viva)


def togli_estranei(db: Session, scontro_id: int, presenti: set[int]) -> int:
    """Toglie gli esemplari dello scontro che non sono più fra i suoi combattenti (un «Annulla» dopo aver aggiunto
    creature). Con loro spariscono PV e status (ON DELETE CASCADE). Ritorna quanti."""
    via = [e for e in dello_scontro(db, scontro_id) if e.id not in presenti]
    for e in via:
        db.delete(e)
    if via:
        db.flush()
    return len(via)
