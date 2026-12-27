"""**I pezzi, i progetti e quanto un'abilità ne aiuta un'altra** (D643, D645, D664, D669, D684): ciò che si sa fare. È il
solo modulo che scrive `pezzo*`, `progetto*`, `materiale_richiesto` e `abilita_compatibilita`.

Un pezzo dice che cosa promette, con quale abilità e statistica si fa, che cosa consuma e che cosa cambia nell'oggetto.
Un progetto mette insieme dei pezzi su un oggetto di base. **Dal primo lavoro non cambiano più**
(nome, descrizione e ciò che riguarda la ricetta a parte): per cambiarli se ne fa un altro che dice da quale deriva. Nessuna funzione fa `commit`.
"""
from __future__ import annotations

import math
from typing import Any, Callable

from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session

from . import catalogo, conti_lavoro as C, maestria, oggetti, qualita as QU, rules
from .models import (_EFFETTI_PEZZO, _LEGAMI_ABILITA, _VOCI_VERSIONE, Abilita, AbilitaCompatibilita, CategoriaOggetto, Classe, Conoscenza, Lavoro, LavoroPezzo, MaterialeRichiesto,
                     Oggetto, OggettoRequisito, Opera, Pezzo, PezzoAusiliaria, PezzoEffetto, Progetto, ProgettoPezzo,
                     ProgettoRequisito, ProgettoVersione, Qualita, Statistica, Status, Voce)

VOCI_VERSIONE: tuple[str, ...] = _VOCI_VERSIONE
EFFETTI: tuple[str, ...] = _EFFETTI_PEZZO
LEGAMI: tuple[str, ...] = _LEGAMI_ABILITA
# i nomi che il client mostra (app/vocabolari.py)
NOMI_EFFETTI = {"danno": "Danno base", "durabilita": "Durabilità", "statistica": "Statistica", "abilita": "Abilità",
                "requisito": "Requisito", "uso": "Quanto fa quando lo si usa",
                "alleggerisce": "Requisito, % in meno", "toglie": "Toglie uno status dall'oggetto",
                "smonta": "Smonta l'oggetto"}
NOMI_LEGAMI = {"gemelle": "Gemelle", "compatibili": "Compatibili", "diverse": "Diverse"}
SENZA_VALORE = ("abilita", "toglie", "smonta")
CON_STATISTICA = ("statistica", "requisito", "alleggerisce")
CALCOLATI = ("danno", "durabilita", "statistica", "uso")  # senza un valore scritto li dice la potenza
AUSILIARIE_MAX, EFFETTI_MAX, PEZZI_MAX, MATERIALI_MAX = 3, 10, 20, 20
NUMERO_MAX, COPIE_MAX, GRADO_MAX = 1_000_000_000, 100, 100
_MANCA = object()


class PezzoNonValido(oggetti.OggettoNonValido):
    pass


# ---------------------------------------------------------------- lettura

def _nomi(db: Session, ids) -> dict[int, str]:
    ids = {i for i in ids if i is not None}
    return dict(db.execute(select(Voce.id, Voce.nome).where(Voce.id.in_(ids))).all()) if ids else {}


def _per(righe, campo: str) -> dict[int, list]:
    out: dict[int, list] = {}
    for r in righe:
        out.setdefault(getattr(r, campo), []).append(r)
    return out


def n(v: float) -> str:
    return f"{rules.clean(round(v, 1))}".replace(".", ",")


def testo_effetto(e: dict) -> str:
    v = "secondo la potenza" if e["valore"] is None else n(e["valore"])
    vale = f" ({e['rarita_nome']})" if e.get("rarita_nome") else ""
    return {"danno": f"Danno: {v}", "durabilita": f"Durabilità: {v}", "statistica": f"{e['nome']}: {v}",
            "abilita": f"Dà «{e['nome']}»{vale}", "requisito": f"Chiede {e['nome']} {v}",
            "toglie": f"Toglie «{e['nome']}» dall'oggetto", "uso": f"Quando lo si usa: {v}", "alleggerisce": f"Chiede {e['nome']}: {v}% in meno",
            "smonta": "Smonta l'oggetto"}[e["cosa"]]


def che_toglie(pezzi: Iterable[dict]) -> set[int]:
    """Gli status che quei pezzi levano dall'oggetto (D716)."""
    return {e["status_id"] for p in pezzi for e in p["effetti"] if e["cosa"] == "toglie"}


def smonta(pezzi: Iterable[dict]) -> bool:
    """Disfa l'oggetto (D718): si perde, e ne tornano la base e una parte dei materiali."""
    return any(e["cosa"] == "smonta" for p in pezzi for e in p["effetti"])


def dalla_potenza(p: dict) -> bool:
    """La sua potenza la fa chi lavora; falso se i numeri sono già scritti."""
    return any((e["cosa"] == "abilita" and e["rarita_id"] is None) or (e["cosa"] in CALCOLATI and e["valore"] is None)
               for e in p["effetti"])


def raccoglie(pr: dict, pezzi: Iterable[dict]) -> bool:
    """**Un lavoro in cui non entra niente** (D660, D716): nessun materiale, e i pezzi non cambiano l'oggetto. Quello che esce lo
    si è trovato, non fatto."""
    pezzi = list(pezzi)
    return pr.get("oggetto_id") is not None and bool(pezzi) and not pr["materiali"] and not pr.get("requisiti") \
        and pr.get("livello_richiesto") is None and not any(p["effetti"] or p["materiali"] for p in pezzi)


