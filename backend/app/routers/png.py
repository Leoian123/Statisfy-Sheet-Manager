"""Sezione PNG: preset componibili, schede semplificate, comparse (solo Master).

I preset sono voci del catalogo (D515) che il Master scrive in Catalogo › Preset (`/api/preset`): qui si leggono e
basta. Gli strati si indicano per id (P-6): `ruolo_id`, `eta_id`, `razza_id`, `regno_id`, `possedimento_id`. Le schede nate dai preset stanno nella tabella `npcs` (la stessa dell'archivio PNG), con nome e
livello nelle colonne e il resto in `scheda`. Vita e danno non si salvano: «combattimento» li calcola al momento.
"""
from __future__ import annotations

import re

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..accesso import per_id, pg_esistente
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Npc, User
from ..png import archivio
from ..png import controlla as K
from ..png import dati as D
from ..png import genera as G
from ..png.componi import ErroreStrato, componi, vista
from .. import fonti_mondo, modificatori, personalita, preset, reputazione, risorse, rules, statistiche
from .. import portatore as PT
from ..serialize import npc_out, scheda_di
from . import crea_in_blocco as CB
from .. import in_blocco as IB
from .. import risposte as RISP
from ..rotte import fai

router = APIRouter(prefix="/api/png", tags=["png"], dependencies=[Depends(require_master)])


class Luogo(BaseModel):
    """Il luogo di un PNG, per id (D515, P-6): `zona_id` = il possedimento di una zona scritta (porta regno e tipo di
    luogo; non colloca il PNG), oppure `regno_id` + `insediamento_id` (un tipo di possedimento). Le chiavi di prima
    (`regno`, `insediamento`, `zona`) valgono ancora; un id vince sulla chiave."""
    model_config = ConfigDict(extra="forbid")
    regno: str | None = Field(None, max_length=60)
    insediamento: str | None = Field(None, max_length=30)
    zona: str | None = Field(None, max_length=80)
    regno_id: int | None = None
    insediamento_id: int | None = None
    zona_id: int | None = None

    def luogo(self) -> dict:
        return {k: v for k, v in (("regno", self.regno), ("insediamento", self.insediamento), ("zona", self.zona)) if v}


class Strati(Luogo):
    """Gli strati: il ruolo (`ruolo_id`, un preset), l'età (`eta_id`), la razza (`razza_id`), il luogo e i ritocchi.
    Senza età e razza valgono «adulto» e «umano»."""
    ruolo: str | None = Field(None, max_length=60)
    eta: str = Field("adulto", max_length=30)
    razza: str = Field("umano", max_length=60)
    ruolo_id: int | None = None
    eta_id: int | None = None
    razza_id: int | None = None
    ritocchi: list[Annotated[str, Field(max_length=120)]] = Field(default_factory=list, max_length=20)


_IDS = ("ruolo_id", "eta_id", "razza_id", "regno_id", "insediamento_id", "zona_id")


def _per_id(db: Session, data: BaseModel, cat: D.Catalogo) -> dict:
    """Gli strati della richiesta come chiavi del motore: le chiavi scritte, poi gli id che vincono (P-6). Un id del
    luogo toglie le chiavi con cui si mescolerebbe: la zona per id prende il posto di regno e tipo, il regno o il tipo
    per id quello della zona."""
    d = data.model_dump()
    ids = {k: d.get(k) for k in _IDS if d.get(k) is not None}
    for campo, tolte in (("zona_id", ("regno", "insediamento", "zona")), ("regno_id", ("regno", "zona")),
                         ("insediamento_id", ("insediamento", "zona"))):
        if campo in ids:
            d.update(dict.fromkeys(tolte))
    try:
        d.update(CB.strati_per_id(db, ids, cat))
    except CB.CreaNonValido as ex:
        raise HTTPException(422, str(ex)) from None
    if not d.get("ruolo"):
        raise HTTPException(422, "Scegli il ruolo (`ruolo_id`).")
    for k in _IDS:
        d.pop(k, None)
    d["luogo"] = {k: d[k] for k in ("regno", "insediamento", "zona") if d.get(k)}
    return d


class NuovoIn(Strati):
    seme: int | None = Field(None, ge=1, le=2**31)
    salva: bool = False
    partita: str | None = Field(None, max_length=40, pattern=r"^[\w-]+$")
    nome: str | None = Field(None, max_length=100)
    livello: int | None = Field(None, ge=1, le=999)
    genere: Literal["m", "f"] | None = None
    campi: dict[str, Annotated[str, Field(max_length=500)]] = Field(default_factory=dict, max_length=20)
    ritratto: dict | None = None


class ComparseIn(Luogo):
    quante: int = Field(5, ge=1, le=30)
    ruoli: list[str] | None = Field(None, max_length=20)
    ruoli_id: list[int] | None = Field(None, max_length=20)  # P-6: i ruoli fra cui pescare, per id
    seme: int | None = Field(None, ge=1, le=2**31)
    salva: bool = False


class AggiornaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    partita: str | None = Field(None, max_length=40, pattern=r"^[\w-]+$")
    giorno: int | None = Field(None, ge=0, le=100_000)
    affinita: int | None = Field(None, ge=-20, le=20)
    eccezione: bool = False
    prima_impressione: bool = False
    motivo: str = Field("", max_length=500)
    memoria: list[Annotated[str, Field(max_length=300)]] = Field(default_factory=list, max_length=20)
    legami: list[Annotated[str, Field(max_length=300)]] = Field(default_factory=list, max_length=20)
    morto: str | None = Field(None, max_length=300)
    annulla_morte: bool = False


# Campi della scheda che il Master riscrive a mano (le rose pescate sono spunti da riscrivere sul posto)
CAMPI_SCRIVIBILI = {"vuole", "teme", "difetto", "forestieri", "prezzo", "vita", "contraddizione", "voce", "tratti",
                    "sa", "dicerie", "puo_dare", "conta", "perche_qui", "motivo", "corporatura", "addestramento",
                    "profilo", "mestiere", "ricchezza", "genere", "eta", "ritratto", "completa"}


class SchedaPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, min_length=1, max_length=100)
    livello: int | None = Field(None, ge=1, le=999)
    campi: dict[str, Any] = Field(default_factory=dict)
    possedimento_id: int | None = None  # D496: dove sta; null esplicito = in nessun possedimento


def _errore(x: Exception) -> HTTPException:
    return HTTPException(422, str(x))


def _partita(db: Session, partita: str | None) -> str:
    return partita or archivio.partita(db)


def _cat(db: Session) -> D.Catalogo:
    """I preset dal catalogo del database (D515, app/preset.py), con l'identità dei regni (D289)."""
    return preset.per_motore(db)


def _usati(db: Session) -> set[str]:
    return archivio.nomi_usati(db)


def _npc(db: Session, npc_id: int) -> Npc:
    n = per_id(db, Npc, npc_id)
    if n is None:
        raise HTTPException(404, "PNG non trovato.")
    if not n.scheda:
        raise HTTPException(409, "Questo PNG è stato scritto a mano prima della sezione PNG: non ha una scheda dai preset.")
    return n


def _salva(db: Session, s: dict, n: Npc | None = None) -> Npc:
    return archivio.salva(db, s, n)


def _immagini(r: Any) -> dict:
    """Ritratto: descrizione e al più 6 immagini, ognuna già ridotta dal browser (data URL, al più 300 kB)."""
    if not isinstance(r, dict):
        raise HTTPException(422, "Ritratto non valido.")
    imm = r.get("immagini") or []
    if not isinstance(imm, list) or len(imm) > 6:
        raise HTTPException(422, "Al più 6 immagini per PNG.")
    out = []
    for i in imm:
        if not isinstance(i, dict):
            raise HTTPException(422, "Immagine non valida.")
        src = str(i.get("src") or "")
        if not re.fullmatch(r"data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+", src) or len(src) > 300_000:
            raise HTTPException(422, "Immagine non valida o troppo grande (massimo 300 kB dopo la riduzione).")
        out.append({"id": str(i.get("id") or "")[:40], "src": src, "principale": bool(i.get("principale")),
                    "nota": str(i.get("nota") or "")[:200]})
    if out and not any(x["principale"] for x in out):
        out[0]["principale"] = True
    return {"descrizione": str(r.get("descrizione") or "")[:2000], "immagini": out}


@router.get("/catalogo", responses=RISP.forma(RISP.CatalogoPng))
def catalogo(db: Session = Depends(get_db)):
    """Gli strati fra cui si sceglie, **per id** (D515, P-6): `id` = il preset (di una razza, la razza del catalogo;
    di un regno, l'organizzazione; di un tipo di luogo, il tipo di possedimento; di una zona, il possedimento), `nome` =
    il suo nome, `chiave` = il segno con cui il motore e le schede già nate lo indicano."""
    cat = _cat(db)
    def eredita(f):
        e = cat.per_pid.get(f.eredita) if f.eredita is not None else None
        return e.id if e is not None else None
    def voci(d, razze=False):
        return [{"id": cat.razze_id.get(k) if razze else f.id, "chiave": k, "preset_id": f.id,
                 "nome": f.nome,
                 "descrizione": f.descrizione or (f.dati or {}).get("descrizione"), "eredita_id": eredita(f)}
                for k, f in d.items()]
    tipi = {}
    for p in cat.preset:
        for (g, k), (_, i) in zip(p.ambiti, p.ambiti_id):
            if g == "insediamento" and i is not None:
                tipi.setdefault(k, i)
    zone = {k: p for p in cat.preset for (g, k), (_, i) in zip(p.ambiti, p.ambiti_id) if g == "zona" and len(p.ambiti) == 1}
    return {"ruoli": voci(cat.ruoli), "eta": voci(cat.eta), "razze": voci(cat.razze, razze=True),
            # D289: i regni del database con una chiave; `id` = l'organizzazione
            "regni": [{"id": (v or {}).get("id"), "chiave": k, "nome": (v or {}).get("nome") or k}
                      for k, v in (cat.regni.dati or {}).items()],
            "insediamenti": [{"id": tipi.get(k), "chiave": k, "nome": _nome_tipo(cat, k)} for k in cat.tipi_luogo],
            "zone": [{"id": zone[k].ambiti_id[0][1] if k in zone else None, "chiave": k, "nome": (v or {}).get("nome") or k,
                      "regno": (v or {}).get("regno"), "insediamento": (v or {}).get("insediamento")}
                     for k, v in (cat.zone.dati or {}).items()],
            "modello_numeri": (cat.regole.dati or {}).get("modello_numeri_png"),
            "fasce_affinita": reputazione.fasce_affinita(db)}  # D535


