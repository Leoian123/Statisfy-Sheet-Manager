"""I regni (D289–D308): tutte le rotte passano da app/regni.py, l'unico che legge e scrive le tabelle dei regni.

Per tutti (D291, D308):
- `GET /api/regni/partenza`: i regni fra cui si sceglie alla creazione, con le loro opportunità, l'accesso e la carta
  (D489: al giocatore un regno nascosto arriva come un posto «????» senza id, nome né carta; il Master vede tutto);
- `GET /api/regni/partenza/luoghi`: i luoghi da cui il Master dice che un PG può partire (D527);
- `GET /api/regni/pubblici`, `GET /api/regni/pubblici/{id}`: ciò che un giocatore sa di un regno (identità, governo,
  chi siede, relazioni in corso che conosce). `?pg_id=` = il PG con cui guarda (D371, D373: le relazioni pubbliche e
  quelle che il Master gli ha rivelato; il giocatore senza PG indicato guarda con il suo primo PG). Il resto è del
  Master. D489: un regno nascosto che chi guarda non conosce è un posto «????» in fondo all'elenco, il suo dettaglio
  un 404, e dove un altro regno lo nomina è «????» (il Master senza `pg_id` vede tutto);
- `GET /api/regni/pg/{char_id}`: il PG e i regni per il suo giocatore (cittadinanza, possedimenti, dominio, signore,
  missioni del suo regno che conosce; scelta 4120). Il giocatore solo i suoi PG, il Master ognuno.

Del Master (scrive solo lui):
- `GET /api/regni`, `POST /api/regni`, `GET|PATCH /api/regni/{id}`: i regni (identità e pezzi; archiviare, D304;
  l'accesso alla creazione, il motivo e la carta, D489);
  `PUT /api/regni/{id}/popoli`, `PUT /api/regni/{id}/culti` (D314), `PUT /api/regni/{id}/mercato` (voci e cambi,
  D299);
- `GET /api/regni/pezzi`, `POST /api/regni/pezzi`, `PATCH /api/regni/pezzi/{id}`: i pezzi del catalogo (forme di
  governo con i loro modificatori, tipi di possedimento, tipi di relazione, leggi di successione, misure, piani);
- `POST /api/regni/{id}/relazioni`, `PATCH|DELETE /api/regni/relazioni/{rid}`, `POST …/fine` (D296);
- `GET|POST /api/regni/possedimenti`, `GET|PATCH|DELETE /api/regni/possedimenti/{pid}`, `POST …/passaggio` (di mano,
  D293, D304), `POST …/posizione` (D295);
- `GET|POST /api/regni/vassallaggi`, `POST /api/regni/vassallaggi/{vid}/rompi`, `DELETE …` (D293, D306);
- `GET /api/regni/dominio?tipo=&id=`: il dominio di un titolare (D292);
- `GET /api/regni/seggi` (i seggi di ogni organizzazione, per i menu), `POST /api/regni/{id}/seggi`, `PATCH|DELETE /api/regni/seggi/{sid}`, `PUT …/elettori`, `GET …/successione`,
  `POST …/insedia` (D297, D300, D301); le facoltà del seggio (`facolta`, D322) si scrivono con il seggio;
- gli inneschi (D302, D306) sono gli inneschi unici (D358): `/api/inneschi` (routers/inneschi.py); il dettaglio
  di un regno e il contratto di un vassallaggio li mostrano filtrati;
- `GET /api/regni/avvisi`, `GET /api/regni/storia`.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import accesso, presenti
from .. import regni as RG
from .. import rotte
from .. import risposte as RISP
from ..accesso import pg_visibile
from ..auth import current_user, require_master
from ..db import get_db
from ..errors import inviati, validate
from ..models import User

pubblico = APIRouter(prefix="/api/regni", tags=["regni"])
router = APIRouter(prefix="/api/regni", tags=["regni"], dependencies=[Depends(require_master)])


def _fai(fn, *args, **kw):
    """Il rifiuto dei regni come risposta (app/rotte.errore): 409 un `Conflitto`, 404 «… non trovato.», 422 il resto."""
    return rotte.fai(RG.RegnoNonValido, fn, *args, conflitti=RG.Conflitto, **kw)


class Chi(BaseModel):
    """Un titolare, un vassallo, un amministratore o un occupante: {tipo, id}."""
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["pg", "npc", "creatura", "regno", "seggio"]
    id: int


def _chi(x: Chi | None) -> dict | None:
    return x.model_dump() if x is not None else None


# ---------------------------------------------------------------- per tutti (D291, D308)

@pubblico.get("/partenza", responses=RISP.forma(list[RISP.RegnoPartenza]))
def partenza(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return RG.di_partenza(db, master=user.role == "master")


@pubblico.get("/partenza/luoghi", responses=RISP.forma(list[RISP.LuogoPartenza]))
def partenza_luoghi(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return RG.luoghi_di_partenza(db)


def _chi_guarda(db: Session, user: User, pg_id: int | None):
    """D371: si guarda con un PG. Indicato: un PG di chi chiede (il Master: ognuno); senza, il primo PG del giocatore
    (il Master, e chi non ha PG: nessuno, cioè ciò che è pubblico)."""
    if pg_id is not None:
        return pg_visibile(db, user, pg_id)
    if user.role == "master":
        return None
    return next(iter(accesso.suoi_pg(db, user)), None)


@pubblico.get("/pubblici", responses=RISP.forma(list[RISP.RegnoPubblico]))
def pubblici(pg_id: int | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    chi = _chi_guarda(db, user, pg_id)
    return RG.pubblici(db, chi, master=user.role == "master" and chi is None)


@pubblico.get("/pubblici/{rid}", responses=RISP.forma(RISP.RegnoPubblico))
def pubblico_uno(rid: int, pg_id: int | None = None, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = _fai(RG.regno, db, rid)
    if RG.archiviato(r):
        raise HTTPException(404, "Regno non trovato.")
    chi = _chi_guarda(db, user, pg_id)
    ignoti = RG.ignoti_a(db, [chi], master=user.role == "master" and chi is None)
    if rid in ignoti:
        # D489: un regno nascosto che chi guarda non conosce è come un regno che non c'è
        raise HTTPException(404, "Regno non trovato.")
    out = RG.pubblico(db, r, chi, ignoti=ignoti)
    if chi is not None and user.role != "master":
        # D481: il giocatore che guarda il regno con il suo PG lo legge al presente del PG (il registro minimo delle
        # osservazioni): chi è indietro e legge ciò che un altro ha già cambiato più avanti è un contatto
        presenti.osserva(db, chi, [r])
        db.commit()
    return out


@pubblico.get("/pg/{char_id}", responses=RISP.forma(RISP.PgRegni))
def del_pg(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Il PG e i regni (passo 2, scelta 4120): cittadinanza, possedimenti con la posizione, dominio, signore, missioni
    del suo regno che conosce. Il giocatore solo per i suoi PG, il Master per ognuno (`accesso.pg_visibile`: 404)."""
    return RG.del_pg(db, pg_visibile(db, user, char_id), master=user.role == "master")