def _materiali(righe, nomi) -> list[dict]:
    return [{"oggetto_id": m.oggetto_id, "nome": nomi.get(m.oggetto_id, "?"), "quantita": m.quantita} for m in righe]


def pezzi(db: Session, ids=None) -> list[dict]:
    """I pezzi in ordine alfabetico, archiviati compresi; con `ids`, solo quelli."""
    q = select(Pezzo)
    if ids is not None:
        q = q.where(Pezzo.voce_id.in_(set(ids)))
    righe = list(db.scalars(q))
    ids = [r.voce_id for r in righe]
    aus = _per(db.scalars(select(PezzoAusiliaria).where(PezzoAusiliaria.pezzo_id.in_(ids))
                          .order_by(PezzoAusiliaria.ordine)), "pezzo_id")
    eff = _per(db.scalars(select(PezzoEffetto).where(PezzoEffetto.pezzo_id.in_(ids)).order_by(PezzoEffetto.id)), "pezzo_id")
    mat = _per(db.scalars(select(MaterialeRichiesto).where(MaterialeRichiesto.pezzo_id.in_(ids))
                          .order_by(MaterialeRichiesto.id)), "pezzo_id")
    usati = set(db.scalars(select(LavoroPezzo.pezzo_id).distinct()))
    vale = dict(db.execute(select(Abilita.voce_id, Abilita.rarita_id).where(  # D697
        Abilita.voce_id.in_({e.abilita_id for v in eff.values() for e in v if e.abilita_id is not None}))).all())
    nomi = _nomi(db, [x for r in righe for x in (r.abilita_id, r.statistica_id, r.difetto_id, r.deriva_da_id, r.maestria_id)]
                 + list(vale.values())
                 + [x.abilita_id for v in aus.values() for x in v]
                 + [x for v in eff.values() for e in v for x in (e.statistica_id, e.abilita_id, e.status_id)]
                 + [x.oggetto_id for v in mat.values() for x in v])
    out = []
    for r in righe:
        effetti = [{"cosa": e.cosa, "statistica_id": e.statistica_id, "abilita_id": e.abilita_id, "status_id": e.status_id, "valore": e.valore,
                    "nome": nomi.get(e.statistica_id or e.abilita_id or e.status_id, ""), "rarita_id": vale.get(e.abilita_id),
                    "rarita_nome": nomi.get(vale.get(e.abilita_id))} for e in eff.get(r.voce_id, [])]
        out.append({
            "id": r.voce_id, "nome": r.voce.nome, "descrizione": r.voce.descrizione or "",
            "abilita_id": r.abilita_id, "abilita_nome": nomi[r.abilita_id],
            "statistica_id": r.statistica_id, "statistica_nome": nomi[r.statistica_id],
            "ausiliarie": [{"id": a.abilita_id, "nome": nomi[a.abilita_id]} for a in aus.get(r.voce_id, [])],
            "difficolta": r.difficolta, "difetto_id": r.difetto_id, "difetto_nome": nomi.get(r.difetto_id),
            "deriva_da_id": r.deriva_da_id, "deriva_da_nome": nomi.get(r.deriva_da_id),
            "maestria_id": r.maestria_id, "maestria_nome": nomi.get(r.maestria_id),
            "effetti": [{**e, "testo": testo_effetto(e)} for e in effetti],
            "materiali": _materiali(mat.get(r.voce_id, []), nomi),
            "usato": r.voce_id in usati, "archiviato": r.voce.stato == "archiviata"})
    return sorted(out, key=lambda x: x["nome"].lower())


