"""**Il portatore** (D522): chi può avere abilità, status, oggetti, classi, titoli, talenti, devozioni… Un PG, un PNG e
un esemplare lo sono allo stesso modo. Qui stanno, una volta sola, le corrispondenze fra i tipi («pg», «npc»,
«creatura», come li scrivono le rotte), le classi dei modelli e i nomi; nel database ogni tabella di stato indica il
portatore con `portatore_id` (app/attori.py dice come si legge e chi lo scrive).

Chi cerca le righe di un portatore confronta `Modello.portatore_id == p.portatore_id`; chi ne crea una scrive
`Modello(portatore_id=p.portatore_id)`. Nessuna colonna per tipo."""
from typing import Any, Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import attori
from .models import _TIPI_PORTATORE, Character, CreaturaIstanza, Npc

Portatore = Character | Npc | CreaturaIstanza
TIPI = _TIPI_PORTATORE
MODELLI: dict[str, type] = {"pg": Character, "npc": Npc, "creatura": CreaturaIstanza}  # come le rotte dicono il tipo
CLASSI: tuple[type, ...] = tuple(MODELLI.values())
TIPO: dict[type, str] = {m: t for t, m in MODELLI.items()}
NOMI = {"pg": "PG", "npc": "PNG", "creatura": "Esemplare"}  # i nomi da mostrare
NOMI_PLURALE = {"pg": "PG", "npc": "PNG", "creatura": "Esemplari"}
CAMPO = {t: f"{t}_id" for t in TIPI}  # come i JSON (contenuti, stato di uno scontro, risposte) chiamano il suo id
TIPO_DI_CAMPO = {c: t for t, c in CAMPO.items()}
NEGLI_ELENCHI = {"pg": "pg", "npc": "png", "creatura": "creatura"}  # `tipo` negli elenchi di chi possiede una fonte


def e_portatore(p) -> bool:
    """È un portatore già scritto (ha un id)?"""
    return isinstance(p, CLASSI) and p.id is not None


def tipo_di(p: Portatore) -> str:
    """«pg», «npc» o «creatura»."""
    return TIPO[type(p)]


def livello_di(p: Portatore) -> int:
    return int((p.livello if isinstance(p, CreaturaIstanza) else p.level) or 0)


def prendi(db: Session, tipo: str | None, ident: Any) -> Portatore | None:
    """Il portatore di quel tipo con quell'id; None se il tipo non è di un portatore o non c'è."""
    modello = MODELLI.get(tipo) if isinstance(tipo, str) else None
    if modello is None or isinstance(ident, bool) or not isinstance(ident, int):
        return None
    return db.get(modello, ident)


def entita(db: Session, portatore_id: int | None) -> Portatore | None:
    """Il PG, il PNG o l'esemplare di un `portatore_id`; None se è vuoto o non c'è più."""
    chi = attori.chi_e(db, portatore_id)
    return db.get(MODELLI[chi[0]], chi[1]) if chi is not None else None


def campi(p: Portatore) -> dict[str, int]:
    """{"pg_id": 3}: il portatore come campo e id, la forma dei contenuti, dello stato e dei corpi delle rotte."""
    return {CAMPO[TIPO[type(p)]]: p.id}


def da_campi(db: Session, dati: dict | None) -> Portatore | None:
    """Il portatore indicato da {"pg_id": 3} (o `npc_id`, `creatura_id`); None se non c'è."""
    for campo, ident in (dati or {}).items():
        if campo in TIPO_DI_CAMPO and isinstance(ident, int) and not isinstance(ident, bool):
            return prendi(db, TIPO_DI_CAMPO[campo], ident)
    return None


def detentori(db: Session, modello: Any, *dove: Any) -> list[Portatore]:
    """Chi ha una riga di `modello` (una tabella con `portatore_id`) che soddisfa le condizioni: i PG, poi i PNG, poi
    gli esemplari, per id. Una lettura per tipo."""
    chi = select(modello.portatore_id).where(*dove)
    return [p for m in CLASSI for p in db.scalars(select(m).where(m.portatore_id.in_(chi)).order_by(m.id)).unique()]


def nomi(db: Session, portatore_ids: Iterable[int]) -> dict[int, dict]:
    """{portatore_id: {tipo, id, nome}}, per gli elenchi di chi possiede una fonte (tipo: `NEGLI_ELENCHI`)."""
    ids = set(portatore_ids)
    out: dict[int, dict] = {}
    if not ids:
        return out
    for tipo, m in MODELLI.items():
        if m is CreaturaIstanza:  # il nome di un esemplare può essere quello della specie
            righe = [(e.portatore_id, e.id, e.name) for e in db.scalars(select(m).where(m.portatore_id.in_(ids)))]
        else:
            righe = db.execute(select(m.portatore_id, m.id, m.name).where(m.portatore_id.in_(ids))).all()
        out.update({pid: {"tipo": NEGLI_ELENCHI[tipo], "id": i, "nome": nome} for pid, i, nome in righe})
    return out