# ---------------------------------------------------------------- avvisi, storia, pezzi, dominio (prima di /{rid})

@router.get("/avvisi", responses=RISP.forma(list[RISP.AvvisoRegno]))
def avvisi(db: Session = Depends(get_db)):
    return RG.avvisi(db)


@router.get("/storia", responses=RISP.forma(list[RISP.Evento]))
def storia(regno_id: int | None = None, possedimento_id: int | None = None, seggio_id: int | None = None,
           db: Session = Depends(get_db)):
    return RG.storia(db, regno_id=regno_id, possedimento_id=possedimento_id, seggio_id=seggio_id)


@router.get("/pezzi", responses=RISP.forma(RISP.Pezzi))
def pezzi(db: Session = Depends(get_db)):
    """I pezzi del catalogo, più il vocabolario delle facoltà di un seggio (D322): [{codice, descrizione}]."""
    return {**RG.pezzi(db), "facolta": [{"codice": k, "descrizione": v} for k, v in RG.FACOLTA.items()]}


class PezzoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: str
    nome: str = Field(min_length=1, max_length=RG.NOME_MAX)
    descrizione: str | None = Field(None, max_length=RG.TESTO_MAX)


class ModificatoreIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    misura_id: int
    tipo: Literal["somma", "aumenta"]
    valore: float