def progetti(db: Session, ids=None) -> list[dict]:
    q = select(Progetto)
    if ids is not None:
        q = q.where(Progetto.voce_id.in_(set(ids)))
    righe = list(db.scalars(q))
    ids = [r.voce_id for r in righe]
    pz = _per(db.scalars(select(ProgettoPezzo).where(ProgettoPezzo.progetto_id.in_(ids)).order_by(ProgettoPezzo.ordine)),
              "progetto_id")
    req = _per(db.scalars(select(ProgettoRequisito).where(ProgettoRequisito.progetto_id.in_(ids))
                          .order_by(ProgettoRequisito.statistica_id)), "progetto_id")
    mat = _per(db.scalars(select(MaterialeRichiesto).where(MaterialeRichiesto.progetto_id.in_(ids))
                          .order_by(MaterialeRichiesto.id)), "progetto_id")
    usati = set(db.scalars(select(Lavoro.progetto_id).distinct()))
    passi = _per(db.scalars(select(ProgettoVersione).where(ProgettoVersione.progetto_id.in_(ids))), "progetto_id")
    da = {r.voce_id: origine(db, r) for r in righe if r.voce_id in passi}
    fatte: dict[int, list[int]] = {}
    for pid, oid in db.execute(select(Opera.progetto_id, Opera.oggetto_id).where(Opera.progetto_id.in_(ids))
                               .order_by(Opera.oggetto_id)):
        fatte.setdefault(pid, []).append(oid)
    con = dict(db.execute(select(Pezzo.voce_id, Pezzo.abilita_id)
                          .where(Pezzo.voce_id.in_({v[0].pezzo_id for v in pz.values()}))).all())
    vale = dict(db.execute(select(Oggetto.voce_id, Oggetto.rarita_id).where(Oggetto.voce_id.in_(
        {x for v in fatte.values() for x in v} | {r.opera_id for r in righe if r.opera_id}))).tuples().all())
    mestiere = {pid: con[v[0].pezzo_id] for pid, v in pz.items()}  # il primo pezzo è la base (D669)
    valori = dict(db.execute(select(Oggetto.voce_id, Oggetto.valore)
                             .where(Oggetto.voce_id.in_({r.oggetto_id for r in righe if r.oggetto_id}))).all())
    nomi = _nomi(db, [x for r in righe for x in (r.oggetto_id, r.categoria_id, r.deriva_da_id, r.qualita_id, r.classe_id)] + list(da.values())
                 + [x for v in fatte.values() for x in v] + list(mestiere.values())
                 + [x.pezzo_id for v in pz.values() for x in v] + [x.statistica_id for v in req.values() for x in v]
                 + [x.oggetto_id for v in mat.values() for x in v])
    out = [{"id": r.voce_id, "nome": r.voce.nome, "descrizione": r.voce.descrizione or "",
            "oggetto_id": r.oggetto_id, "oggetto_nome": nomi.get(r.oggetto_id),
            "categoria_id": r.categoria_id, "categoria_nome": nomi.get(r.categoria_id),
            "livello_richiesto": r.livello_richiesto,
            "quanti": r.quanti, "deriva_da_id": r.deriva_da_id, "deriva_da_nome": nomi.get(r.deriva_da_id),
            "versione": {x.voce: x.passi for x in passi.get(r.voce_id, [])},
            "origine_id": da.get(r.voce_id), "origine_nome": nomi.get(da.get(r.voce_id)),
            "pezzi": [{"id": x.pezzo_id, "nome": nomi[x.pezzo_id]} for x in pz.get(r.voce_id, [])],
            "requisiti": [{"statistica_id": x.statistica_id, "nome": nomi[x.statistica_id], "valore": x.valore}
                          for x in req.get(r.voce_id, [])],
            "materiali": _materiali(mat.get(r.voce_id, []), nomi),
            "qualita_id": r.qualita_id, "qualita_nome": nomi.get(r.qualita_id),
            "opera_id": r.opera_id, "opere": [{"id": x, "nome": nomi[x]} for x in fatte.get(r.voce_id, [])],
            "mestiere_id": mestiere.get(r.voce_id), "mestiere_nome": nomi.get(mestiere.get(r.voce_id)),
            "grado_richiesto": r.grado_richiesto, "grado_suggerito": grado_suggerito(db, [vale[x] for x in ([r.opera_id] if r.opera_id else fatte.get(r.voce_id, []))], valori.get(r.oggetto_id)),
            "classe_id": r.classe_id, "classe_nome": nomi.get(r.classe_id),
            "usato": r.voce_id in usati, "archiviato": r.voce.stato == "archiviata"} for r in righe]
    return sorted(out, key=lambda x: x["nome"].lower())


def origine(db: Session, r: Progetto) -> int:
    """La ricetta originale di cui questa è una versione; se non lo è, lei stessa (D671)."""
    while r.deriva_da_id is not None and db.scalar(select(ProgettoVersione.voce).where(
            ProgettoVersione.progetto_id == r.voce_id).limit(1)) is not None:
        r = db.get(Progetto, r.deriva_da_id)
    return r.voce_id


def grado_suggerito(db: Session, uscite: list[int | None], valore: float | None) -> int | None:
    """A16: guarda alla più alta fra la rarità di ciò che ne è già uscito (D708) e quella del valore in corone, che hanno le stesse
    soglie. Vuoto finché non ne è uscito niente: prima si sa solo chi lo lavora."""
    scala = QU.definizioni(db)
    base = QU.di_base(scala)
    if base is None or not uscite:
        return None
    g = max([C.gradino(x) for x in [*uscite, C.rarita_di(valore or 0)]])
    return C.grado_suggerito(g, base["punti_minimi"] or 1, QU.fondo(scala))


def compatibilita(db: Session) -> list[dict]:
    righe = list(db.scalars(select(AbilitaCompatibilita)))
    nomi = _nomi(db, [x for r in righe for x in (r.abilita_id, r.altra_id)])
    return sorted(({"abilita_id": r.abilita_id, "abilita_nome": nomi[r.abilita_id], "altra_id": r.altra_id,
                    "altra_nome": nomi[r.altra_id], "legame": r.legame} for r in righe),
                  key=lambda x: (x["abilita_nome"].lower(), x["altra_nome"].lower()))


def legami_di(db: Session, abilita_id: int) -> list[tuple[int, str]]:
    """[(altra abilità, legame)]: vale nei due sensi (D664)."""
    A = AbilitaCompatibilita
    return [(r.altra_id if r.abilita_id == abilita_id else r.abilita_id, r.legame)
            for r in db.scalars(select(A).where(or_(A.abilita_id == abilita_id, A.altra_id == abilita_id)))]


def requisiti_di(db: Session, oggetto_id: int) -> dict[int, float]:
    return {r.statistica_id: float(r.valore)
            for r in db.scalars(select(OggettoRequisito).where(OggettoRequisito.oggetto_id == oggetto_id))}


def quanti_con(quantita: int, passi: int) -> int:
    """A29: quante copie di un materiale chiede una versione spostata di quei passi."""
    return max(1, math.floor(quantita * C.versione("lavoro_versione_passo", passi) + 0.5)) if passi else quantita


