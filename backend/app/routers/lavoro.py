"""Il lavoro dell'artigiano (D643–D670; app/pezzi.py, app/lavoro.py).

Il Master scrive ciò che si sa fare:
- `GET /api/catalogo/pezzi`: {pezzi, progetti, compatibilita, scelte};
- `POST /api/catalogo/pezzi`, `PATCH /api/catalogo/pezzi/{id}`; `POST /api/catalogo/progetti`,
  `PATCH /api/catalogo/progetti/{id}`; `PUT /api/catalogo/compatibilita` {righe}: l'elenco intero.
Al banco:
- `GET /api/lavori` (`?tipo=&id=` = quelli di un portatore): il giocatore vede quelli del suo PG;
- `GET /api/lavori/conoscenza?tipo=&id=&luogo=`: che cosa sa fare un portatore; `POST` {portatore, progetto_id e come, oppure
  pezzo_id o materiale_id, da} e `DELETE /api/lavori/conoscenza/{id}`: solo Master;
- `POST /api/lavori` {portatore, progetto_id, istanza_id, bottone, possedimento_id}: il giocatore solo con un progetto che il suo PG conosce e
  può usare, `bottone` = con la ricetta (D644); il Master sempre. `GET /api/lavori/{id}`;
- `GET /api/lavori/versioni?tipo=&id=&progetto=`: che cosa si può migliorare e peggiorare di una ricetta che sa (D671); `POST /api/lavori`
  con `versione` {migliora, peggiora}: comincia a cercarla, a mano;
- `POST /api/lavori/{id}/pezzi/{pezzo_id}/comincia` {altro, senza_tirare} e `…/passa` {stop, modo}: chi lavora, o il Master;
- `POST /api/lavori/{id}/finisci` e `…/annulla`: chi lavora, o il Master;
- `PUT /api/lavori/{id}/pezzi/{pezzo_id}/forza` {forza}: chi lavora, o il Master, prima del primo pezzo (D708);
- `POST /api/lavori/{id}/paga` {a, importo, resto_mancante_accettato}: chi l'ha aperto, o il Master, paga chi ha aiutato (D720); 409 = manca
  del resto, e chi paga conferma (D615);
- `PUT /api/lavori/{id}/luogo` {possedimento_id}: solo Master, dove si lavora (D704);
- `GET`/`PUT /api/catalogo/oggetti/{id}/materiale` {righe}: solo Master, che cosa porta un materiale (D705, D724), e
  `DELETE /api/catalogo/oggetti/{id}/passa/{abilita_id}`: un'opera non passa più quell'effetto a chi la usa;
- `POST /api/lavori/{id}/riprendi` e `…/concludi`: solo Master (D664).
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from .. import accesso, al_posto, conoscenza as CO, conti_lavoro, lavoro as LV, materiali as MT, oggetti, opere, paga_lavoro as PL, pezzi as PZ, png_nomi, portatore as PT, qualita as QU
from .. import risposte as RISP
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Abilita, CategoriaOggetto, Character, Classe, Npc, Oggetto, Opera, Statistica, Status, User, Voce
from .oggetti import Corpo, Numero, PortatoreIn, RequisitoIn, Testo, Tipo, _fai, _portatore

catalogo = APIRouter(prefix="/api/catalogo", tags=["lavoro"], dependencies=[Depends(require_master)])
router = APIRouter(prefix="/api/lavori", tags=["lavoro"])

Nome = Field(None, min_length=1, max_length=120)


class MaterialeIn(Corpo):
    oggetto_id: int
    quantita: int = Field(1, ge=1, le=oggetti.QUANTITA_MAX)


class EffettoIn(Corpo):
    cosa: Literal[PZ.EFFETTI]
    statistica_id: int | None = None
    abilita_id: int | None = None
    status_id: int | None = None
    valore: float | None = Field(None, gt=0, le=PZ.NUMERO_MAX, allow_inf_nan=False)


class PezzoModifica(Corpo):
    nome: str | None = Nome
    descrizione: str | None = Testo
    abilita_id: int | None = None
    statistica_id: int | None = None
    ausiliarie: list[int] = Field([], max_length=PZ.AUSILIARIE_MAX)
    difficolta: float | None = Field(None, ge=0, le=PZ.NUMERO_MAX, allow_inf_nan=False)
    difetto_id: int | None = None
    deriva_da_id: int | None = None
    effetti: list[EffettoIn] = Field([], max_length=PZ.EFFETTI_MAX)
    materiali: list[MaterialeIn] = Field([], max_length=PZ.MATERIALI_MAX)
    archiviato: bool | None = None


class PezzoIn(PezzoModifica):
    nome: str = Field(min_length=1, max_length=120)
    abilita_id: int
    statistica_id: int


class ProgettoModifica(Corpo):
    nome: str | None = Nome
    descrizione: str | None = Testo
    oggetto_id: int | None = None
    categoria_id: int | None = None
    livello_richiesto: int | None = Field(None, ge=1, le=9999)
    quanti: int = Field(1, ge=1, le=PZ.COPIE_MAX)
    deriva_da_id: int | None = None
    pezzi: list[int] = Field([], max_length=PZ.PEZZI_MAX)
    requisiti: list[RequisitoIn] = Field([], max_length=50)
    materiali: list[MaterialeIn] = Field([], max_length=PZ.MATERIALI_MAX)
    qualita_id: int | None = None
    opera_id: int | None = None
    grado_richiesto: int | None = Field(None, ge=1, le=PZ.GRADO_MAX)
    classe_id: int | None = None
    archiviato: bool | None = None


class ProgettoIn(ProgettoModifica):
    nome: str = Field(min_length=1, max_length=120)


class RigaMaterialeIn(Corpo):
    cosa: Literal[MT.COSE]
    statistica_id: int | None = None
    valore: float = Field(ge=-MT.NUMERO_MAX, le=MT.NUMERO_MAX, allow_inf_nan=False)
    abilita_id: int | None = None
    con_materiale_id: int | None = None
    abilita_minimo: int | None = Field(None, ge=1, le=oggetti.GRADO_USO_MAX)


class RigheMaterialeIn(Corpo):
    righe: list[RigaMaterialeIn] = Field(max_length=MT.RIGHE_MAX)


class LegameIn(Corpo):
    abilita_id: int
    altra_id: int
    legame: Literal[PZ.LEGAMI]


class LegamiIn(Corpo):
    righe: list[LegameIn] = Field(max_length=2000)


class VersioneIn(Corpo):
    migliora: Literal[PZ.VOCI_VERSIONE]
    peggiora: Literal[PZ.VOCI_VERSIONE]


class ApriIn(Corpo):
    portatore: PortatoreIn
    progetto_id: int
    istanza_id: int | None = None
    bottone: bool = False
    versione: VersioneIn | None = None  # D671: si cerca una versione di quella ricetta
    possedimento_id: int | None = None  # D704: dove si lavora
    copie: list[al_posto.CopiaIn] = Field([], max_length=al_posto.SCELTE_MAX)  # D683: le opere date al posto dei materiali


class InsegnaIn(Corpo):
    portatore: PortatoreIn
    progetto_id: int | None = None
    come: Literal[CO.COME] | None = None
    pezzo_id: int | None = None
    materiale_id: int | None = None
    da: PortatoreIn | None = None


class LuogoIn(Corpo):
    possedimento_id: int | None


class CominciaIn(Corpo):
    altro: PortatoreIn | None = None
    senza_tirare: bool = False
    copie: list[al_posto.CopiaIn] = Field([], max_length=al_posto.SCELTE_MAX)  # D683: le opere date al posto dei materiali


class ForzaIn(Corpo):
    forza: float | None = Field(gt=0, le=opere.POTENZA_MAX, allow_inf_nan=False)  # vuota = tutta quella che sa dare


class PassaIn(Corpo):
    stop: int | None = Field(None, ge=1, le=LV.STOP_MAX)
    modo: Literal[LV.MODI] = "fermati"


class ConfermaPezzo(Corpo):
    """Ciò che il Master cambia di un pezzo; un campo non indicato resta com'è nella proposta."""
    pezzo_id: int
    riuscito: bool | None = None
    rotto: bool | None = None
    qualita_id: int | None = None
    potenza: float | None = Field(None, ge=0, le=opere.POTENZA_MAX, allow_inf_nan=False)
    difetto_id: int | None = None