class PezzoModifica(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, min_length=1, max_length=RG.NOME_MAX)
    descrizione: str | None = Field(None, max_length=RG.TESTO_MAX)
    archiviato: bool | None = None
    emerge_da_id: int | None = None
    emerge_soglia: int | None = None
    portata: float | None = None
    flag: list[str] | None = None
    modificatori: list[ModificatoreIn] | None = None


@router.post("/pezzi", status_code=201, responses=RISP.forma(RISP.Pezzo, 201))
def crea_pezzo(data: PezzoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    v = _fai(RG.crea_pezzo, db, data.tipo, data.nome, data.descrizione, creata_da=user.id)
    db.commit()
    return next(x for x in RG.pezzi(db)[v.tipo] if x["id"] == v.id)


@router.patch("/pezzi/{vid}", responses=RISP.forma(RISP.Pezzo))
def modifica_pezzo(vid: int, data: PezzoModifica, db: Session = Depends(get_db)):
    v = _fai(RG.modifica_pezzo, db, vid, **inviati(data))
    db.commit()
    return next(x for x in RG.pezzi(db)[v.tipo] if x["id"] == v.id)


@router.get("/dominio", responses=RISP.forma(RISP.Dominio))
def dominio(tipo: Literal["pg", "npc", "creatura", "regno"], id: int, db: Session = Depends(get_db)):  # noqa: A002
    return _fai(RG.dominio_api, db, tipo, id)


# ---------------------------------------------------------------- possedimenti

class PosizioneIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    piano_id: int
    x: float
    y: float


class PossedimentoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=RG.NOME_MAX)
    tipo_id: int
    descrizione: str = Field("", max_length=RG.TESTO_MAX)
    contenitore_id: int | None = None
    titolare: Chi | None = None
    amministratore: Chi | None = None
    capitale: bool = False
    partenza: bool = False
    portata: float | None = None
    misure: dict[int, float | None] = Field(default_factory=dict, max_length=50)
    posizione: PosizioneIn | None = None


class PossedimentoModifica(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, min_length=1, max_length=RG.NOME_MAX)
    descrizione: str | None = Field(None, max_length=RG.TESTO_MAX)
    tipo_id: int | None = None
    contenitore_id: int | None = None
    amministratore: Chi | None = None
    capitale: bool | None = None
    partenza: bool | None = None
    portata: float | None = None
    misure: dict[int, float | None] | None = Field(None, max_length=50)


class PassaggioIn(BaseModel):
    """Il titolare nuovo (null = nessuno: terra di nessuno) e il motivo (una conquista, un'eredità…)."""
    model_config = ConfigDict(extra="forbid")
    titolare: Chi | None = None
    motivo: str = Field("", max_length=RG.NOTA_MAX)


@router.get("/possedimenti", responses=RISP.forma(list[RISP.Possedimento]))
def possedimenti(tipo: Literal["pg", "npc", "creatura", "regno"] | None = None, id: int | None = None,  # noqa: A002
                 contenitore_id: int | None = None, db: Session = Depends(get_db)):
    titolare = {"tipo": tipo, "id": id} if tipo is not None else None
    return _fai(RG.possedimenti, db, titolare=titolare, contenitore_id=contenitore_id)