def _nome_tipo(cat: D.Catalogo, k: str) -> str:
    p = next((p for p in cat.preset if len(p.ambiti) == 1 and p.ambiti[0] == ("insediamento", k)), None)
    return p.nome if p is not None else k


@router.post("/componi", responses=RISP.forma(RISP.Composizione))
def componi_preset(data: Strati, db: Session = Depends(get_db)):
    cat = _cat(db)
    d = _per_id(db, data, cat)
    try:
        return vista(componi(d["ruolo"], d["eta"], d["razza"], d["luogo"], d["ritocchi"], cat))
    except (ErroreStrato, ValueError, OverflowError) as x:
        raise _errore(x)


@router.get("/confronta/{ruolo_id}", responses=RISP.forma(RISP.ConfrontoPng))
def confronta(ruolo_id: int, regno_id: int | None = None, insediamento_id: int | None = None,
              db: Session = Depends(get_db)):
    """Le varianti di razza di un ruolo (un preset, per id) rispetto all'umano adulto; il luogo per id, di partenza un
    villaggio di Valeria."""
    cat = _cat(db)
    d = _per_id(db, Strati(ruolo_id=ruolo_id, regno_id=regno_id, insediamento_id=insediamento_id), cat)
    luogo = {"regno": d["luogo"].get("regno") or "valeria", "insediamento": d["luogo"].get("insediamento") or "villaggio"}
    try:
        return G.confronta(d["ruolo"], luogo, cat=cat)
    except (ErroreStrato, ValueError, OverflowError) as x:
        raise _errore(x)


@router.post("/nuovo", responses=RISP.forma(RISP.NuovoOut))
def nuovo(data: NuovoIn, db: Session = Depends(get_db)):
    """Compone, pesca e propone una scheda. Con `salva` (in partita) la salva subito come bozza."""
    cat = _cat(db)
    d = _per_id(db, data, cat)
    bozza = {k: v for k, v in d.items() if k not in ("salva", "partita", "ritratto", "luogo")} | d["luogo"]
    try:
        out = G.da_bozza(bozza, _usati(db), cat=cat)
    except (ErroreStrato, ValueError, OverflowError) as x:
        raise _errore(x)
    if out["scheda"] is None:
        raise HTTPException(422, "; ".join(out["errori"]))
    if data.ritratto is not None:
        out["scheda"]["ritratto"] = _immagini({**data.ritratto, "descrizione": data.ritratto.get("descrizione")
                                               or out["scheda"]["ritratto"]["descrizione"]})
    if data.salva:
        s = out["scheda"]
        s["stato"] = {_partita(db, data.partita): dict(s["stato_iniziale"])}
        n = _salva(db, s)
        db.commit()
        out["npc"] = npc_out(n)
    return out


@router.post("/comparse", responses=RISP.forma(RISP.PngComparseNuovoEsito))
def comparse(data: ComparseIn, db: Session = Depends(get_db)):
    cat = _cat(db)
    d = _per_id(db, Strati(ruolo="-", **data.model_dump(include=set(Luogo.model_fields))), cat)
    ruoli = list(data.ruoli or [])
    for i in data.ruoli_id or []:
        k = next((k for k, p in cat.ruoli.items() if p.id == i), None)
        if k is None:
            raise HTTPException(422, f"ruoli_id {i}: non è un ruolo.")
        ruoli.append(k)
    try:
        out = G.comparse(d["luogo"], data.quante, ruoli or None, data.seme, _usati(db), cat=cat)
    except (ErroreStrato, ValueError, OverflowError) as x:
        raise _errore(x)
    if data.salva:
        out["npc"] = []
        for r in out["comparse"]:
            n = Npc(name=r["nome"][:100], level=r["livello"], role=r["ruolo"],
                    place=r["provenienza"]["luogo"], history=[], dettaglio="comparsa",
                    scheda={k: v for k, v in r.items() if k not in archivio.IN_COLONNA})
            db.add(n)
            db.flush()
            archivio.razza_e_pezzi(db, n, r.get("razza"), r.get("per_id"))  # per id (D515, P-4)
            out["npc"].append(n)
        db.commit()
        out["npc"] = [npc_out(n) for n in out["npc"]]
    return out


