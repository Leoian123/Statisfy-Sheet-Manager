"""**Una sola via per creare una voce del catalogo** (D426; scelte tecniche 5400–5419). Solo Master.

`POST /api/catalogo/voci` = {tipo, nome, …le poche scelte che la definiscono}. È la stessa creazione degli editor
(ogni tipo passa dalla sua rotta di sempre, con le sue regole e i suoi controlli): qui non nasce nessun caso nuovo.
Ciò che aggiunge è per chi scrive a mano (un Master, un domani un LLM che agisce solo scrivendo dati):
- **un nome al posto di un id** nei campi che indicano un'altra voce (app/riferimenti.py): tradotto in id qui, alla
  soglia, con un 422 chiaro se non indica nulla o indica più voci. Nessun nome si salva;
- **un solo gesto anche per un oggetto**: ciò che fa (statistiche, concessioni, bonus, uso) nella stessa richiesta;
- **la risposta è la voce creata**, con i valori che vengono dalle regole (D427: costo e ricarica di un incantesimo,
  i numeri della scala di una specie, chiave e ordine di una rarità), non la sezione intera del catalogo.
`GET /api/catalogo/voci/tipi` dice, per ogni tipo, che cosa serve e quali campi accettano un nome.
"""
from __future__ import annotations

from typing import Any, Callable

from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from .. import derivate as DV
from .. import elenchi, errors, rarita, regole, riferimenti, slot
from ..auth import require_master
from ..db import get_db
from ..models import User
from . import abilita as R_abilita
from . import catalogo as R_catalogo
from . import classi as R_classi
from . import elenchi as R_elenchi
from . import voci_guadagno as R_guadagno
from . import oggetti as R_oggetti
from . import qualita as R_qualita
from . import razze as R_razze
from . import status as R_status
from . import talenti as R_talenti
from . import titoli as R_titoli

router = APIRouter(prefix="/api/catalogo/voci", tags=["catalogo"], dependencies=[Depends(require_master)])


class _Tipo:
    """Un tipo di voce: il corpo della sua rotta di sempre, la rotta, la sezione della risposta dove sta la voce, il
    tipo di voce del catalogo (per i riferimenti) e i campi che la rotta riceve già scritti (il sottotipo). `chiede` =
    ciò che il servizio vuole anche se il corpo lo dice facoltativo (il dominio di un dio: D158, D475). Ciò che le regole
    completano alla nascita lo completa il servizio del tipo, per ogni via (D465: costo e ricarica di un incantesimo
    in `abilita.crea`)."""

    def __init__(self, modello: type[BaseModel], rotta: Callable, sezione: str, voce: str,
                 chiede: tuple[str, ...] = (), **fissi: Any):
        self.modello, self.rotta, self.sezione, self.voce, self.chiede, self.fissi = \
            modello, rotta, sezione, voce, chiede, fissi


def _abilita(sottotipo: str) -> _Tipo:
    return _Tipo(R_abilita.NuovaIn, R_abilita.crea, "abilita", "abilita", tipo=sottotipo)