@router.post("/possedimenti", status_code=201, responses=RISP.forma(RISP.Possedimento, 201))
def crea_possedimento(data: PossedimentoIn, db: Session = Depends(get_db)):
    p = _fai(RG.crea_possedimento, db, data.nome, data.tipo_id, descrizione=data.descrizione,
             contenitore_id=data.contenitore_id, titolare=_chi(data.titolare),
             amministratore=_chi(data.amministratore), capitale=data.capitale, portata=data.portata,
             partenza=data.partenza,
             misure=data.misure, posizione=data.posizione.model_dump() if data.posizione else None)
    db.commit()
    return RG.possedimento_api(db, p, storia_=True)


@router.get("/possedimenti/{pid}", responses=RISP.forma(RISP.Possedimento))
def possedimento(pid: int, db: Session = Depends(get_db)):
    return RG.possedimento_api(db, _fai(RG.possedimento, db, pid), storia_=True)


class VoceMercatoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    verso: Literal["produce", "cerca"]
    oggetto_id: int | None = None
    categoria_id: int | None = None
    nota: str = Field("", max_length=300)


class MercatoLuogoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    voci: list[VoceMercatoIn] = Field(max_length=200)


class InBlocco(BaseModel):
    """D495: le righe scelte e i campi da dare a tutte."""
    model_config = ConfigDict(extra="forbid")
    ids: list[int] = Field(..., min_length=1, max_length=RG.IN_BLOCCO_MAX)
    campi: dict
    nota: str = Field("", max_length=RG.NOTA_MAX)


def _in_blocco(db: Session, cosa: str, data: InBlocco, modello: type[BaseModel]) -> dict:
    out = _fai(RG.in_blocco, db, cosa, data.ids, inviati(validate(modello, data.campi)), nota=data.nota)
    db.commit()
    return out


@router.patch("/possedimenti/in-blocco", responses=RISP.forma(RISP.InBloccoEsito))
def possedimenti_in_blocco(data: InBlocco, db: Session = Depends(get_db)):
    """D495: gli stessi campi (tipo, contenitore, amministratore) a più possedimenti; tutto o niente, un evento."""
    return _in_blocco(db, "possedimenti", data, PossedimentoModifica)


@router.patch("/possedimenti/{pid}", responses=RISP.forma(RISP.RegniPossedimentiModificaEsito))
def modifica_possedimento(pid: int, data: PossedimentoModifica, db: Session = Depends(get_db)):
    campi = inviati(data)
    p = _fai(RG.modifica_possedimento, db, pid, **campi)
    db.commit()
    from .. import fonti_mondo  # D515: ciò che il tipo nuovo consegna a chi ci vive
    return {**RG.possedimento_api(db, p, storia_=True), "note": fonti_mondo.note_raccolte(db)}


@router.post("/possedimenti/{pid}/passaggio", responses=RISP.forma(RISP.Possedimento))
def passaggio(pid: int, data: PassaggioIn, db: Session = Depends(get_db)):
    p = _fai(RG.passa_di_mano, db, pid, _chi(data.titolare), motivo=data.motivo)
    db.commit()
    return RG.possedimento_api(db, p, storia_=True)


@router.put("/possedimenti/{pid}/mercato", responses=RISP.forma(RISP.Possedimento))
def mercato_del_luogo(pid: int, data: MercatoLuogoIn, db: Session = Depends(get_db)):
    """D724: che cosa produce o cerca questo luogo, al posto del suo regno."""
    p = _fai(RG.imposta_mercato_del_luogo, db, pid, [x.model_dump() for x in data.voci])
    db.commit()
    return RG.possedimento_api(db, p, storia_=True)


@router.post("/possedimenti/{pid}/posizione", responses=RISP.forma(RISP.Possedimento))
def posizione(pid: int, data: PosizioneIn, db: Session = Depends(get_db)):
    p = _fai(RG.sposta, db, pid, **data.model_dump())
    db.commit()
    return RG.possedimento_api(db, p, storia_=True)


@router.delete("/possedimenti/{pid}", status_code=204)
def elimina_possedimento(pid: int, db: Session = Depends(get_db)):
    _fai(RG.elimina_possedimento, db, pid)  # D496: i legami che lo hanno per capo se ne vanno con lui
    db.commit()


