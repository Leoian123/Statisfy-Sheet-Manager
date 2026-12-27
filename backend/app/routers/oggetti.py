"""Gli oggetti, pacchetto A (D159–D163, D168): il catalogo e il dare e spostare. Solo Master.

- `GET /api/catalogo/oggetti`: la sezione del catalogo (categorie, definizioni, il vocabolario degli slot, le
  statistiche che un requisito può indicare);
- `POST /api/catalogo/categorie-oggetti`, `PATCH …/{id}`, `POST …/{id}/archivia|ripristina`: le categorie (D159, D160);
- `POST /api/catalogo/oggetti`, `PATCH …/{id}`, `POST …/{id}/archivia|ripristina`: le definizioni (D163);
- `GET|PUT /api/catalogo/moneta-di-conto`: la moneta di conto della campagna e la categoria delle monete (D323);
  cambiarla riscala i valori degli oggetti e i cambi dei regni;
- `GET /api/oggetti/{tipo}/{id}`: le istanze di un portatore (`pg`, `npc`, `creatura`);
- `POST /api/oggetti/dai`: il Master dà un oggetto del catalogo a un portatore (D168);
- `POST /api/oggetti/istanze/{id}/sposta`: un'istanza (o una parte della pila) passa a un altro portatore (D168);
- `DELETE /api/oggetti/istanze/{id}`: toglie un'istanza, o `quantita` copie della pila.
Pacchetto B (OGGETTI_B.md):
- `PATCH /api/catalogo/oggetti/{id}/comportamenti`: ciò che l'oggetto fa, come ogni fonte (D113, D164): le statistiche
  che dà, ciò che concede, i bonus (passive concesse in un gesto), l'uso (D166). Ogni riga dice quando vale
  («indossato» o «posseduto»);
- `POST /api/oggetti/istanze/{id}/indossa` {alternativa?} e `…/togli-di-dosso`: indossare e togliere, per qualunque
  portatore (il giocatore lo fa per il suo PG da routers/oggetti_pg.py).
Dare, spostare, togliere e indossare rispondono anche con le `note`: ciò che il portatore ha ricevuto o perso perché
l'oggetto è una fonte (D164).
Il giocatore non dà dal catalogo e non sposta né toglie oggetti di altri portatori: vede le istanze del suo PG sulla
scheda (`oggetti`), e le passa a un altro PG o le butta da routers/oggetti_pg.py (D180). Le tabelle le scrive solo
app/oggetti.py; qui si traduce la richiesta e si conferma la transazione.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import concessioni as CONC
from .. import oggetti, registro, rules, serialize, statistiche
from .. import statistiche_fonte as SF
from .. import risposte as RISP
from .. import portatore as PT
from .. import status_istanze as SI
from ..auth import current_user, require_master
from ..db import get_db
from ..applicazione import MAX_SECONDI
from ..models import User

router = APIRouter(tags=["oggetti"], dependencies=[Depends(require_master)])

Nome = Field(min_length=1, max_length=120)
Testo = Field(None, max_length=4000)
Alias = Field(None, max_length=20)
Ids = Field(None, max_length=50)
Tipo = Literal["pg", "npc", "creatura"]
Slot = str | int  # uno slot del catalogo: la chiave, il nome o l'id (D534)


class Corpo(BaseModel):
    model_config = ConfigDict(extra="forbid")


def _campi(data: BaseModel) -> dict:
    campi = {k: getattr(data, k) for k in data.model_fields_set}
    if "nome" in campi and campi["nome"] is None:
        raise HTTPException(422, "Il nome non può essere vuoto.")
    return campi


def _fai(fn, *args, **kw):
    try:
        return fn(*args, **kw)
    except oggetti.OggettoNonValido as ex:
        testo = str(ex)
        raise HTTPException(404 if testo.endswith(("non trovata.", "non trovato.")) else 422, testo) from None


def _sezione(db: Session, **extra) -> dict:
    """La sezione del catalogo. Pacchetto B: `concedibili` (ciò che si può concedere: abilità, status, oggetti) e
    `statistiche_catalogo` come negli editor delle altre fonti, `usi` (le abilità attive che possono essere l'uso di
    un oggetto, D166), `stati` (quando vale ciò che un oggetto dà, il primo è quello proposto, D164),
    `stati_concessione` (gli stessi e «mentre lo si studia», D703)."""
    return {**extra, "categorie": oggetti.categorie(db), "oggetti": oggetti.definizioni(db),
            "slot": rules.slots(),
            "statistiche": [{"id": s["id"], "codice": s["codice"], "nome": s["nome"]}
                            for s in statistiche.definizioni(db) if not s["archiviata"]],
            "concedibili": CONC.per_editor(db), "statistiche_catalogo": SF.per_editor(db),
            "usi": [{"id": a["id"], "nome": a["nome"], "tipo": a["tipo"], "archiviata": a["archiviata"]}
                    for a in CONC.per_editor(db)["abilita"] if a["tipo"] in oggetti.TIPI_USO],
            "stati": list(oggetti.STATI), "stati_concessione": list(oggetti.STATI_CONCESSIONE),
            # D172: come l'editor propone una concessione nuova di abilità o status (vincolata, per un oggetto)
            "vincolata_proposta": CONC.vincolata_proposta(oggetti.TIPO_FONTE)}


# ---------------------------------------------------------------- catalogo

@router.get("/api/catalogo/oggetti", responses=RISP.forma(RISP.SezOggetti))
def sezione(db: Session = Depends(get_db)):
    return _sezione(db)


class CategoriaIn(Corpo):
    """`genitori` = gli id delle categorie sotto cui sta (D160: anche più d'una); nessuno = macro categoria."""
    nome: str = Nome
    descrizione: str | None = Testo
    genitori: list[int] | None = Ids
    alias: list[str] | None = Alias


class CategoriaModifica(Corpo):
    nome: str | None = Field(None, min_length=1, max_length=120)
    descrizione: str | None = Testo
    genitori: list[int] | None = Ids
    alias: list[str] | None = Alias


@router.post("/api/catalogo/categorie-oggetti", status_code=201, responses=RISP.forma(RISP.SezOggetti, 201))
def crea_categoria(data: CategoriaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = _fai(oggetti.crea_categoria, db, data.nome, descrizione=data.descrizione, genitori=data.genitori or (),
             alias=data.alias or (), creata_da=user.id)
    db.commit()
    return _sezione(db, id=c.voce_id)


@router.patch("/api/catalogo/categorie-oggetti/{categoria_id}", responses=RISP.forma(RISP.SezOggetti))
def modifica_categoria(categoria_id: int, data: CategoriaModifica, db: Session = Depends(get_db)):
    _fai(oggetti.modifica_categoria, db, categoria_id, **_campi(data))
    db.commit()
    return _sezione(db, id=categoria_id)


@router.post("/api/catalogo/categorie-oggetti/{categoria_id}/archivia", responses=RISP.forma(RISP.SezOggetti))
def archivia_categoria(categoria_id: int, db: Session = Depends(get_db)):
    _fai(oggetti.archivia_categoria, db, categoria_id, True)
    db.commit()
    return _sezione(db, id=categoria_id)


@router.post("/api/catalogo/categorie-oggetti/{categoria_id}/ripristina", responses=RISP.forma(RISP.SezOggetti))
def ripristina_categoria(categoria_id: int, db: Session = Depends(get_db)):
    _fai(oggetti.archivia_categoria, db, categoria_id, False)
    db.commit()
    return _sezione(db, id=categoria_id)


class MonetaDiContoIn(Corpo):
    """D323: la moneta di conto (un oggetto della categoria delle monete) e, se indicata, la categoria delle monete."""
    moneta_id: int
    categoria_id: int | None = None


@router.get("/api/catalogo/moneta-di-conto", responses=RISP.forma(RISP.MonetaDiConto))
def moneta_di_conto(db: Session = Depends(get_db)):
    return oggetti.moneta_di_conto_api(db)


@router.put("/api/catalogo/moneta-di-conto", responses=RISP.forma(RISP.CatalogoMonetaDiContoScrittoEsito))
def imposta_moneta_di_conto(data: MonetaDiContoIn, db: Session = Depends(get_db)):
    """D323: cambiarla riscala i valori degli oggetti e i cambi dei regni (lo stesso valore relativo)."""
    kw = {"categoria_id": data.categoria_id} if data.categoria_id is not None else {}
    note = _fai(oggetti.imposta_moneta_di_conto, db, data.moneta_id, **kw)
    db.commit()
    return {**oggetti.moneta_di_conto_api(db), "note": note}


class RequisitoIn(Corpo):
    statistica_id: int
    valore: float


Numero = Field(None, ge=0, le=oggetti.NUMERO_MAX)


class OggettoIn(Corpo):
    """La definizione (D163). Bastano id e nome (D6): un campo vuoto = non definito. `slot` = le alternative, ciascuna
    l'insieme di slot (la chiave, il nome o l'id) che l'oggetto occupa tutti insieme (scelta 3010): `[["anello1"], ["anello2"]]` per un anello,
    `[["manoPrincipale", "manoSecondaria"]]` per un'arma a due mani. `valore` in corone: contratto (D161)."""
    nome: str = Nome
    descrizione: str | None = Testo
    categorie: list[int] | None = Ids
    slot: list[list[Slot]] | None = Field(None, max_length=oggetti.ALTERNATIVE_MAX)
    requisiti: list[RequisitoIn] | None = Field(None, max_length=50)
    livello_richiesto: int | None = Field(None, ge=1, le=9999)
    valore: float | None = Numero
    peso: float | None = Numero
    durabilita_max: int | None = Field(None, ge=1, le=oggetti.NUMERO_MAX)
    impilabile: bool = False
    slot_incantesimi: int | None = Field(None, ge=1, le=99)  # D404: gli slot di un grimorio
    rarita: int | str | None = Field(None)  # D447, D464: l'id di una rarità, oppure la chiave o il nome
    danno_base: float | None = Numero  # D456: il danno base di un'arma; vuoto = dalla rarità
    alias: list[str] | None = Alias
    # studio sull'inserimento (piano A): creato al volo da un nome scritto altrove nasce abbozzo (D6), finché il Master
    # non lo salva dal catalogo (la modifica lo rende definito)
    abbozzo: bool = False


class OggettoModifica(Corpo):
    nome: str | None = Field(None, min_length=1, max_length=120)
    descrizione: str | None = Testo
    categorie: list[int] | None = Ids
    slot: list[list[Slot]] | None = Field(None, max_length=oggetti.ALTERNATIVE_MAX)
    requisiti: list[RequisitoIn] | None = Field(None, max_length=50)
    livello_richiesto: int | None = Field(None, ge=1, le=9999)
    valore: float | None = Numero
    peso: float | None = Numero
    durabilita_max: int | None = Field(None, ge=1, le=oggetti.NUMERO_MAX)
    impilabile: bool | None = None
    slot_incantesimi: int | None = Field(None, ge=1, le=99)  # D404: gli slot di un grimorio
    rarita: int | str | None = Field(None)  # D447, D464: l'id di una rarità, oppure la chiave o il nome
    danno_base: float | None = Numero  # D456: il danno base di un'arma; vuoto = dalla rarità
    alias: list[str] | None = Alias


def _definizione(campi: dict) -> dict:
    if "requisiti" in campi and campi["requisiti"] is not None:
        campi["requisiti"] = [r.model_dump() if isinstance(r, BaseModel) else r for r in campi["requisiti"]]
    if "impilabile" in campi and campi["impilabile"] is None:
        raise HTTPException(422, "«Si impila» è sì o no.")
    return campi


@router.post("/api/catalogo/oggetti", status_code=201, responses=RISP.forma(RISP.SezOggetti, 201))
def crea_oggetto(data: OggettoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    campi = _definizione({k: getattr(data, k) for k in OggettoIn.model_fields if k not in ("nome", "abbozzo")})
    for k in ("categorie", "slot", "requisiti", "alias"):
        campi[k] = campi.get(k) or ()
    o = _fai(oggetti.crea, db, data.nome, creata_da=user.id, abbozzo=data.abbozzo, **campi)
    db.commit()
    return _sezione(db, id=o.voce_id)


@router.patch("/api/catalogo/oggetti/{oggetto_id}", responses=RISP.forma(RISP.SezOggetti))
def modifica_oggetto(oggetto_id: int, data: OggettoModifica, db: Session = Depends(get_db)):
    _fai(oggetti.modifica, db, oggetto_id, **_definizione(_campi(data)))
    db.commit()
    return _sezione(db, id=oggetto_id)


class UsoIn(Corpo):
    """L'uso (D166, D174): l'abilità del catalogo che esegue (un'attiva, una skill o un incantesimo), il grado a cui la
    esegue (vuoto = 1; il grado di chi la usa non conta), se consuma una copia, quando si usa (vuoto: indossato se
    l'oggetto si indossa, altrimenti posseduto); `cariche` = la carica sull'istanza, quante ne ha ogni copia (vuoto =
    nessuna); `ricarica_s` = in quanti secondi di tempo di gioco tornano tutte (vuoto = non tornano con il tempo).
    D166, D73."""
    abilita_id: int
    grado: int | None = Field(None, ge=1, le=oggetti.GRADO_USO_MAX)
    consuma: bool = False
    vale_se: Literal[oggetti.STATI] | None = None  # type: ignore[valid-type]
    cariche: int | None = Field(None, ge=1, le=oggetti.CARICHE_MAX)
    ricarica_s: float | None = Field(None, ge=1, le=oggetti.RICARICA_MAX_S, allow_inf_nan=False)
    # D506: il numero fisso dell'effetto («cura 80») al posto delle formule dell'abilità; vuoto = le formule
    valore: float | None = Field(None, ge=0, le=oggetti.VALORE_USO_MAX, allow_inf_nan=False)
    costo: bool = False  # D506: usarlo paga i costi dell'abilità; no = l'azione e la copia


class ComportamentiIn(Corpo):
    """Ciò che l'oggetto fa (D113 §3, D164, D166). Ogni campo indicato sostituisce l'elenco intero; `uso` vuoto (null)
    = non si usa. Un campo non indicato resta com'è."""
    statistiche: list[SF.RigaIn] | None = Field(None, max_length=SF.MAX_RIGHE)
    concessioni: list[CONC.RigaIn] | None = Field(None, max_length=CONC.MAX_RIGHE)
    bonus: list[CONC.BonusIn] | None = Field(None, max_length=CONC.MAX_BONUS)
    uso: UsoIn | None = None


@router.patch("/api/catalogo/oggetti/{oggetto_id}/comportamenti", responses=RISP.forma(RISP.SezOggetti))
def comportamenti(oggetto_id: int, data: ComportamentiIn, user: User = Depends(current_user),
                  db: Session = Depends(get_db)):
    campi = {}
    if "statistiche" in data.model_fields_set:
        campi["statistiche"] = SF.righe_di(data.statistiche) or []
    if "concessioni" in data.model_fields_set:
        campi["concessioni_"] = CONC.righe_di(data.concessioni) or []
    if "bonus" in data.model_fields_set:
        campi["bonus"] = CONC.bonus_di(data.bonus) or []
    if "uso" in data.model_fields_set:
        campi["uso"] = data.uso.model_dump() if data.uso is not None else None
    note = _fai(oggetti.comportamenti, db, oggetto_id, creata_da=user.id, **campi)
    db.commit()
    return _sezione(db, id=oggetto_id, note=note)


@router.post("/api/catalogo/oggetti/{oggetto_id}/archivia", responses=RISP.forma(RISP.SezOggetti))
def archivia_oggetto(oggetto_id: int, db: Session = Depends(get_db)):
    _fai(oggetti.archivia, db, oggetto_id, True)
    db.commit()
    return _sezione(db, id=oggetto_id)


@router.post("/api/catalogo/oggetti/{oggetto_id}/ripristina", responses=RISP.forma(RISP.SezOggetti))
def ripristina_oggetto(oggetto_id: int, db: Session = Depends(get_db)):
    _fai(oggetti.archivia, db, oggetto_id, False)
    db.commit()
    return _sezione(db, id=oggetto_id)


# ---------------------------------------------------------------- istanze: dare, spostare, togliere (D168)

class PortatoreIn(Corpo):
    tipo: Tipo
    id: int


Quantita = Field(None, ge=1, le=oggetti.QUANTITA_MAX)


class DaiIn(Corpo):
    oggetto_id: int
    portatore: PortatoreIn
    quantita: int = Field(1, ge=1, le=oggetti.QUANTITA_MAX)


class SpostaIn(Corpo):
    """`quantita` vuota = tutta l'istanza; altrimenti quante copie della pila passano."""
    portatore: PortatoreIn
    quantita: int | None = Quantita


def _portatore(db: Session, p: PortatoreIn):
    chi = oggetti.portatore(db, p.tipo, p.id)
    if chi is None:
        raise HTTPException(404, "Portatore non trovato.")
    return chi


def _mano(user: User) -> registro.Causa:
    """D609: il Master dà, sposta o toglie a mano."""
    return registro.Causa("master", autore_id=user.id)


def _istanze(db: Session, chi) -> dict:
    return {"tipo": PT.tipo_di(chi), "id": chi.id,
            "istanze": serialize.oggetti_di(db, chi, master=True)}  # D507, D714


@router.get("/api/oggetti/{tipo}/{portatore_id}", responses=RISP.forma(RISP.IstanzeDi))
def istanze_di(tipo: Tipo, portatore_id: int, db: Session = Depends(get_db)):
    return _istanze(db, _portatore(db, PortatoreIn(tipo=tipo, id=portatore_id)))


@router.post("/api/oggetti/dai", responses=RISP.forma(RISP.OggettiDaiNuovoEsito))
def dai(data: DaiIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    chi = _portatore(db, data.portatore)
    note: list[str] = []
    toccate = _fai(oggetti.dai, db, chi, data.oggetto_id, data.quantita, note=note, causa=_mano(user))
    db.commit()
    return {"ids": [i.id for i in toccate], "a": _istanze(db, chi), "note": note}


@router.post("/api/oggetti/istanze/{istanza_id}/sposta", responses=RISP.forma(RISP.OggettiIstanzeSpostaNuovoEsito))
def sposta(istanza_id: int, data: SpostaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    ist = _fai(oggetti.istanza_esistente, db, istanza_id)
    da = oggetti.portatore_di(db, ist)
    verso = _portatore(db, data.portatore)
    note: list[str] = []
    arrivata = _fai(oggetti.sposta, db, istanza_id, verso, data.quantita, note=note, causa=_mano(user))
    db.commit()
    return {"id": arrivata.id, "da": _istanze(db, da), "a": _istanze(db, verso), "note": note}


@router.delete("/api/oggetti/istanze/{istanza_id}", responses=RISP.forma(RISP.OggettiIstanzeToltoEsito))
def togli(istanza_id: int, quantita: int | None = None, user: User = Depends(current_user),
          db: Session = Depends(get_db)):
    ist = _fai(oggetti.istanza_esistente, db, istanza_id)
    da = oggetti.portatore_di(db, ist)
    note: list[str] = []
    _fai(oggetti.togli, db, istanza_id, quantita, note=note, causa=_mano(user))
    db.commit()
    return {"da": _istanze(db, da), "note": note}


class StatusSuCopiaIn(Corpo):
    """D714: `durata_s` vuota = finché non viene tolto. `occulta`: 0 = lo vedono tutti, n = chi ha almeno quella Lettura, vuoto = nessuno."""
    status_id: int
    durata_s: int | None = Field(None, ge=1, le=MAX_SECONDI)
    stack: int = Field(1, ge=1, le=SI.STACK_ISTANZA_MAX)
    valore: float = 0
    occulta: int | None = Field(None, ge=0, le=oggetti.NUMERO_MAX)
    stack: int = Field(1, ge=1, le=oggetti.QUANTITA_MAX)


class CambiaStatusIn(Corpo):
    """Solo i campi indicati cambiano; `durata_s` vuota = finché non viene tolto."""
    durata_s: int | None = Field(None, ge=1, le=MAX_SECONDI)
    stack: int = Field(1, ge=1, le=SI.STACK_ISTANZA_MAX)
    valore: float = 0
    occulta: int | None = Field(None, ge=0, le=oggetti.NUMERO_MAX)


@router.post("/api/oggetti/istanze/{istanza_id}/status", status_code=201,
             responses=RISP.forma(RISP.OggettiStatusEsito, 201))
def metti_status(istanza_id: int, data: StatusSuCopiaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """**Il Master mette uno status su una copia** (D714). Di una pila ne prende una: `id` è la copia che ce l'ha."""
    note: list[str] = []
    copia = _fai(oggetti.metti_status, db, istanza_id, data.status_id, durata_s=data.durata_s, occulta=data.occulta,
                 stack=data.stack, valore=data.valore, applicata_da=user.id, note=note)
    return _di_chi_ha(db, copia, note)


def _di_chi_ha(db: Session, copia: int, note: list[str]) -> dict:
    chi = oggetti.portatore_di(db, oggetti.istanza_esistente(db, copia))
    db.commit()
    return {"id": copia, "a": _istanze(db, chi), "note": note}


@router.patch("/api/oggetti/status/{riga_id}", responses=RISP.forma(RISP.OggettiStatusEsito))
def cambia_status(riga_id: int, data: CambiaStatusIn, db: Session = Depends(get_db)):
    note: list[str] = []
    return _di_chi_ha(db, _fai(oggetti.cambia_status, db, riga_id, note=note, **_campi(data)), note)


@router.delete("/api/oggetti/status/{riga_id}", responses=RISP.forma(RISP.OggettiStatusEsito))
def togli_status(riga_id: int, db: Session = Depends(get_db)):
    note: list[str] = []
    return _di_chi_ha(db, _fai(oggetti.togli_status, db, riga_id, note=note), note)


class IndossaIn(Corpo):
    alternativa: int | None = Field(None, ge=1, le=oggetti.ALTERNATIVE_MAX)  # vuota = la prima con gli slot liberi


@router.post("/api/oggetti/istanze/{istanza_id}/indossa", responses=RISP.forma(RISP.OggettiIstanzeIndossaNuovoEsito))
def indossa(istanza_id: int, data: IndossaIn | None = None, db: Session = Depends(get_db)):
    """D163, D6: indossa in un'alternativa di slot della definizione, per qualunque portatore."""
    ist = _fai(oggetti.istanza_esistente, db, istanza_id)
    chi = oggetti.portatore_di(db, ist)
    note: list[str] = []
    tolte = _fai(oggetti.indossa, db, istanza_id, (data or IndossaIn()).alternativa, note=note)
    db.commit()
    return {"tolte": [i.id for i in tolte], "a": _istanze(db, chi), "note": note}


@router.post("/api/oggetti/istanze/{istanza_id}/togli-di-dosso",
             responses=RISP.forma(RISP.OggettiIstanzeTogliDiDossoNuovoEsito))
def togli_di_dosso(istanza_id: int, db: Session = Depends(get_db)):
    ist = _fai(oggetti.istanza_esistente, db, istanza_id)
    chi = oggetti.portatore_di(db, ist)
    note: list[str] = []
    _fai(oggetti.togli_di_dosso, db, istanza_id, note=note)
    db.commit()
    return {"a": _istanze(db, chi), "note": note}