def requisito_con(valore: float, passi: int) -> float:
    return max(1.0, float(round(valore * C.versione("lavoro_versione_requisiti", passi)))) if passi else valore


def con_versione(pr: dict, pezzi: list[dict]) -> list[dict]:
    """I pezzi con i materiali che chiedono in quella versione della ricetta (D671)."""
    passi = pr["versione"].get("materiali", 0)
    return [{**p, "materiali": [{**m, "quantita": quanti_con(m["quantita"], passi)} for m in p["materiali"]]} for p in pezzi] if passi else pezzi


def requisiti_dopo(prima: dict[int, float], effetti, passi: int = 0) -> dict[int, float]:
    """Che cosa chiede l'oggetto con quegli effetti (D684, D700): prima i requisiti scritti per intero, poi le parti tolte, una
    dopo l'altra, e alla fine quanto li sposta la versione (`passi`, D671). Ciò che l'oggetto non chiede non si abbassa, e un requisito non arriva mai a zero."""
    out, effetti = dict(prima), list(effetti)
    out.update({e["statistica_id"]: e["valore"] for e in effetti if e["cosa"] == "requisito"})
    meno: dict[int, float] = {}
    for e in effetti:
        if e["cosa"] == "alleggerisce" and e["statistica_id"] in out:
            meno[e["statistica_id"]] = meno.get(e["statistica_id"], 1.0) * (1 - e["valore"] / 100)
    out.update({s: min(out[s], max(1.0, float(round(out[s] * m)))) for s, m in meno.items()})
    return {s: requisito_con(v, passi) for s, v in out.items()}


# ---------------------------------------------------------------- controlli

def _intero(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _voce_di(db: Session, modello, vid, che: str):
    r = db.get(modello, vid) if _intero(vid) else None
    if r is None:
        raise PezzoNonValido(f"{che}: scegli una voce del catalogo.")
    return r


def _numero(v, che: str, *, vuoto: bool = True, zero: bool = False) -> float | None:
    if v is None and vuoto:
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) \
            or not (0 <= v if zero else 0 < v) or v > NUMERO_MAX:
        raise PezzoNonValido(f"{che}: un numero {'da 0 in su' if zero else 'maggiore di zero'}"
                             + (", oppure vuoto." if vuoto else "."))
    return float(v)


def _elenco(v, che: str, massimo: int) -> list:
    v = list(v or [])
    if len(v) > massimo:
        raise PezzoNonValido(f"{che}: al massimo {massimo}.")
    return v


def _unici(ids: list, che: str) -> None:
    if len(set(ids)) != len(ids):
        raise PezzoNonValido(f"{che}: la stessa voce c'è due volte.")


def _materiali_validi(db: Session, righe) -> list[dict]:
    out = []
    for g in _elenco(righe, "Materiali", MATERIALI_MAX):
        o = _voce_di(db, Oggetto, g.get("oggetto_id"), "Materiali")
        q = g.get("quantita", 1)
        if not _intero(q) or not 1 <= q <= oggetti.QUANTITA_MAX:
            raise PezzoNonValido(f"«{o.voce.nome}»: quante copie servono, da 1 in su.")
        out.append({"oggetto_id": o.voce_id, "quantita": q})
    _unici([r["oggetto_id"] for r in out], "Materiali")
    return out


def _effetti_validi(db: Session, righe) -> list[dict]:
    out, visti = [], set()
    for g in _elenco(righe, "Che cosa cambia", EFFETTI_MAX):
        cosa = g.get("cosa")
        if cosa not in EFFETTI:
            raise PezzoNonValido(f"Che cosa cambia: uno fra {', '.join(EFFETTI)}.")
        sid = _voce_di(db, Statistica, g.get("statistica_id"), "Statistica").voce_id \
            if cosa in CON_STATISTICA else None
        aid, st = None, None
        if cosa == "smonta" and len(righe) > 1:
            raise PezzoNonValido("Un pezzo che smonta l'oggetto fa solo quello: non ne resta niente da cambiare.")
        if cosa == "toglie":
            st = _voce_di(db, Status, g.get("status_id"), "Status che toglie").voce_id
        if cosa == "abilita":
            a = _voce_di(db, Abilita, g.get("abilita_id"), "Abilità")
            aid = a.voce_id
        valore = _numero(g.get("valore"), "Valore", vuoto=cosa not in ("requisito", "alleggerisce")) if cosa not in SENZA_VALORE else None
        if cosa == "alleggerisce" and valore >= 100:
            raise PezzoNonValido("Un requisito si abbassa di una parte: meno di 100 su cento.")
        chiave = (cosa, sid, aid, st)
        if chiave in visti:
            raise PezzoNonValido("Che cosa cambia: la stessa cosa c'è due volte.")
        visti.add(chiave)
        out.append({"cosa": cosa, "statistica_id": sid, "abilita_id": aid, "status_id": st, "valore": valore})
    if sum(1 for e in out if e["cosa"] in CALCOLATI and e["valore"] is None) > 1:
        raise PezzoNonValido("Un pezzo ha una potenza sola: al massimo un numero lo dice lei, agli altri scrivi il valore. "
                             "Oppure fanne due pezzi.")
    return out


def _ausiliarie_valide(db: Session, principale: int | None, ids) -> list[int]:
    ids = [_voce_di(db, Abilita, x, "Abilità che aiutano").voce_id for x in _elenco(ids, "Abilità che aiutano", AUSILIARIE_MAX)]
    _unici([*([] if principale is None else [principale]), *ids], "Abilità che aiutano")
    return ids


