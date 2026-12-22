"""**Commercio non legge mai il guadagno, nemmeno per via indiretta** (D611, D635; tappa 7 del motore economico, D613).

Il guadagno dipende dai prezzi, i prezzi dal Commercio (D606): se il Commercio dipendesse dal guadagno, comprare e
rivendere si alimenterebbe da solo. Qui si trova che cosa, **nelle definizioni del catalogo**, dipende dal guadagno, e
una riga che di lì cambierebbe la statistica con il flag `commercio` non vale, con il motivo (`tace`); l'editor lo dice
prima, con lo stesso elenco. Nulla è rifiutato, e nessun nome conta (D112): decide solo il percorso.

Dipende dal guadagno, a punto fisso:
- lo status che un effetto con la base di formula «voce del guadagno» applica;
- ciò che uno status così porta con sé, lui o un suo antenato: le voci che concede (e ciò che quelle concedono), lo
  status che arriva alla sua scadenza, quello in cui si trasforma, il risultato di una combinazione;
- lo status applicato da un'abilità che c'è solo per quella via, o da un effetto che la guarda (condizione, scalatura,
  costo, consumo su uno status così; una statistica o una derivata che una riga così ha cambiato);
- lo status aggiunto (D120) o di cui cambia l'intensità (D112) per opera di un'abilità o su uno status così.

Vale per la definizione: uno status che un'abilità del genere applica dipende dal guadagno anche quando lo dà il Master a
mano. Fa eccezione lo status generico «Modifica» (flag `stat_mod`), che non dice da sé che cosa cambia: di quello si
guarda l'abilità da cui l'istanza viene.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Callable

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import memo
from . import mech as MECH
from . import tipi_danno as TD
from .catena import catena_di, genitori
from .models import (Abilita, Derivata, Modificatore, Particolarita, PgAbilita, Statistica, Status, StatusIstanza,
                     VoceFlag)

FLAG = "commercio"
FLAG_MODIFICA = "stat_mod"
MOTIVO = "viene dal guadagno, e Commercio non lo legge mai (D611)"


# Ogni tabella ha il suo modulo, e quei moduli usano i modificatori, che usano questo: ognuno registra qui come si
# leggono i suoi legami (`registra`), e questo modulo non importa nessuno di loro
_ARCHI: dict[str, Callable[[Session], list[tuple]]] = {}


def registra(nome: str, leggi: Callable[[Session], list[tuple]]) -> None:
    """`leggi(db)` = le righe di un legame: `concessioni` (fonte, voce concessa), `scadenze` (status, status che arriva),
    `combinazioni` (status, status, risultato), `aggiunte` (abilità, status, status aggiunto), `statistiche` (fonte,
    statistica), `stat_mod` (abilità, statistica, derivata)."""
    _ARCHI[nome] = leggi


@dataclass(frozen=True)
class Dipende:
    """`voci` = le voci del catalogo che dipendono dal guadagno; `modifica` = le abilità il cui status «Modifica» ne
    dipende; `commercio` = le statistiche con il flag."""
    voci: frozenset[int] = frozenset()
    modifica: frozenset[int] = frozenset()
    commercio: frozenset[int] = frozenset()


def _varianti(db: Session) -> list[tuple[int, dict]]:
    """Le varianti che portano una meccanica loro (D1), con l'abilità a cui si aggiunge."""
    return [(a, m) for a, m in db.execute(
        select(PgAbilita.abilita_id, Particolarita.mech).join(PgAbilita, PgAbilita.id == Particolarita.istanza_id)
        .where(Particolarita.tipo == "variante", Particolarita.abilita_id.is_(None))) if isinstance(m, dict)]


def dipende(db: Session) -> Dipende:
    """Che cosa dipende dal guadagno, adesso. Si calcola una volta finché il catalogo non cambia."""
    extra = memo.di_sessione(db, "anello_commercio.varianti", lambda: _varianti(db))
    if extra:
        return memo.di_sessione(db, "anello_commercio.dipende", lambda: _cerca(db, extra), copia=False)
    return memo.di_catalogo(db, "anello_commercio.dipende", lambda: _cerca(db, []), copia=False)


def _vid(x) -> int | None:
    if isinstance(x, int) and not isinstance(x, bool):
        return x
    return TD.voce_di(x)


