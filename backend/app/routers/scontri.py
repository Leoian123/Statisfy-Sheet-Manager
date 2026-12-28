"""Scontri sulla plancia: avvio dall'incontro della Forgia, azioni con anteprima, reazioni, turni, annulla.

Lo stato vive nella tabella `scontri` (motore: `engine.py`); le risorse dei PG sono sincronizzate con le loro righe
(`pg_risorsa`, app/risorse.py) in entrambe le direzioni: prima di ogni azione si leggono (il giocatore può averle
cambiate dalla sua plancia), dopo si scrivono. Vale per ogni risorsa che il PG possiede, non per un elenco fisso.

Dal passo 6b lo stesso vale per gli **status** e per le **creature** (SCHEMA.md §4.6 e §4.6b; scelta tecnica 14):
- gli status di PG e creature stanno sul portatore (`status_istanza`, app/status_istanze.py) e restano addosso quando
  lo scontro si chiude. Lo stato dello scontro ne tiene una copia di lavoro, perché il motore non tocca il database:
  `pull` la rilegge dalle tabelle prima di ogni azione, `push` riporta le differenze dopo, nella stessa transazione che
  salva lo scontro (se il blocco ottimistico dello scontro fallisce non resta scritto nulla);
- ogni creatura che entra in uno scontro è un esemplare salvato (`creatura_istanza`, app/creature.py) di una voce del
  bestiario, con i PV in `pg_risorsa`. Sulla plancia resta `n1`, `n2`…; il combattente porta `creatura_id`.
Le evocazioni restano nello stato fino al passo 7.

**Lo scontro è uno strato facoltativo sopra il nucleo** (D224, app/portatore_motore.py): ogni portatore che entra
(PG, PNG, esemplare di creatura) lo carica il nucleo; prima di ogni azione `pull` rilegge dalle tabelle tutto ciò che
porta (risorse, status, ricariche a turni e lunghe con gli usi fatti, scudo speso, posizione: le tabelle sono la
verità, D226); dopo, `push` riscrive solo ciò che lo stato ha cambiato (le ricariche dagli usi contati). La posizione
cambiata da un'abilità torna sulla plancia (D227). «Annulla» riporta anche ciò che lo stato non tiene: ricariche,
scudo speso, copie e cariche degli oggetti (D228: la storia porta la foto delle tabelle).

Dal passo 7c **un personaggio usa solo le abilità del catalogo che conosce** (`pg_abilita`, D59): le prepara
app/uso.py (`per_motore`), con la meccanica effettiva. Abilità, titoli e talenti
scritti sulle schede prima del catalogo non esistono più (D107): titoli e talenti del catalogo agiscono con le
abilità che concedono. L'azione indica l'abilità con la sua chiave (`abilita`, quella che lo stato dà in
`combattenti[..].abilita[..].id`) e il paradigma con gli id dei nodi (`nodi`, D10); ogni uso si registra in
`uso_abilita` nella stessa transazione che salva lo scontro, e «Annulla» lo toglie.
"""
from __future__ import annotations

import copy
import json
import random
from datetime import datetime, timezone
from typing import Any, Callable, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session, object_session
from sqlalchemy.orm.attributes import flag_modified

from .. import engine as E
from .. import gesto as G
from .. import improvvisati as IMP
from .. import classi, creature, decisioni, famigli, gruppi, incontrati, incontri, libreria_forgia, oggetti, regole, risorse, rules, sessioni, status, tempo
from .. import personalita, png_nomi, presenti, ricordi, visione, viste
from .. import portatore as PT
from .. import pg_abilita as PA
from .. import portatore_motore as PM
from .. import status_istanze as SI
from .. import studio_al_tavolo as SAT
from .. import uso as USO
from .. import risposte as RISP
from ..accesso import ids_suoi
from ..auth import current_user, require_master
from ..db import get_db
from ..models import Character, CreaturaIstanza, Npc, Scontro, User
from . import status as R_STATUS
from .characters import tidy

router = APIRouter(prefix="/api/scontri", tags=["scontri"])

HISTORY_MAX = 10
Nodi = Field(default_factory=list, max_length=USO.MAX_NODI)
Id = Field(min_length=1, max_length=40)
# D354: con quale dei suoi combattenti guarda il giocatore (la plancia lo sa: chi sta per agire); senza, il suo primo PG
Come = Query(None, max_length=40)


class CreatureIn(BaseModel):
    """Una riga di creature. `creatura_id` = la specie del Bestiario; senza, la specie è quella che ha quel nome (un
    nome nuovo la crea come abbozzo, D6). `level` e `rarity` (chiave della scala, o il nome) omessi = quelli che
    propone la specie (D68), altrimenti livello 1 e Comune come prima; indicati, valgono per questi esemplari."""
    model_config = ConfigDict(extra="forbid")
    creatura_id: int | None = Field(None, ge=1)
    name: str = Field("", max_length=60)
    count: int = Field(1, ge=1, le=20)
    level: int | None = Field(None, ge=0, le=9999)
    rarity: str | None = Field(None, max_length=20)
    size: str | None = Field(None, max_length=20)  # D407: omessa = quella della specie, altrimenti Normale

    @model_validator(mode="after")
    def _nome_o_specie(self):
        if self.creatura_id is None and not self.name.strip():
            raise ValueError("Indica il nome della creatura o la specie del Bestiario.")
        return self


class PngIn(BaseModel):
    """Un PNG che entra nello scontro (D224: un'entità come le altre), dalla parte indicata."""
    model_config = ConfigDict(extra="forbid")
    id: int
    lato: Literal["alleati", "nemici"] = "nemici"


def _png_dell_incontro(e) -> list["PngIn"]:
    """D508: i PNG dell'archivio che l'incontro della Forgia fa entrare ({id, lato}, `forge.png_incontro`)."""
    from ..forge import png_incontro
    return [PngIn(**x) for x in png_incontro(e.data or {})]


class StartIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field("", max_length=120)
    encounter_id: int | None = None
    pg_ids: list[int] = Field(default_factory=list, max_length=20)
    png: list[PngIn] = Field(default_factory=list, max_length=20)  # D224: un PNG è un'entità come le altre
    creature: list[CreatureIn] = Field(default_factory=list, max_length=12)
    tutti: bool = False  # tutto il gruppo (ogni PG della campagna)
    tiri: dict[str, float] = Field(default_factory=dict, max_length=60)


class _ConAbilita(BaseModel):
    """L'abilità (la chiave nello stato) oppure, D401, un incantesimo improvvisato con la sua definizione in linea
    (app/improvvisati.py): uno dei due."""
    @model_validator(mode="after")
    def _una(self):
        if bool(self.abilita) == (self.improvvisato is not None):
            raise ValueError("Indica l'abilità oppure l'incantesimo improvvisato.")
        return self


class ActionIn(_ConAbilita):
    model_config = ConfigDict(extra="forbid")
    version: int
    attore: str = Id
    abilita: str = Field("", max_length=120)  # la chiave dell'abilità nello stato (`abilita[..].id`)
    improvvisato: dict[str, Any] | None = None  # D401
    nodi: list[int] = Nodi  # il paradigma (D10): i nodi con cui la esegue; vuoto = quelli predefiniti
    grado_lancio: int | None = Field(None, ge=1, le=10000)  # D437: con la capacità di frazionare il grado
    bersagli: list[str] = Field(default_factory=list, max_length=20)
    tiri: dict[str, float] = Field(default_factory=dict, max_length=200)
    forza: bool = False
    stordire: bool = False  # D506: l'attacco «per stordire» (armi e magie): chi arriva a 0 resta privo di sensi
    oggetto: int | None = None  # D714: la copia di chi agisce, per un'abilità che agisce su un oggetto


class PreviewIn(_ConAbilita):
    model_config = ConfigDict(extra="forbid")
    attore: str = Id
    abilita: str = Field("", max_length=120)
    improvvisato: dict[str, Any] | None = None  # D401
    nodi: list[int] = Nodi
    grado_lancio: int | None = Field(None, ge=1, le=10000)  # D437
    bersagli: list[str] = Field(default_factory=list, max_length=20)
    stordire: bool = False  # D506
    oggetto: int | None = None  # D714


class TargetsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    attore: str = Id
    improvvisato: dict[str, Any]  # D401


class ReactIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int
    finestra: str = Id
    attore: str | None = Field(None, max_length=40)
    abilita: str | None = Field(None, max_length=120)
    improvvisato: dict[str, Any] | None = None  # D439: con la capacità di improvvisare una reazione
    nodi: list[int] = Nodi
    grado_lancio: int | None = Field(None, ge=1, le=10000)  # D437
    bersagli: list[str] = Field(default_factory=list, max_length=20)
    tiri: dict[str, float] = Field(default_factory=dict, max_length=200)
    oggetto: int | None = None  # D714


class VersionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int


class StopIn(VersionIn):
    attore: str = Id
    abilita: str = Field(min_length=1, max_length=120)


class AdjustIn(VersionIn):
    """Correzione del Master su un combattente (vita, risorse, status rimossi, rimesso in piedi).
    `vivo` si manda solo vero («Rialza»): chi è inerme lo dice la vita (`hp` a 0), e «A terra» è uno status (D559).
    Uno status si toglie con l'id della sua istanza (`rimuovi_istanza`); `remove_status`, con il testo mostrato, resta
    per ciò che non è un'istanza salvata: le etichette senza meccanica e gli status delle evocazioni."""
    hp: float | None = Field(None, ge=0, le=1e9, allow_inf_nan=False)
    mp: float | None = Field(None, ge=0, le=1e9, allow_inf_nan=False)
    sp: float | None = Field(None, ge=0, le=1e9, allow_inf_nan=False)
    remove_status: str | None = Field(None, max_length=80)
    rimuovi_istanza: int | None = None
    vivo: bool | None = None
    interrompi: bool = False  # D433: il Master interrompe ciò che il combattente canalizza o sta lanciando
    motivo: str | None = Field(None, max_length=200)  # D550: facoltativo; il registro lo mostra in coda alla riga


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------- Costruzione dei combattenti ----------

def abilities_of(c: Character) -> list[dict]:
    """Abilità di un PG per lo scontro (passo 7c, D59): **solo quelle del catalogo che conosce** (`uso.per_motore`: la
    meccanica effettiva; anche quelle concesse da un titolo, da un talento o da una specializzazione, D112), più
    **l'uso dei suoi oggetti** (D165, D166: `oggetti.usi_per_motore`, una voce per istanza: due spade, due attacchi).
    Sulla scheda non c'è altro (D107). Un titolo o un talento del catalogo agisce con le abilità che concede."""
    db = object_session(c)
    return USO.per_motore(db, c) + oggetti.usi_per_motore(db, c)


# Le statistiche di combattimento dalla funzione unica (passo 8): `rules.valori_scheda` (lo usa anche lo stato di
# lavoro fuori dagli scontri, app/status_istanze.py)
STAT_SCONTRO = rules.STAT_SCONTRO
valori_scheda = rules.valori_scheda
uso_azione = G.uso_azione  # il paradigma e le passive con condizione d'uso, per chi agisce (D100, D112)
creature_combatants = PM.creature_da_righe  # le creature di un incontro (lo stesso costruttore del nucleo)
cid_di = PM.cid_di  # l'id nello stato


def entra(db: Session, p) -> tuple[dict, PM.Caricato]:
    """Il combattente di un portatore che entra nello scontro, caricato dal nucleo con tutto ciò che porta: risorse,
    statistiche, abilità e usi degli oggetti, status e tratti, ricariche a turni e lunghe (D226), scudo già speso
    (D219), posizione della plancia (D227). Un PG e un PNG nello stesso modo."""
    return PM.carica(db, p, cid=cid_di(p))


def pg_combatant(c: Character) -> dict:
    """Il combattente di un PG (per chi costruisce uno stato da sé, come i test): il nucleo, `entra`."""
    return entra(object_session(c), c)[0]


def esemplari(db: Session, user: User,
              scontro_id: int | None = None) -> tuple[Callable[[str, str, int, int | None], int], list[int]]:
    """Per `creature_combatants`: salva un esemplare per ogni creatura che entra in uno scontro (`creature.fabbrica`,
    l'unico modo in cui nasce un esemplare). Ritorna la funzione e l'elenco degli id nati."""
    return creature.fabbrica(db, user.id, scontro_id=scontro_id)


def dall_incontro(db: Session, e, user: User, k: int = 0, taken: set | None = None,
                  presenti: set[int] | None = None) -> list[dict]:
    """I combattenti che entrano da un incontro della Forgia: i suoi esemplari vivi con le ferite che hanno, senza
    doppioni (D236; se l'incontro non era avviato, si avvia: `incontri.per_lo_scontro`)."""
    if e.closed:
        raise HTTPException(409, "Incontro già chiuso.")
    return incontri.per_lo_scontro(db, e, user.id, k, taken, presenti)


def rileggi_entrati(db: Session, state: dict, cids: set[str]) -> list[PM.Caricato]:
    """Chi entra già salvato con le sue ferite (l'esemplare di un incontro, D236) si rilegge dalle tabelle: la vita
    della riga è piena, quella dell'esemplare no. Ritorna i caricati, con la foto."""
    out = []
    for c in PM.caricati_di(db, state):
        if c.cid in cids:
            PM.rileggi(db, state, c)
            out.append(c)
    return out