def _requisiti_validi(db: Session, righe) -> list[tuple[int, float]]:
    out = [(_voce_di(db, Statistica, g.get("statistica_id"), "Requisiti").voce_id,
            _numero(g.get("valore"), "Requisiti", vuoto=False)) for g in _elenco(righe, "Requisiti", 50)]
    _unici([s for s, _ in out], "Requisiti")
    return out


def _difetto(db: Session, vid) -> int | None:
    if vid is None:
        return None
    if _voce_di(db, Abilita, vid, "Difetto").sottotipo != "passiva":
        raise PezzoNonValido("Il difetto è un'abilità passiva del catalogo (D647).")
    return vid


def _deriva(db: Session, modello, vid, mio: int | None) -> int | None:
    if vid is None:
        return None
    r, passi = _voce_di(db, modello, vid, "Deriva da"), 0
    while r is not None:
        if r.voce_id == mio or passi > 1000:
            raise PezzoNonValido("Deriva da: farebbe un giro su se stesso.")
        r, passi = (db.get(modello, r.deriva_da_id) if r.deriva_da_id is not None else None), passi + 1
    return vid


def _testi(db: Session, v: Voce, campi: dict) -> None:
    try:
        if campi.get("nome") is not None:
            catalogo.rinomina(db, v, campi["nome"])
        if "descrizione" in campi:
            catalogo.descrivi(db, v, (campi["descrizione"] or "").strip() or None)
        if campi.get("archiviato") is not None and campi["archiviato"] != (v.stato == "archiviata"):
            catalogo.imposta_stato(db, v, campi["archiviato"])
    except catalogo.VoceNonValida as ex:
        raise PezzoNonValido(str(ex)) from None


_TESTI = {"nome", "descrizione", "archiviato"}
RICETTA = {"qualita_id", "opera_id", "grado_richiesto", "classe_id"}  # si scrivono anche dopo il primo lavoro


def _nuova(db: Session, tipo: str, nome: str, descrizione, creata_da) -> Voce:
    try:
        return catalogo.crea(db, tipo, nome, descrizione=(descrizione or "").strip() or None, creata_da=creata_da,
                             stato="definita")
    except catalogo.VoceNonValida as ex:
        raise PezzoNonValido(str(ex)) from None


# ---------------------------------------------------------------- scrittura

def _campi_pezzo(db: Session, r: Pezzo, c: dict) -> None:
    if "abilita_id" in c:
        a = _voce_di(db, Abilita, c["abilita_id"], "Abilità con cui si fa")
        r.abilita_id = a.voce_id
    if "statistica_id" in c:
        r.statistica_id = _voce_di(db, Statistica, c["statistica_id"], "Statistica con cui si fa").voce_id
    if "difficolta" in c:
        r.difficolta = _numero(c["difficolta"], "Difficoltà", zero=True)
    if "difetto_id" in c:
        r.difetto_id = _difetto(db, c["difetto_id"])
    if "deriva_da_id" in c:
        r.deriva_da_id = _deriva(db, Pezzo, c["deriva_da_id"], r.voce_id)


def _righe_pezzo(db: Session, r: Pezzo, c: dict) -> None:
    pid = r.voce_id
    if "ausiliarie" in c or "abilita_id" in c:
        ids = c["ausiliarie"] if "ausiliarie" in c else \
            list(db.scalars(select(PezzoAusiliaria.abilita_id).where(PezzoAusiliaria.pezzo_id == pid)
                            .order_by(PezzoAusiliaria.ordine)))
        ids = _ausiliarie_valide(db, r.abilita_id, ids)
        db.execute(delete(PezzoAusiliaria).where(PezzoAusiliaria.pezzo_id == pid))
        db.add_all(PezzoAusiliaria(pezzo_id=pid, abilita_id=x, ordine=i) for i, x in enumerate(ids))
    if "effetti" in c:
        righe = _effetti_validi(db, c["effetti"])
        db.execute(delete(PezzoEffetto).where(PezzoEffetto.pezzo_id == pid))
        db.add_all(PezzoEffetto(pezzo_id=pid, **x) for x in righe)
    if "materiali" in c:
        righe = _materiali_validi(db, c["materiali"])
        db.execute(delete(MaterialeRichiesto).where(MaterialeRichiesto.pezzo_id == pid))
        db.add_all(MaterialeRichiesto(pezzo_id=pid, **x) for x in righe)
    db.flush()


def controlla_pezzo(db: Session, campi: dict) -> None:
    """Ciò che `crea_pezzo` rifiuterebbe, senza scrivere niente: una proposta si controlla prima che esista (D13). Un campo
    che manca non si guarda."""
    r = Pezzo()
    _campi_pezzo(db, r, campi)
    _ausiliarie_valide(db, r.abilita_id, campi.get("ausiliarie"))
    _effetti_validi(db, campi.get("effetti"))
    _materiali_validi(db, campi.get("materiali"))


def crea_pezzo(db: Session, nome: str, *, descrizione: str | None = None, creata_da: int | None = None, **campi) -> Pezzo:
    r = Pezzo()
    _campi_pezzo(db, r, {"abilita_id": None, "statistica_id": None, **campi})
    v = _nuova(db, "pezzo", nome, descrizione, creata_da)
    r.voce_id = v.id
    db.add(r)
    db.flush()
    _righe_pezzo(db, r, campi)
    return r