@router.get("/schede", responses=RISP.forma(list[RISP.Npc]))
def schede(luogo: str | None = None, db: Session = Depends(get_db)):
    # D590: con chi ha più personalità, anche senza scheda
    q = select(Npc).where(or_(Npc.scheda.is_not(None), Npc.corpo_id.is_not(None),
                              Npc.id.in_(select(Npc.corpo_id).where(Npc.corpo_id.is_not(None))))).order_by(Npc.id)
    out = [npc_out(n) for n in db.scalars(q)]
    return [x for x in out if not luogo or (x["place"] or "").startswith(luogo)]


class PngInBlocco(BaseModel):
    """D495: i PNG scelti e i campi da dare a tutti (`luogo`, `possedimento_id`)."""
    model_config = ConfigDict(extra="forbid")
    ids: list[int] = Field(..., min_length=1, max_length=IB.MAX)
    campi: dict


Rif = Annotated[str, Field(min_length=1, max_length=30)]
Chiave = Annotated[str, Field(min_length=2, max_length=31)]   # «png:12» o «@madre»


class PngDaCreare(Strati):
    """Un PNG dal generatore (gli strati), con ciò che è già deciso: nome, livello, genere, campi della scheda. Gli
    strati si indicano anche **per id** (D515, P-4): `ruolo_id` ed `eta_id` (un preset), `razza_id`, `regno_id`;
    `possedimento_id` dà regno, insediamento e zona che non sono scritti. Un id vince sulla chiave."""
    rif: Rif
    ruolo: str | None = Field(None, max_length=60)
    ruolo_id: int | None = None
    eta_id: int | None = None
    razza_id: int | None = None
    regno_id: int | None = None
    nome: str | None = Field(None, max_length=100)
    livello: int | None = Field(None, ge=1, le=999)
    genere: Literal["m", "f"] | None = None
    seme: int | None = Field(None, ge=1, le=2**31)
    campi: dict[str, Annotated[str, Field(max_length=500)]] = Field(default_factory=dict, max_length=20)
    possedimento_id: int | None = None


class PersonaDaCreare(BaseModel):
    """Un segnaposto nella mappa del Master: un nome e una nota, senza scheda (diventa PNG dalla mappa)."""
    model_config = ConfigDict(extra="forbid")
    rif: Rif
    nome: str = Field(min_length=1, max_length=60)
    nota: str = Field("", max_length=300)


class LegameDaCreare(BaseModel):
    model_config = ConfigDict(extra="forbid")
    da: Chiave
    a: Chiave
    tipo_id: int = Field(gt=0, lt=2 ** 62)  # D519: un tipo di legame del catalogo
    nota: str = Field("", max_length=300)
    reciproco: bool = False
    visibile_a: list[int] = Field(default_factory=list, max_length=50)


class MembroDaCreare(BaseModel):
    model_config = ConfigDict(extra="forbid")
    chi: Chiave
    organizzazione_id: int
    rango_id: int | None = None


class CreaInBloccoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    png: list[PngDaCreare] = Field(default_factory=list, max_length=CB.MAX_RIGHE)
    persone: list[PersonaDaCreare] = Field(default_factory=list, max_length=CB.MAX_RIGHE)
    legami: list[LegameDaCreare] = Field(default_factory=list, max_length=CB.MAX_RIGHE)
    membri: list[MembroDaCreare] = Field(default_factory=list, max_length=CB.MAX_RIGHE)
    partita: str | None = Field(None, max_length=40, pattern=r"^[\w-]+$")
    prova: bool = False