def righe_creature(db: Session, righe: list[CreatureIn]) -> list[dict]:
    """Le righe scritte dal Master, completate dal Bestiario (D68, `creature.riga_incontro`): livello, rarità e taglia
    (D407) omessi sono quelli della specie; se nemmeno la specie li ha, livello 1, Comune e Normale come prima."""
    out = []
    for c in righe:
        try:
            r = creature.riga_incontro(db, c.model_dump())
        except creature.CreaturaNonValida as e:
            raise HTTPException(404, str(e)) from None
        if r.get("level") is None:
            r["level"] = 1
        if r.get("rarity") is None:
            r["rarity"] = rules.rarita_chiavi()[0]
        if not r.get("size"):
            r["size"] = "Normale"
        out.append(r)
    return out


# ---------- Accesso ----------

def _get(db: Session, sid: int) -> Scontro:
    s = db.get(Scontro, sid)
    if s is None:
        raise HTTPException(404, "Scontro non trovato.")
    return s


def _active(db: Session) -> Scontro | None:
    return db.scalar(select(Scontro).where(Scontro.active.is_(True)).order_by(Scontro.id.desc()))


def _mine(state: dict, user: User, db: Session) -> list[str]:
    """Combattenti che l'utente controlla: il Master tutti, il giocatore i propri PG, i loro pet in campo (D348) e le
    loro evocazioni."""
    cs = state.get("combattenti") or {}
    if user.role == "master":
        return list(cs)
    own = {f"pg:{cid}" for cid in ids_suoi(db, user)}
    mine = [k for k, c in cs.items() if c.get("rif") in own]
    mine += [k for k, c in cs.items() if c.get("padrone") in mine]
    mine += [k for k, c in cs.items() if (c.get("evocazione") or {}).get("fonte") in mine]
    return mine


def _check_version(s: Scontro, v: int):
    if s.version != v:
        raise HTTPException(409, "Lo scontro è cambiato nel frattempo: ricarica e riprova.")


def pull(db: Session, state: dict) -> list[PM.Caricato]:
    """**Le tabelle sono la verità** (D226): prima di ogni azione il nucleo rilegge ogni combattente che è un portatore
    salvato (PG, PNG, esemplari): abilità, statistiche, massimi, risorse, status, ricariche a turni e lunghe con gli usi
    fatti, scudo speso dalle passive, posizione della plancia. Aggiorna anche i codici delle risorse e il catalogo
    degli status: il motore non tocca il database. Prende la foto delle tabelle che lo stato non tiene (ricariche,
    scudo speso, copie e cariche degli oggetti) per «Annulla» (D228). Ritorna i portatori caricati, per `push`."""
    state["codici_risorse"] = risorse.codici(db)
    state["catalogo_status"] = status.per_scontro(db)
    state["strutturato"] = True  # D433: è uno scontro strutturato (anche uno aperto prima della 0103)
    cs = PM.caricati_di(db, state)
    for c in cs:
        if PM.volto_cambiato(c.portatore, state["combattenti"][c.cid]):  # D590: chi si aveva davanti resta nei ricordi
            ricordi.all_uscita(db, state, c.cid)
        PM.rileggi(db, state, c)
    for c in PM.copie_di(db, state):  # D714: le copie che un'azione non ancora compiuta aspetta
        PM.rileggi(db, state, c)
        cs.append(c)
    state["_tabelle"] = PM.fotografa_tabelle(db, cs)
    for t in state["_tabelle"]:  # D719: anche ciò che ognuno ha aperto
        t["studio"] = SAT.fotografa(db, SI.portatore(db, t["portatore"]))
    return cs


def push(db: Session, state: dict, utente: int | None = None, caricati: list[PM.Caricato] | None = None, *,
         scontro_id: int | None = None, ripristino: bool = False) -> None:
    """Riporta sulle tabelle ciò che lo stato ha cambiato, con il nucleo (`portatore_motore.salva`): status, risorse
    (e il massimo di un esemplare, D125), ricariche dagli usi contati e dal tempo dei turni (D226), scudo speso,
    posizione (D227), «inerme» di un esemplare. `caricati` = quelli di `pull` (con la foto di ciò che si è letto);
    senza, la foto si prende adesso dalle tabelle. `ripristino` («Annulla»): ricariche e scudo non si scrivono dallo
    stato (li rimette la foto delle tabelle della storia, D228). Scrive nello stato gli id delle istanze nuove: va
    chiamata prima di salvare lo stato."""
    state.pop("_tabelle", None)
    if caricati is None:
        caricati = PM.caricati_di(db, state)
        for c in caricati:
            PM.foto_tabelle(db, state, c, ricariche_dallo_stato=ripristino)
    PM.salva(db, state, caricati, utente=utente, scontro_id=scontro_id)


_propri = viste.propri


def _pg_di(db: Session, cb: dict | None) -> Character | None:
    rif = str((cb or {}).get("rif") or "")
    return db.get(Character, int(rif[3:])) if rif.startswith("pg:") and rif[3:].isdigit() else None


def guarda(db: Session, state: dict, user: User, come: str | None = None) -> tuple[E.Vista | None, str | None]:
    """**Con chi guarda chi legge** (D354, D371): il Master vede tutto (None). Un giocatore guarda con uno dei suoi PG
    nello scontro: `come` (l'id del combattente) se è suo, altrimenti il primo; vede interi i combattenti che controlla
    (i suoi PG e le loro evocazioni). Senza PG nello scontro guarda come uno spettatore (la partenza).
    Ritorna (vista, id del combattente con cui guarda)."""
    if user.role == "master":
        return None, None
    mine = _mine(state, user, db)
    cs = state.get("combattenti") or {}
    pg = [k for k in mine if _pg_di(db, cs.get(k)) is not None]
    chi = come if come in pg else (pg[0] if pg else None)
    return visione.vista_scontro(db, state, _pg_di(db, cs.get(chi)) if chi else None, set(mine)), chi


def vista_di(db: Session, state: dict, cid: str | None) -> E.Vista | None:
    """Ciò che vede il combattente `cid`, se è un PG (lo storico dei suoi usi lo legge il suo giocatore); None per
    gli altri (lo legge il Master)."""
    pg = _pg_di(db, (state.get("combattenti") or {}).get(cid)) if cid else None
    return visione.vista_scontro(db, state, pg, set(_propri(state, cid))) if pg is not None else None


def png_in_campo(state: dict) -> list[int]:
    """Gli id dei PNG dell'archivio che combattono nello scontro (`npc:ID`, D508), come le personalità che si sono
    viste (D590)."""
    out = []
    for c in (state.get("combattenti") or {}).values():
        rif = str(c.get("rif") or "")
        if rif.startswith("npc:") and rif[4:].isdigit():
            out += [c.get("volto") or int(rif[4:]), *(c.get("volti") or [])]
    return out


def _solo_il_volto(st: dict, master: bool) -> None:
    """D590: chi gioca riceve la personalità che ha davanti, senza l'id del PNG che è in realtà; il Master il PNG."""
    for c in (st.get("combattenti") or {}).values():
        volto = c.pop("volto", None)
        c.pop("volti", None)
        if volto is not None and not master:
            c["rif"], c["portatore"] = f"npc:{volto}", {"npc_id": volto}


def nomi_noti(db: Session, state: dict, pg: Character | None, *xs, fissi: dict[int, str] | None = None):
    """**D511: lo scontro con i nomi dei PNG che il PG con cui si guarda conosce** (app/png_nomi.py, D508): i
    combattenti e ogni riga che li nomina («Merrow (Merren)», «????» se non ne conosce nessuno). Senza PG (uno
    spettatore) il nome di sempre. `fissi` = i nomi di allora (D588, app/viste.py). Ritorna gli `xs` mascherati."""
    if pg is None:
        return xs if len(xs) != 1 else xs[0]
    nomi, npcs = png_nomi.Nomi(db, pg, fissi=fissi), png_in_campo(state)
    out = tuple(nomi.maschera(x, testi=npcs) if x is not None else None for x in xs)
    return out if len(out) != 1 else out[0]


def out(s: Scontro, user: User, db: Session, result: dict | None = None, come: str | None = None,
        guarda_pg: int | None = None, state: dict | None = None) -> dict:
    """Lo scontro per chi legge. Solo il Master riceve gli status nascosti e le righe di registro che li nominano
    (D53); un giocatore riceve ciò che vede il PG con cui guarda (D354, `guarda`): `come` = quel combattente.
    Il Master con `guarda_pg` (D354 passo 5, «guarda come»): i dati come li vede quel PG (anche fuori dallo scontro:
    la partenza), i comandi restano i suoi (`guarda_come` nella risposta). `state` = lo stato da mostrare, se non è
    quello salvato (D503: la lettura riletta dalle tabelle, `stato_fresco`)."""
    state = state if state is not None else (s.state or {})
    master = user.role == "master"
    vista, chi = guarda(db, state, user, come)
    come_pg = db.get(Character, guarda_pg) if master and guarda_pg is not None else None
    if come_pg is not None:
        cs = state.get("combattenti") or {}
        cid = next((k for k, c in cs.items() if c.get("rif") == f"pg:{come_pg.id}"), None)
        vista = visione.vista_scontro(db, state, come_pg, set(_propri(state, cid)) if cid else set())
        master = False
    # D588: chiuso lo scontro, tutto si legge come il PG lo vedeva alla fine; uno di prima di D588 non dice che cosa
    # vedeva ogni PG, e si legge al grado di partenza
    oss = allora = None
    if not master:
        oss = come_pg if come_pg is not None else _pg_di(db, (state.get("combattenti") or {}).get(chi)) if chi else None
    if oss is not None and not s.active:
        allora = viste.ultima(state, oss.id)
        vista = viste.vista(allora) if allora else \
            visione.vista_scontro(db, state, None, set(_mine(state, user, db)) if come_pg is None else set())
    st = E.public(state, master=master, vista=vista)
    st.pop("seq", None)
    st.pop("usi_abilita", None)
    st.pop(TIRI_ANNULLATI, None)  # D552: i dadi da riusare restano del server, nessuno li legge prima del tiro
    _solo_il_volto(st, master)
    _effetti_degli_status(db, st)
    mine = _mine(state, user, db)
    if result is not None:
        result = {**result, "eventi": E.righe(result.get("eventi") or [], master, vista),
                  "passi": E.passi(result, vista)}
        result.pop("passi_vista", None)
    if not master:  # D511: i PNG con i nomi che conosce il PG con cui si guarda
        st, result = nomi_noti(db, state, oss, st, result, fissi=viste.nomi(allora) if allora else None)
        if oss is not None:  # D588: ogni riga come la si vedeva quando è nata
            st["registro"] = viste.registro(state, oss.id, vista,
                                            lambda righe, nomi: nomi_noti(db, state, oss, righe, fissi=nomi))
    return {"id": s.id, "name": s.name, "version": s.version, "active": s.active, "encounter_id": s.encounter_id,
            "state": st, "mine": mine, "come": chi, "master": user.role == "master", "can_undo": bool(s.history),
            "guarda_come": {"id": come_pg.id, "nome": come_pg.name} if come_pg is not None else None,
            "tiri_a_mano": user.role == "master" or regole.dadi_del_tavolo(db),
            "pet": pet_dei_pg(db, state, mine),
            "oggetti": oggetti_da_scegliere(db, state, mine),
            "studio": studio_di(db, state, mine, user.role == "master"),
            "improvvisati": improvvisati_in_attesa(db, s, mine, user.role == "master"),
            **({"result": result} if result is not None else {})}


def _effetti_degli_status(db: Session, st: dict) -> None:
    """D503: ogni status che chi legge vede porta ciò che fa, in numeri (`effetti`: «DEX −5»), dai modificatori
    del catalogo, con l'intensità dell'istanza; e la durata come la dice la plancia (`durata`: «60 min»)."""
    defs = None
    for c in (st.get("combattenti") or {}).values():
        for x in c.get("status") or []:
            if defs is None:
                defs = status.definizioni_per_id(db)
            sid = x.get("status_id")
            e = status.effetti_testi(defs.get(sid), x.get("valore")) if sid is not None else []
            if e:
                x["effetti"] = e
            if not x.get("finche_origine"):
                x["durata"] = status.durata_leggibile(status.durata_di(x))


def stato_fresco(db: Session, s: Scontro) -> dict:
    """**La vista rilegge le tabelle** (D503, N27; D226): fra due azioni il giocatore beve una pozione, spende Mana
    dalla scheda, il Master gli dà uno status dalla plancia. Chi legge lo scontro vede ciò che le tabelle dicono
    adesso, come lo vedrebbe il nucleo all'azione dopo (`pull`), su una copia dello stato: lo scontro salvato non
    cambia e la sua versione resta quella (il blocco ottimistico conta le scritture dello scontro, non le letture).
    Chi chiama annulla la transazione dopo aver letto: `pull` non scrive, ma la lettura non lascia nulla."""
    state = copy.deepcopy(s.state or {})
    if s.active and state.get("combattenti"):
        pull(db, state)
        state.pop("_tabelle", None)
    return state


PREFISSO_PET = famigli.PREFISSO_PET