class PagaIn(Corpo):
    """`a` vuoto = qualcuno che non è nel gioco: le monete escono e basta."""
    a: PortatoreIn | None = None
    importo: float = Field(gt=0, le=PZ.NUMERO_MAX, allow_inf_nan=False)
    resto_mancante_accettato: bool = False


class ConcludiIn(Corpo):
    nome: str | None = Nome
    descrizione: str | None = Testo
    rarita_id: int | None = None
    valore: float | None = Numero
    pezzi: list[ConfermaPezzo] = Field([], max_length=PZ.PEZZI_MAX)
    togli_difetti: list[int] = Field([], max_length=opere.PROMESSE_MAX)
    influssi: list[int] | None = Field(None, max_length=200)  # D723: le passive degli influssi che valgono; vuoto = quelli riusciti


# ---------------------------------------------------------------- ciò che si sa fare

def _voci(db: Session, modello, *dove) -> list[dict]:
    return [{"id": i, "nome": n} for i, n in db.execute(
        select(Voce.id, Voce.nome).join(modello, modello.voce_id == Voce.id)
        .where(Voce.stato != "archiviata", *dove).order_by(Voce.nome))]


def _sezione(db: Session, **extra) -> dict:
    monete = {o.voce_id for o in oggetti.oggetti_valuta(db)}
    return {**extra, "pezzi": PZ.pezzi(db), "progetti": PZ.progetti(db), "compatibilita": PZ.compatibilita(db),
            "scelte": {"abilita": _voci(db, Abilita), "passive": _voci(db, Abilita, Abilita.sottotipo == "passiva"),
                       "statistiche": _voci(db, Statistica),
                       "oggetti": _voci(db, Oggetto, Voce.id.not_in(monete), Voce.id.not_in(select(Opera.oggetto_id)) | Voce.id.in_(PZ.basi(db))),
                       "stati": _voci(db, Status), "categorie": _voci(db, CategoriaOggetto),
                       "rarita": [{"id": r["id"], "nome": r["nome"]} for r in conti_lavoro.scala()],
                       "classi": _voci(db, Classe), "qualita": [{"id": q["id"], "nome": q["nome"]} for q in QU.definizioni(db) if not q["archiviata"]]}}