# Il vocabolario dei tipi che si creano da qui: ogni riga rimanda alla rotta che il tipo ha già.
TIPI: dict[str, _Tipo] = {
    **{t: _abilita(t) for t in ("incantesimo", "miracolo", "skill", "passiva", "attiva")},
    "oggetto": _Tipo(R_oggetti.OggettoIn, R_oggetti.crea_oggetto, "oggetti", "oggetto"),
    "creatura": _Tipo(R_catalogo.CreaturaIn, R_catalogo.crea_creatura, "creature", "creatura"),
    "classe": _Tipo(R_classi.ClasseIn, R_classi.crea, "classi", "classe"),
    "razza": _Tipo(R_razze.RazzaIn, R_razze.crea, "razze", "razza"),
    "talento": _Tipo(R_talenti.TalentoIn, R_talenti.crea, "talenti", "talento"),
    "titolo": _Tipo(R_titoli.TitoloIn, R_titoli.crea, "titoli", "titolo"),
    "status": _Tipo(R_status.StatusIn, R_status.crea, "status", "status"),  # D466: senza polarità è neutro
    "statistica": _Tipo(R_catalogo.StatisticaIn, R_catalogo.crea_statistica, "statistiche", "statistica"),
    "risorsa": _Tipo(R_catalogo.RisorsaIn, R_catalogo.crea_risorsa, "risorse", "risorsa"),
    "sfera": _Tipo(R_catalogo.SferaIn, R_catalogo.crea_sfera, "sfere", "sfera"),
    "dio": _Tipo(R_catalogo.DioIn, R_catalogo.crea_dio, "dei", "dio", chiede=("dominio",)),  # D158, D475
    "dominio": _Tipo(R_catalogo.DominioIn, R_catalogo.crea_dominio, "domini", "dominio"),
    "etichetta": _Tipo(R_catalogo.EtichettaIn, R_catalogo.crea_etichetta, "etichette", "etichetta"),
    # D535: gli elenchi del mondo (ambienti, categorie di bottino, modi di acquisizione, rapporti fra razze)
    **{t: _Tipo(R_elenchi.ElencoVoceIn, R_elenchi.crea, "voci", t, tipo=t) for t in elenchi.TIPI},
    "voce_guadagno": _Tipo(R_guadagno.VoceGuadagnoIn, R_guadagno.crea, "voci", "voce_guadagno"),  # D610, D632
    "qualita": _Tipo(R_qualita.QualitaIn, R_qualita.crea, "qualita", "qualita"),  # D647
}
# Le voci con una chiave al posto dell'id (D412, D413): le scrive il loro servizio, come l'import JSON
CON_CHIAVE = ("rarita", "slot", "derivata")
# Ciò che un oggetto fa (routers/oggetti.py, `ComportamentiIn`): nella stessa richiesta della definizione
_COMPORTAMENTI = ("statistiche", "concessioni", "bonus", "uso")


def _voce_di(risposta: dict, sezione: str, vid: int) -> dict | None:
    return next((v for v in risposta.get(sezione) or [] if isinstance(v, dict) and v.get("id") == vid), None)


def _crea_oggetto(corpo: dict, user: User, db: Session) -> dict:
    """La definizione e ciò che fa, in una sola transazione."""
    resto = {k: v for k, v in corpo.items() if k not in _COMPORTAMENTI}
    comp = {k: v for k, v in corpo.items() if k in _COMPORTAMENTI}
    data = errors.validate(R_oggetti.OggettoIn, resto)
    fa = errors.validate(R_oggetti.ComportamentiIn, comp) if comp else None
    campi = R_oggetti._definizione({k: getattr(data, k) for k in R_oggetti.OggettoIn.model_fields
                                    if k not in ("nome", "abbozzo")})
    for k in ("categorie", "slot", "requisiti", "alias"):
        campi[k] = campi.get(k) or ()
    o = R_oggetti._fai(R_oggetti.oggetti.crea, db, data.nome, creata_da=user.id, abbozzo=data.abbozzo, **campi)
    note: list[str] = []
    if fa is not None:
        db.flush()
        note = R_oggetti.comportamenti(o.voce_id, fa, user=user, db=db).get("note") or []
    else:
        db.commit()
    return R_oggetti._sezione(db, id=o.voce_id, note=note)


def _crea_con_chiave(tipo: str, corpo: dict, db: Session) -> dict:
    """Una rarità, uno slot o una derivata: la chiave, se non scritta, dal nome (D427)."""
    nome = corpo.pop("nome", None)
    chiave = corpo.pop("chiave", None)
    if not isinstance(nome, str) or not nome.strip():
        raise HTTPException(422, "Il nome non può essere vuoto.")
    try:
        if tipo == "rarita":
            voce = rarita.crea(db, nome.strip(), corpo, chiave)
            voce["crescita"] = regole.crescita(db, voce["chiave"])  # D420: la regola della crescita delle sue specie
        elif tipo == "slot":
            voce = slot.crea(db, nome.strip(), corpo, chiave)
        else:
            voce = DV.crea(db, nome.strip(), corpo, chiave)
    except (rarita.RaritaNonValida, slot.SlotNonValido, DV.FormulaNonValida, regole.RegolaNonValida) as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    return {"tipo": tipo, "id": voce["chiave"], "voce": voce, "note": []}