def pet_dei_pg(db: Session, state: dict, mine: list[str]) -> dict[str, dict]:
    """I pet che i PG di chi legge (`mine`; il Master: tutti) possono chiamare in campo (D348, D375), per id del
    padrone nello stato: {limite (la derivata `pet_in_campo`), in_campo (quanti, vivi, ci sono ora), pet [{id, nome,
    livello, viva, cid (nello stato, o None se non è mai entrato), in_campo}]}. Gli affidati a una stalla non ci
    sono (D376)."""
    cs = state.get("combattenti") or {}
    out = {}
    for k in mine:
        pg = _pg_di(db, cs.get(k))
        if pg is None or cs[k].get("uscito"):
            continue
        voci = []
        for e in famigli.legati(db, pg):
            cid = f"{PREFISSO_PET}{e.id}"
            cb = cs.get(cid)
            dentro = cb is not None and not cb.get("uscito") and cb.get("padrone") == k
            if e.stalla_id is not None and not dentro:
                continue
            voci.append({"id": e.id, "nome": creature.nome_di(e), "livello": e.livello,
                         "viva": bool(cb.get("vivo", True)) if dentro else bool(e.viva),
                         "cid": cid if cb is not None else None, "in_campo": dentro})
        if voci:
            out[k] = {"limite": rules.clean(famigli.in_campo(famigli._ri(pg))), "pet": voci,
                      "in_campo": sum(1 for v in voci if v["in_campo"] and v["viva"])}
    return out


def oggetti_da_scegliere(db: Session, state: dict, mine: list[str]) -> dict[str, list[dict]]:
    """D714: le copie fra cui scegliere, per id del combattente, di chi ha un'abilità che si usa su un oggetto."""
    out = {}
    for k in mine:
        cb = (state.get("combattenti") or {}).get(k) or {}
        if any(G.su_oggetto(a) for a in cb.get("abilita") or []):
            p = SI.portatore(db, status.portatore_di(cb))
            if p is not None:
                out[k] = [{"id": o["id"], "nome": o["nome"], "quantita": o["quantita"]} for o in oggetti.di(db, p)]
    return out


def studio_di(db: Session, state: dict, mine: list[str], master: bool) -> dict[str, dict]:
    """D719: per ogni PG di chi legge, che cosa ha aperto e che cosa può aprire: {cid: {pg_id, aperto, copie, abilita}}."""
    out = {}
    for k in mine:
        cb = (state.get("combattenti") or {}).get(k) or {}
        pg = _pg_di(db, cb)
        if pg is not None and not cb.get("uscito"):
            out[k] = SAT.scelte(db, pg, master=master)
    return out


def _sull_oggetto(db: Session, state: dict, attore: str, abilita: str | None, oggetto: int | None,
                  cs: list[PM.Caricato]) -> dict:
    """La copia su cui si usa l'abilità, come nel gesto (`gesto.sull_oggetto`)."""
    cb = state["combattenti"].get(attore) or {}
    ab = E.ability(cb, abilita or "")
    if oggetto is None or ab is None:  # un'abilità che non conosce la rifiuta il motore
        return {}
    try:
        return G.sull_oggetto(db, state, SI.portatore(db, status.portatore_di(cb)), ab, oggetto,
                              oggetti.istanza_di_chiave(abilita), cs)
    except G.GestoNonValido as ex:
        raise HTTPException(422, str(ex)) from None


def pet_in_campo_ora(db: Session, esemplare_id: int) -> bool:
    """Il pet è in campo nello scontro in corso (D376: non si affida)."""
    s = _active(db)
    cb = ((s.state or {}).get("combattenti") or {}).get(f"{PREFISSO_PET}{esemplare_id}") if s else None
    return cb is not None and not cb.get("uscito")


def _salva(db: Session, s: Scontro, state: dict, before: dict | None, utente: int | None = None,
           caricati: list[PM.Caricato] | None = None):
    """Scrive lo scontro e, nella stessa transazione, ciò che sta sui portatori. Prima i portatori (`push` scrive
    nello stato gli id delle istanze nuove; le combinazioni riconosciute diventano richieste, D12; gli status scaduti
    avvisano il Master, D9), poi lo scontro, con una sola scrittura: la sua versione avanza di uno e, se nel frattempo
    è cambiata (blocco ottimistico), non resta scritto nulla. Nella storia va lo stato di prima con la foto delle
    tabelle presa da `pull` (D228)."""
    tabelle = state.get("_tabelle")
    push(db, state, utente, caricati, scontro_id=s.id)
    incontrati.nello_scontro(db, [c.portatore for c in PM.caricati_di(db, state)])  # D586: anche chi è appena entrato
    # D261: ogni round passato è tempo del tavolo (un turno, `rules.turno_secondi()`: 6 secondi nel seme, D461): l'orologio della campagna avanza
    round_passati = int(rules.num(state.get("round")) or 1) - int(rules.num((before or {}).get("round")) or 1)
    passati = 0
    mossi: list[int] = []
    if before is not None and round_passati > 0:
        passati = round_passati * rules.turno_secondi()
        tempo.avanza_orologio(db, passati)
        # D388: i combattenti hanno vissuto quei turni nello scontro: chi li legge dopo non li fa rivivere. D469: il
        # presente dei PG che combattono avanza dei round, e solo il loro
        mossi = tempo.ha_vissuto(db, [c.portatore for c in (caricati if caricati is not None
                                                            else PM.caricati_di(db, state))
                                      if PT.e_portatore(c.portatore)], passati)
    SAT.nello_scontro(db, [c.portatore for c in PM.caricati_di(db, state)], passati)  # D719
    if before is not None:
        hist = list(s.history or [])
        voce = {"stato": before, "tabelle": tabelle} if tabelle is not None else {"stato": before}
        if passati:
            voce["orologio"] = passati  # D270: quanto tempo del mondo ha fatto passare l'azione, per «Annulla»
            if mossi:
                voce["presenti"] = mossi  # D469: i PG il cui presente si è mosso con lei
        hist.append(voce if tabelle is not None or passati else before)
        s.history = hist[-HISTORY_MAX:]
        flag_modified(s, "history")
    viste.segna(db, state)  # D588
    state.pop(TIRI_ANNULLATI, None)  # D552: dopo un'altra mossa i dadi dell'azione annullata non valgono più
    s.state = tidy(state)
    flag_modified(s, "state")


def _commit(db: Session, s: Scontro, state: dict, before: dict | None, utente: int | None = None,
            caricati: list[PM.Caricato] | None = None):
    _salva(db, s, state, before, utente, caricati)
    db.commit()
    db.refresh(s)


def _esegui_combinazione(db: Session, tk, c: status.ContenutoCombinazione) -> dict:
    """Esecutore della decisione `combinazione_status` (D12, D13): toglie i due status e applica il risultato sul
    portatore, con le operazioni di base. Se il portatore è in uno scontro in corso lo fa il motore sullo stato dello
    scontro (così compare nel registro e si annulla con «Annulla»); altrimenti si fa direttamente sul portatore, dentro
    o fuori da qualsiasi scontro. Lavora nella transazione della decisione: se qualcosa non va (status non più
    presenti, nessuna alternativa scelta, evocazione di uno scontro chiuso) la richiesta resta aperta e nulla cambia.
    **Risultato vuoto (D122)**: i due status si tolgono e non nasce nulla."""
    scelta = c.scelta()
    if scelta is None:
        raise decisioni.DecisioneNonValida("Le combinazioni possibili sono più di una: accettala «con modifiche» "
                                           "indicando quale (regola_id, oppure presente_id e risultato_id).")
    presente_id, risultato_id = scelta
    durata = c.durata_s
    if risultato_id is not None:
        definizione = next((d for d in status.definizioni(db) if d["id"] == risultato_id), None)
        if definizione is None:
            raise decisioni.DecisioneNonValida("Il risultato non è uno status del catalogo.")
        if durata is None:  # la durata suggerita dello status, altrimenti un turno come la trasformazione a soglia
            durata = definizione["durata_suggerita_s"] or rules.turno_secondi()
    else:
        durata = 0
    chi = c.portatore()
    s = _active(db)
    cid = None
    if s is not None and chi:
        cid = next((k for k, cb in s.state["combattenti"].items() if status.portatore_di(cb) == chi), None)
    elif s is not None and s.id == c.scontro_id and c.combattente_id in s.state["combattenti"]:
        cid = c.combattente_id
    if cid is None and not chi:
        raise decisioni.DecisioneNonValida("Lo scontro è chiuso: la combinazione non si può più fare, rifiuta la richiesta.")
    if cid is None:  # fuori dagli scontri: direttamente sul portatore
        p = SI.portatore(db, chi)
        if p is None:
            raise decisioni.DecisioneNonValida("Il portatore non esiste più: rifiuta la richiesta.")
        if isinstance(p, CreaturaIstanza) and p.scontro_id is not None:  # l'esemplare di uno scontro finito
            raise decisioni.DecisioneNonValida("Lo scontro è chiuso: la combinazione non si può più fare, rifiuta la richiesta.")
        try:
            SI.combina(db, p, presente_id, c.in_arrivo_id, risultato_id, durata_s=durata, valore=c.valore)
        except SI.IstanzaNonValida as ex:
            raise decisioni.DecisioneNonValida(str(ex)) from None
        return {**chi, "applicato_id": risultato_id, "durata_s": durata}
    before = copy.deepcopy(s.state)
    state = copy.deepcopy(s.state)
    cs = pull(db, state)
    try:
        E.combina(state, cid, presente_id, c.in_arrivo_id, risultato_id, durata_s=durata, valore=c.valore)
    except E.EngineError as ex:
        raise decisioni.DecisioneNonValida(str(ex)) from None
    _salva(db, s, state, before, caricati=cs)  # il risultato può a sua volta combinarsi con altro: nasce un'altra richiesta
    return {**chi, "scontro_id": s.id, "combattente_id": cid, "applicato_id": risultato_id, "durata_s": durata}


# versione 2 del contenuto (passo 6b): il portatore per id e la durata in secondi
decisioni.registra(status.TIPO_DECISIONE, status.ContenutoCombinazione, _esegui_combinazione, versione=2)


def _rng() -> random.Random:
    return random.SystemRandom()


def _engine(fn, *a, **kw):
    try:
        return fn(*a, **kw)
    except E.EngineError as ex:
        raise HTTPException(422, str(ex)) from None


def _owns(state: dict, user: User, db: Session, cid: str):
    if cid not in _mine(state, user, db):
        raise HTTPException(403, "Puoi agire solo con i tuoi personaggi.")


def _paradigma(db: Session, state: dict, cid: str | None, abilita: str | None, nodi: list[int],
               grado_lancio: int | None = None):
    """L'istanza del catalogo che il combattente sta per usare e il paradigma verificato (D10): (istanza, paradigma),
    come nel gesto unico (`gesto.paradigma`). (None, None) se l'abilità non è un'istanza del catalogo."""
    cb = (state.get("combattenti") or {}).get(str(cid or ""))
    p = SI.portatore(db, status.portatore_di(cb)) if cb is not None else None
    try:
        return G.paradigma(db, p, cb or {"nome": ""}, abilita, nodi, grado_lancio)
    except G.GestoNonValido as ex:
        raise HTTPException(422, str(ex)) from None


def _consuma(db: Session, state: dict, abilita: str | None, scontro_id: int | None = None,
             autore_id: int | None = None) -> None:
    """D166: l'azione era l'uso di un oggetto che consuma: se ne toglie una copia (a zero l'istanza sparisce, e lo
    scontro non la offre più dall'azione dopo)."""
    iid = oggetti.istanza_di_chiave(abilita)
    if iid is not None:
        oggetti.consuma(db, iid, scontro_id=scontro_id, autore_id=autore_id)


def _cariche(db: Session, abilita: str | None) -> None:
    """D166: una copia con le cariche finite non si usa finché non tornano (prima dell'azione: non si paga nulla)."""
    iid = oggetti.istanza_di_chiave(abilita)
    if iid is not None:
        try:
            oggetti.puo_usare(db, iid)
        except oggetti.OggettoNonValido as ex:
            raise HTTPException(422, str(ex)) from None


def _turni_finiti(prima: dict, dopo: dict) -> list[str]:
    """Chi ha chiuso il suo turno fra due stati dello scontro (`engine.next_turn` chiude anche il turno di chi salta):
    dalla posizione di prima a quella di dopo, esclusa, contando i round passati."""
    ordine = list(dopo.get("ordine") or [])
    n = len(ordine)
    if not n:
        return []
    t1, t2 = int(prima.get("turno") or 0), int(dopo.get("turno") or 0)
    passi = (int(dopo.get("round") or 1) - int(prima.get("round") or 1)) * n + (t2 - t1)
    return [ordine[(t1 + k) % n] for k in range(max(0, passi))]


def _cariche_a_fine_turno(db: Session, state: dict, chi: list[str]) -> None:
    """D166 con D73: la carica sull'istanza di un oggetto si ricarica come ogni ricarica, anche dentro uno scontro: a
    ogni fine turno del portatore passa un turno (`rules.turno_secondi()`, D461), come per le sue ricariche lunghe."""
    for cid in chi:
        cb = (state.get("combattenti") or {}).get(cid)
        p = SI.portatore(db, status.portatore_di(cb)) if cb is not None and status.portatore_di(cb) else None
        if p is not None:
            oggetti.passa_cariche(db, p, rules.turno_secondi())
    for c in PM.copie_di(db, state):  # D714: il tempo è passato anche per gli status di quelle in attesa
        PM.rileggi(db, state, c)