@dataclass
class _Dati:
    """Ciò che del catalogo serve a seguire i percorsi, letto una volta."""
    mech: list[tuple[int, dict]]
    commercio: set[int]
    concede: dict[int, set[int]] = field(default_factory=lambda: defaultdict(set))
    diventa: dict[int, set[int]] = field(default_factory=lambda: defaultdict(set))
    antenati: dict[int, set[int]] = field(default_factory=dict)
    generici: set[int] = field(default_factory=set)
    combina: list[tuple[int, int, int]] = field(default_factory=list)
    aggiunte: list[tuple[int, int, int]] = field(default_factory=list)
    intensita: list[tuple[int, int]] = field(default_factory=list)
    statistiche: dict[int, set[int]] = field(default_factory=lambda: defaultdict(set))
    derivate: dict[int, set[str]] = field(default_factory=lambda: defaultdict(set))
    lette: dict[str, set[int]] = field(default_factory=dict)
    fede: set[int] = field(default_factory=set)


def _leggi(db: Session, mech: list[tuple[int, dict]]) -> _Dati:
    flag: dict[str, set[int]] = defaultdict(set)
    for vid, f in db.execute(select(VoceFlag.voce_id, VoceFlag.flag)):
        flag[f].add(vid)
    d = _Dati(mech, set(flag[FLAG]), fede=set(flag["fede"]))
    for fonte, cosa in _ARCHI["concessioni"](db):
        d.concede[fonte].add(cosa)
    madri = genitori(db)
    for sid, poi in db.execute(select(Status.voce_id, Status.diventa_id)):
        d.antenati[sid] = set(catena_di(madri, sid)) | {sid}
        if poi is not None:
            d.diventa[sid].add(poi)
    d.generici = {s for s, sopra in d.antenati.items() if sopra & flag[FLAG_MODIFICA]}
    for sid, poi in _ARCHI["scadenze"](db):
        d.diventa[sid].add(poi)
    d.combina, d.aggiunte = _ARCHI["combinazioni"](db), _ARCHI["aggiunte"](db)
    for fonte, stat in _ARCHI["statistiche"](db):
        d.statistiche[fonte].add(stat)
    for abilita, stat, derivata in _ARCHI["stat_mod"](db):
        if stat is not None:
            d.statistiche[abilita].add(stat)
        if derivata:
            d.derivate[abilita].add(derivata)
    for m in db.scalars(select(Modificatore)):
        if m.bersaglio_tipo == "intensita_status" and m.status_id is not None:
            d.intensita.append((m.voce_id, m.status_id))
        elif m.statistica_id is not None:  # il totale, o il contributo che dà alle formule
            d.statistiche[m.voce_id].add(m.statistica_id)
        elif m.derivata:
            d.derivate[m.voce_id].add(m.derivata)
    codici = dict(db.execute(select(Statistica.codice, Statistica.voce_id)).all())
    for chiave, formula in db.execute(select(Derivata.chiave, Derivata.formula)):
        d.lette[chiave] = {x for r in _stat_della_formula(formula)
                           for x in (flag.get(r["flag"], ()) if isinstance(r, dict)
                                     else (r,) if isinstance(r, int) else (codici.get(r),)) if x is not None}
    return d


def _stat_della_formula(n):
    if isinstance(n, dict):
        if "stat" in n:
            yield n["stat"]
        for v in n.values():
            for x in v if isinstance(v, list) else [v]:
                yield from _stat_della_formula(x)


def _cerca(db: Session, extra: list[tuple[int, dict]]) -> Dipende:
    mech = [(a, m) for a, m in db.execute(select(Abilita.voce_id, Abilita.mech).where(Abilita.mech.is_not(None)))
            if isinstance(m, dict)] + extra
    commercio = frozenset(db.scalars(select(VoceFlag.voce_id).where(VoceFlag.flag == FLAG)))
    if not any(MECH.voci_guadagno_citate(m) for _, m in mech):
        return Dipende(commercio=commercio)
    d = _leggi(db, mech)
    voci: set[int] = set()
    modifica: set[int] = set()
    while True:
        prima = (len(voci), len(modifica))
        _un_giro(d, voci, modifica)
        if (len(voci), len(modifica)) == prima:
            return Dipende(frozenset(voci), frozenset(modifica), commercio)


def _un_giro(d: _Dati, voci: set[int], modifica: set[int]) -> None:
    # ciò che le voci trovate portano con sé; uno status porta anche ciò che è dei suoi antenati
    portano = set(voci) | {a for v in voci for a in d.antenati.get(v, ())}

    def segna(sid: int | None, da: int | None = None) -> None:
        """Uno status dipende dal guadagno; se è generico lo si guarda sull'abilità che lo applica."""
        if sid is None:
            return
        if sid in d.generici:
            if da is not None:
                modifica.add(da)
        else:
            voci.add(sid)
    for v in portano:
        voci.update(x for x in d.concede.get(v, ()) if x not in d.generici)
        for x in d.diventa.get(v, ()):
            segna(x)
    for a, b, esito in d.combina:
        if portano & {a, b}:
            segna(esito)
    for abilita, su, aggiunge in d.aggiunte:
        if abilita in voci or su in portano:
            segna(aggiunge, abilita)
    for chi, su in d.intensita:
        if chi in portano:
            for s, sopra in d.antenati.items():
                if su in sopra:
                    segna(s)
    # le statistiche e le derivate che ne sono cambiate, tranne il Commercio: le sue righe non valgono
    stat = {s for v in portano | modifica for s in d.statistiche.get(v, ())}
    for a, m in d.mech:
        if a in modifica:
            stat |= {_vid((e.get("azione") or {}).get("stat")) for e in _effetti(m)} - {None}
    stat -= d.commercio
    derivate = {k for v in portano for k in d.derivate.get(v, ())} | {k for k, lette in d.lette.items() if lette & stat}
    for a, m in d.mech:
        tutta = a in voci or any(_vid(c.get("status")) in portano for c in m.get("costi") or [])
        for e in _effetti(m):
            if tutta or _guarda(e, d, portano, voci, stat, derivate):
                _segna_effetto(e, a, segna, modifica)