@router.post("", status_code=201)
def crea(corpo: dict[str, Any] = Body(...), user: User = Depends(require_master), db: Session = Depends(get_db)):
    """{tipo, nome, …}: crea la voce e risponde {tipo, id, voce, note}. I campi sono quelli della rotta del tipo
    (`GET /api/catalogo/voci/tipi`); dove quella vuole un id si può scrivere il nome."""
    corpo = dict(corpo)
    tipo = corpo.pop("tipo", None)
    if tipo in CON_CHIAVE:
        return _crea_con_chiave(tipo, corpo, db)
    t = TIPI.get(tipo) if isinstance(tipo, str) else None
    if t is None:
        raise HTTPException(422, f"tipo: uno fra {', '.join([*TIPI, *CON_CHIAVE])}.")
    try:
        corpo = riferimenti.risolvi_corpo(db, corpo, t.voce)
    except riferimenti.RiferimentoNonValido as ex:
        raise HTTPException(422, str(ex)) from None
    if tipo == "oggetto":
        risposta = _crea_oggetto(corpo, user, db)
    else:
        risposta = t.rotta(errors.validate(t.modello, {**corpo, **t.fissi}), user=user, db=db)
    vid = risposta["id"]
    return {"tipo": tipo, "id": vid, "voce": _voce_di(risposta, t.sezione, vid), "note": risposta.get("note") or []}


def _riferimenti(schema: dict) -> list[str]:
    """I campi (a ogni profondità) del corpo di una rotta che accettano un nome al posto dell'id."""
    trovati: list[str] = []

    def giu(x: Any) -> None:
        if isinstance(x, dict):
            for k, v in (x.get("properties") or {}).items():
                if (k in riferimenti.CAMPI or k in riferimenti.CAMPI_RARITA) and k not in trovati:
                    trovati.append(k)
            for v in x.values():
                giu(v)
        elif isinstance(x, list):
            for v in x:
                giu(v)
    giu(schema)
    return trovati


@router.get("/tipi")
def tipi():
    """Per ogni tipo: i campi obbligatori, quelli facoltativi e quelli che accettano un nome. Tutto il resto lo dice la
    rotta del tipo (docs/API.md)."""
    out = []
    for nome, t in TIPI.items():
        schema = t.modello.model_json_schema()
        campi = [k for k in schema.get("properties", {}) if k not in t.fissi]
        if nome == "oggetto":
            campi += list(_COMPORTAMENTI)
            schema = {"a": schema, "b": R_oggetti.ComportamentiIn.model_json_schema()}
        obbligatori = [k for k in t.modello.model_json_schema().get("required", []) if k not in t.fissi] + list(t.chiede)
        out.append({"tipo": nome, "obbligatori": obbligatori, "facoltativi": [k for k in campi if k not in obbligatori],
                    "per_nome": _riferimenti(schema)})
    out.append({"tipo": "rarita", "obbligatori": ["nome"],  # D466: i numeri non scritti sono quelli della precedente
                "facoltativi": ["chiave", "ordine", "arma_base_min", "arma_base_max", "molt_creatura", "fino_al_livello",
                                "valore_oggetto"], "per_nome": []})
    out.append({"tipo": "slot", "obbligatori": ["nome"], "facoltativi": ["chiave", "lato", "ordine"], "per_nome": []})
    out.append({"tipo": "derivata", "obbligatori": ["nome", "formato", "formula"],
                "facoltativi": ["chiave", *[c for c in DV.COLONNE if c not in ("nome", "formato", "formula")]],
                "per_nome": []})
    return {"tipi": out}