# ---------------------------------------------------------------- vassallaggi

class VassallaggioIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    vassallo: Chi
    signore: Chi
    nota: str = Field("", max_length=RG.NOTA_MAX)


@router.get("/vassallaggi", responses=RISP.forma(list[RISP.Vassallaggio]))
def vassallaggi(db: Session = Depends(get_db)):
    return RG.vassallaggi(db)


@router.post("/vassallaggi", status_code=201, responses=RISP.forma(RISP.Vassallaggio, 201))
def crea_vassallaggio(data: VassallaggioIn, db: Session = Depends(get_db)):
    v = _fai(RG.crea_vassallaggio, db, _chi(data.vassallo), _chi(data.signore), nota=data.nota)
    db.commit()
    return RG.vassallaggio_api(db, v)


@router.post("/vassallaggi/{vid}/rompi", responses=RISP.forma(RISP.Vassallaggio))
def rompi_vassallaggio(vid: int, db: Session = Depends(get_db)):
    v = _fai(RG.rompi_vassallaggio, db, vid)
    db.commit()
    return RG.vassallaggio_api(db, v)


@router.delete("/vassallaggi/{vid}", status_code=204)
def elimina_vassallaggio(vid: int, db: Session = Depends(get_db)):
    _fai(RG.elimina_vassallaggio, db, vid)
    db.commit()


# ---------------------------------------------------------------- relazioni

class RelazioneIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    altro_id: int
    tipo_id: int
    pubblica: bool = True
    nota: str = Field("", max_length=RG.NOTA_MAX)


class RelazioneModifica(BaseModel):
    model_config = ConfigDict(extra="forbid")
    vista: bool | None = None
    pubblica: bool | None = None
    nota: str | None = Field(None, max_length=RG.NOTA_MAX)


@router.patch("/relazioni/{xid}", responses=RISP.forma(RISP.Relazione))
def modifica_relazione(xid: int, data: RelazioneModifica, db: Session = Depends(get_db)):
    x = _fai(RG.modifica_relazione, db, xid, **inviati(data))
    db.commit()
    return RG.relazione_api(db, x)


@router.post("/relazioni/{xid}/fine", responses=RISP.forma(RISP.Relazione))
def fine_relazione(xid: int, db: Session = Depends(get_db)):
    x = _fai(RG.finisci_relazione, db, xid)
    db.commit()
    return RG.relazione_api(db, x)


@router.delete("/relazioni/{xid}", status_code=204)
def elimina_relazione(xid: int, db: Session = Depends(get_db)):
    _fai(RG.elimina_relazione, db, xid)
    db.commit()


# ---------------------------------------------------------------- seggi

class SeggioIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=RG.NOME_MAX)
    descrizione: str = Field("", max_length=RG.TESTO_MAX)
    titolo_id: int | None = None
    legge_id: int | None = None
    mandato_s: int | None = None
    ordine: int = 0
    facolta: list[str] | None = Field(None, max_length=20)  # D322: codici di regni.FACOLTA


class SeggioModifica(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, min_length=1, max_length=RG.NOME_MAX)
    descrizione: str | None = Field(None, max_length=RG.TESTO_MAX)
    titolo_id: int | None = None
    legge_id: int | None = None
    mandato_s: int | None = None
    ordine: int | None = None
    facolta: list[str] | None = Field(None, max_length=20)  # D322: l'elenco intero


class ElettoreIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["seggio", "gruppo"]
    id: int


class InsediaIn(BaseModel):
    """Chi siede (un PG o un PNG; null = il seggio resta vuoto) e il motivo (successione, elezione, usurpazione…)."""
    model_config = ConfigDict(extra="forbid")
    occupante: Chi | None = None
    motivo: str = Field("", max_length=RG.NOTA_MAX)