def _bersagli(state: dict, ids: list[str]) -> list[dict]:
    """Su chi: il portatore di ogni bersaglio per id, oppure il nome per chi non è un portatore salvato."""
    out = []
    for cid in ids:
        cb = (state.get("combattenti") or {}).get(cid)
        if cb is not None:
            p = status.portatore_di(cb)
            out.append({**p, **({"volto_id": cb["volto"]} if cb.get("volto") else {})} if p else {"nome": cb.get("nome")})
    return out


def _esito(res: dict, vista: E.Vista | None = None) -> str:
    """L'esito di un uso come si salva nello storico: le righe del registro che i giocatori leggono, come le vede chi
    ha agito (D354, `vista_di`)."""
    return " ".join(E.testi(res.get("eventi") or [], False, vista))


def _vite(state: dict, ids) -> dict[str, float]:
    """La vita dei combattenti indicati adesso (D442: prima del lancio, per sapere che cosa il lancio ha cambiato)."""
    cs = state.get("combattenti") or {}
    return {cid: rules.num(cs[cid].get("hp")) for cid in dict.fromkeys(ids or []) if cid in cs}


def _registra(db: Session, s: Scontro, state: dict, r, par, bersagli: list[str], res: dict, utente: int,
              attore: str | None = None, improvvisato: dict | None = None, vite_prima: dict | None = None):
    """Scrive l'uso nello storico (D2) e ne tiene l'id nello stato dello scontro: «Annulla» toglie gli usi che lo
    stato tornato indietro non conosce. Con il backlash che il motore ha tirato per il lancio di `attore` (D391).
    D401: un incantesimo improvvisato si registra con la sua definizione in linea, senza istanza."""
    kw = dict(scontro_id=s.id, turno=int(rules.num(state.get("round")) or 1), bersagli=_bersagli(state, bersagli),
              esito=_esito(res, vista_di(db, state, attore)), usata_da=utente, backlash=E.backlash_di(res, attore))
    if improvvisato is not None:
        cb = (state.get("combattenti") or {}).get(attore) or {}
        u = USO.registra_improvvisato(db, SI.portatore(db, status.portatore_di(cb)), improvvisato, par, **kw)
    else:
        u = USO.registra(db, r, par, **kw)
    if u.backlash and vite_prima:
        # D442: la vita che il lancio ha cambiato a ogni bersaglio; una correzione del backlash la riscala da sola
        cs = state.get("combattenti") or {}
        u.backlash = {**u.backlash, "bersagli_vita": [
            {"portatore": status.portatore_di(cs[cid]), "nome": cs[cid].get("nome") or "",
             "vita": round(rules.num(cs[cid].get("hp")) - hp, 6)}
            for cid, hp in vite_prima.items() if cid in cs and status.portatore_di(cs[cid])]}
    state.setdefault("usi_abilita", []).append(u.id)
    return u


# ---------- Endpoint ----------

@router.get("/attivo", responses=RISP.forma(RISP.ScontriAttivoEsito))
def active(come: str | None = Come, guarda_pg: int | None = None, user: User = Depends(current_user),
           db: Session = Depends(get_db)):
    """`guarda_pg` (solo il Master, D354 passo 5): lo scontro come lo vede quel PG. D503: con le risorse e gli status
    che i portatori hanno adesso (`stato_fresco`), senza avanzare la versione."""
    s = _active(db)
    if s is None:
        return {"scontro": None}
    try:
        return {"scontro": out(s, user, db, come=come, guarda_pg=guarda_pg, state=stato_fresco(db, s))}
    finally:
        db.rollback()  # una lettura: nulla di ciò che il nucleo ha toccato rileggendo resta in sessione


def _in_attesa(db: Session) -> list[Scontro]:
    return list(db.scalars(select(Scontro).where(Scontro.active.is_(False), Scontro.closed_at.is_(None))
                           .order_by(Scontro.id)))


@router.get("/in-attesa", dependencies=[Depends(require_master)], responses=RISP.forma(list[RISP.ScontroInAttesa]))
def in_attesa(db: Session = Depends(get_db)):
    """D706: gli scontri passati dalle routine al tavolo mentre ce n'era un altro in corso."""
    return [{"id": s.id, "nome": s.name, "ora_inizio": s.ora_inizio,
             "calendario": tempo.calendario(db, s.ora_inizio)["testo"] if s.ora_inizio is not None else None}
            for s in _in_attesa(db)]


@router.post("/{sid}/riprendi", responses=RISP.forma(RISP.Battle))
def riprendi(sid: int, user: User = Depends(require_master), db: Session = Depends(get_db)):
    """D706: uno scontro in attesa va al tavolo, com'era quando la routine si è fermata."""
    s = _get(db, sid)
    if _active(db):
        raise HTTPException(409, "C'è già uno scontro in corso: chiudilo prima di riprendere questo.")
    if s.closed_at is not None:
        raise HTTPException(409, "Lo scontro è già chiuso.")
    s.active = True
    s.sessione_id = sessioni.id_di(db, sessioni.corrente(db))  # si gioca in questa sessione
    db.commit()
    db.refresh(s)
    return out(s, user, db)