def _solo_testi(campi: dict, usato: bool, che: str, anche: set[str] = frozenset()) -> None:
    if usato and set(campi) - _TESTI - anche:
        raise PezzoNonValido(f"{che} è già servito a un lavoro: resta com'è (D263). Per cambiarlo fanne un altro che deriva "
                             "da questo.")


def modifica_pezzo(db: Session, pezzo_id: int, **campi) -> Pezzo:
    r = db.get(Pezzo, pezzo_id)
    if r is None:
        raise PezzoNonValido("Pezzo non trovato.")
    _solo_testi(campi, db.scalar(select(LavoroPezzo.id).where(LavoroPezzo.pezzo_id == pezzo_id).limit(1)) is not None
                or db.scalar(select(Lavoro.id).join(ProgettoPezzo, ProgettoPezzo.progetto_id == Lavoro.progetto_id)
                             .where(ProgettoPezzo.pezzo_id == pezzo_id).limit(1)) is not None, "Questo pezzo")
    prima = r.voce.nome
    _testi(db, r.voce, campi)
    if r.maestria_id is not None:
        maestria.segue_il_nome(db, r, prima)
    _campi_pezzo(db, r, campi)
    _righe_pezzo(db, r, campi)
    return r


def basi(db: Session, ids=None) -> set[int]:
    """Gli oggetti che qualcuno ha imparato come base, smontando (D665): un progetto ci può partire."""
    q = select(Conoscenza.base_id).where(Conoscenza.base_id.is_not(None))
    return set(db.scalars(q if ids is None else q.where(Conoscenza.base_id.in_(ids))))


def _campi_progetto(db: Session, r: Progetto, c: dict) -> None:
    if "oggetto_id" in c:
        if c["oggetto_id"] is not None:
            o = _voce_di(db, Oggetto, c["oggetto_id"], "Oggetto di base")
            if db.get(Opera, o.voce_id) is not None and o.voce_id not in basi(db, [o.voce_id]):
                raise PezzoNonValido("La base è un oggetto del catalogo: per lavorare un'opera, rielabora la sua copia (D683).")
            if o.voce_id in {x.voce_id for x in oggetti.oggetti_valuta(db)}:
                raise PezzoNonValido(f"«{o.voce.nome}» è una moneta: non si lavora.")
        r.oggetto_id = c["oggetto_id"]
    if "categoria_id" in c:
        r.categoria_id = None if c["categoria_id"] is None \
            else _voce_di(db, CategoriaOggetto, c["categoria_id"], "Che cosa si rielabora").voce_id
    if r.categoria_id is not None and r.oggetto_id is not None:
        raise PezzoNonValido("La categoria dice quali oggetti si rielaborano: con un oggetto di base non serve.")
    if "livello_richiesto" in c:
        v = c["livello_richiesto"]
        if v is not None and (not _intero(v) or not 1 <= v <= 9999):
            raise PezzoNonValido("Livello richiesto: un numero intero da 1 in su, oppure vuoto.")
        r.livello_richiesto = v
    if "quanti" in c:
        if not _intero(c["quanti"]) or not 1 <= c["quanti"] <= COPIE_MAX:
            raise PezzoNonValido(f"Quanti ne escono: da 1 a {COPIE_MAX}.")
        r.quanti = c["quanti"]
    if r.oggetto_id is None and (r.quanti or 1) != 1:
        raise PezzoNonValido("Chi rielabora un oggetto lavora una copia sola.")
    if "deriva_da_id" in c:
        r.deriva_da_id = _deriva(db, Progetto, c["deriva_da_id"], r.voce_id)
    if "grado_richiesto" in c:
        v = c["grado_richiesto"]
        if v is not None and (not _intero(v) or not 1 <= v <= GRADO_MAX):
            raise PezzoNonValido(f"Grado richiesto: da 1 a {GRADO_MAX}, oppure vuoto.")
        r.grado_richiesto = v
    if "classe_id" in c:
        r.classe_id = None if c["classe_id"] is None else _voce_di(db, Classe, c["classe_id"], "Classe richiesta").voce_id
    if "qualita_id" in c:
        v = None if c["qualita_id"] is None else _voce_di(db, Qualita, c["qualita_id"], "Qualità della ricetta").voce_id
        if v != r.qualita_id:  # le copie già fatte restano; le prossime sono un'altra opera (D263)
            r.qualita_id, r.opera_id = v, None
    if "opera_id" in c:
        o = None if c["opera_id"] is None else _voce_di(db, Opera, c["opera_id"], "Che cosa esce dalla ricetta")
        if o is not None and (o.progetto_id is None or o.progetto_id != r.voce_id or r.oggetto_id is None):
            raise PezzoNonValido("Che cosa esce dalla ricetta: un'opera nata da questo progetto.")
        r.opera_id = None if o is None else o.oggetto_id


def _cose(db: Session, ids: list[int]) -> dict[int, list[str]]:
    out: dict[int, list[str]] = {}
    for pid, cosa in db.execute(select(PezzoEffetto.pezzo_id, PezzoEffetto.cosa).where(PezzoEffetto.pezzo_id.in_(ids))):
        out.setdefault(pid, []).append(cosa)
    return out


