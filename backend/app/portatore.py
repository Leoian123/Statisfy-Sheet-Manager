"""**Il portatore** (D522): chi può avere abilità, status, oggetti, classi, titoli, talenti, devozioni… Un PG, un PNG e
un esemplare lo sono allo stesso modo. Qui stanno, una volta sola, le corrispondenze fra i tipi («pg», «npc»,
«creatura», come li scrivono le rotte), le classi dei modelli e i nomi; nel database ogni tabella di stato indica il
portatore con `portatore_id` (app/attori.py dice come si legge e chi lo scrive).

Chi cerca le righe di un portatore confronta `Modello.portatore_id == p.portatore_id`; chi ne crea una scrive
`Modello(portatore_id=p.portatore_id)`. Nessuna colonna per tipo."""
from dataclasses import dataclass, field
from typing import Any, Iterable

from sqlalchemy import event, select
from sqlalchemy.orm import Session, object_session

from . import attori
from .models import _DEL_CORPO, _TIPI_PORTATORE, Character, CreaturaIstanza, Npc, OggettoIstanza, PgAbilita, StatusIstanza, UsoAbilita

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


@dataclass(eq=False)
class Copia:
    """**La copia di un oggetto come portatore dei suoi status** (D661, D715). I suoi status sono istanze come quelle di
    chiunque e passano dalle stesse regole (app/status_istanze.py). Non ha altro: né abilità, né vita, né statistiche; per
    questo non è un `e_portatore`, e chi legge quelle cose non la incontra. `note` = ciò che un cambio dei suoi status ha
    dato o tolto a chi ce l'ha."""
    ist: OggettoIstanza
    note: list[str] = field(default_factory=list)

    @property
    def id(self) -> int:
        return self.ist.id

    @property
    def portatore_id(self) -> int | None:
        return self.ist.suo_portatore_id

    @property
    def name(self) -> str:
        return f"«{self.ist.oggetto.voce.nome}»"

    def di_chi(self) -> "Portatore | None":
        """Chi ce l'ha."""
        return entita(object_session(self.ist), self.ist.portatore_id)


CAMPO_COPIA = "copia_id"


def copia(db: Session, copia_id: Any) -> Copia | None:
    ist = db.get(OggettoIstanza, copia_id) if isinstance(copia_id, int) and not isinstance(copia_id, bool) else None
    return Copia(ist) if ist is not None else None


def con_status(db: Session, portatore_id: int | None) -> "Portatore | Copia | None":
    """Chi porta un'istanza di status: un PG, un PNG, un esemplare, o la copia di un oggetto (D715)."""
    chi = attori.chi_e(db, portatore_id)
    return copia(db, chi[1]) if chi is not None and chi[0] == attori.COPIA else entita(db, portatore_id)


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
    return db.get(MODELLI[chi[0]], chi[1]) if chi is not None and chi[0] in MODELLI else None


def campi(p: "Portatore | Copia") -> dict[str, int]:
    """{"pg_id": 3}: il portatore come campo e id, la forma dei contenuti, dello stato e dei corpi delle rotte."""
    return {CAMPO_COPIA if isinstance(p, Copia) else CAMPO[TIPO[type(p)]]: p.id}


def da_campi(db: Session, dati: dict | None) -> "Portatore | Copia | None":
    """Il portatore indicato da {"pg_id": 3} (o `npc_id`, `creatura_id`, `copia_id`); None se non c'è."""
    if (dati or {}).get(CAMPO_COPIA) is not None:
        return copia(db, dati[CAMPO_COPIA])
    for campo, ident in (dati or {}).items():
        if campo in TIPO_DI_CAMPO and isinstance(ident, int) and not isinstance(ident, bool):
            return prendi(db, TIPO_DI_CAMPO[campo], ident)
    return None


# ---------------------------------------------------------------- il corpo e la personalità (D590)

def corpo(p: Any) -> Any:
    """Chi ha il corpo: di una personalità il suo PNG, di chiunque altro lui stesso. La vita, gli status, le
    statistiche, le abilità, gli oggetti e la memoria stanno lì."""
    if isinstance(p, Npc) and p.corpo_id is not None:
        s = object_session(p)
        return (s.get(Npc, p.corpo_id) if s is not None else None) or p
    return p


def volto(p: Any) -> Any:
    """Chi si incontra adesso: di un PNG la personalità in scena, di chiunque altro lui stesso."""
    p = corpo(p)
    if isinstance(p, Npc) and p.in_scena_id is not None:
        s = object_session(p)
        return (s.get(Npc, p.in_scena_id) if s is not None else None) or p
    return p


def tutte(p: Npc) -> list[Npc]:
    """Le personalità del PNG: prima quella che ha il corpo."""
    p = corpo(p)
    s = object_session(p)
    return [p, *(s.scalars(select(Npc).where(Npc.corpo_id == p.id).order_by(Npc.id)) if s is not None else ())]


def visto(db: Session, cb: dict, p: Any) -> Any:
    """Chi si vede al posto del combattente `cb` del portatore `p`: la personalità che era in scena (`volto`)."""
    i = (cb or {}).get("volto")
    return (db.get(Npc, i) if i is not None else None) or p


def campi_visti(p: Any, v: Any = None) -> dict[str, int]:
    """Il portatore come campo e id (`campi`), con la personalità che si vedeva se non era lui stesso."""
    v = v if v is not None else volto(p)
    return {**campi(p), **({"volto_id": v.id} if v is not p else {})}


@event.listens_for(Session, "before_flush")
def _del_corpo(session: Session, _ctx, _istanze) -> None:
    """**Punto unico di D590 in scrittura**: una riga del corpo (`models._DEL_CORPO`) scritta a nome di una personalità va al corpo; un uso e
    uno status causato ricordano la personalità che era in scena (`volto_id`)."""
    with session.no_autoflush:
        for o in list(session.new):
            if not isinstance(o, _DEL_CORPO):
                continue
            pid = o.portatore_id
            n = _npc(session, pid)
            if n is not None and n.corpo_id is not None:
                o.portatore_id = corpo(n).portatore_id
            if isinstance(o, (UsoAbilita, StatusIstanza)) and o.volto_id is None:
                if isinstance(o, StatusIstanza):
                    pid = o.usata_da_portatore_id
                elif o.istanza_id is not None:
                    r = session.get(PgAbilita, o.istanza_id)
                    pid = r.portatore_id if r is not None else None
                n = _npc(session, pid)
                if n is not None and volto(n) is not n:
                    o.volto_id = volto(n).id


def _npc(session: Session, portatore_id: int | None) -> Npc | None:
    chi = attori.chi_e(session, portatore_id) if portatore_id is not None else None
    return session.get(Npc, chi[1]) if chi is not None and chi[0] == "npc" else None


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