@router.post("", responses=RISP.forma(RISP.Battle))
def start(data: StartIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    if _active(db):
        raise HTTPException(409, "C'è già uno scontro in corso: chiudilo prima di iniziarne un altro.")
    combattenti: list[dict] = []
    dall_enc: list[dict] = []
    nasce, nati = esemplari(db, user)
    name = data.name.strip()
    pg_ids = list(dict.fromkeys(data.pg_ids))
    if data.tutti:  # D406: «tutti» sono i PG al tavolo, se la sessione lo dice
        al_tavolo = sessioni.presenza(db)
        pg_ids = al_tavolo if al_tavolo is not None else list(db.scalars(select(Character.id).order_by(Character.id)))
    if data.encounter_id is not None:
        e = libreria_forgia.voce(db, data.encounter_id, "encounters")
        if e is None:
            raise HTTPException(404, "Incontro non trovato.")
        # D236: gli esemplari dell'incontro, con le ferite che hanno (se non era avviato, nascono adesso)
        dall_enc = dall_incontro(db, e, user)
        combattenti += dall_enc
        name = name or e.name
        if not pg_ids:
            pg_ids = [int(x) for x in (e.data or {}).get("party") or [] if str(x).isdigit()]
    # D508: i PNG dell'archivio scritti nell'incontro, con la loro scheda (dopo quelli indicati qui, che vincono)
    png_in = list(data.png) + (_png_dell_incontro(e) if data.encounter_id is not None else [])
    manuali: list[dict] = []
    if data.creature:
        manuali = creature_combatants(righe_creature(db, data.creature), "manuale", len(combattenti), esemplare=nasce)
        combattenti += manuali
    chars = list(db.scalars(select(Character).where(Character.id.in_(pg_ids)))) if pg_ids else []
    if len(chars) != len(pg_ids):
        raise HTTPException(404, "Personaggio non trovato.")
    scelti: dict[int, tuple] = {}
    for x in reversed(png_in):
        n = db.get(Npc, x.id)
        if n is None:
            raise HTTPException(404, "PNG non trovato.")
        scelti[PT.corpo(n).id] = (n, x.lato)  # D590: di un PNG entra una personalità sola
    png = list(scelti.values())
    for n, _ in png:
        personalita.metti_in_scena(db, n)
    # Ognuno entra con tutto ciò che porta (il nucleo: status, scudo speso, ricariche…), anche le ricariche a turni
    # ancora in corso: avviare uno scontro non le azzera (D230)
    entrati = [entra(db, c)[0] for c in chars]
    for n, lato in png:
        cb = entra(db, n)[0]
        cb["lato"] = lato
        entrati.append(cb)
    combattenti = entrati + combattenti
    if not any(c["lato"] == "alleati" for c in combattenti):
        raise HTTPException(422, "Serve almeno un personaggio: i nemici si possono aggiungere dopo.")
    state = E.new_state(combattenti, risorse.codici(db), status.per_scontro(db))
    # D236: gli esemplari dell'incontro con le loro ferite; B4 del 05/12: chi nasce adesso entra con ciò che la sua
    # specie gli dà (le abilità, D400), caricato dal nucleo come all'azione dopo
    rileggi_entrati(db, state, {c["id"] for c in dall_enc} | {c["id"] for c in manuali})
    _engine(E.start, state, _rng(), data.tiri)
    pendenti = state.pop("combinazioni", None)  # le passive di inizio scontro possono già proporre una combinazione
    push(db, state, user.id)  # prima di salvare lo stato: vi scrive gli id delle istanze nuove
    viste.segna(db, state)  # D588
    s = Scontro(name=name or "Scontro", encounter_id=data.encounter_id, state=tidy(state), history=[], active=True,
                created_at=now(), sessione_id=sessioni.id_di(db, sessioni.corrente(db)),
                ora_inizio=tempo.ora_di_gioco(db))  # D409
    db.add(s)
    db.flush()  # serve l'id dello scontro
    incontrati.nello_scontro(db, [c.portatore for c in PM.caricati_di(db, state)])  # D586
    creature.entra_in_scontro(db, nati + [c["creatura_id"] for c in dall_enc], s.id)
    if pendenti:
        status.proponi_combinazioni(db, s.id, {**state, "combinazioni": pendenti})
    db.commit()
    db.refresh(s)
    return out(s, user, db)


def _improvvisato(db: Session, state: dict, attore: str, raw: dict | None, nodi: list[int], abilita: str,
                  grado_lancio: int | None = None):
    """D401: l'incantesimo improvvisato entra nello stato come un'abilità di chi lancia, con una chiave nuova
    (`imp:<n>`): ci resta per ciò che dura (una finestra di reazione, un effetto mantenuto), ma non si offre come
    abilità da usare. Ritorna (la chiave, l'istanza (None), il paradigma, la definizione). Senza `raw` è l'abilità di
    sempre (una chiave `imp:` non si riusa: un improvvisato si improvvisa di nuovo)."""
    if raw is None:
        if abilita.startswith(USO.PREFISSO_IMPROVVISATO):
            raise HTTPException(422, "Un incantesimo improvvisato si usa una volta: improvvisalo di nuovo.")
        r, par = _paradigma(db, state, attore, abilita, nodi, grado_lancio)
        return abilita, r, par, None
    cb = (state.get("combattenti") or {}).get(attore)
    p = SI.portatore(db, status.portatore_di(cb)) if cb is not None and status.portatore_di(cb) else None
    if p is None:
        raise HTTPException(422, "Improvvisa un incantesimo un personaggio, un PNG o un esemplare.")
    try:
        d, par, ab = IMP.prepara(db, p, raw, nodi, E.new_id(state, USO.PREFISSO_IMPROVVISATO), cb,
                                 grado_lancio=grado_lancio)
    except IMP.ImprovvisatoNonValido as ex:
        raise HTTPException(422, str(ex)) from None
    cb.setdefault("abilita", []).append(ab)
    par["_uso"] = G.uso_azione(db, p, par)
    return ab["id"], None, par, d


@router.post("/{sid}/bersagli", responses=RISP.forma(RISP.BattleTargets))
def targets(sid: int, data: TargetsIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D224, D401: chi l'incantesimo improvvisato può scegliere come bersaglio adesso. Le abilità di sempre portano
    l'elenco nello stato dello scontro (`CombatAbility.bersagli`); un improvvisato nasce nel client, e il client lo
    chiede qui invece di ricalcolarlo."""
    state = copy.deepcopy(_get(db, sid).state)
    _owns(state, user, db, data.attore)
    pull(db, state)
    chiave, _, _, _ = _improvvisato(db, state, data.attore, data.improvvisato, [], "")
    cb = state["combattenti"][data.attore]
    m = E.mech_of(next(a for a in cb["abilita"] if E.kid(a) == chiave))
    sceglie = m.effetti and m.effetti[0].bersaglio.lato != "se"  # «se» non sceglie: va su chi lancia
    return {"bersagli": [c["id"] for c in E.bersagli_possibili(state, cb, m.effetti[0])] if sceglie else [],
            "fuori_portata": [c["id"] for c in E.bersagli_fuori_portata(state, cb, m.effetti[0])] if sceglie else []}


@router.post("/{sid}/anteprima", responses=RISP.forma(RISP.BattlePreview))
def preview(sid: int, data: PreviewIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = _get(db, sid)
    state = copy.deepcopy(s.state)
    _owns(state, user, db, data.attore)
    cs = pull(db, state)
    abilita, _, par, _ = _improvvisato(db, state, data.attore, data.improvvisato, data.nodi, data.abilita,
                                            data.grado_lancio)
    azione = {"attore": data.attore, "abilita": abilita, "bersagli": data.bersagli, "forza": user.role == "master",
              "stordire": data.stordire, **_sull_oggetto(db, state, data.attore, abilita, data.oggetto, cs),
              **({"uso": par["_uso"]} if par else {})}
    avviso = None
    try:
        p = E.preview(state, azione)
    except E.EngineError as ex:  # D422: costo o ricarica non fermano l'anteprima; lo dice
        p = _engine(E.preview, G._senza_costi(state, data.attore), azione)
        avviso = f"{ex} L'anteprima vale come se potesse."
    # le righe che nominano uno status nascosto le legge solo il Master (D53), anche in anteprima; chi agisce legge
    # ciò che vede (D354): la vita dei bersagli, i passi e le soglie che dicono i loro valori
    vista, chi = guarda(db, state, user, data.attore)
    p = {**p, "eventi": E.righe(p.get("eventi") or [], user.role == "master", vista), "passi": E.passi(p, vista),
         "richieste": E.richieste(p.get("richieste") or [], vista)}
    p.pop("passi_vista", None)
    if user.role != "master":  # D511: i PNG con i nomi che conosce chi agisce
        p = nomi_noti(db, state, _pg_di(db, (state.get("combattenti") or {}).get(chi)) if chi else None, p)
    return {**p, "paradigma": USO.per_anteprima(par) if par else None, **({"avviso": avviso} if avviso else {})}


@router.post("/{sid}/azione", responses=RISP.forma(RISP.Battle))
def action(sid: int, data: ActionIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = _get(db, sid)
    if not s.active:
        raise HTTPException(409, "Lo scontro è chiuso.")
    _check_version(s, data.version)
    state = copy.deepcopy(s.state)
    _owns(state, user, db, data.attore)
    if data.forza and user.role != "master":
        raise HTTPException(403, "Solo il Master può forzare un'azione.")
    regole.controlla_tiri(db, user.role, data.tiri)
    if data.improvvisato is not None:
        try:
            IMP.puo_applicare(user)  # D401: il livello richiesto lo giudica il Master
        except IMP.NonPermesso as ex:
            raise HTTPException(403, str(ex)) from None
    state, before, cs, res = _lancia(db, s, data, user.id)
    _commit(db, s, state, before, user.id, cs)
    return out(s, user, db, _result(res), come=data.attore)


TIRI_ANNULLATI = "tiri_annullati"  # D552: nello stato di prima di un'azione, i suoi tiri e la sua firma


def _firma(data: ActionIn) -> str:
    """D552: che cosa rende «la stessa azione»: chi agisce, con che cosa, su chi e con quali scelte."""
    return json.dumps({"attore": data.attore, "abilita": data.abilita, "bersagli": list(data.bersagli),
                       "nodi": list(data.nodi or []), "grado": data.grado_lancio, "forza": data.forza,
                       "stordire": data.stordire, "improvvisato": data.improvvisato,
                       "oggetto": data.oggetto}, sort_keys=True, default=str)


def _lancia(db: Session, s: Scontro, data: ActionIn, utente: int):
    """L'azione sullo stato dello scontro, senza salvarla: la usano la rotta dell'azione e l'esecutore della richiesta
    `improvvisato` (D543), che salva nella transazione della decisione. Ritorna (stato, stato di prima, caricati,
    esito del motore). I controlli su chi può agire li fa chi chiama."""
    state = copy.deepcopy(s.state)
    before = copy.deepcopy(s.state)
    cs = pull(db, state)
    _cariche(db, data.abilita)
    abilita, r, par, d_imp = _improvvisato(db, state, data.attore, data.improvvisato, data.nodi, data.abilita,
                                            data.grado_lancio)
    vite = _vite(state, data.bersagli)
    su = _sull_oggetto(db, state, data.attore, abilita, data.oggetto, cs)
    # D552: «Annulla» conserva i tiri; la stessa azione ripetuta subito dopo riusa gli stessi dadi, un'altra tira
    firma = _firma(data)
    annullata = state.pop(TIRI_ANNULLATI, None) or {}
    riusa = annullata.get("tiri") if annullata.get("firma") == firma else None
    res = _engine(E.act, state, {"attore": data.attore, "abilita": abilita, "bersagli": data.bersagli,
                                 "forza": data.forza, "stordire": data.stordire, **su,  # D506, D714
                                 **({"uso": par["_uso"]} if par else {})}, _rng(), data.tiri, riusa=riusa)
    if res.get("esito") == "ok":  # nella storia, perché «Annulla» li riporti con lo stato di prima
        before.pop(TIRI_ANNULLATI, None)
        before[TIRI_ANNULLATI] = {"firma": firma, "tiri": dict(res.get("tiri_usati") or {})}
    _azione_fatta(db, state, data.attore)
    _tocca(db, state, data.attore, data.bersagli)
    u = None
    if par is not None:
        u = _registra(db, s, state, r, par, data.bersagli, res, utente, data.attore, d_imp, vite)
        if res.get("esito") == "reazione":  # l'abilità è stata pagata ma non ancora eseguita: l'esito arriva dopo
            res["finestra"]["uso_id"] = u.id
    # D403: chi è nello scontro vede lanciare l'incantesimo (ciò che la visione gli lascia vedere)
    ab = E.ability(state["combattenti"][data.attore], abilita)
    if ab is not None:
        IMP.registra_lancio(db, state, data.attore, ab, list(state.get("combattenti") or {}),
                            uso_id=u.id if u is not None else None, scontro_id=s.id)
    _consuma(db, state, data.abilita, s.id, utente)
    return state, before, cs, res


# ---------- D543: l'improvvisato del giocatore è una richiesta al Master ----------

class ChiediImpIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    attore: str = Id
    improvvisato: dict[str, Any]
    nodi: list[int] = Nodi
    grado_lancio: int | None = Field(None, ge=1, le=10000)
    bersagli: list[str] = Field(default_factory=list, max_length=20)
    stordire: bool = False


def _richieste_imp(db: Session, sid: int) -> list:
    """Le richieste `improvvisato` aperte di uno scontro (D543)."""
    from ..models import Ticket
    righe = db.scalars(select(Ticket).where(Ticket.kind == decisioni.KIND, Ticket.decisione_tipo == IMP.TIPO_DECISIONE,
                                            Ticket.status.in_(decisioni.APERTE))).all()
    return [t for t in righe if (t.contenuto or {}).get("scontro_id") == sid]


def improvvisati_in_attesa(db: Session, s: Scontro, mine: list[str], master: bool) -> list[dict]:
    """Per lo stato dello scontro: le richieste di improvvisato aperte che chi legge può vedere (il Master tutte, un
    giocatore quelle dei suoi combattenti)."""
    out_ = []
    for t in _richieste_imp(db, s.id):
        c = t.contenuto or {}
        if master or c.get("combattente_id") in mine:
            out_.append({"ticket_id": t.id, "combattente_id": c.get("combattente_id"),
                         "nome": str((c.get("definizione") or {}).get("nome") or "Improvvisato")})
    return out_


@router.post("/{sid}/improvvisato/chiedi", responses=RISP.forma(RISP.Battle))
def chiedi_improvvisato(sid: int, data: ChiediImpIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """D543: il giocatore chiede al Master di lanciare l'incantesimo improvvisato che ha composto. Si prova come
    un'anteprima (ciò che non si potrebbe lanciare non diventa richiesta); un'altra richiesta aperta dello stesso
    combattente in questo scontro si ritira, perché vale l'ultima."""
    s = _get(db, sid)
    if not s.active:
        raise HTTPException(409, "Lo scontro è chiuso.")
    state = copy.deepcopy(s.state)
    _owns(state, user, db, data.attore)
    pull(db, state)
    abilita, _, par, d = _improvvisato(db, state, data.attore, data.improvvisato, data.nodi, "", data.grado_lancio)
    _engine(E.preview, G._senza_costi(state, data.attore), {
        "attore": data.attore, "abilita": abilita, "bersagli": data.bersagli, "forza": False, "stordire": data.stordire,
        **({"uso": par["_uso"]} if par else {})})
    cb = state["combattenti"][data.attore]
    pg = _pg_di(db, cb)
    for t in _richieste_imp(db, s.id):
        if (t.contenuto or {}).get("combattente_id") == data.attore:
            decisioni.ritira(db, t, "Ne è arrivata un'altra dello stesso personaggio.")
    nome = str((d or {}).get("nome") or data.improvvisato.get("nome") or "Improvvisato")
    try:
        decisioni.proponi(db, IMP.TIPO_DECISIONE, {
            "scontro_id": s.id, "combattente_id": data.attore, "pg_id": pg.id if pg is not None else None,
            "definizione": data.improvvisato, "bersagli": data.bersagli, "nodi": data.nodi,
            "grado_lancio": data.grado_lancio, "stordire": data.stordire},
            autore_tipo="master" if user.role == "master" else "giocatore", autore_id=user.id,
            titolo=f"{cb.get('nome')}: lanciare «{nome}»",
            testo=f"Incantesimo improvvisato nello scontro «{s.name}», round {state.get('round', 1)}.",
            char_id=pg.id if pg is not None else None)
    except decisioni.DecisioneNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    db.commit()
    db.refresh(s)
    return out(s, user, db, come=data.attore)


def _esegui_improvvisato(db: Session, tk, c: IMP.ContenutoImprovvisato) -> dict:
    """Esecutore della richiesta `improvvisato` (D543): lancia come l'azione del Master, nella transazione della
    decisione. Se non si può (scontro chiuso, combattente uscito, azione già usata) la richiesta resta aperta.
    Una richiesta nata nel gesto, fuori dagli scontri, si applica come il gesto del Master."""
    if c.scontro_id is None:
        return _esegui_improvvisato_gesto(db, tk, c)
    s = db.get(Scontro, c.scontro_id)
    if s is None or not s.active:
        raise decisioni.DecisioneNonValida("Lo scontro è chiuso: l'incantesimo non si può più lanciare, rifiuta la richiesta.")
    if c.combattente_id not in (s.state.get("combattenti") or {}):
        raise decisioni.DecisioneNonValida("Chi lo lanciava non è più nello scontro: rifiuta la richiesta.")
    # come il Master nella plancia: fuori dal turno di chi lancia l'azione è forzata (BattleB1, `forza`)
    cur = E.current(s.state)
    data = ActionIn(version=s.version, attore=c.combattente_id, improvvisato=c.definizione, nodi=c.nodi,
                    grado_lancio=c.grado_lancio, bersagli=c.bersagli, stordire=c.stordire,
                    forza=cur is None or cur["id"] != c.combattente_id)
    try:
        state, before, cs, res = _lancia(db, s, data, tk.deciso_da)
    except HTTPException as ex:
        raise decisioni.DecisioneNonValida(f"Così com'è non si può lanciare: {ex.detail}") from None
    _salva(db, s, state, before, tk.deciso_da, cs)
    return {"scontro_id": s.id, "combattente_id": c.combattente_id, "esito": res.get("esito"),
            "eventi": [r["t"] for r in E.righe(res.get("eventi") or [], True)][:12]}


def _esegui_improvvisato_gesto(db: Session, tk, c: IMP.ContenutoImprovvisato) -> dict:
    """D543 nel gesto: il Master che decide applica l'improvvisato come farebbe dal gesto (app/gesto.py); i tiri li
    fa il server."""
    decisore = db.get(User, tk.deciso_da)
    try:
        g = G.prepara(db, decisore, dict(c.chi or {}), None, [dict(b) for b in c.bersagli_gesto], c.nodi, None,
                      c.definizione, c.grado_lancio)
        esito = G.applica(db, decisore, g, None)
    except (G.NonTrovato, G.Vietato, G.GestoNonValido) as ex:
        raise decisioni.DecisioneNonValida(f"Così com'è non si può lanciare: {ex}") from None
    return {"chi": c.chi, "esito": "applicato", "eventi": list(esito.get("eventi") or [])[:12]}


decisioni.registra(IMP.TIPO_DECISIONE, IMP.ContenutoImprovvisato, _esegui_improvvisato)


FLAG_REAZIONE_IMPROVVISATA = "reazione_improvvisata"


def _reazione_improvvisata(db: Session, state: dict, attore: str) -> None:
    """**Improvvisare una reazione** (D439): di base no; lo può chi possiede un'abilità con il flag
    `reazione_improvvisata` (una passiva concessa da un talento, una specializzazione, uno status…)."""
    cb = (state.get("combattenti") or {}).get(attore) or {}
    p = SI.portatore(db, status.portatore_di(cb)) if status.portatore_di(cb) else None
    if p is None or not PA.ha_flag(db, p, FLAG_REAZIONE_IMPROVVISATA):
        raise HTTPException(422, f"{cb.get('nome') or 'Chi reagisce'} non può improvvisare una reazione: serve "
                                 "un'abilità che lo conceda.")


def _azione_fatta(db: Session, state: dict, attore: str | None) -> None:
    """Chi ha agito: l'esito della sua ultima morte resta visibile solo fino all'azione successiva, come sulla plancia e
    nel gesto (prova «Regole» del 05/12, B1)."""
    cb = (state.get("combattenti") or {}).get(attore or "") or {}
    p = SI.portatore(db, status.portatore_di(cb)) if status.portatore_di(cb) else None
    if getattr(p, "death", None):
        p.death = None


def _tocca(db: Session, state: dict, attore: str | None, bersagli: list | None) -> None:
    """D473: un PG che agisce nello scontro tocca i bersagli; se un altro PG li ha già vissuti più avanti, il Master
    riceve un avviso di contatto (app/presenti.py). L'azione non si vieta mai."""
    cbs = state.get("combattenti") or {}
    chi = SI.portatore(db, status.portatore_di(cbs.get(attore or "") or {})) if status.portatore_di(
        cbs.get(attore or "") or {}) else None
    if not isinstance(chi, Character):
        return
    toccati = []
    for cid in bersagli or []:
        cb = cbs.get(cid) or {}
        q = SI.portatore(db, status.portatore_di(cb)) if status.portatore_di(cb) else None
        if q is not None:
            toccati.append(q)
    presenti.tocca(db, chi, toccati)


def _result(res: dict) -> dict:
    """L'esito per il client; `out` lo riduce a ciò che vede chi legge (righe, passi)."""
    return {"esito": res.get("esito"), "eventi": res.get("eventi") or [], "passi": res.get("passi") or [],
            "passi_vista": res.get("passi_vista") or {},
            "tiri": res.get("tiri_usati") or {}, "tiri_a_mano": res.get("tiri_a_mano") or [],
            # la finestra come la riceve un client: senza i valori di chi agisce calcolati per l'azione (D100)
            "finestra": E.finestra_pubblica(res["finestra"]) if res.get("finestra") else None}


@router.post("/{sid}/reazione", responses=RISP.forma(RISP.Battle))
def reaction(sid: int, data: ReactIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = _get(db, sid)
    _check_version(s, data.version)
    state = copy.deepcopy(s.state)
    w = next((x for x in state.get("in_attesa") or [] if x.get("id") == data.finestra), None)
    if w is None:
        raise HTTPException(409, "La finestra di reazione è già chiusa.")
    mine = _mine(state, user, db)
    if data.attore:
        _owns(state, user, db, data.attore)
    elif user.role != "master" and w["attore"] not in mine and not any(c["id"] in mine for c in w["candidati"]):
        raise HTTPException(403, "Non puoi chiudere questa finestra.")
    regole.controlla_tiri(db, user.role, data.tiri)
    if data.improvvisato is not None:
        if not data.attore:
            raise HTTPException(422, "Indica chi reagisce con l'incantesimo improvvisato.")
        try:
            IMP.puo_applicare(user)  # D401: il livello richiesto lo giudica il Master
        except IMP.NonPermesso as ex:
            raise HTTPException(403, str(ex)) from None
    before = copy.deepcopy(s.state)
    cs = pull(db, state)
    if data.attore:
        _cariche(db, data.abilita)
        if (data.abilita or "").startswith(USO.PREFISSO_IMPROVVISATO):
            raise HTTPException(422, "Un incantesimo improvvisato si usa una volta: improvvisalo di nuovo.")
    abilita, r, par, d_imp = data.abilita, None, None, None
    if data.improvvisato is not None:
        _reazione_improvvisata(db, state, data.attore)
        abilita, r, par, d_imp = _improvvisato(db, state, data.attore, data.improvvisato, data.nodi, "",
                                               data.grado_lancio)
    elif data.attore:
        r, par = _paradigma(db, state, data.attore, data.abilita, data.nodi, data.grado_lancio)
    react = {"attore": data.attore, "abilita": abilita, "bersagli": data.bersagli,
             **_sull_oggetto(db, state, data.attore, abilita, data.oggetto, cs),
             **({"uso": par["_uso"]} if par else {})} if data.attore else None
    vite = _vite(state, data.bersagli or [w["attore"]])
    res = _engine(E.react, state, data.finestra, react, _rng(), data.tiri)
    u = None
    if par is not None:
        u = _registra(db, s, state, r, par, data.bersagli or [w["attore"]], res, user.id, data.attore, d_imp, vite)
    if data.attore:
        _azione_fatta(db, state, data.attore)
        # D403 (prova «Regole» del 05/12, B5): anche una reazione si vede lanciare, come un'azione
        ab = E.ability(state["combattenti"][data.attore], abilita or "")
        if ab is not None:
            IMP.registra_lancio(db, state, data.attore, ab, list(state.get("combattenti") or {}),
                                uso_id=u.id if u is not None else None, scontro_id=s.id)
        _consuma(db, state, data.abilita, s.id, user.id)
    in_sospeso = USO.uso(db, w.get("uso_id"))  # l'uso che aveva aperto la finestra: ora ha il suo esito
    if in_sospeso is not None:
        USO.aggiungi_esito(db, in_sospeso, _esito(res, vista_di(db, state, w["attore"])))
        USO.backlash_al_lancio(db, in_sospeso, E.backlash_di(res, w["attore"]))  # D391: il lancio è avvenuto ora
    _commit(db, s, state, before, user.id, cs)
    return out(s, user, db, _result(res), come=data.attore)


@router.post("/{sid}/mantenuto/stop", responses=RISP.forma(RISP.Battle))
def stop_maintained(sid: int, data: StopIn, come: str | None = Come, user: User = Depends(current_user),
                    db: Session = Depends(get_db)):
    s = _get(db, sid)
    _check_version(s, data.version)
    state = copy.deepcopy(s.state)
    _owns(state, user, db, data.attore)
    before = copy.deepcopy(s.state)
    cs = pull(db, state)
    _engine(E.toggle_off, state, data.attore, data.abilita)
    _commit(db, s, state, before, user.id, cs)
    return out(s, user, db, come=come or data.attore)


@router.post("/{sid}/fine-turno", responses=RISP.forma(RISP.Battle))
def end_turn(sid: int, data: VersionIn, come: str | None = Come, user: User = Depends(current_user),
             db: Session = Depends(get_db)):
    s = _get(db, sid)
    if not s.active:
        raise HTTPException(409, "Lo scontro è chiuso.")
    _check_version(s, data.version)
    state = copy.deepcopy(s.state)
    cur = E.current(state)
    if user.role != "master" and (cur is None or cur["id"] not in _mine(state, user, db)):
        raise HTTPException(403, "Solo chi ha il turno (o il Master) può chiuderlo.")
    if any(w.get("tipo") == "reazione" for w in state.get("in_attesa") or []):
        raise HTTPException(409, "C'è una reazione in sospeso: risolvila prima.")
    before = copy.deepcopy(s.state)
    cs = pull(db, state)
    if cur is not None:  # D503: «Passa» lascia la sua riga nel registro (ord. 104 bis)
        state.setdefault("registro", []).append({"r": state.get("round", 1), "k": "turno",
                                                 "t": f"{cur['nome']} passa e chiude il turno."})
    res = _engine(E.next_turn, state, _rng())
    _cariche_a_fine_turno(db, state, _turni_finiti(before, state))
    _commit(db, s, state, before, user.id, cs)
    return out(s, user, db, _result(res), come=come)


@router.post("/{sid}/combattenti/{cid}", responses=RISP.forma(RISP.Battle))
def adjust(sid: int, cid: str, data: AdjustIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    s = _get(db, sid)
    _check_version(s, data.version)
    state = copy.deepcopy(s.state)
    c = state["combattenti"].get(cid)
    if c is None:
        raise HTTPException(404, "Combattente non trovato.")
    if data.vivo is False:  # D559
        raise HTTPException(422, "Per far cadere un combattente imposta la sua vita a 0; per buttarlo a terra senza "
                                 "toccare la vita mettigli uno status.")
    before = copy.deepcopy(s.state)
    cs = pull(db, state)
    parts = []
    riservate = []  # le parti che nominano uno status nascosto: il registro le mostra solo al Master (D53)
    # D354 (tavolo di gruppo del 16/12, rilievo 9): le parti che dicono un valore; chi non vede esatto quel campo del
    # combattente legge la stessa riga senza il numero
    senza_valori: dict[str, str] = {}
    for k in ("hp", "mp", "sp"):
        v = getattr(data, k)
        if v is None:
            continue
        massimo = rules.num(c.get(f"{k}_max"))
        if v > 0 and massimo <= 0:  # prova «Regole» del 05/12, B6: niente più valori tagliati in silenzio
            raise HTTPException(422, f"{c['nome']} non ha {k.upper()}: il suo massimo è 0.")
        c[k] = min(massimo, v)
        parts.append(f"{k.upper()} {rules.fmt_res(c[k])}" + (
            f" (chiesti {rules.fmt_res(v)}: il massimo è {rules.fmt_res(massimo)})" if v > massimo else ""))
        senza_valori[parts[-1]] = f"{k.upper()} corretti"
    if data.rimuovi_istanza is not None:
        via = [x for x in c.get("status") or [] if x.get("istanza") == data.rimuovi_istanza]
        if not via:
            raise HTTPException(404, "Status non trovato su questo combattente.")
        c["status"] = [x for x in c["status"] if x.get("istanza") != data.rimuovi_istanza]
        parts.append(f"rimosso {via[0]['nome']}")
        if via[0].get("nascosto"):
            riservate.append(parts[-1])
    if data.remove_status:
        via = [x for x in c.get("status") or [] if x.get("nome") == data.remove_status]
        c["status"] = [x for x in c.get("status") or [] if x.get("nome") != data.remove_status]
        if via:
            parts.append(f"rimosso {data.remove_status}")
            if all(x.get("nascosto") for x in via):
                riservate.append(parts[-1])
    if data.interrompi:
        nomi = E.interrompi_lancio(state, cid)
        if not nomi:
            raise HTTPException(409, f"{c['nome']} non sta canalizzando né lanciando nulla.")
        parts.append("interrotto " + ", ".join(n for n in nomi if n))
    caduta = None
    if not data.vivo and data.hp is not None and rules.num(c.get("hp")) <= 0 and c.get("vivo", True):
        # prova «Regole» del 05/12, Q5: il Master scrive la vita (un dato), il motore ne ricava lo stato: chi arriva a
        # 0 HP cade per la stessa strada di un colpo (`engine.check_death`: un salvavita vale, chi mantiene smette)
        caduta = E.Ctx(state, None, None)
        E.check_death(caduta, c, c, 0.0, autore=False)
        E.drain(caduta)
    if data.vivo:
        c["vivo"] = True
        if rules.num(c.get("hp")) <= 0:
            c["hp"] = 1
        parts.append("in piedi")
    if parts:
        motivo = " ".join((data.motivo or "").split()).rstrip(".")  # D550: una riga sola, senza il punto finale
        coda = f" Motivo: {motivo}." if motivo else ""

        def con_riserva(riga: dict, quali: list[str]) -> dict:
            if not any(x in senza_valori for x in quali):
                return riga
            campo = "vita" if data.hp is not None else "risorse"
            alt = f"Master: {c['nome']} — {', '.join(senza_valori.get(x, x) for x in quali)}.{coda}"
            return {**riga, "ris": {"di": [cid], "campo": campo, "alt": alt}}

        riga = {"r": state.get("round", 1), "k": "master", "t": f"Master: {c['nome']} — {', '.join(parts)}.{coda}"}
        pubbliche = [x for x in parts if x not in riservate]
        if riservate:
            state.setdefault("registro", []).append({**riga, "per": "master"})
            if pubbliche:
                state["registro"].append(con_riserva(
                    {**riga, "t": f"Master: {c['nome']} — {', '.join(pubbliche)}.{coda}", "per": "giocatori"}, pubbliche))
        else:
            state.setdefault("registro", []).append(con_riserva(riga, parts))
    _commit(db, s, state, before, user.id, cs)
    return out(s, user, db)


class StatusScontroIn(R_STATUS.ApplicaIn):
    """D502: lo status che il Master mette a un combattente dalla plancia dello scontro. I campi sono quelli di
    «dare uno status» (`routers/status.ApplicaIn`), più la versione dello scontro."""
    version: int


@router.post("/{sid}/combattenti/{cid}/status", responses=RISP.forma(RISP.Battle))
def metti_status(sid: int, cid: str, data: StatusScontroIn, user: User = Depends(require_master),
                 db: Session = Depends(get_db)):
    """D502: il Master mette uno status a un combattente dal suo segnalino. Passa dalla stessa funzione di
    `/api/status` (stesse regole: stack, soglie, combinazioni), poi rilegge lo scontro, ne avanza la versione e
    scrive una riga nel registro. Chi non è un portatore salvato (un'evocazione, un bersaglio «a voce») non può."""
    s = _get(db, sid)
    if not s.active:
        raise HTTPException(409, "Lo scontro è chiuso.")
    _check_version(s, data.version)
    c = s.state["combattenti"].get(cid)
    if c is None:
        raise HTTPException(404, "Combattente non trovato.")
    p = SI.portatore(db, status.portatore_di(c))
    if p is None:
        raise HTTPException(422, f"{c['nome']} non è un portatore salvato (un'evocazione o un bersaglio «a voce»): "
                                 "non può ricevere uno status da qui.")
    before = copy.deepcopy(s.state)
    state = copy.deepcopy(s.state)
    esito = R_STATUS.applica_a(db, p, R_STATUS.ApplicaIn(**data.model_dump(exclude={"version"}, exclude_unset=True)),
                               user.id)
    db.flush()
    cs = pull(db, state)  # le tabelle sono la verità (D226): lo status nuovo entra nello stato da qui
    righe = esito["registro"] or [f"{c['nome']} riceve uno status."]
    pubbliche = [r for r in righe if r in esito["registro_pubblico"]]
    rnd = state.get("round", 1)
    if len(pubbliche) == len(righe):
        state.setdefault("registro", []).append({"r": rnd, "k": "master", "t": f"Master: {' '.join(righe)}"})
    else:  # ciò che nomina uno status nascosto lo legge solo il Master (D53)
        state.setdefault("registro", []).append({"r": rnd, "k": "master", "t": f"Master: {' '.join(righe)}",
                                                 "per": "master"})
        if pubbliche:
            state["registro"].append({"r": rnd, "k": "master", "t": f"Master: {' '.join(pubbliche)}",
                                      "per": "giocatori"})
    _commit(db, s, state, before, user.id, cs)
    return out(s, user, db)


class DiventaPngIn(VersionIn):
    nome: str | None = Field(None, max_length=100)  # D508: vuoto = il nome dell'esemplare


@router.post("/{sid}/combattenti/{cid}/diventa-png",
             responses=RISP.forma(RISP.ScontriCombattentiDiventaPngNuovoEsito))
def diventa_png(sid: int, cid: str, data: DiventaPngIn, user: User = Depends(require_master),
                db: Session = Depends(get_db)):
    """**D508: l'esemplare diventa un PNG**, dal suo segnalino. Porta tutto ciò che ha (app/persone.py: nome, livello,
    statistiche e abilità della specie, ferite, status, oggetti); da qui in poi nello scontro c'è il PNG, con lo stesso
    segnalino, dalla stessa parte. «Annulla» non attraversa la promozione: la storia dello scontro riparte da qui."""
    from .. import persone
    s = _get(db, sid)
    if not s.active:
        raise HTTPException(409, "Lo scontro è chiuso.")
    _check_version(s, data.version)
    state = copy.deepcopy(s.state)
    c = state["combattenti"].get(cid)
    if c is None:
        raise HTTPException(404, "Combattente non trovato.")
    e = creature.esemplare(db, c.get("creatura_id"))
    if e is None or status.portatore_di(c) != {"creatura_id": e.id}:
        raise HTTPException(422, f"{c['nome']} non è l'esemplare di una creatura: solo un esemplare diventa PNG.")
    pull(db, state)  # le tabelle sono la verità (D226): ciò che ha adesso
    try:
        n, note = persone.promuovi(db, e, nome=data.nome)
    except persone.PromozioneNonValida as ex:
        raise HTTPException(409, str(ex)) from None
    nuovo, _ = PM.carica(db, n, cid=cid, lato=c.get("lato") or "nemici")
    cb = {k: v for k, v in c.items() if k != "creatura_id"}
    cb.update(nuovo)
    state["combattenti"][cid] = cb
    state.setdefault("registro", []).append({"r": state.get("round", 1), "k": "master",
                                             "t": f"Master: {c['nome']} è ora un PNG ({n.name})."})
    cs = pull(db, state)
    s.history = []
    _commit(db, s, state, None, user.id, cs)
    return {**out(s, user, db), "npc_id": n.id, "note": note}


class AddIn(VersionIn):
    creature: list[CreatureIn] = Field(default_factory=list, max_length=12)
    encounter_id: int | None = None
    pg_ids: list[int] = Field(default_factory=list, max_length=20)
    png: list[PngIn] = Field(default_factory=list, max_length=20)


@router.post("/{sid}/aggiungi", responses=RISP.forma(RISP.Battle))
def add(sid: int, data: AddIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    """Il Master aggiunge creature (a mano o da un incontro della Forgia), PG o PNG a uno scontro in corso. Ognuno
    entra con tutto ciò che porta (il nucleo); le sue ricariche a turni restano (è lo stesso scontro)."""
    s = _get(db, sid)
    if not s.active:
        raise HTTPException(409, "Lo scontro è chiuso.")
    _check_version(s, data.version)
    state = copy.deepcopy(s.state)
    taken = set(state["combattenti"])
    new: list[dict] = []
    rows = righe_creature(db, data.creature)
    dall_enc: list[dict] = []
    if data.encounter_id is not None:
        e = libreria_forgia.voce(db, data.encounter_id, "encounters")
        if e is None:
            raise HTTPException(404, "Incontro non trovato.")
        # D236: entrano gli esemplari dell'incontro che non sono già nello scontro, con le ferite che hanno
        dentro = {c["creatura_id"] for c in state["combattenti"].values() if c.get("creatura_id") is not None}
        dall_enc = dall_incontro(db, e, user, 0, taken, dentro)
        new += dall_enc
        taken |= {c["id"] for c in dall_enc}
        data.png = list(data.png) + [x for x in _png_dell_incontro(e) if x.id not in {y.id for y in data.png}]  # D508
    if rows:
        new += creature_combatants(rows, "manuale", 0, taken, esemplare=esemplari(db, user, s.id)[0])
    for cid in dict.fromkeys(data.pg_ids):
        if f"p{cid}" in taken:
            continue
        ch = db.get(Character, cid)
        if ch is None:
            raise HTTPException(404, "Personaggio non trovato.")
        new.append(entra(db, ch)[0])
    for x in {x.id: x for x in data.png}.values():
        n = db.get(Npc, x.id)
        if n is None:
            raise HTTPException(404, "PNG non trovato.")
        if cid_di(n) in taken or any(status.portatore_di(c) == PM.chiave_di(PT.corpo(n))
                                     for c in [*state["combattenti"].values(), *new]):
            continue  # c'è già, forse con un'altra personalità (D590)
        personalita.metti_in_scena(db, n)
        new.append({**entra(db, n)[0], "lato": x.lato})
    if not new:
        raise HTTPException(422, "Niente da aggiungere.")
    before = copy.deepcopy(s.state)
    cs = pull(db, state)
    _engine(E.add_combatants, state, new, _rng())
    # D236: le ferite dell'esemplare di un incontro; B4 del 05/12: gli esemplari nati adesso con le abilità della specie
    riletti = {c["id"] for c in new if c.get("creatura_id") is not None}
    nuovi = {c["id"] for c in new} - riletti
    for c in PM.caricati_di(db, state):  # chi entra: la foto dalle tabelle, per scrivere solo ciò che cambia
        if c.cid in nuovi:
            PM.foto_tabelle(db, state, c)
            cs.append(c)
    cs += rileggi_entrati(db, state, riletti)  # D236: le ferite dell'esemplare, non la vita piena della riga
    creature.entra_in_scontro(db, [c["creatura_id"] for c in dall_enc], s.id)
    _commit(db, s, state, before, user.id, cs)
    return out(s, user, db)


@router.post("/{sid}/annulla", responses=RISP.forma(RISP.Battle))
def undo(sid: int, data: VersionIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    s = _get(db, sid)
    _check_version(s, data.version)
    hist = list(s.history or [])
    if not hist:
        raise HTTPException(409, "Niente da annullare.")
    voce = copy.deepcopy(hist.pop())
    # D228: la storia porta lo stato di prima e la foto delle tabelle che lo stato non tiene (una voce di prima del
    # nucleo è solo lo stato)
    state, tabelle = (voce["stato"], voce.get("tabelle")) if "stato" in voce else (voce, None)
    state.setdefault("registro", []).append({"r": state.get("round", 1), "k": "master", "t": "Master: ultima azione annullata."})
    # Lo stato di prima torna anche sui portatori: status, risorse e posizione come erano, e via gli esemplari aggiunti
    # dopo; poi ricariche, scudo speso, copie e cariche degli oggetti come nella foto
    push(db, state, user.id, ripristino=tabelle is not None)
    staccate = set((s.state or {}).get("staccate") or []) - set(state.get("staccate") or [])
    PM.ripristina_tabelle(db, tabelle or [], staccate)
    for t in tabelle or []:
        if t.get("studio") is not None and (p := SI.portatore(db, t["portatore"])) is not None:
            SAT.ripristina(db, p, t["studio"])
    creature.togli_estranei(db, s.id, {c["creatura_id"] for c in state["combattenti"].values()
                                       if c.get("creatura_id") is not None})
    USO.annulla(db, s.id, state.get("usi_abilita") or [])  # gli usi registrati dopo non sono mai avvenuti
    # D270: il tempo del mondo che l'azione annullata aveva fatto passare torna indietro (e un finale scaduto in quel
    # round si riapre: la reazione all'orologio, app/missioni.py). Solo quello: la storia non porta altro tempo, e il
    # tempo fatto passare fuori dallo scontro nel frattempo resta (scelta 3899)
    indietro = int(voce.get("orologio") or 0) if "stato" in voce else 0
    if indietro > 0:
        tempo.imposta_orologio(db, max(0, tempo.ora_di_gioco(db) - indietro))
        # D469 (Q15): tornano indietro solo i presenti di chi era nello scontro
        presenti.indietro(db, [int(i) for i in voce.get("presenti") or []], indietro)
    s.history = hist
    flag_modified(s, "history")
    viste.segna(db, state)  # D588: la riga «annullata»
    s.state = tidy(state)
    flag_modified(s, "state")
    db.commit()
    db.refresh(s)
    return out(s, user, db)


def _insieme_fuori(db: Session, state: dict):
    """Per `engine.fine_scontro` (D126): il combattente `c` e chi mantiene l'istanza `st` restano insieme fuori dallo
    scontro? Sì se sono lo stesso portatore o sono nello stesso gruppo (`gruppi.insieme`, senza lo scontro). Chi non è
    un portatore salvato (un'evocazione) non ha un gruppo."""
    def insieme(c: dict, st: dict) -> bool:
        a = SI.portatore(db, status.portatore_di(c))
        o = E.origine_cb(state, st)
        chi = (st.get("finche_origine") or {}).get("chi") or (status.portatore_di(o) if o is not None else {})
        b = SI.portatore(db, chi) if chi else None
        # D192: ciò che un'abilità mantiene su chi ha la sua portata resta, insieme o no
        return a is not None and b is not None and (
            gruppi.insieme(db, a, b, None) or SI.raggiunto_da(db, a, (st.get("abilita") or {}).get("voce")))
    return insieme


class EsceIn(VersionIn):
    pass


@router.post("/{sid}/combattenti/{cid}/esce", responses=RISP.forma(RISP.Battle))
def leave(sid: int, cid: str, data: EsceIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    """**Il combattente esce dallo scontro** (D126: fuga o uscita), per decisione del Master. Non è più insieme agli
    altri combattenti: gli status che manteneva sugli altri finiscono, e perde quelli che gli altri mantenevano su di
    lui (D124). Resta nello stato, segnato `uscito`, fuori dall'ordine dei turni."""
    s = _get(db, sid)
    if not s.active:
        raise HTTPException(409, "Lo scontro è chiuso.")
    _check_version(s, data.version)
    state = copy.deepcopy(s.state)
    if cid not in (state.get("combattenti") or {}):
        raise HTTPException(404, "Combattente non trovato.")
    before = copy.deepcopy(s.state)
    cs = pull(db, state)
    ricordi.all_uscita(db, state, cid)  # D587: com'erano in quel momento
    res = _engine(E.esce, state, cid)
    _commit(db, s, state, before, user.id, cs)
    return out(s, user, db, _result(res))


class PetIn(VersionIn):
    padrone: str = Field(max_length=40)
    esemplare_id: int
    oltre: bool = False  # solo il Master: oltre il numero di pet in campo (D30)


@router.post("/{sid}/pet/chiama", responses=RISP.forma(RISP.Battle))
def call_pet(sid: int, data: PetIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """**Il padrone chiama in campo un suo pet** (D348, D375): nel turno del suo PG, con l'azione bonus; entra dopo di
    lui e agisce dal suo turno. Al più quanti ne dice la derivata `pet_in_campo` del PG (di base 1), vivi; un pet
    morto non entra. Il Master può sempre: fuori dal turno del padrone senza costo, e oltre il limite (`oltre`)."""
    s = _get(db, sid)
    if not s.active:
        raise HTTPException(409, "Lo scontro è chiuso.")
    _check_version(s, data.version)
    state = copy.deepcopy(s.state)
    master = user.role == "master"
    cs = state.get("combattenti") or {}
    pg = _pg_di(db, cs.get(data.padrone))
    if pg is None:
        raise HTTPException(404, "Il padrone non è un PG di questo scontro.")
    turno = (E.current(state) or {}).get("id") == data.padrone
    if not master:
        _owns(state, user, db, data.padrone)
        if not turno:
            raise HTTPException(409, f"{pg.name} chiama un pet solo nel suo turno.")
    e = famigli.legato_o_none(db, pg, data.esemplare_id)
    if e is None:
        raise HTTPException(404, f"Non è un pet di {pg.name}.")
    if e.stalla_id is not None:
        raise HTTPException(409, f"{creature.nome_di(e)} è affidato a una stalla: reclamalo prima di chiamarlo.")
    info = pet_dei_pg(db, state, [data.padrone]).get(data.padrone) or {"limite": 1, "in_campo": 0}
    if info["in_campo"] >= info["limite"] and not (master and data.oltre):
        raise HTTPException(409, f"{pg.name} ha già {info['in_campo']} pet in campo su {rules.fmt_it(info['limite'])}"
                                 + (": il Master può farne entrare altri." if not master else
                                    ": per farne entrare un altro scegli «oltre il limite»."))
    bonus = int((cs[data.padrone].get("azioni") or {}).get("bonus", 0))
    costo = turno and (not master or bonus > 0)
    cid = f"{PREFISSO_PET}{e.id}"
    before = copy.deepcopy(s.state)
    caricati = pull(db, state)
    if cid in cs:
        _engine(E.chiama_pet, state, data.padrone, cid=cid, costo=costo)
    else:
        if not e.viva:
            raise HTTPException(409, f"{creature.nome_di(e)} è morto: non può entrare in campo.")
        cb, c = PM.carica(db, e, cid=cid, lato=cs[data.padrone]["lato"], tab=state.get("catalogo_status"))
        cb["creatura_id"] = e.id  # come ogni esemplare nello stato; nessuno scontro_id: un «Annulla» non lo toglie
        _engine(E.chiama_pet, state, data.padrone, cb, costo=costo)
        PM.foto_tabelle(db, state, c)
        caricati.append(c)
    _commit(db, s, state, before, user.id, caricati)
    return out(s, user, db)


class RitiraIn(VersionIn):
    padrone: str = Field(max_length=40)
    cid: str = Field(max_length=40)


@router.post("/{sid}/pet/ritira", responses=RISP.forma(RISP.Battle))
def withdraw_pet(sid: int, data: RitiraIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """**Il padrone ritira un suo pet dal campo** (D375): nel turno del suo PG, con l'azione bonus; il pet esce come chi
    lascia lo scontro, con ciò che ha, e si può richiamare. Il Master può sempre (fuori turno senza costo)."""
    s = _get(db, sid)
    if not s.active:
        raise HTTPException(409, "Lo scontro è chiuso.")
    _check_version(s, data.version)
    state = copy.deepcopy(s.state)
    master = user.role == "master"
    cs = state.get("combattenti") or {}
    pg = _pg_di(db, cs.get(data.padrone))
    if pg is None:
        raise HTTPException(404, "Il padrone non è un PG di questo scontro.")
    turno = (E.current(state) or {}).get("id") == data.padrone
    if not master:
        _owns(state, user, db, data.padrone)
        if not turno:
            raise HTTPException(409, f"{pg.name} ritira un pet solo nel suo turno.")
    bonus = int((cs[data.padrone].get("azioni") or {}).get("bonus", 0))
    before = copy.deepcopy(s.state)
    caricati = pull(db, state)
    _engine(E.ritira_pet, state, data.padrone, data.cid, costo=turno and (not master or bonus > 0))
    _commit(db, s, state, before, user.id, caricati)
    return out(s, user, db)


class ApreIn(VersionIn, SAT.ApreCorpo):
    """D719: che cosa apre chi combatte: una sua copia (`copia_id`) o, solo il Master, un oggetto non suo (`oggetto_id`)."""
    cid: str = Field(max_length=40)


class ChiudeIn(VersionIn):
    cid: str = Field(max_length=40)


def _studio(db: Session, sid: int, data: VersionIn, user: User, gesto: Callable[[Character, bool], str], *, costa: bool) -> dict:
    """Un PG apre o chiude ciò che studia, nel suo turno; il Master quando vuole, e fuori dal turno senza costo. `gesto` lo fa sulle
    tabelle e dice la riga del registro."""
    s = _get(db, sid)
    if not s.active:
        raise HTTPException(409, "Lo scontro è chiuso.")
    _check_version(s, data.version)
    state, master = copy.deepcopy(s.state), user.role == "master"
    pg = _pg_di(db, (state.get("combattenti") or {}).get(data.cid))
    if pg is None:
        raise HTTPException(404, "Non è un PG di questo scontro.")
    turno = (E.current(state) or {}).get("id") == data.cid
    if not master:
        _owns(state, user, db, data.cid)
        if not turno:
            raise HTTPException(409, f"{pg.name} lo fa solo nel suo turno.")
    if state.get("in_attesa"):
        raise HTTPException(409, "C'è una reazione in sospeso: risolvila prima.")
    before = copy.deepcopy(s.state)
    cs = pull(db, state)
    try:
        riga = gesto(pg, master)
    except SAT.StudioNonValido as e:
        raise HTTPException(422, str(e)) from None
    costo = costa and turno and (not master or int((state["combattenti"][data.cid].get("azioni") or {}).get("principale", 0)) > 0)
    _engine(E.spende_azione, state, data.cid, riga, costo=costo)
    for c in cs:  # ciò che l'oggetto concede vale da subito
        if c.cid == data.cid:
            PM.rileggi(db, state, c)
    _commit(db, s, state, before, user.id, cs)
    return out(s, user, db)


@router.post("/{sid}/studio/apri", responses=RISP.forma(RISP.Battle))
def apre(sid: int, data: ApreIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """**Aprire un oggetto per studiarlo costa l'azione** (D719). Da lì in poi vale ciò che fa a chi lo studia."""
    def gesto(pg: Character, master: bool) -> str:
        if data.copia_id is None and not master:
            raise SAT.StudioNonValido("Un oggetto non suo lo apre il Master.")
        SAT.apri(db, pg, copia_id=data.copia_id, oggetto_id=data.oggetto_id, abilita_id=data.abilita_id)
        return f"apre «{SAT.api(db, pg, master=master)['oggetto']}» e comincia a studiarlo."
    return _studio(db, sid, data, user, gesto, costa=True)


@router.post("/{sid}/studio/chiudi", responses=RISP.forma(RISP.Battle))
def smette(sid: int, data: ChiudeIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """**Chiuderlo è gratis** (D719), se niente lo trattiene; il Master può sempre."""
    def gesto(pg: Character, master: bool) -> str:
        aperto = SAT.api(db, pg, master=master)
        SAT.chiudi(db, pg, forza=master)
        return f"chiude «{aperto['oggetto']}»."
    return _studio(db, sid, data, user, gesto, costa=False)


@router.post("/{sid}/mantenuti/smetti", responses=RISP.forma(RISP.Battle))
def stop_keeping(sid: int, data: StopIn, come: str | None = Come, user: User = Depends(current_user),
                 db: Session = Depends(get_db)):
    """Il combattente smette volontariamente di mantenere gli status di una sua abilità (D124, `abilita` = la sua
    chiave nello stato): si tolgono da tutti. Il giocatore lo fa per i propri combattenti."""
    s = _get(db, sid)
    _check_version(s, data.version)
    state = copy.deepcopy(s.state)
    _owns(state, user, db, data.attore)
    before = copy.deepcopy(s.state)
    cs = pull(db, state)
    _engine(E.smetti_di_mantenere, state, data.attore, data.abilita)
    _commit(db, s, state, before, user.id, cs)
    return out(s, user, db, come=come or data.attore)


@router.post("/{sid}/chiudi", responses=RISP.forma(RISP.Battle))
def close(sid: int, data: VersionIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    s = _get(db, sid)
    _check_version(s, data.version)
    if not s.active:
        raise HTTPException(409, "Lo scontro è già chiuso.")
    state = copy.deepcopy(s.state)
    cs = pull(db, state)
    # Gli status restano addosso a PG e creature (D4, D49), tranne quelli che hanno senso solo fra i combattenti di
    # questo scontro (flag `termina_con_scontro`, D51): il motore li toglie dalla copia e `_salva` dalle righe.
    # D126: degli status «finché l'origine lo mantiene» restano quelli la cui origine è nel gruppo di chi li porta
    E.fine_scontro(state, _insieme_fuori(db, state))
    state.setdefault("registro", []).append({"r": state.get("round", 1), "k": "round", "t": "Scontro chiuso."})
    _salva(db, s, state, None, user.id, cs)
    ricordi.dallo_scontro(db, s, state)  # D587
    s.state = tidy(state)
    s.active = False
    s.closed_at = now()
    s.ora_fine = tempo.ora_di_gioco(db)  # D409
    for t in _richieste_imp(db, s.id):  # D543: un improvvisato chiesto non si lancia più a scontro chiuso
        decisioni.ritira(db, t, "Lo scontro si è chiuso prima della decisione.")
    s.history = []
    flag_modified(s, "history")
    db.commit()
    db.refresh(s)
    return out(s, user, db)


# ---------- D408: la chiusura con l'EXP e il bottino ----------

class NemicoIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    cid: str = Id
    inerme: bool = False
    fuggito: bool | None = Field(None, description="D430: fuggito (dà la parte `exp_fuggiti_fattore`); "
                                 "vuoto = come dice lo scontro (uscito senza essere inerme)")
    # D506, D553: uno di `ricompense.ESITI`; vuoto = come dice lo scontro (o `fuggito`)
    esito: RISP.EsitoNemico | None = None


class BottinoIn(BaseModel):
    """Una riga del bottino: a quale PG (`a`), che cosa (un oggetto nella borsa di un nemico sconfitto, `istanza_id`,
    oppure uno del catalogo, `oggetto_id`) e quante copie (vuota = tutta la pila, o 1 dal catalogo)."""
    model_config = ConfigDict(extra="forbid")
    a: int
    istanza_id: int | None = None
    oggetto_id: int | None = None
    quantita: int | None = Field(None, ge=1, le=oggetti.QUANTITA_MAX)

    @model_validator(mode="after")
    def _uno(self):
        if (self.istanza_id is None) == (self.oggetto_id is None):
            raise ValueError("indica un oggetto della borsa (istanza_id) oppure del catalogo (oggetto_id)")
        return self


class RicompenseIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    modo: Literal["intera", "divisa"] = "intera"
    exp: bool = True
    nemici: list[NemicoIn] | None = Field(None, max_length=200)
    pg_ids: list[int] | None = Field(None, max_length=200)
    bottino: list[BottinoIn] = Field(default_factory=list, max_length=200)


def _ricompense(fn, *a, **kw):
    from .. import ricompense as RC
    try:
        return fn(*a, **kw)
    except RC.GiaAssegnata as e:
        raise HTTPException(409, str(e)) from None
    except RC.RicompensaNonValida as e:
        raise HTTPException(422, str(e)) from None


@router.get("/{sid}/ricompense", responses=RISP.forma(RISP.AnteprimaRicompense))
def ricompense_anteprima(sid: int, modo: Literal["intera", "divisa"] = "intera", user: User = Depends(require_master),
                         db: Session = Depends(get_db)):
    """D408: ciò che la chiusura darebbe (EXP per PG con i nemici contati, il bottino nelle borse degli sconfitti, i
    PG al tavolo a cui darlo). Non cambia nulla."""
    from .. import ricompense as RC
    return _ricompense(RC.anteprima, db, _get(db, sid), modo=modo)


@router.post("/{sid}/ricompense", responses=RISP.forma(RISP.EsitoRicompense))
def ricompense_assegna(sid: int, data: RicompenseIn, user: User = Depends(require_master),
                       db: Session = Depends(get_db)):
    """D408: lo scontro chiuso dà l'EXP (ai PG che hanno combattuto, o a `pg_ids`; per i nemici sconfitti, o per
    `nemici` con gli inermi) e il bottino (ai PG al tavolo), una volta sola. Ritorna {exp, bottino, messaggi}."""
    from .. import ricompense as RC
    s = _get(db, sid)
    out = _ricompense(RC.assegna, db, s, user, modo=data.modo, exp=data.exp,
                      scelti=[x.model_dump() for x in data.nemici] if data.nemici is not None else None,
                      pg_ids=data.pg_ids, bottino=[x.model_dump() for x in data.bottino])
    db.commit()
    return out


@router.get("/candidati", responses=RISP.forma(RISP.BattleCandidates))
def candidates(user: User = Depends(require_master), db: Session = Depends(get_db)) -> dict[str, Any]:
    """Per avviare uno scontro: incontri aperti della Forgia e PG (con quante abilità meccaniche hanno).
    Di ogni PG anche gli status che ha già addosso, con la durata che resta (D52): è solo un'informazione per il
    Master, che decide se toglierli o far passare il tempo prima di cominciare. Nulla si toglie da solo."""
    encs = reversed(libreria_forgia.voci(db, "encounters"))
    chars = db.scalars(select(Character).order_by(Character.id))
    nomi_classe = classi.nomi_attuali(db)
    al_tavolo = sessioni.presenza(db)  # D406
    return {
        "encounters": [{"id": e.id, "name": e.name, "summary": e.summary, "party": (e.data or {}).get("party") or [],
                        "creatures": sum(int(rules.num(c.get("count")) or 1) for c in (e.data or {}).get("creatures") or [])}
                       for e in encs if not e.closed],
        "characters": [{"id": c.id, "name": c.name, "level": c.level, "classe": nomi_classe.get(c.id, ""),
                        "abilities": len(abilities_of(c)), "presente": al_tavolo is None or c.id in al_tavolo,
                        "status": [{k: x[k] for k in ("id", "nome", "polarita", "durata_s", "turni", "stack", "visibile")}
                                   for x in SI.di(db, c, nascosti=True)]} for c in chars],
        # D224: i PNG entrano come ogni altra entità
        "npcs": [{"id": n.id, "name": n.name, "level": PT.corpo(n).level, "corpo_id": PT.corpo(n).id}
                 for n in db.scalars(select(Npc).order_by(Npc.id))],
        # D68: ciò che ogni specie del Bestiario propone a una riga di creature, e la scala delle rarità
        "bestiario": creature.per_incontro(db), "rarita": rules.rarita_vocabolario(),
    }