@router.get("/seggi", responses=RISP.forma(list[RISP.RegniSeggiEsito]))
def seggi_di_tutte(db: Session = Depends(get_db)):
    """I seggi di ogni organizzazione, non solo dei regni, per i menu (amministratore di un possedimento, elettori)."""
    return RG.seggi_di_tutte(db)


@router.patch("/seggi/{sid}", responses=RISP.forma(RISP.RegniSeggiModificaEsito))
def modifica_seggio(sid: int, data: SeggioModifica, user: User = Depends(current_user),
                    db: Session = Depends(get_db)):
    s, note = _fai(RG.modifica_seggio, db, sid, applicata_da=user.id, **inviati(data))
    db.commit()
    return {"seggio": RG.seggio_api(db, s), "note": note}


@router.delete("/seggi/{sid}", responses=RISP.forma(RISP.RegniSeggiToltoEsito))
def elimina_seggio(sid: int, db: Session = Depends(get_db)):
    note = _fai(RG.elimina_seggio, db, sid)
    db.commit()
    return {"note": note}


@router.put("/seggi/{sid}/elettori", responses=RISP.forma(RISP.Seggio))
def elettori(sid: int, data: list[ElettoreIn] = Body(..., max_length=100), db: Session = Depends(get_db)):
    s = _fai(RG.imposta_elettori, db, sid, [x.model_dump() for x in data])
    db.commit()
    return RG.seggio_api(db, s)


@router.get("/seggi/{sid}/successione", responses=RISP.forma(RISP.Successione))
def successione(sid: int, db: Session = Depends(get_db)):
    return RG.successione(db, _fai(RG.seggio, db, sid))


