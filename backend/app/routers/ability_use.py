"""«Usa abilità» dalla plancia di un PG: la forma di richiesta della plancia sopra **il gesto unico** (D224,
app/gesto.py). Non c'è una strada a parte verso il motore: il PG che agisce, l'abilità del catalogo indicata con l'id
della sua istanza (`istanza_id`, D59) e un bersaglio diventano un gesto, stimato (`/anteprima`) o applicato.

- Bersaglio: nessuno (su di sé), un PG (alleato), un esemplare di creatura al tavolo (`creatura`, con l'id
  dell'esemplare: nemico) oppure «a voce» (difesa e resistenza indicate). Gli status che riceve un esemplare restano
  suoi (prima la creatura dell'incontro era un numero nel JSON della Forgia, e li perdeva).
- Il nucleo (app/portatore_motore.py) riscrive su chi agisce e sui bersagli ciò che è cambiato: status, tutte le
  risorse, ricariche dagli usi contati (anche quelli delle passive: lo scudo esaurito, il salvavita), scudo speso
  dalle passive (D219), posizione (D227).
- Il giocatore sceglie il paradigma (`nodi`, D10); l'overcast si calcola al lancio (D30); ogni uso si registra in
  `uso_abilita`. Un giocatore usa solo le abilità dei suoi PG e non può ferire il PG di un altro giocatore.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

from .. import gesto as G
from .. import pg_abilita as PA
from .. import png_nomi, status
from .. import uso as USO
from .. import risposte as RISP
from ..accesso import pg_visibile
from ..auth import current_user
from ..db import get_db
from ..models import Character, Scontro, User
from .characters import save
from .gesto import fai

router = APIRouter(prefix="/api/characters/{char_id}/abilita", tags=["abilita"])

SELF = G.ATTORE
TARGET = G.cid_bersaglio(0)
# ciò che il giocatore legge di un uso della sua abilità
CAMPI_USO = ("id", "istanza_id", "scontro_id", "turno", "at", "grado", "livello_lancio", "overcast", "esito", "nodi")


class TargetIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["nessuno", "pg", "creatura", "voce"] = "nessuno"
    id: int | None = None  # pg: id del PG; creatura: id dell'esemplare
    nome: str = Field("Bersaglio", max_length=60)  # voce
    difesa: float = Field(0, ge=0, le=1e9, allow_inf_nan=False)
    resistenza: float = Field(0, ge=0, le=100, allow_inf_nan=False)  # % a tutti i danni non puri


class UseIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    istanza_id: int  # l'abilità del catalogo che il PG conosce (`pg_abilita.id`)
    nodi: list[int] = Field(default_factory=list, max_length=USO.MAX_NODI)  # il paradigma (D10); vuoto = predefinito
    bersaglio: TargetIn = Field(default_factory=TargetIn)
    oggetto: int | None = None  # D714: la copia del PG, per un'abilità che agisce su un oggetto
    tiri: dict[str, float] = Field(default_factory=dict, max_length=200)


def bersagli_di(c: Character, t: TargetIn) -> list[dict]:
    """Il bersaglio della plancia come entità del gesto: un PG è un alleato, una creatura e un «a voce» nemici."""
    if t.tipo == "nessuno" or (t.tipo == "pg" and t.id == c.id):
        return []
    if t.tipo in ("pg", "creatura"):
        if t.id is None:
            raise HTTPException(422, "Scegli il personaggio." if t.tipo == "pg" else "Scegli la creatura.")
        return [{"tipo": t.tipo, "id": t.id, "lato": "alleato" if t.tipo == "pg" else "nemico"}]
    return [{"tipo": "voce", "nome": t.nome.strip() or "Bersaglio", "difesa": t.difesa, "resistenza": t.resistenza,
             "lato": "nemico"}]


def prepara(db: Session, user: User, c: Character, chiave: str, t: TargetIn, nodi: list[int] | None = None,
            oggetto: int | None = None) -> G.Gesto:
    """Il gesto del PG con l'abilità di chiave `chiave` sul bersaglio della plancia. Un'abilità senza meccanica non
    arriva al motore: si dice così, non «non la conosce»."""
    try:
        return G.prepara(db, user, {"tipo": "pg", "id": c.id}, chiave, bersagli_di(c, t), nodi, oggetto=oggetto)
    except G.NonTrovato as ex:
        if str(ex).startswith(c.name):
            raise HTTPException(422, "Questa abilità non ha una meccanica: non c'è nulla da calcolare.") from None
        raise HTTPException(404, str(ex)) from None
    except G.Vietato as ex:
        raise HTTPException(403, str(ex)) from None
    except G.GestoNonValido as ex:
        raise HTTPException(422, str(ex)) from None


def _chiave(db: Session, c: Character, istanza_id: int) -> str:
    r = PA.istanza(db, istanza_id)
    if r is None or r.pg_id != c.id:
        raise HTTPException(404, f"{c.name} non conosce questa abilità.")
    return USO.chiave(PA.nodo_di(db, r).id)  # D100: un percorso fuso si usa come il suo nodo


@router.get("", responses=RISP.forma(RISP.CharactersAbilitaEsito))
def list_abilities(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Abilità usabili dal pannello: solo quelle del catalogo che il PG conosce e che hanno una meccanica (D59), con
    `istanza_id` (con cui la si usa), ricarica (D86: dell'abilità), `usi_per_ricarica`, `usi_fatti`,
    `usi_disponibili` (D96) e il `paradigma`. Bersagli possibili: i PG e gli esemplari di creatura al tavolo."""
    c = pg_visibile(db, user, char_id)
    abilita = [a for a in fai(G.abilita_di, db, user, {"tipo": "pg", "id": c.id}) if a.get("istanza_id") is not None]
    # D354: il giocatore li vede come li vede questo PG; il Master tutto («guarda come» è solo una sua scelta, passo 5)
    lista = G.entita(db, user, None if user.role == "master" else {"tipo": "pg", "id": c.id})["bersagli"]
    return {"abilita": abilita,
            "bersagli": {"pg": [{"id": x["id"], "nome": x["nome"]} for x in lista if x["tipo"] == "pg"],
                         "creature": [{"id": x["id"], "nome": x["nome"], "hp": x["hp"], "max": x["hp_max"]}
                                      for x in lista if x["tipo"] == "creatura"]}}