@router.get("/in-blocco/vocabolario", responses=RISP.forma(RISP.Vocabolario))
def vocabolario(db: Session = Depends(get_db)):
    """D496: in una chiamata i valori che `POST /api/png/in-blocco` accetta, per chi scrive la richiesta (un assistente):
    gli strati del generatore (anche per id, D515), i tipi di legame, le organizzazioni con i ranghi, i possedimenti, i PG e i nodi già
    nella mappa del Master (PNG e persone), ognuno con la sua chiave."""
    from .legami import Ctx
    from .. import organizzazioni as OR
    cat = _cat(db)
    ctx = Ctx(db)
    return {
        "ruoli": sorted(cat.ruoli), "eta": sorted(cat.eta), "razze": sorted(cat.razze),
        "regni": sorted((cat.regni.dati or {})), "insediamenti": list(cat.tipi_luogo),
        "zone": [{"zona": k, "nome": (v or {}).get("nome")} for k, v in (cat.zone.dati or {}).items()],
        # D515 (P-4): gli stessi strati per id (`ruolo_id`, `eta_id`, `razza_id`, `regno_id` di una riga)
        "strati_id": {"ruoli": [{"chiave": k, "ruolo_id": p.id} for k, p in sorted(cat.ruoli.items())],
                      "eta": [{"chiave": k, "eta_id": p.id} for k, p in sorted(cat.eta.items())],
                      "razze": [{"chiave": k, "razza_id": cat.razze_id.get(k)} for k in sorted(cat.razze)],
                      "regni": [{"chiave": k, "regno_id": (v or {}).get("id")}
                                for k, v in sorted((cat.regni.dati or {}).items())]},
        "tipi_legame": [{"tipo_id": t["id"], "nome": t["nome"]} for t in ctx.tipi.values() if not t["archiviata"]],
        "organizzazioni": [{"organizzazione_id": r.voce_id, "key": f"org:{r.voce_id}", "nome": r.voce.nome,
                            "ranghi": [{"rango_id": g["id"], "nome": g["nome"]} for g in OR.per_api(db, r).get("ranghi", [])]}
                           for r in OR.tutte(db, archiviate=False)],
        "possedimenti": [{"possedimento_id": p.id, "key": f"pos:{p.id}", "nome": p.nome} for p in ctx.pos.values()],
        "pg": [{"key": f"pg:{c.id}", "nome": c.name} for c in ctx.pg.values()],
        "png": [{"key": f"png:{n.id}", "nome": n.name, "ruolo": n.role} for n in ctx.png.values()],
        "persone": [{"key": f"per:{x.id}", "nome": x.nome} for x in ctx.per.values() if x.char_id is None],
    }