def _righe_progetto(db: Session, r: Progetto, c: dict) -> None:
    pid = r.voce_id
    if "pezzi" in c:
        ids = [_voce_di(db, Pezzo, x, "Pezzi").voce_id for x in _elenco(c["pezzi"], "Pezzi", PEZZI_MAX)]
        if not ids:
            raise PezzoNonValido("Un progetto ha almeno un pezzo.")
        _unici(ids, "Pezzi")
        db.execute(delete(ProgettoPezzo).where(ProgettoPezzo.progetto_id == pid))
        if r.oggetto_id is not None and db.scalar(select(PezzoEffetto.id).where(PezzoEffetto.pezzo_id.in_(ids),
                                                                                PezzoEffetto.cosa == "toglie").limit(1)) is not None:
            raise PezzoNonValido("Un pezzo di questi toglie uno status: serve a un progetto che rielabora un oggetto, non a uno che lo crea.")
        cose = {k: set(v) for k, v in _cose(db, ids).items()}
        if any("smonta" in v for v in cose.values()):
            if any(v - {"smonta"} for v in cose.values()):
                raise PezzoNonValido("Un progetto che smonta un oggetto fa solo quello: gli altri pezzi non devono cambiarlo.")
            if r.oggetto_id is not None or r.livello_richiesto is not None or c.get("requisiti"):
                raise PezzoNonValido("Un progetto che smonta parte da un oggetto che si ha già, e non ne fa un altro.")
        db.add_all(ProgettoPezzo(progetto_id=pid, pezzo_id=x, ordine=i) for i, x in enumerate(ids))
    if "requisiti" in c:
        righe = _requisiti_validi(db, c["requisiti"])
        db.execute(delete(ProgettoRequisito).where(ProgettoRequisito.progetto_id == pid))
        db.add_all(ProgettoRequisito(progetto_id=pid, statistica_id=s, valore=v) for s, v in righe)
    if "materiali" in c:
        righe = _materiali_validi(db, c["materiali"])
        db.execute(delete(MaterialeRichiesto).where(MaterialeRichiesto.progetto_id == pid))
        db.add_all(MaterialeRichiesto(progetto_id=pid, **x) for x in righe)
    db.flush()


def controlla_progetto(db: Session, campi: dict) -> None:
    """Come `controlla_pezzo`, per un progetto; `pezzi` = quelli del catalogo."""
    _campi_progetto(db, Progetto(quanti=1), campi)
    _unici([_voce_di(db, Pezzo, x, "Pezzi").voce_id for x in campi.get("pezzi") or []], "Pezzi")
    _requisiti_validi(db, campi.get("requisiti"))
    _materiali_validi(db, campi.get("materiali"))


def crea_progetto(db: Session, nome: str, *, descrizione: str | None = None, creata_da: int | None = None,
                  **campi) -> Progetto:
    r = Progetto(quanti=1)
    campi = {"pezzi": [], **campi}
    _campi_progetto(db, r, campi)
    v = _nuova(db, "progetto", nome, descrizione, creata_da)
    r.voce_id = v.id
    db.add(r)
    db.flush()
    _righe_progetto(db, r, campi)
    return r


def crea_versione(db: Session, da: Progetto, nome: str, passi: dict[str, int], *, creata_da: int | None = None, **campi) -> Progetto:
    """Una versione di una ricetta (D671): chi la chiama ha già fatto i conti (app/versioni.py). `passi` = quelli dall'originale."""
    r = crea_progetto(db, nome, descrizione=da.voce.descrizione, creata_da=creata_da, deriva_da_id=da.voce_id, **campi)
    db.add_all(ProgettoVersione(progetto_id=r.voce_id, voce=k, passi=v) for k, v in passi.items() if v)
    db.flush()
    return r


def modifica_progetto(db: Session, progetto_id: int, **campi) -> Progetto:
    r = db.get(Progetto, progetto_id)
    if r is None:
        raise PezzoNonValido("Progetto non trovato.")
    _solo_testi(campi, db.scalar(select(Lavoro.id).where(Lavoro.progetto_id == progetto_id).limit(1)) is not None,
                "Questo progetto", RICETTA)
    _testi(db, r.voce, campi)
    _campi_progetto(db, r, campi)
    _righe_progetto(db, r, campi)
    return r


def voci_indicate(dati: dict) -> set[tuple[str, str, str]]:
    """Le voci che i pezzi e i progetti d'esempio indicano, tranne i pezzi, e gli attrezzi e le tecniche (`mezzi`):
    (tipo, sottotipo, nome)."""
    out: set[tuple[str, str, str]] = {(m["tipo"], m["sottotipo"], m["nome"]) for m in dati.get("mezzi", ())}
    for d in dati["pezzi"]:
        out |= {("abilita", "skill", x) for x in (d["abilita"], *d["ausiliarie"])}
        out |= {("statistica", "", d["statistica"]), ("abilita", "passiva", d["difetto"])}
        out |= {("abilita", "passiva", e["abilita"]) for e in d["effetti"] if e.get("abilita")}
        out |= {("statistica", "", e["statistica"]) for e in d["effetti"] if e.get("statistica")}
        out |= {("status", "", e["status"]) for e in d["effetti"] if e.get("status")}
    for d in dati["progetti"]:
        out |= {("oggetto", "", d["oggetto"]), ("categoria_oggetto", "", d.get("categoria"))} | {("statistica", "", k) for k in d["requisiti"]}
    out |= {("oggetto", "", k) for d in (*dati["pezzi"], *dati["progetti"]) for k in d["materiali"]}
    return {k for k in out if k[2] is not None}  # un progetto senza base, un pezzo senza difetto tipico