@router.get("/{istanza_id}/usi", responses=RISP.forma(RISP.StoricoUsiGiocatore))
def usi(char_id: int, istanza_id: int, limite: int = 50, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Lo storico d'uso di un'abilità del PG, dal più recente, per il suo giocatore. Di ogni uso solo ciò che lui sa:
    quando, con quali nodi e a che grado, se era overcast, e l'esito, che il nucleo scrive già come l'ha visto il PG
    (D354), con i PNG che il PG conosce (D511, come nel racconto della sessione). Restano del Master i fattori del backlash (che nominano gli status addosso), i bersagli con il loro nome
    vero, con chi l'ha usata e ciò che il programma aveva calcolato prima della sua correzione."""
    c = pg_visibile(db, user, char_id)
    r = PA.istanza(db, istanza_id)
    if r is None or r.pg_id != c.id:
        raise HTTPException(404, f"{c.name} non conosce questa abilità.")
    nomi = None if user.role == "master" else png_nomi.Nomi(db, c)
    return {"istanza_id": r.id, "usi": [_uso_del_giocatore(db, u, nomi) for u in USO.storico(db, r, limite)]}


def _uso_del_giocatore(db: Session, u: dict, nomi: png_nomi.Nomi | None) -> dict:
    out = {k: u[k] for k in CAMPI_USO}
    if nomi is not None and out["esito"]:
        s = db.get(Scontro, u["scontro_id"]) if u["scontro_id"] is not None else None
        chi = [*u["bersagli"], *({**(status.portatore_di(cb) or {}), "volto_id": v} for cb in ((s.state if s else None) or {}).get("combattenti", {}).values()
                                 for v in (cb.get("volto"), *(cb.get("volti") or ())))]
        # D590: di un PNG, la personalità che si aveva davanti
        out["esito"] = nomi.maschera(out["esito"], testi={x.get("volto_id") or x["npc_id"] for x in chi
                                                          if x.get("npc_id") is not None})
    return out


@router.post("/{istanza_id}/riapprendi", status_code=201,
             responses=RISP.forma(RISP.CharactersAbilitaRiapprendiNuovoEsito, 201))
def riapprendi(char_id: int, istanza_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """**Torna ai fondamentali** (D62): il giocatore (per il suo PG) o il Master fa nascere una **nuova istanza**
    della stessa abilità, al grado I, accanto a quella indicata. Quella di prima resta com'è, con ciò che ha
    prodotto. Nessun limite, nessuna penalità, nessuna approvazione: ramo e passiva nasceranno alla chiusura della
    nuova istanza, dal suo storico d'uso. Ritorna la scheda e l'id dell'istanza nata."""
    c = pg_visibile(db, user, char_id)
    r = PA.istanza(db, istanza_id)
    if r is None or r.pg_id != c.id:
        raise HTTPException(404, f"{c.name} non conosce questa abilità.")
    try:
        nuova = PA.riapprendi(db, r)
    except PA.IstanzaNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    return {"character": save(db, c, user), "istanza_id": nuova.id}


def anteprima_di(db: Session, g: G.Gesto, user: User) -> dict:
    """La stima nella forma della plancia: {stima: {nome: {danno: [min, max]…}}, passi, richieste, colpire}."""
    s = fai(G.stima, db, g, user.role == "master")
    nomi = {**{x["cid"]: x["nome"] for x in s["bersagli"]}, SELF: g.state["combattenti"][SELF]["nome"]}
    return {"stima": {nomi.get(x["cid"], x["cid"]): x["stima"] for x in s["bersagli"]}, "passi": s["passi"],
            "richieste": s["richieste"], "colpire": s["colpire"],
            # D395: il costo che chi lancia pagherebbe (al lancio, sul grado)
            "costo": s["costo"], "costo_valore": s["costo_valore"]}


@router.post("/anteprima", responses=RISP.forma(RISP.CharactersAbilitaAnteprimaNuovoEsito))
def preview(char_id: int, data: UseIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = pg_visibile(db, user, char_id)
    g = prepara(db, user, c, _chiave(db, c, data.istanza_id), data.bersaglio, data.nodi, data.oggetto)
    return {**anteprima_di(db, g, user), "paradigma": USO.per_anteprima(g.par) if g.par else None}


@router.post("", responses=RISP.forma(RISP.EsitoUsoPlancia))
def use(char_id: int, data: UseIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = pg_visibile(db, user, char_id)
    g = prepara(db, user, c, _chiave(db, c, data.istanza_id), data.bersaglio, data.nodi, data.oggetto)
    out = fai(G.applica, db, user, g, data.tiri)
    return {"character": save(db, c, user), "eventi": out["eventi"], "passi": out["passi"], "tiri": out["tiri"],
            "tiri_a_mano": out["tiri_a_mano"],
            "uso": out["uso"]}
