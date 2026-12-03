"""**La visione** (D354, D371, revisione 0081): chi guarda che cosa, con che grado, perché. È **l'unico lettore**:
ogni uscita del server che mostra un dato di qualcun altro chiede qui il grado (`grado`), e il Master chiede qui il
perché (`spiega`). Il programma non decide casi (D112, D119): somma fonti.

**La scala** (`GRADI`): nulla < esiste (il nome) < minimo (la fascia, lo stato a parole) < esatto (il valore) <
intero (tutto). Un dato sì/no (uno status) usa solo nulla ed esatto.

**Chi guarda** (l'osservatore): un PG, un PNG, un esemplare di creatura o un'organizzazione; i membri di
un'organizzazione ne ereditano le visioni finché ne fanno parte (D371). Il Master guarda con `master=True`: vede tutto.

**Il dato**: un portatore (PG, PNG, esemplare) e un suo campo (`CAMPI`; `""` = il portatore in sé), oppure
un'istanza di status (campo sempre `""`).

**Le fonti**, il grado che vale è il più alto fra tutte, tranne la prima che vince su tutto:
1. **il Master rivela** (riga `master`): vince su ogni altra fonte, anche se abbassa. La riga del PG vince su quelle
   delle sue organizzazioni; fra organizzazioni vale la più alta. Una riga sul campo vince su quella del portatore in
   sé (`""`), che vale per ogni campo senza riga sua.
2. **esserne parte** (calcolata): il proprio portatore e il proprio famiglio, interi; dei compagni del proprio gruppo
   (`gruppi.stesso_gruppo`, D125) la vita e le risorse esatte (D371);
3. **percepire** (calcolata): arriva con lettura e furtività (passo 3 di D354);
4. **saperlo da un altro** (riga `altri`, con chi l'ha detto).
Senza nessuna fonte vale il **grado di partenza** (regole `visione_partenza_<campo>`, app/regole.py). Di un'istanza
di status il punto di partenza è ancora `visibile_al_giocatore` (D53: esatto se visibile, nulla se nascosto) finché
il passo 3 non lo converte.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from . import famigli, gruppi, regole
from . import organizzazioni as OR
from .accesso import per_id
from .models import _CAMPI_VISIONE, _FONTI_VISIONE, Character, CreaturaIstanza, Npc, Regno, StatusIstanza, Visione, Voce

GRADI = ("nulla", "esiste", "minimo", "esatto", "intero")
NULLA, ESISTE, MINIMO, ESATTO, INTERO = range(len(GRADI))
CAMPI = _CAMPI_VISIONE
FONTI = _FONTI_VISIONE
MASTER, ALTRI = FONTI
NOTA_MAX = 500
# D371: dei compagni di gruppo si vedono esatte la vita e le risorse, non statistiche né scheda
CAMPI_DEI_COMPAGNI = ("vita", "risorse")

# come le rotte indicano chi guarda e che cosa: tipo -> (modello, colonna dell'osservatore, colonna del dato)
OSSERVATORI = {"pg": (Character, "pg_id"), "npc": (Npc, "npc_id"), "creatura": (CreaturaIstanza, "creatura_id"),
               "organizzazione": (Regno, "regno_id")}
DATI = {"pg": (Character, "di_pg_id"), "npc": (Npc, "di_npc_id"), "creatura": (CreaturaIstanza, "di_creatura_id"),
        "status": (StatusIstanza, "di_status_id")}
_COL_OSS = {m: c for m, c in OSSERVATORI.values()}
_COL_DATO = {m: c for m, c in DATI.values()}
_TIPO_OSS = {m: t for t, (m, _) in OSSERVATORI.items()}
_TIPO_DATO = {m: t for t, (m, _) in DATI.items()}


class VisioneNonValida(ValueError):
    pass


class NonTrovata(VisioneNonValida):
    pass


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _id(x) -> int | None:
    return x.voce_id if isinstance(x, Regno) else getattr(x, "id", None)


def nome_grado(g: int) -> str:
    return GRADI[max(NULLA, min(INTERO, int(g)))]


# ---------------------------------------------------------------- chi e che cosa, per le rotte

def osservatore(db: Session, tipo: str, oid) -> Any:
    m = OSSERVATORI.get(tipo)
    x = per_id(db, m[0], oid) if m else None
    if x is None:
        raise NonTrovata(f"Chi guarda non c'è: {tipo} {oid}.")
    return x


def dato(db: Session, tipo: str, did) -> Any:
    m = DATI.get(tipo)
    x = per_id(db, m[0], did) if m else None
    if x is None:
        raise NonTrovata(f"Il dato non c'è: {tipo} {did}.")
    return x


def _nome(db: Session, x) -> str:
    if isinstance(x, Regno):
        return OR.nome_org(db, x.voce_id)
    if isinstance(x, StatusIstanza):
        voce = db.get(Voce, x.status_id)
        return x.etichetta or (voce.nome if voce else f"status {x.id}")
    from .status_istanze import nome_di
    return nome_di(x)


def chiave_api(db: Session, x, *, dato_: bool = False) -> dict:
    """{tipo, id, nome}: come le rotte indicano chi guarda o il dato."""
    tipo = (_TIPO_DATO if dato_ else _TIPO_OSS)[type(x)]
    return {"tipo": tipo, "id": _id(x), "nome": _nome(db, x)}


def _chiave(oss, dat, campo: str, fonte: str) -> str:
    return f"{_COL_OSS[type(oss)]}:{_id(oss)}|{_COL_DATO[type(dat)]}:{_id(dat)}|{campo}|{fonte}"


# ---------------------------------------------------------------- lettura

@dataclass
class _Fonte:
    fonte: str  # master, parte, compagno, altri, partenza
    grado: int
    perche: str
    riga_id: int | None = None


@dataclass
class Lettore:
    """Le visioni di un osservatore, lette una volta (le sue righe e quelle delle sue organizzazioni). `master`: il
    Master guarda, vede tutto."""
    db: Session
    oss: Any = None
    master: bool = False
    _righe: list[Visione] = field(default_factory=list, init=False)
    _orgs: dict[int, str] = field(default_factory=dict, init=False)

    def __post_init__(self) -> None:
        if self.master or self.oss is None:  # senza osservatore (uno spettatore): solo il grado di partenza
            return
        if type(self.oss) not in _COL_OSS:
            raise VisioneNonValida("Chi guarda è un PG, un PNG, un esemplare o un'organizzazione.")
        if not isinstance(self.oss, Regno):
            self._orgs = {r.voce_id: r for r in OR.di(self.db, self.oss, archiviate=False)}
        conds = [getattr(Visione, _COL_OSS[type(self.oss)]) == _id(self.oss)]
        if self._orgs:
            conds.append(Visione.regno_id.in_(list(self._orgs)))
        self._righe = list(self.db.scalars(select(Visione).where(or_(*conds)).order_by(Visione.id)))

    def _sue(self, dat, campo: str, fonte: str) -> list[Visione]:
        col = _COL_DATO[type(dat)]
        return [r for r in self._righe if getattr(r, col) == _id(dat) and r.campo == campo and r.fonte == fonte]

    def _del_master(self, dat, campo: str) -> _Fonte | None:
        """La riga del Master che vale: sul campo, altrimenti sul portatore in sé; quella dell'osservatore vince su
        quelle delle sue organizzazioni, fra queste la più alta."""
        for c in ((campo, "") if campo else ("",)):
            righe = self._sue(dat, c, MASTER)
            if not righe:
                continue
            proprie = [r for r in righe if r.regno_id is None or isinstance(self.oss, Regno)]
            r = proprie[0] if proprie else max(righe, key=lambda x: x.grado)
            chi = "" if r in proprie else f" all'organizzazione {_nome(self.db, self._orgs[r.regno_id])}"
            su = "" if c == campo else " (sul portatore in sé)"
            return _Fonte(MASTER, r.grado, f"Il Master l'ha rivelato{chi}{su}.", r.id)
        return None

    def fonti(self, dat, campo: str = "") -> list[_Fonte]:
        """Tutte le fonti che danno un grado su quel dato, la prima che vale per prima."""
        _controlla(dat, campo)
        if self.master:
            return [_Fonte("master", INTERO, "Il Master vede tutto.")]
        m = self._del_master(dat, campo)
        if m is not None:
            return [m]
        out: list[_Fonte] = []
        oss, db = self.oss, self.db
        if isinstance(dat, StatusIstanza):
            g = ESATTO if dat.visibile_al_giocatore else NULLA
            out.append(_Fonte("partenza", g, "Uno status visibile." if g else "Uno status nascosto (D53)."))
        else:
            if type(oss) is type(dat) and oss.id == dat.id:
                out.append(_Fonte("parte", INTERO, "È lui stesso."))
            elif isinstance(dat, CreaturaIstanza) and isinstance(oss, Character) and famigli.padrone_id(db, dat) == oss.id:
                out.append(_Fonte("parte", INTERO, "È il suo famiglio."))
            elif campo in CAMPI_DEI_COMPAGNI and not isinstance(oss, Regno) and gruppi.stesso_gruppo(db, oss, dat):
                out.append(_Fonte("compagno", ESATTO, "È un compagno del suo gruppo."))
            out.append(_Fonte("partenza", regole.visione_partenza(db, campo), "Il grado di partenza (regola del Master)."))
        for c in ((campo, "") if campo else ("",)):
            for r in self._sue(dat, c, ALTRI):
                da = _da(db, r)
                chi = _nome(db, da) if da is not None else "qualcuno"
                out.append(_Fonte(ALTRI, r.grado, f"Gliel'ha detto {chi}.", r.id))
        out.sort(key=lambda f: -f.grado)
        return out

    def grado(self, dat, campo: str = "") -> int:
        return self.fonti(dat, campo)[0].grado


def _controlla(dat, campo: str) -> None:
    if type(dat) not in _COL_DATO:
        raise VisioneNonValida("Il dato è un PG, un PNG, un esemplare o un'istanza di status.")
    if campo not in CAMPI:
        raise VisioneNonValida(f"Campo sconosciuto: «{campo}» (oggi: {', '.join(c for c in CAMPI if c)}).")
    if isinstance(dat, StatusIstanza) and campo:
        raise VisioneNonValida("Di uno status si vede lo status in sé: nessun campo.")


def grado(db: Session, oss, dat, campo: str = "", *, master: bool = False) -> int:
    """Il grado con cui `oss` vede `dat` (e il suo `campo`). Per molte letture dello stesso osservatore: `Lettore`."""
    return Lettore(db, oss, master).grado(dat, campo)


def spiega(db: Session, oss, dat, campo: str = "", *, master: bool = False) -> dict:
    """Il perché, per il Master: il grado che vale e tutte le fonti, la vincente per prima."""
    fs = Lettore(db, oss, master).fonti(dat, campo)
    return {"grado": fs[0].grado, "nome_grado": nome_grado(fs[0].grado),
            "fonti": [{"fonte": f.fonte, "grado": f.grado, "nome_grado": nome_grado(f.grado), "perche": f.perche,
                       "riga_id": f.riga_id} for f in fs]}


# ---------------------------------------------------------------- la vista di uno scontro (D354, passo 2)

def vista_scontro(db: Session, state: dict, oss, propri=()) -> "E.Vista":
    """**Ciò che `oss` vede dei combattenti di uno scontro** (o dello stato di lavoro di un gesto), per il motore
    (`engine.Vista`): per ogni combattente che è un portatore salvato i gradi del `Lettore`; chi non lo è (un'evocazione,
    un bersaglio «a voce», una creatura senza esemplare) vale la partenza. `propri` = gli id dei combattenti di chi
    guarda (i suoi PG e le loro evocazioni): li vede interi. `oss` None = uno spettatore senza PG: la partenza.
    Delle istanze di status: il grado di quelle su cui chi guarda ha una riga (il Master le mostra o le nasconde)."""
    from . import engine as E
    from . import status as ST
    from . import status_istanze as SI
    lettore = Lettore(db, oss)
    campi = E.CAMPI_VISTA
    gradi: dict[str, dict] = {}
    for cid, cb in (state.get("combattenti") or {}).items():
        if cid in propri:
            gradi[cid] = {k: INTERO for k in campi}
            continue
        p = SI.portatore(db, ST.portatore_di(cb))
        if p is not None and type(p) in _COL_DATO:
            gradi[cid] = {k: lettore.grado(p, k) for k in campi}
    istanze = {r.di_status_id: lettore.grado(db.get(StatusIstanza, r.di_status_id))
               for r in lettore._righe if r.di_status_id is not None and db.get(StatusIstanza, r.di_status_id)}
    return E.Vista(gradi, {k: regole.visione_partenza(db, k) for k in campi}, istanze, regole.stato_grave_sotto(db))


# ---------------------------------------------------------------- scrittura (il Master)

def rivela(db: Session, oss, dat, campo: str, g: int, *, fonte: str = MASTER, da=None, nota: str = "") -> Visione:
    """Scrive (o cambia) una visione: una per osservatore, dato, campo e fonte. `da` (solo fonte `altri`): il PG o il
    PNG che l'ha detto."""
    _controlla(dat, campo)
    if type(oss) not in _COL_OSS:
        raise VisioneNonValida("Chi guarda è un PG, un PNG, un esemplare o un'organizzazione.")
    if fonte not in FONTI:
        raise VisioneNonValida(f"Fonte sconosciuta: «{fonte}» (oggi: {', '.join(FONTI)}).")
    if isinstance(g, bool) or not isinstance(g, int) or not NULLA <= g <= INTERO:
        raise VisioneNonValida(f"Il grado va da {NULLA} ({GRADI[NULLA]}) a {INTERO} ({GRADI[INTERO]}).")
    if da is not None and (fonte != ALTRI or not isinstance(da, (Character, Npc))):
        raise VisioneNonValida("Chi l'ha detto si indica solo per «saperlo da un altro», ed è un PG o un PNG.")
    nota = str(nota or "").strip()
    if len(nota) > NOTA_MAX:
        raise VisioneNonValida(f"La nota è lunga al massimo {NOTA_MAX} caratteri.")
    k = _chiave(oss, dat, campo, fonte)
    v = db.scalar(select(Visione).where(Visione.chiave == k))
    if v is None:
        v = Visione(chiave=k, campo=campo, fonte=fonte, **{_COL_OSS[type(oss)]: _id(oss), _COL_DATO[type(dat)]: _id(dat)})
        db.add(v)
    v.grado, v.nota, v.at = g, nota, _ora()
    v.da_pg_id = da.id if isinstance(da, Character) else None
    v.da_npc_id = da.id if isinstance(da, Npc) else None
    db.flush()
    return v