def semina(db: Session, dati: dict, trova: Callable[[str, str | None, str], list[int]] | None = None) -> list[dict]:
    """I pezzi e i progetti d'esempio (`app/seme/lavoro.json`), che indicano ogni voce per nome. Passano dagli stessi
    controlli di quelli scritti a mano; un nome che il catalogo non ha, o che ne indica due, ferma tutto. Con `trova`
    (app/esempi_lavoro.py) il DB c'è già: valgono anche gli alias, e ciò che c'è resta com'è. Rende che cosa ha fatto."""
    fatti: list[dict] = []

    def cerca(tipo: str, nome: str, sottotipi: tuple[str, ...]) -> list[int]:
        if trova is not None and tipo not in ("pezzo", "progetto"):  # i pezzi nati qui l'indice non li conosce
            return [i for s in (sottotipi or ("",)) for i in trova(tipo, s, nome)]
        return list(db.scalars(select(Voce.id).where(Voce.tipo == tipo, Voce.nome_norm == catalogo.norm(nome),
                                                     *([Voce.sottotipo.in_(sottotipi)] if sottotipi else []))))

    def c_e_gia(tipo: str, nome: str) -> bool:
        gia = trova is not None and bool(cerca(tipo, nome, ()) or trova(tipo, "", nome))
        fatti.append({"tipo": tipo, "nome": nome, "esito": "salta" if gia else "crea", "cambia": [], "errori": []})
        return gia

    def id_di(tipo: str, nome: str | None, *sottotipi: str) -> int | None:
        if nome is None:
            return None
        ids = cerca(tipo, nome, sottotipi) or (trova(tipo, "", nome) if trova is not None else [])
        if len(ids) != 1:
            raise RuntimeError(f"Il file del lavoro indica {tipo} «{nome}», e nel catalogo ce ne sono {len(ids)}.")
        return ids[0]

    def materiali(d: dict) -> list[dict]:
        return [{"oggetto_id": id_di("oggetto", k), "quantita": q} for k, q in d["materiali"].items()]
    for d in dati["pezzi"]:
        if c_e_gia("pezzo", d["nome"]):
            continue
        crea_pezzo(db, d["nome"], descrizione=d["descrizione"], abilita_id=id_di("abilita", d["abilita"], "skill"),
                   statistica_id=id_di("statistica", d["statistica"]),
                   ausiliarie=[id_di("abilita", x, "skill") for x in d["ausiliarie"]],
                   difetto_id=id_di("abilita", d["difetto"], "passiva"), deriva_da_id=id_di("pezzo", d.get("deriva_da")),
                   effetti=[{"cosa": e["cosa"], "statistica_id": id_di("statistica", e.get("statistica")),
                             "abilita_id": id_di("abilita", e.get("abilita"), "passiva", "attiva"),
                             "status_id": id_di("status", e.get("status")), "valore": e.get("valore")}
                            for e in d["effetti"]], materiali=materiali(d))
    for d in dati["progetti"]:
        if c_e_gia("progetto", d["nome"]):
            continue
        crea_progetto(db, d["nome"], descrizione=d["descrizione"], oggetto_id=id_di("oggetto", d["oggetto"]),
                      categoria_id=id_di("categoria_oggetto", d.get("categoria")),
                      quanti=d["quanti"], pezzi=[id_di("pezzo", x) for x in d["pezzi"]],
                      requisiti=[{"statistica_id": id_di("statistica", k), "valore": v} for k, v in d["requisiti"].items()],
                      materiali=materiali(d))
    return fatti


def aggiungi_compatibilita(db: Session, abilita_id: int, righe: list[dict]) -> None:
    """I legami di un mestiere appena nominato (D692): [{abilita_id, legame}]. Una coppia già giudicata resta com'è."""
    ci_sono = {x for x, _ in legami_di(db, abilita_id)}
    nuovi = [{"abilita_id": abilita_id, "altra_id": r["abilita_id"], "legame": r["legame"]} for r in righe
             if r["abilita_id"] not in ci_sono]
    if nuovi:
        imposta_compatibilita(db, [*({k: x[k] for k in ("abilita_id", "altra_id", "legame")} for x in compatibilita(db)), *nuovi])


def imposta_compatibilita(db: Session, righe: Any) -> None:
    """L'elenco intero dei legami: [{abilita_id, altra_id, legame}]. Uno per coppia, comunque sia girata."""
    out: dict[tuple[int, int], str] = {}
    for g in righe or []:
        a = _voce_di(db, Abilita, g.get("abilita_id"), "Compatibilità").voce_id
        b = _voce_di(db, Abilita, g.get("altra_id"), "Compatibilità").voce_id
        if a == b:
            raise PezzoNonValido("Compatibilità: due abilità diverse.")
        if g.get("legame") not in LEGAMI:
            raise PezzoNonValido(f"Compatibilità: una fra {', '.join(LEGAMI)}.")
        k = (min(a, b), max(a, b))
        if k in out:
            raise PezzoNonValido("Compatibilità: la stessa coppia c'è due volte.")
        out[k] = g["legame"]
    db.execute(delete(AbilitaCompatibilita))
    db.add_all(AbilitaCompatibilita(abilita_id=a, altra_id=b, legame=g) for (a, b), g in out.items())
    db.flush()