def _effetti(m: dict):
    """Gli effetti di una meccanica, senza i figli (li percorre chi legge): quello di un'interazione porta anche lo
    status che consuma e l'abilità dopo cui viene, perché ne dipende."""
    yield from m.get("effetti") or []
    for i in m.get("interazioni") or []:
        if i.get("effetto"):
            yield {**i["effetto"], "_guarda": [i.get("consuma_status")], "_dopo": i.get("dopo")}
    yield from (r["effetto"] for r in m.get("rider") or [] if r.get("effetto"))


def _guarda(e: dict, d: _Dati, portano: set[int], voci: set[int], stat: set[int], derivate: set[str]) -> bool:
    """L'effetto (o un suo figlio: allora si segna tutto l'effetto) legge il guadagno o qualcosa che ne dipende."""
    f = e.get("formula") or {}
    if f.get("base") == MECH.VOCE_GUADAGNO:
        return True
    if f.get("molt") == MECH.STATISTICA and _vid(f.get("stat")) in stat:
        return True
    if f.get("base") == MECH.BASE_POTENZA and stat & d.fede:
        return True
    legge = {"incantesimo": "moltMag", "arma": "moltFis"}.get(f.get("base")) or f.get("molt")
    if legge in derivate:
        return True
    guardati = [x.get("status") for x in (e.get("condizioni") or []) + (e.get("scaling") or [])] + e.get("_guarda", [])
    if any(_vid(x) in portano for x in guardati if x):
        return True
    dopo = e.get("_dopo") or ((e.get("trigger") or {}).get("abilita"))
    if dopo and _vid(dopo) in voci:
        return True
    return any(_guarda(x, d, portano, voci, stat, derivate) for x in e.get("figli") or [])


def _segna_effetto(e: dict, abilita: int, segna, modifica: set[int]) -> None:
    az = e.get("azione") or {}
    if az.get("op") == "status_applica":
        segna(_vid((az.get("applicazione") or {}).get("status_id") or az.get("status")), abilita)
    elif az.get("op") == "stat_mod":
        modifica.add(abilita)
    for x in e.get("figli") or []:
        _segna_effetto(x, abilita, segna, modifica)


# ---------------------------------------------------------------- chi lo legge

def zittisci(db: Session, mods: list[dict]) -> None:
    """Le righe che cambierebbero il Commercio e dipendono dal guadagno ricevono `tace`, con il motivo: restano
    nell'elenco e la spiegazione del numero le mostra (`calcolo.calcola`)."""
    righe = [m for m in mods if m.get("bersaglio_tipo") == "statistica" and not m.get("tace")]
    if not righe:
        return
    d = dipende(db)
    if not (d.voci or d.modifica):
        return
    for m in righe:
        if m.get("statistica_id") not in d.commercio:
            continue
        o = m.get("origine") or {}
        if o.get("tipo") == "istanza_status":
            if _abilita_di(db, o.get("istanza")) & d.modifica:
                m["tace"] = MOTIVO
        elif o.get("id") in d.voci:
            m["tace"] = MOTIVO


def _abilita_di(db: Session, istanza: int | None) -> set[int]:
    """L'abilità da cui viene un'istanza di status (D55)."""
    r = db.get(StatusIstanza, istanza) if istanza is not None else None
    if r is None:
        return set()
    ab = db.scalar(select(PgAbilita.abilita_id).where(PgAbilita.id == r.origine_pg_abilita_id)) \
        if r.origine_pg_abilita_id is not None else None
    return {x for x in (ab, r.origine_voce_id) if x is not None}


def per_editor(db: Session) -> dict:
    """Ciò che serve all'editor per avvisare: le voci che dipendono dal guadagno, le statistiche col flag, il motivo."""
    d = dipende(db)
    return {"voci": sorted(d.voci), "statistiche": sorted(d.commercio), "motivo": MOTIVO}