@router.post("/seggi/{sid}/insedia", responses=RISP.forma(RISP.RegniSeggiInsediaNuovoEsito))
def insedia(sid: int, data: InsediaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s, note = _fai(RG.insedia, db, sid, _chi(data.occupante), motivo=data.motivo, applicata_da=user.id)
    db.commit()
    return {"seggio": RG.seggio_api(db, s), "note": note}


# ---------------------------------------------------------------- il regno

class RegnoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str = Field(min_length=1, max_length=RG.NOME_MAX)
    descrizione: str | None = Field(None, max_length=RG.TESTO_MAX)
    opportunita: str = Field("", max_length=RG.TESTO_MAX)
    chiave: str | None = Field(None, max_length=40)
    # D489: l'accesso alla creazione, il motivo di un regno chiuso e la carta (vuoti = non ancora scritti)
    accesso: Literal["aperto", "consigliato", "chiuso", "nascosto"] = "aperto"
    motivo: str | None = Field(None, max_length=RG.MOTIVO_MAX)
    stile: str | None = Field(None, max_length=RG.CARTA["stile"])
    atmosfera: str | None = Field(None, max_length=RG.CARTA["atmosfera"])
    adatto_a: str | None = Field(None, max_length=RG.CARTA["adatto_a"])
    colore: str | None = Field(None, max_length=RG.CARTA["colore"])
    icona: str | None = Field(None, max_length=RG.CARTA["icona"])


class RegnoModifica(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nome: str | None = Field(None, min_length=1, max_length=RG.NOME_MAX)
    descrizione: str | None = Field(None, max_length=RG.TESTO_MAX)
    opportunita: str | None = Field(None, max_length=RG.TESTO_MAX)
    chiave: str | None = Field(None, max_length=40)
    forma_governo_id: int | None = None
    moneta_id: int | None = None
    baratto: bool | None = None  # D311
    archiviato: bool | None = None
    accesso: Literal["aperto", "consigliato", "chiuso", "nascosto"] | None = None  # D489
    motivo: str | None = Field(None, max_length=RG.MOTIVO_MAX)
    stile: str | None = Field(None, max_length=RG.CARTA["stile"])
    atmosfera: str | None = Field(None, max_length=RG.CARTA["atmosfera"])
    adatto_a: str | None = Field(None, max_length=RG.CARTA["adatto_a"])
    colore: str | None = Field(None, max_length=RG.CARTA["colore"])
    icona: str | None = Field(None, max_length=RG.CARTA["icona"])


class PopoloIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    razza_id: int
    quota: int


class CultoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dio_id: int
    quota: int


class CambioIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    moneta_id: int
    in_moneta_id: int
    tasso: float


class MercatoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    voci: list[VoceMercatoIn] | None = Field(None, max_length=200)
    cambi: list[CambioIn] | None = Field(None, max_length=100)


@router.get("", responses=RISP.forma(list[RISP.Regno]))
def elenco(db: Session = Depends(get_db)):
    return RG.elenco(db)


@router.post("", status_code=201, responses=RISP.forma(RISP.RegnoDettaglio, 201))
def crea(data: RegnoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = _fai(RG.crea, db, data.nome, descrizione=data.descrizione, opportunita=data.opportunita, chiave=data.chiave,
             creata_da=user.id, **data.model_dump(include={"accesso", "motivo", *RG.CARTA}))
    db.commit()
    return RG.dettaglio(db, r.voce_id)


@router.get("/{rid}", responses=RISP.forma(RISP.RegnoDettaglio))
def dettaglio(rid: int, db: Session = Depends(get_db)):
    return _fai(RG.dettaglio, db, rid)


@router.patch("/in-blocco", responses=RISP.forma(RISP.InBloccoEsito))
def regni_in_blocco(data: InBlocco, db: Session = Depends(get_db)):
    """D495: gli stessi campi (accesso, motivo, archiviato) a più regni; tutto o niente, un evento nella storia."""
    return _in_blocco(db, "regni", data, RegnoModifica)


@router.patch("/{rid}", responses=RISP.forma(RISP.RegnoDettaglio))
def modifica(rid: int, data: RegnoModifica, db: Session = Depends(get_db)):
    _fai(RG.modifica, db, rid, **inviati(data))
    db.commit()
    return RG.dettaglio(db, rid)


@router.put("/{rid}/popoli", responses=RISP.forma(RISP.RegnoDettaglio))
def popoli(rid: int, data: list[PopoloIn] = Body(..., max_length=50), db: Session = Depends(get_db)):
    _fai(RG.imposta_popoli, db, rid, [x.model_dump() for x in data])
    db.commit()
    return RG.dettaglio(db, rid)


@router.put("/{rid}/culti", responses=RISP.forma(RISP.RegnoDettaglio))
def culti(rid: int, data: list[CultoIn] = Body(..., max_length=50), db: Session = Depends(get_db)):
    _fai(RG.imposta_culti, db, rid, [x.model_dump() for x in data])
    db.commit()
    return RG.dettaglio(db, rid)


@router.put("/{rid}/mercato", responses=RISP.forma(RISP.RegnoDettaglio))
def mercato(rid: int, data: MercatoIn, db: Session = Depends(get_db)):
    _fai(RG.imposta_mercato, db, rid, voci=[x.model_dump() for x in data.voci] if data.voci is not None else None,
         cambi=[x.model_dump() for x in data.cambi] if data.cambi is not None else None)
    db.commit()
    return RG.dettaglio(db, rid)


@router.post("/{rid}/relazioni", status_code=201, responses=RISP.forma(RISP.Relazione, 201))
def inizia_relazione(rid: int, data: RelazioneIn, db: Session = Depends(get_db)):
    x = _fai(RG.inizia_relazione, db, rid, data.altro_id, data.tipo_id, pubblica=data.pubblica, nota=data.nota)
    db.commit()
    return RG.relazione_api(db, x)


@router.post("/{rid}/seggi", status_code=201, responses=RISP.forma(RISP.Seggio, 201))
def crea_seggio(rid: int, data: SeggioIn, db: Session = Depends(get_db)):
    s = _fai(RG.crea_seggio, db, rid, data.nome, descrizione=data.descrizione, titolo_id=data.titolo_id,
             legge_id=data.legge_id, mandato_s=data.mandato_s, ordine=data.ordine, facolta=data.facolta)
    db.commit()
    return RG.seggio_api(db, s)


