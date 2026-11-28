"""Gli oggetti, pacchetto A (D159–D163, D168): il catalogo e il dare e spostare. Solo Master.

- `GET /api/catalogo/oggetti`: la sezione del catalogo (categorie, definizioni, il vocabolario degli slot, le
  statistiche che un requisito può indicare);
- `POST /api/catalogo/categorie-oggetti`, `PATCH …/{id}`, `POST …/{id}/archivia|ripristina`: le categorie (D159, D160);
- `POST /api/catalogo/oggetti`, `PATCH …/{id}`, `POST …/{id}/archivia|ripristina`: le definizioni (D163);
- `GET /api/oggetti/{tipo}/{id}`: le istanze di un portatore (`pg`, `npc`, `creatura`);
- `POST /api/oggetti/dai`: il Master dà un oggetto del catalogo a un portatore (D168);
- `POST /api/oggetti/istanze/{id}/sposta`: un'istanza (o una parte della pila) passa a un altro portatore (D168);
- `DELETE /api/oggetti/istanze/{id}`: toglie un'istanza, o `quantita` copie della pila.
Il giocatore non dà né sposta: vede le istanze del suo PG sulla scheda (`oggetti`). Le tabelle le scrive solo
app/oggetti.py; qui si traduce la richiesta e si conferma la transazione.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import oggetti, rules, statistiche
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User

router = APIRouter(tags=["oggetti"], dependencies=[Depends(require_master)])

Nome = Field(min_length=1, max_length=120)
Testo = Field(None, max_length=4000)
Alias = Field(None, max_length=20)
Ids = Field(None, max_length=50)
Tipo = Literal["pg", "npc", "creatura"]
Slot = Literal[oggetti.SLOT]  # type: ignore[valid-type]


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
    return {**extra, "categorie": oggetti.categorie(db), "oggetti": oggetti.definizioni(db),
            "slot": [dict(s) for s in rules.SLOTS],
            "statistiche": [{"id": s["id"], "codice": s["codice"], "nome": s["nome"]}
                            for s in statistiche.definizioni(db) if not s["archiviata"]]}


# ---------------------------------------------------------------- catalogo

@router.get("/api/catalogo/oggetti")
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


@router.post("/api/catalogo/categorie-oggetti", status_code=201)
def crea_categoria(data: CategoriaIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = _fai(oggetti.crea_categoria, db, data.nome, descrizione=data.descrizione, genitori=data.genitori or (),
             alias=data.alias or (), creata_da=user.id)
    db.commit()
    return _sezione(db, id=c.voce_id)


@router.patch("/api/catalogo/categorie-oggetti/{categoria_id}")
def modifica_categoria(categoria_id: int, data: CategoriaModifica, db: Session = Depends(get_db)):
    _fai(oggetti.modifica_categoria, db, categoria_id, **_campi(data))
    db.commit()
    return _sezione(db, id=categoria_id)


@router.post("/api/catalogo/categorie-oggetti/{categoria_id}/archivia")
def archivia_categoria(categoria_id: int, db: Session = Depends(get_db)):
    _fai(oggetti.archivia_categoria, db, categoria_id, True)
    db.commit()
    return _sezione(db, id=categoria_id)


@router.post("/api/catalogo/categorie-oggetti/{categoria_id}/ripristina")
def ripristina_categoria(categoria_id: int, db: Session = Depends(get_db)):
    _fai(oggetti.archivia_categoria, db, categoria_id, False)
    db.commit()
    return _sezione(db, id=categoria_id)


class RequisitoIn(Corpo):
    statistica_id: int
    valore: float


Numero = Field(None, ge=0, le=oggetti.NUMERO_MAX)


class OggettoIn(Corpo):
    """La definizione (D163). Bastano id e nome (D6): un campo vuoto = non definito. `slot` = le alternative, ciascuna
    l'insieme di slot che l'oggetto occupa tutti insieme (scelta 3010): `[["anello1"], ["anello2"]]` per un anello,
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
    alias: list[str] | None = Alias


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
    alias: list[str] | None = Alias


def _definizione(campi: dict) -> dict:
    if "requisiti" in campi and campi["requisiti"] is not None:
        campi["requisiti"] = [r.model_dump() if isinstance(r, BaseModel) else r for r in campi["requisiti"]]
    if "impilabile" in campi and campi["impilabile"] is None:
        raise HTTPException(422, "«Si impila» è sì o no.")
    return campi


@router.post("/api/catalogo/oggetti", status_code=201)
def crea_oggetto(data: OggettoIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    campi = _definizione({k: getattr(data, k) for k in OggettoIn.model_fields if k != "nome"})
    for k in ("categorie", "slot", "requisiti", "alias"):
        campi[k] = campi.get(k) or ()
    o = _fai(oggetti.crea, db, data.nome, creata_da=user.id, **campi)
    db.commit()
    return _sezione(db, id=o.voce_id)


@router.patch("/api/catalogo/oggetti/{oggetto_id}")
def modifica_oggetto(oggetto_id: int, data: OggettoModifica, db: Session = Depends(get_db)):
    _fai(oggetti.modifica, db, oggetto_id, **_definizione(_campi(data)))
    db.commit()
    return _sezione(db, id=oggetto_id)


@router.post("/api/catalogo/oggetti/{oggetto_id}/archivia")
def archivia_oggetto(oggetto_id: int, db: Session = Depends(get_db)):
    _fai(oggetti.archivia, db, oggetto_id, True)
    db.commit()
    return _sezione(db, id=oggetto_id)


@router.post("/api/catalogo/oggetti/{oggetto_id}/ripristina")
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


def _istanze(db: Session, chi) -> dict:
    return {"tipo": next(k for k, m in oggetti.TIPI_PORTATORE.items() if isinstance(chi, m)), "id": chi.id,
            "istanze": oggetti.di(db, chi)}


@router.get("/api/oggetti/{tipo}/{portatore_id}")
def istanze_di(tipo: Tipo, portatore_id: int, db: Session = Depends(get_db)):
    return _istanze(db, _portatore(db, PortatoreIn(tipo=tipo, id=portatore_id)))


@router.post("/api/oggetti/dai")
def dai(data: DaiIn, db: Session = Depends(get_db)):
    chi = _portatore(db, data.portatore)
    toccate = _fai(oggetti.dai, db, chi, data.oggetto_id, data.quantita)
    db.commit()
    return {"ids": [i.id for i in toccate], "a": _istanze(db, chi)}


@router.post("/api/oggetti/istanze/{istanza_id}/sposta")
def sposta(istanza_id: int, data: SpostaIn, db: Session = Depends(get_db)):
    ist = _fai(oggetti.istanza_esistente, db, istanza_id)
    da = oggetti.portatore_di(db, ist)
    verso = _portatore(db, data.portatore)
    arrivata = _fai(oggetti.sposta, db, istanza_id, verso, data.quantita)
    db.commit()
    return {"id": arrivata.id, "da": _istanze(db, da), "a": _istanze(db, verso)}


@router.delete("/api/oggetti/istanze/{istanza_id}")
def togli(istanza_id: int, quantita: int | None = None, db: Session = Depends(get_db)):
    ist = _fai(oggetti.istanza_esistente, db, istanza_id)
    da = oggetti.portatore_di(db, ist)
    _fai(oggetti.togli, db, istanza_id, quantita)
    db.commit()
    return {"da": _istanze(db, da)}