@router.post("/in-blocco", responses=RISP.forma(RISP.CreaInBloccoEsito))
def crea_in_blocco(data: CreaInBloccoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D496: PNG, persone segnaposto, legami e membri in una richiesta; tutto o niente (`app/crea_in_blocco.py`)."""
    from .legami import _SCRIVI   # le scritture della mappa una alla volta, come le rotte dei legami
    with _SCRIVI:
        try:
            out = CB.crea(db, data.model_dump() | {"autore_id": user.id}, cat=_cat(db), usati=_usati(db),
                          partita=_partita(db, data.partita))
        except CB.CreaNonValido as ex:
            db.rollback()
            raise HTTPException(422, str(ex)) from None
        db.commit()
    return out


@router.patch("/schede/in-blocco", responses=RISP.forma(RISP.PngSchedeInBloccoModificaEsito))
def png_in_blocco(data: PngInBlocco, db: Session = Depends(get_db)):
    """D495: lo stesso luogo a più PNG; tutto o niente. → {cambiati, nomi, testo}."""
    out = fai(IB.InBloccoNonValido, IB.png, db, data.ids, data.campi)
    db.commit()
    return out


@router.patch("/schede/{npc_id}", responses=RISP.forma(RISP.PngSchedeModificaEsito))
def ritocca(npc_id: int, data: SchedaPatch, db: Session = Depends(get_db)):
    """Riscrive a mano i campi di una scheda (le rose pescate sono spunti). Mai i valori derivati."""
    n = _npc(db, npc_id)
    fuori = [k for k in data.campi if k not in CAMPI_SCRIVIBILI]
    if fuori:
        raise HTTPException(422, f"Campi non modificabili qui: {', '.join(fuori)}. "
                                 "Vita e danno non si scrivono: si calcolano con «combattimento».")
    if n.dettaglio == "comparsa" and set(data.campi) - {"ritratto"}:
        raise HTTPException(409, "Una comparsa è una riga: promuovila a scheda prima di riscriverne i campi.")
    s = scheda_di(n)
    campi = _valida_campi(data.campi, s, _cat(db))
    s.update(campi)
    for k in [k for k in campi if k != "ritratto"]:
        if k in (s.get("da_ritoccare") or []):
            s["da_ritoccare"].remove(k)
        s.setdefault("origine", {})[k] = "scritto a mano"
    nome = " ".join((data.nome or "").split())
    if data.nome is not None and not nome:
        raise HTTPException(422, "Il nome non può essere vuoto.")
    if nome:
        s["nome"] = nome
    if data.livello:
        s["livello"] = data.livello
        s.setdefault("origine", {})["livello"] = "scritto a mano"
    _salva(db, s, n)
    if "possedimento_id" in data.model_fields_set:
        try:
            archivio.colloca(db, n, data.possedimento_id)
        except archivio.LuogoNonValido as ex:
            raise HTTPException(404, str(ex)) from None
    db.commit()
    avvisi = K.controlla_schede([scheda_di(n)], _cat(db)).vista()
    return {"npc": npc_out(n), **avvisi, "note": fonti_mondo.note_raccolte(db)}  # D515: ciò che il luogo consegna


TESTI_SCHEDA = {"vuole", "teme", "difetto", "forestieri", "prezzo", "vita", "contraddizione", "voce", "perche_qui", "motivo"}
LISTE_SCHEDA = {"tratti", "sa", "dicerie", "puo_dare"}


def _valida_campi(campi: dict[str, Any], s: dict, cat: D.Catalogo) -> dict:
    """Ogni campo scritto a mano con il suo tipo: testi brevi, elenchi di testi, valori delle scale. Un tipo sbagliato
    salvato romperebbe la scheda in tutte le schermate che la mostrano."""
    reg = cat.regole.dati or {}
    out: dict[str, Any] = {}
    for k, v in campi.items():
        if k in TESTI_SCHEDA:
            if v is not None and not isinstance(v, str):
                raise HTTPException(422, f"«{k}» dev'essere un testo.")
            out[k] = " ".join((v or "").split())[:500] or None
        elif k in LISTE_SCHEDA:
            if not isinstance(v, list) or len(v) > 20 or not all(isinstance(x, str) for x in v):
                raise HTTPException(422, f"«{k}» dev'essere un elenco di al più 20 testi.")
            out[k] = [t for t in (" ".join(x.split())[:200] for x in v) if t]
        elif k in ("corporatura", "addestramento", "ricchezza", "conta", "genere"):
            ammessi = D.SCALE.get(k) or (list(reg.get("conta") or {}) if k == "conta" else ["m", "f"])
            if v not in ammessi:
                raise HTTPException(422, f"«{k}»: {v!r} non è ammesso (si può: {', '.join(ammessi)}).")
            out[k] = v
        elif k == "profilo":
            if not isinstance(v, dict) or any(a not in D.STATISTICHE or b not in D.SCALE["profilo"] for a, b in v.items()):
                raise HTTPException(422, "«profilo»: STR, DEX, VIT, INT con bassa, media o alta.")
            out[k] = {**(s["profilo"] if isinstance(s.get("profilo"), dict) else {}), **v}
        elif k == "mestiere":
            if v is None:
                out[k] = None
            elif (not isinstance(v, dict) or not isinstance(v.get("nome"), str) or not v["nome"].strip()
                  or v.get("grado") not in (None, *D.GRADI)):
                raise HTTPException(422, "«mestiere»: {nome, grado} con grado da I a X, oppure nessuno.")
            else:
                out[k] = {"nome": " ".join(v["nome"].split())[:100], "grado": v.get("grado")}
        elif k == "eta":
            eta = {**(s["eta"] if isinstance(s.get("eta"), dict) else {"fase": None, "apparente": None, "vera": None})}
            if not isinstance(v, dict):
                raise HTTPException(422, "«eta»: {apparente, vera}.")
            for a in ("apparente", "vera"):
                if a in v:
                    x = v[a]
                    if x is not None and (not isinstance(x, int) or isinstance(x, bool) or not 0 <= x <= 10_000):
                        raise HTTPException(422, f"«eta.{a}»: un numero di anni da 0 a 10.000.")
                    eta[a] = x
            out[k] = eta
        elif k == "ritratto":
            out[k] = _immagini(v)
        elif k == "completa":
            # scheda completa (Sistema_PNG §4): sezioni di testi brevi, unite a quelle che ci sono
            if s.get("dettaglio") != "completa":
                raise HTTPException(409, "Solo una scheda completa ha background, obiettivi e quest: promuovila prima.")
            if not isinstance(v, dict) or not all(isinstance(x, dict) and all(isinstance(t, str) for t in x.values()) for x in v.values()):
                raise HTTPException(422, "«completa»: sezioni con campi di testo.")
            att = dict(s.get("completa") or {})
            for sez, campi_sez in v.items():
                if sez not in ("background", "obiettivi", "quest") or not set(campi_sez) <= {
                        "origine", "eventi_formativi", "relazioni", "segreti", "breve", "lungo", "conflitti", "principale", "secondarie", "ganci"}:
                    raise HTTPException(422, f"«completa.{sez}»: campo sconosciuto.")
                att[sez] = {**(att.get(sez) or {}), **{a: " ".join(t.split())[:1000] for a, t in campi_sez.items()}}
            out[k] = att
    return out


@router.get("/schede/{npc_id}/combattimento", responses=RISP.forma(RISP.Combattimento))
def combattimento(npc_id: int, db: Session = Depends(get_db)):
    """Calcolato dai dati della scheda, non salvato."""
    npc = _npc(db, PT.corpo(_png(db, npc_id)).id)  # D590: i numeri sono del corpo
    mods = modificatori.del_portatore(db, npc)  # gli status che il PNG ha addosso e le sue specializzazioni (passo 8)

    def massimi(stats: list[dict]) -> dict:
        righe = statistiche.annota(db, stats)
        sue = risorse.per_scheda(db, righe)
        vita = next((r for r in sue if r["code"] == "hp"), None)
        return {**rules.resource_maxes(rules.con_modificatori({"stats": righe, "risorse": sue}, mods)),
                "formula_vita": rules.formula_text_of(vita["max"]) if vita else ""}  # la formula è del catalogo
    return G.combattimento(scheda_di(npc), _cat(db), massimi=massimi)


@router.post("/schede/{npc_id}/promuovi", responses=RISP.forma(RISP.PngSchedePromuoviNuovoEsito))
def promuovi(npc_id: int, db: Session = Depends(get_db)):
    n = _npc(db, npc_id)
    try:
        out = G.promuovi(scheda_di(n), _usati(db) - {n.name}, cat=_cat(db))
    except ErroreStrato as x:
        raise HTTPException(422, f"Questo PNG non si può promuovere: {x}")
    except (ValueError, KeyError, TypeError):
        raise HTTPException(422, "Questo PNG non si può promuovere: la sua scheda è incompleta.")
    if out["errori"]:
        raise HTTPException(422, "; ".join(out["errori"]))
    _salva(db, out["scheda"], n)
    db.commit()
    return {"npc": npc_out(n), "avvisi": out["avvisi"]}


@router.post("/schede/{npc_id}/aggiorna", responses=RISP.forma(RISP.PngSchedePromuoviNuovoEsito))
def aggiorna(npc_id: int, data: AggiornaIn, db: Session = Depends(get_db)):
    """Dopo una sessione: affinità, memoria, legami, stato. Non tocca mai i preset."""
    n = _npc(db, npc_id)
    if n.dettaglio == "comparsa":
        raise HTTPException(409, "Una comparsa non ha stato: promuovila a scheda.")
    ev = data.model_dump(exclude={"partita"})
    out = G.aggiorna(scheda_di(n), _partita(db, data.partita), ev, cat=_cat(db))
    _salva(db, out["scheda"], n)
    db.commit()
    return {"npc": npc_out(n), "avvisi": out["avvisi"]}


@router.get("/schede/{npc_id}/riga", responses=RISP.forma(RISP.PngSchedeRigaEsito))
def riga(npc_id: int, db: Session = Depends(get_db)):
    return G.riga_zona(scheda_di(_npc(db, npc_id)))


@router.get("/controlla", responses=RISP.forma(RISP.Controllo))
def controlla(db: Session = Depends(get_db)):
    schede = [scheda_di(n) for n in db.scalars(select(Npc).where(Npc.scheda.is_not(None)))]
    return K.controlla(schede, _cat(db))


# ---------------------------------------------------------------- D508: dove si trova, gli altri nomi, da esemplare

def _png(db: Session, npc_id: int) -> Npc:
    """Un PNG qualunque, anche scritto a mano o promosso da un esemplare (senza scheda dai preset)."""
    n = per_id(db, Npc, npc_id)
    if n is None:
        raise HTTPException(404, "PNG non trovato.")
    return n


class SiTrovaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    possedimento_id: int | None = None  # null = in nessun luogo noto


@router.put("/schede/{npc_id}/si-trova", responses=RISP.forma(RISP.PngSchedeSiTrovaScrittoEsito))
def si_trova(npc_id: int, data: SiTrovaIn, db: Session = Depends(get_db)):
    """D508: dove il PNG si trova adesso (in custodia, in arresto, fuggito…), un possedimento per id; separato da
    «Vive a» (D496). Vale per ogni PNG, anche senza scheda della sezione PNG."""
    from .. import persone
    n = _png(db, npc_id)
    try:
        persone.trova_a(db, PT.corpo(n), data.possedimento_id)
    except persone.PromozioneNonValida as ex:
        raise HTTPException(404, str(ex)) from None
    db.commit()
    return {"npc": npc_out(n), "note": fonti_mondo.note_raccolte(db)}


class AliasIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=100)


@router.post("/schede/{npc_id}/alias", status_code=201, responses=RISP.forma(RISP.PngSchedeAliasNuovoEsito, 201))
def nuovo_alias(npc_id: int, data: AliasIn, db: Session = Depends(get_db)):
    """D508: un altro nome del PNG, nascosto a tutti finché il Master non lo rivela («Rivela a…», dato `alias`)."""
    from .. import png_nomi
    n = _png(db, npc_id)
    try:
        a = png_nomi.aggiungi(db, n, data.nome)
    except png_nomi.NomeNonValido as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return {"npc": npc_out(n), "alias": png_nomi.alias_api(a)}


@router.delete("/alias/{alias_id}", responses=RISP.forma(RISP.PngAliasToltoEsito))
def togli_alias(alias_id: int, db: Session = Depends(get_db)):
    """D508: toglie un altro nome del PNG, con chi lo conosceva."""
    from .. import png_nomi
    try:
        n = png_nomi.togli(db, alias_id)
    except png_nomi.NomeNonValido as ex:
        raise HTTPException(404, str(ex)) from None
    db.commit()
    return {"npc": npc_out(n)}


# ---------------------------------------------------------------- D589, D590: le personalità

def _personalita(f, *a, **k):
    try:
        return f(*a, **k)
    except personalita.PersonalitaNonValida as ex:
        raise HTTPException(409, str(ex)) from None


class PersonalitaIn(BaseModel):
    """Una personalità nuova (`nome`), oppure un PNG già scritto che è la stessa persona (`npc_id`)."""
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, min_length=1, max_length=100)
    ruolo: str = Field("", max_length=200)
    npc_id: int | None = Field(None, gt=0, lt=2 ** 62)


@router.post("/schede/{npc_id}/personalita", status_code=201,
             responses=RISP.forma(RISP.PngSchedeSiTrovaScrittoEsito, 201))
def nuova_personalita(npc_id: int, data: PersonalitaIn, db: Session = Depends(get_db)):
    """D589: un'altra personalità del PNG. La risposta è la personalità aggiunta. Per chi l'ha incontrata non cambia
    nulla: nessuno sa che è la stessa persona finché il Master non lo rivela."""
    n = _png(db, npc_id)
    if (data.nome is None) == (data.npc_id is None):
        raise HTTPException(422, "Scrivi il nome di una personalità nuova, oppure scegli un PNG che c'è già.")
    p = (_personalita(personalita.crea, db, n, data.nome, ruolo=data.ruolo) if data.npc_id is None
         else _personalita(personalita.unisci, db, n, _png(db, data.npc_id)))
    db.commit()
    return {"npc": npc_out(p), "note": fonti_mondo.note_raccolte(db)}


@router.delete("/schede/{npc_id}/personalita", responses=RISP.forma(RISP.PngSchedeSiTrovaScrittoEsito))
def separa_personalita(npc_id: int, db: Session = Depends(get_db)):
    """D589: la personalità torna un PNG a sé, con un corpo suo."""
    p = _personalita(personalita.separa, db, _png(db, npc_id))
    db.commit()
    return {"npc": npc_out(p), "note": fonti_mondo.note_raccolte(db)}


@router.put("/schede/{npc_id}/in-scena", responses=RISP.forma(RISP.PngAliasToltoEsito))
def in_scena(npc_id: int, db: Session = Depends(get_db)):
    """D590: da adesso chi incontra questo PNG incontra questa personalità."""
    n = _png(db, npc_id)
    personalita.metti_in_scena(db, n)
    db.commit()
    return {"npc": npc_out(n)}


class IdentitaIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pg_id: int = Field(gt=0, lt=2 ** 62)
    npc_ids: list[int] = Field(max_length=50)  # due o più personalità; vuoto = non lo sa più


@router.put("/schede/{npc_id}/identita", responses=RISP.forma(RISP.PngAliasToltoEsito))
def rivela_identita(npc_id: int, data: IdentitaIn, db: Session = Depends(get_db)):
    """D590: quel PG sa che queste personalità sono la stessa persona. Gli altri PG no."""
    n = _png(db, npc_id)
    _personalita(personalita.sa, db, pg_esistente(db, data.pg_id), n, data.npc_ids)
    db.commit()
    return {"npc": npc_out(n)}


class DaEsemplareIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, max_length=100)


@router.post("/da-esemplare/{esemplare_id}", status_code=201,
             responses=RISP.forma(RISP.PngSchedeSiTrovaScrittoEsito, 201))
def da_esemplare(esemplare_id: int, data: DaEsemplareIn | None = None, db: Session = Depends(get_db)):
    """D508: l'esemplare di una creatura diventa un PNG con tutto ciò che ha (app/persone.py). Fuori da uno scontro;
    dentro uno scontro in corso passa dalla plancia (`/api/scontri/{id}/combattenti/{cid}/diventa-png`)."""
    from .. import creature, incontri, persone
    e = creature.esemplare(db, esemplare_id)
    if e is None:
        raise HTTPException(404, "Esemplare non trovato.")
    s = incontri.scontro_attivo(db)
    if s is not None and any(c.get("creatura_id") == e.id for c in (s.state or {}).get("combattenti", {}).values()):
        raise HTTPException(409, "L'esemplare è nello scontro in corso: fallo diventare PNG dalla plancia dello scontro.")
    try:
        n, note = persone.promuovi(db, e, nome=(data.nome if data else None))
    except persone.PromozioneNonValida as ex:
        raise HTTPException(409, str(ex)) from None
    db.commit()
    return {"npc": npc_out(n), "note": note}