def _campi(data: Corpo) -> dict:
    return {k: v for k, v in data.model_dump().items() if k in data.model_fields_set}


@catalogo.get("/pezzi", responses=RISP.forma(RISP.SezPezzi))
def elenco_pezzi(db: Session = Depends(get_db)):
    return _sezione(db)


@catalogo.post("/pezzi", status_code=201, responses=RISP.forma(RISP.SezPezzi, 201))
def crea_pezzo(data: PezzoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = _fai(PZ.crea_pezzo, db, creata_da=user.id, **{k: v for k, v in _campi(data).items() if k != "archiviato"})
    db.commit()
    return _sezione(db, id=r.voce_id)


@catalogo.patch("/pezzi/{pezzo_id}", responses=RISP.forma(RISP.SezPezzi))
def modifica_pezzo(pezzo_id: int, data: PezzoModifica, db: Session = Depends(get_db)):
    _fai(PZ.modifica_pezzo, db, pezzo_id, **_campi(data))
    db.commit()
    return _sezione(db, id=pezzo_id)


@catalogo.post("/progetti", status_code=201, responses=RISP.forma(RISP.SezPezzi, 201))
def crea_progetto(data: ProgettoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = _fai(PZ.crea_progetto, db, creata_da=user.id, **{k: v for k, v in _campi(data).items() if k != "archiviato"})
    db.commit()
    return _sezione(db, id=r.voce_id)


@catalogo.patch("/progetti/{progetto_id}", responses=RISP.forma(RISP.SezPezzi))
def modifica_progetto(progetto_id: int, data: ProgettoModifica, db: Session = Depends(get_db)):
    _fai(PZ.modifica_progetto, db, progetto_id, **_campi(data))
    db.commit()
    return _sezione(db, id=progetto_id)


@catalogo.put("/compatibilita", responses=RISP.forma(RISP.SezPezzi))
def compatibilita(data: LegamiIn, db: Session = Depends(get_db)):
    _fai(PZ.imposta_compatibilita, db, [r.model_dump() for r in data.righe])
    db.commit()
    return _sezione(db)


@catalogo.get("/oggetti/{oggetto_id}/materiale", responses=RISP.forma(RISP.RigheMateriale))
def materiale(oggetto_id: int, db: Session = Depends(get_db)):
    return _fai(MT.per_editor, db, oggetto_id)


@catalogo.put("/oggetti/{oggetto_id}/materiale", responses=RISP.forma(RISP.RigheMateriale))
def imposta_materiale(oggetto_id: int, data: RigheMaterialeIn, db: Session = Depends(get_db)):
    _fai(MT.imposta, db, oggetto_id, [r.model_dump() for r in data.righe])
    db.commit()
    return MT.per_editor(db, oggetto_id)


@catalogo.delete("/oggetti/{oggetto_id}/passa/{abilita_id}", responses=RISP.forma(RISP.RigheMateriale))
def togli_effetto(oggetto_id: int, abilita_id: int, db: Session = Depends(get_db)):
    _fai(MT.togli_effetto, db, oggetto_id, abilita_id)
    db.commit()
    return MT.per_editor(db, oggetto_id)


# ---------------------------------------------------------------- al banco

def _master(user: User) -> bool:
    return user.role == "master"


def _suo(db: Session, user: User, lavoro_id: int, pezzo_id: int | None = None):
    """Il lavoro, se chi chiama è il Master o vede chi ci lavora; con `pezzo_id`, anche chi fa quel pezzo."""
    r = _fai(LV.esistente, db, lavoro_id)
    if _master(user):
        return r
    chi = [LV.di_chi(db, r)]
    tent = LV._tentativi(db, r)
    chi += [LV.chi_fa(db, r, t) for pid, tt in tent.items() if pezzo_id in (None, pid) for t in tt[-1:]]
    if not any(accesso.vede(user, p) for p in chi):
        raise HTTPException(404, "Lavoro non trovato.")
    return r


def _padrone(db: Session, user: User, r) -> None:
    if not _master(user) and not accesso.vede(user, LV.di_chi(db, r)):
        raise HTTPException(403, "Lo decide chi ha aperto il lavoro.")


def _esito(db: Session, user: User, r, note: list[str], **extra) -> dict:
    db.commit()
    return {**extra, "lavoro": _letto(db, user, r), "note": note}


def _letto(db: Session, user: User, r) -> dict:
    return LV.leggi(db, r, master=_master(user), padrone=accesso.vede(user, LV.di_chi(db, r)))


@router.get("", responses=RISP.forma(RISP.SezLavori))
def elenco(tipo: Tipo | None = Query(None), id: int | None = Query(None), user: User = Depends(current_user),
           db: Session = Depends(get_db)):
    if tipo is not None and id is not None:
        chi = _portatore(db, PortatoreIn(tipo=tipo, id=id))
        if not accesso.vede(user, chi):
            raise HTTPException(404, "Portatore non trovato.")
        di = {chi.portatore_id}
    else:
        di = None if _master(user) else {c.portatore_id for c in accesso.pg_visibili(db, user)}
    return {"lavori": [LV.breve(db, r) for r in LV.elenco(db, di)],
            "progetti": [{"id": p["id"], "nome": p["nome"], "rielabora": p["oggetto_id"] is None}
                         for p in PZ.progetti(db) if not p["archiviato"]] if _master(user) else []}


def _visto(db: Session, user: User, rif: PortatoreIn):
    chi = _portatore(db, rif)
    if not accesso.vede(user, chi):
        raise HTTPException(404, "Portatore non trovato.")
    return chi


@router.get("/conoscenza", responses=RISP.forma(RISP.SaFare))
def conoscenza(tipo: Tipo = Query(), id: int = Query(), luogo: int | None = Query(None), user: User = Depends(current_user),
               db: Session = Depends(get_db)):
    chi = _visto(db, user, PortatoreIn(tipo=tipo, id=id))
    _luogo_noto(db, user, chi, luogo)
    return _sa_fare(db, user, chi, luogo)


def _luogo_noto(db: Session, user: User, chi, luogo: int | None) -> None:
    if luogo is not None and luogo not in {x["id"] for x in LV.luoghi(db, chi, master=_master(user))}:
        raise HTTPException(404, "Luogo non trovato.")


def _sa_fare(db: Session, user: User, chi, luogo: int | None = None) -> dict:
    dove = {"luoghi": LV.luoghi(db, chi, master=_master(user))}
    if _master(user):
        return LV.sa_fare(db, chi, luogo_id=luogo) | dove
    noti = png_nomi.Nomi(db, chi if isinstance(chi, Character) else None)  # D508: il PNG con il nome che il PG conosce
    return LV.sa_fare(db, chi, lambda x: noti(x) if isinstance(x, Npc) else x.name, luogo) | dove


@router.get("/versioni", responses=RISP.forma(RISP.SezVersioni))
def versioni(tipo: Tipo = Query(), id: int = Query(), progetto: int = Query(), user: User = Depends(current_user), db: Session = Depends(get_db)):
    return {"voci": _fai(LV.versioni, db, _visto(db, user, PortatoreIn(tipo=tipo, id=id)), progetto)}


@router.post("/conoscenza", status_code=201, responses=RISP.forma(RISP.SaFare, 201), dependencies=[Depends(require_master)])
def insegna(data: InsegnaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if sum(x is not None for x in (data.progetto_id, data.pezzo_id, data.materiale_id)) != 1:
        raise HTTPException(422, "Scegli un progetto, un pezzo o un materiale.")
    chi, da = _portatore(db, data.portatore), _portatore(db, data.da) if data.da is not None else None
    if data.progetto_id is not None:
        _fai(CO.impara_progetto, db, chi, data.progetto_id, data.come, da=da)
    elif data.pezzo_id is not None:
        _fai(CO.impara_pezzo, db, chi, data.pezzo_id, da=da)
    else:
        # il Master dice tutto ciò che porta, anche ciò che non si scopre lavorando (D724)
        righe = MT.di(db, [data.materiale_id]).get(data.materiale_id, [])
        _fai(CO.impara_materiale, db, chi, data.materiale_id, a_parte=[r["id"] for r in righe if r["a_parte"]], da=da)
    db.commit()
    return _sa_fare(db, user, chi)


@router.delete("/conoscenza/{conoscenza_id}", status_code=204, dependencies=[Depends(require_master)])
def dimentica(conoscenza_id: int, db: Session = Depends(get_db)):
    _fai(CO.dimentica, db, conoscenza_id)
    db.commit()


@router.post("", status_code=201, responses=RISP.forma(RISP.LavoroEsito, 201))
def apri(data: ApriIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    note: list[str] = []
    chi = _visto(db, user, data.portatore)
    _luogo_noto(db, user, chi, data.possedimento_id)
    if data.versione is not None and data.bottone:
        raise HTTPException(422, "Una versione nuova si fa a mano, non con la ricetta.")
    fa, cambia = (LV.prova_versione, (data.versione.migliora, data.versione.peggiora)) if data.versione is not None \
        else (LV.usa_ricetta if data.bottone else LV.apri, ())
    r = _fai(fa, db, chi, data.progetto_id, *cambia, luogo_id=data.possedimento_id,
             istanza_id=data.istanza_id, utente=user.id, eccezione=_master(user), note=note, copie=data.copie)
    return _esito(db, user, r, note)


@router.get("/{lavoro_id}", responses=RISP.forma(RISP.LavoroIntero))
def leggi(lavoro_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _letto(db, user, _suo(db, user, lavoro_id))


@router.post("/{lavoro_id}/pezzi/{pezzo_id}/comincia", responses=RISP.forma(RISP.LavoroEsito))
def comincia(lavoro_id: int, pezzo_id: int, data: CominciaIn, user: User = Depends(current_user),
             db: Session = Depends(get_db)):
    r = _suo(db, user, lavoro_id)
    _padrone(db, user, r)
    altro = _portatore(db, data.altro) if data.altro is not None else None
    if altro is not None and not _master(user) and not accesso.vede(user, altro):
        raise HTTPException(403, "Chi altro ci lavora lo dice il Master.")
    note: list[str] = []
    _fai(LV.comincia, db, r, pezzo_id, altro=altro, senza_tirare=data.senza_tirare, utente=user.id, note=note,
         copie=data.copie)
    return _esito(db, user, r, note)


@router.put("/{lavoro_id}/pezzi/{pezzo_id}/forza", responses=RISP.forma(RISP.LavoroEsito))
def forza(lavoro_id: int, pezzo_id: int, data: ForzaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = _suo(db, user, lavoro_id)
    _padrone(db, user, r)
    _fai(LV.imposta_forza, db, r, pezzo_id, data.forza)
    return _esito(db, user, r, [])


@router.post("/{lavoro_id}/pezzi/{pezzo_id}/passa", responses=RISP.forma(RISP.LavoroEsito))
def passa(lavoro_id: int, pezzo_id: int, data: PassaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = _suo(db, user, lavoro_id, pezzo_id)
    note: list[str] = []
    esito = _fai(LV.passa, db, r, pezzo_id, stop=data.stop, modo=data.modo, utente=user.id, note=note)
    return _esito(db, user, r, note, **esito)


@router.post("/{lavoro_id}/finisci", responses=RISP.forma(RISP.LavoroEsito))
def finisci(lavoro_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = _suo(db, user, lavoro_id)
    _padrone(db, user, r)
    _fai(LV.finisci, db, r)
    return _esito(db, user, r, [])


@router.post("/{lavoro_id}/annulla", responses=RISP.forma(RISP.LavoroEsito))
def annulla(lavoro_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = _suo(db, user, lavoro_id)
    _padrone(db, user, r)
    note: list[str] = []
    _fai(LV.annulla, db, r, utente=user.id, note=note)
    return _esito(db, user, r, note)


@router.post("/{lavoro_id}/paga", responses=RISP.forma(RISP.LavoroEsito))
def paga(lavoro_id: int, data: PagaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = _suo(db, user, lavoro_id)
    _padrone(db, user, r)
    a = _portatore(db, data.a) if data.a is not None else None
    note: list[str] = []
    try:
        _fai(PL.paga, db, r, a, data.importo, resto_ok=data.resto_mancante_accettato, utente=user.id, note=note)
    except PL.RestoDaConfermare as ex:
        raise HTTPException(409, str(ex)) from None
    return _esito(db, user, r, note)


@router.put("/{lavoro_id}/luogo", responses=RISP.forma(RISP.LavoroEsito), dependencies=[Depends(require_master)])
def luogo(lavoro_id: int, data: LuogoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = _fai(LV.esistente, db, lavoro_id)
    _fai(LV.sposta, db, r, data.possedimento_id)
    return _esito(db, user, r, [])


@router.post("/{lavoro_id}/riprendi", responses=RISP.forma(RISP.LavoroEsito), dependencies=[Depends(require_master)])
def riprendi(lavoro_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = _fai(LV.esistente, db, lavoro_id)
    _fai(LV.riprendi, db, r)
    return _esito(db, user, r, [])


@router.post("/{lavoro_id}/concludi", responses=RISP.forma(RISP.LavoroEsito), dependencies=[Depends(require_master)])
def concludi(lavoro_id: int, data: ConcludiIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    r = _fai(LV.esistente, db, lavoro_id)
    note: list[str] = []
    campi = _campi(data)
    campi["pezzi"] = [{k: v for k, v in p.model_dump().items() if k in p.model_fields_set} for p in data.pezzi]
    _fai(LV.concludi, db, r, utente=user.id, note=note, **campi)
    return _esito(db, user, r, note)