def togli(db: Session, vid) -> None:
    v = per_id(db, Visione, vid)
    if v is None:
        raise NonTrovata(f"Visione non trovata: {vid}.")
    db.delete(v)
    db.flush()


def _da(db: Session, v: Visione) -> Any:
    """Chi l'ha detto (fonte `altri`): il PG o il PNG, se c'è ancora."""
    return db.get(Character, v.da_pg_id) if v.da_pg_id else db.get(Npc, v.da_npc_id) if v.da_npc_id else None


def _portatore_di(db: Session, v: Visione, colonne: dict) -> Any:
    for m, c in colonne.items():
        if getattr(v, c) is not None:
            return db.get(m, getattr(v, c))
    return None


def per_api(db: Session, v: Visione) -> dict:
    oss, dat = _portatore_di(db, v, _COL_OSS), _portatore_di(db, v, _COL_DATO)
    da = _da(db, v)
    return {"id": v.id, "osservatore": chiave_api(db, oss), "dato": chiave_api(db, dat, dato_=True), "campo": v.campo,
            "grado": v.grado, "nome_grado": nome_grado(v.grado), "fonte": v.fonte,
            "da": {"tipo": "pg" if isinstance(da, Character) else "npc", "id": da.id, "nome": _nome(db, da)} if da else None,
            "nota": v.nota, "at": v.at}


def elenco(db: Session, oss=None) -> list[Visione]:
    """Le visioni scritte, di un osservatore se si indica (solo le sue righe, non quelle ereditate)."""
    q = select(Visione)
    if oss is not None:
        q = q.where(getattr(Visione, _COL_OSS[type(oss)]) == _id(oss))
    return list(db.scalars(q.order_by(Visione.id)))
