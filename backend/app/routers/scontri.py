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

Dal passo 7c **un personaggio usa solo le abilità del catalogo che conosce** (`pg_abilita`, D59): le prepara
app/uso.py (`per_motore`), con la meccanica effettiva. Abilità, titoli e talenti
scritti sulle schede prima del catalogo non esistono più (D107): titoli e talenti del catalogo agiscono con le
abilità che concedono. L'azione indica l'abilità con la sua chiave (`abilita`, quella che lo stato dà in
`combattenti[..].abilita[..].id`) e il paradigma con gli id dei nodi (`nodi`, D10); ogni uso si registra in
`uso_abilita` nella stessa transazione che salva lo scontro, e «Annulla» lo toglie.
"""
from __future__ import annotations

import copy
import random
from datetime import datetime, timezone
from typing import Any, Callable

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session, object_session
from sqlalchemy.orm.attributes import flag_modified

from .. import engine as E
from .. import calcolo, classi, creature, decisioni, gruppi, libreria_forgia, modificatori, oggetti, ricariche, risorse, rules, status
from .. import pg_abilita as PA
from .. import status_istanze as SI
from .. import uso as USO
from ..auth import current_user, require_master
from ..db import get_db
from ..catalogo import norm as catalogo_norm
from ..models import Character, CreaturaIstanza, Scontro, User
from ..serialize import maxes_of, resources_of, rules_input
from .characters import tidy

router = APIRouter(prefix="/api/scontri", tags=["scontri"])

HISTORY_MAX = 10
Nodi = Field(default_factory=list, max_length=USO.MAX_NODI)
Id = Field(min_length=1, max_length=40)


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
    size: str = Field("Normale", max_length=20)

    @model_validator(mode="after")
    def _nome_o_specie(self):
        if self.creatura_id is None and not self.name.strip():
            raise ValueError("Indica il nome della creatura o la specie del Bestiario.")
        return self


class StartIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field("", max_length=120)
    encounter_id: int | None = None
    pg_ids: list[int] = Field(default_factory=list, max_length=20)
    creature: list[CreatureIn] = Field(default_factory=list, max_length=12)
    tutti: bool = False  # tutto il gruppo (ogni PG della campagna)
    tiri: dict[str, float] = Field(default_factory=dict, max_length=60)


class ActionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int
    attore: str = Id
    abilita: str = Field(min_length=1, max_length=120)  # la chiave dell'abilità nello stato (`abilita[..].id`)
    nodi: list[int] = Nodi  # il paradigma (D10): i nodi con cui la esegue; vuoto = quelli predefiniti
    bersagli: list[str] = Field(default_factory=list, max_length=20)
    tiri: dict[str, float] = Field(default_factory=dict, max_length=200)
    forza: bool = False


class PreviewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    attore: str = Id
    abilita: str = Field(min_length=1, max_length=120)
    nodi: list[int] = Nodi
    bersagli: list[str] = Field(default_factory=list, max_length=20)


class ReactIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int
    finestra: str = Id
    attore: str | None = Field(None, max_length=40)
    abilita: str | None = Field(None, max_length=120)
    nodi: list[int] = Nodi
    bersagli: list[str] = Field(default_factory=list, max_length=20)
    tiri: dict[str, float] = Field(default_factory=dict, max_length=200)


class VersionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int


class StopIn(VersionIn):
    attore: str = Id
    abilita: str = Field(min_length=1, max_length=120)


class AdjustIn(VersionIn):
    """Correzione del Master su un combattente (vita, risorse, status rimossi, a terra/in piedi).
    Uno status si toglie con l'id della sua istanza (`rimuovi_istanza`); `remove_status`, con il testo mostrato, resta
    per ciò che non è un'istanza salvata: le etichette senza meccanica e gli status delle evocazioni."""
    hp: float | None = Field(None, ge=0, le=1e9, allow_inf_nan=False)
    mp: float | None = Field(None, ge=0, le=1e9, allow_inf_nan=False)
    sp: float | None = Field(None, ge=0, le=1e9, allow_inf_nan=False)
    remove_status: str | None = Field(None, max_length=80)
    rimuovi_istanza: int | None = None
    vivo: bool | None = None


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


def _con_attacco_base(cb: dict, abilita: list[dict]) -> list[dict]:
    """D165: chi ha un'arma pronta (l'uso di un suo oggetto è un attacco) attacca con lei; senza, resta l'attacco base,
    costruito sulla media della rarità del livello all'ingresso (`arma`)."""
    if oggetti.armato(abilita):
        return abilita
    basi = [a for a in cb.get("abilita") or [] if a.get("base")] or [E.basic_attack(list(cb.get("arma") or [10, 10]))]
    return basi + abilita


# D117: anche il Bonus Fortuna, che il motore somma al tiro per colpire e al tiro del critico di chi agisce (0 per chi
# non ha la Fortuna: la derivata non c'è)
STAT_SCONTRO = ("precisione", "evasione", "critico", "blocco", "difesa", "difesaMag", "moltFis", "moltMag", "iniziativa",
                "bonusFortuna")


def valori_scheda(ri: dict) -> tuple[dict, dict, dict]:
    """Le statistiche di combattimento di un PG **dalla funzione unica** (passo 8), come lo scontro le riceve:
    (`stat` = il valore di ognuna, `calcolo` = {chiave: {base, mods}} per quelle che hanno già dei modificatori,
    `tetti` = {chiave: tetto} per critico e blocco: il tetto che vale per questo personaggio, D69, che il motore
    applica per ultimo anche a ciò che gli status aggiungono dal vivo).
    Si calcolano senza ciò che gli status fanno al valore finale di una derivata: quello lo aggiunge il motore dal
    vivo, leggendo gli status nello stato (engine.stat), così non conta due volte e cambia appena uno status arriva
    o scade. Ciò che gli status fanno alle statistiche (STR, VIT…), ai parametri e ai massimi è già qui dentro.
    `calcolo` c'è anche per un valore che il tetto ha tagliato (base ≠ valore): il motore somma il Bonus Fortuna al
    critico **prima** del tetto (D117, D69), quindi gli serve il valore non tagliato."""
    fermi = {**ri, "modificatori": calcolo.senza_vivi(ri.get("modificatori"))}
    d = rules.derived_combat(fermi, STAT_SCONTRO)
    stat_vals = {k: rules.num((d.get(k) or {}).get("valore")) for k in STAT_SCONTRO}
    stat_vals["moltFis"] = stat_vals["moltFis"] or 1
    stat_vals["moltMag"] = stat_vals["moltMag"] or 1
    return (stat_vals, {k: {"base": v["base"], "mods": v["mods"]} for k, v in d.items()
                        if v["mods"] or rules.num(v["base"]) != rules.num(v["valore"])},
            {k: v["tetto"] for k, v in d.items() if v.get("tetto") is not None})


def uso_azione(db: Session, p, par: dict) -> dict:
    """Ciò che del paradigma va al motore con l'azione (`uso.per_azione`), più, per un PG, **le sue statistiche di
    combattimento con le righe delle abilità passive la cui condizione d'uso è vera in questa azione** (D112,
    `condizione`). Sul combattente quelle righe tacciono; qui si ricalcolano gli stessi tre dati di `valori_scheda`
    con i modificatori nel contesto dell'azione (`par["attivi"]`), e il motore li usa per chi agisce (`uso.valori`).
    Se nessuna riga con una condizione d'uso vale in questa azione non si aggiunge nulla."""
    uso = USO.per_azione(par)
    if isinstance(p, Character):
        mods = modificatori.del_portatore(db, p, in_uso=par.get("attivi") or [])
        if any(m.get("condizione") and not m.get("tace") for m in mods):
            stat_vals, calc, tetti = valori_scheda(rules.con_modificatori(rules_input(p), mods))
            uso["valori"] = {"stat": stat_vals, "calcolo": calc, "tetti": tetti}
    return uso


def pg_combatant(c: Character) -> dict:
    ri = rules_input(c)
    mx = maxes_of(ri)
    res = rules.clamp_resources(resources_of(ri), mx)
    # Senza armi, l'attacco base (D165): la media della rarità del livello. Un'arma attacca con il suo uso
    # (`oggetti.usi_per_motore`), e allora l'attacco base non c'è
    base = rules.weapon_base_mid(rules.rarity_for_level(c.level))
    stat_vals, calc, tetti = valori_scheda(ri)
    combat = c.combat or {}
    abilita = abilities_of(c)
    cb = E.combatant(f"p{c.id}", c.name, "alleati", mx["hp"], mp=mx["mp"], sp=mx["sp"],
                     risorse=risorse.per_scontro(object_session(c), ri), stat_vals=stat_vals, arma=[base, base],
                     abilita=abilita, attacco_base=not oggetti.armato(abilita), rif=f"pg:{c.id}", tipo="pg",
                     posizione=combat.get("position") or "Mischia",
                     hp_cur=res.get("hp"), mp_cur=res.get("mp"), sp_cur=res.get("sp"))
    if calc:
        cb["calcolo"] = calc
    cb["tetti"] = tetti
    # D73: le ricariche lunghe (tempo di gioco) in corso entrano nello scontro; `push` le riporta. D86: sono
    # dell'abilità, non dell'istanza. D96: con ognuna entrano gli usi già fatti da quando è partita
    _, lunghe, usi = ricariche.per_motore(object_session(c), c)
    cb["ricarica_lunga"] = {USO.chiave_uso(a): s for a, s in lunghe.items()}
    usi = {USO.chiave_uso(a): n for a, n in usi.items() if a in lunghe}
    if usi:
        cb["usi_ricarica"] = usi
    return cb


def _aggiorna_valori(db: Session, cb: dict, ri: dict) -> None:
    """A scontro aperto, i numeri che un PG prende dalla scheda si rileggono a ogni azione (passo 8): statistiche di
    combattimento, massimi delle risorse e rigenerazione a turno. Così uno status che cambia una statistica o un
    massimo («−10% a tutte le statistiche») vale dall'azione successiva, come già le abilità rilette dal catalogo.
    I valori attuali non si alzano mai: restano entro i nuovi massimi."""
    stat_vals, calc, tetti = valori_scheda(ri)
    cb["stat"] = {**(cb.get("stat") or {}), **stat_vals}
    cb.pop("calcolo", None)
    if calc:
        cb["calcolo"] = calc
    cb["tetti"] = tetti
    nuove = risorse.per_scontro(db, ri)
    mx = maxes_of(ri)
    for rid, e in (cb.get("risorse") or {}).items():
        n = nuove.get(rid)
        if n is None:
            continue
        e["regen"] = n["regen"]
        if e.get("campo"):
            campo = e["campo"]
            cb[f"{campo}_max"] = mx.get(campo, cb.get(f"{campo}_max"))
            cb[campo] = min(rules.num(cb.get(campo)), rules.num(cb[f"{campo}_max"]))
        else:
            e["max"] = n["max"]
            e["att"] = min(rules.num(e.get("att")), rules.num(e["max"]))


def creature_combatants(rows: list[dict], ref: Any = "x", k: int = 0, taken: set | None = None,
                        esemplare: Callable[[str, str, int, int | None], int] | None = None) -> list[dict]:
    """Combattenti dalle righe di creature. `taken` = id già usati (scontro in corso): si salta oltre.
    `esemplare(specie, nome, livello, specie_id)` = chi salva l'esemplare e ne ritorna l'id (`esemplari`): in uno scontro ogni
    creatura è un esemplare salvato e il combattente ne porta l'id in `creatura_id`. Senza (simulatore, «usa
    abilità» dalla scheda) le creature sono solo numeri e non si salva nulla."""
    out = []
    taken = set(taken or ())
    for row in rows:
        n = max(0, int(rules.num(row.get("count")) or 1))
        hp = rules.num(row.get("hp")) or rules.creature(row.get("level"), row.get("rarity"), row.get("size"))["hp"]
        dmg = rules.num(row.get("dmg")) or rules.creature(row.get("level"), row.get("rarity"), row.get("size"))["dmg"]
        lv = rules.num(row.get("level"))
        for i in range(n):
            k += 1
            while f"n{k}" in taken:
                k += 1
            specie = name = str(row.get("name") or "Creatura").strip()[:60]
            if n > 1:
                name += f" {chr(65 + i) if i < 26 else i + 1}"
            cb = E.combatant(f"n{k}", name, "nemici", hp, arma=[rules.js_round(dmg * 0.8), rules.js_round(dmg * 1.2)],
                             stat_vals={"precisione": 75, "evasione": min(40, 5 + lv / 10), "critico": 5,
                                        "iniziativa": 10 + lv / 10},
                             rif=f"creatura:{ref}:{k}", tipo=str(row.get("type") or "creatura"),
                             taglia=str(row.get("size") or "Normale"))
            if esemplare is not None:
                cb["creatura_id"] = esemplare(specie, name, int(lv), row.get("creatura_id"))
            out.append(cb)
    return out


def esemplari(db: Session, user: User,
              scontro_id: int | None = None) -> tuple[Callable[[str, str, int, int | None], int], list[int]]:
    """Per `creature_combatants`: salva un esemplare per ogni creatura che entra in uno scontro. La riga indica la
    specie per id (`creatura_id`, D68); se porta solo un nome libero, quello diventa una voce del bestiario in un punto
    solo (`creature.trova_o_crea`), che la trova per nome o alias oppure la crea come abbozzo (D6). Ritorna la
    funzione e l'elenco degli id nati."""
    nati: list[int] = []

    def nasce(specie: str, nome: str, livello: int, specie_id: int | None = None) -> int:
        c = creature.specie(db, specie_id) or creature.trova_o_crea(db, specie, creata_da=user.id)
        e = creature.nuovo_esemplare(db, c, nome=nome if catalogo_norm(nome) != c.voce.nome_norm else None,
                                     livello=livello, scontro_id=scontro_id)
        nati.append(e.id)
        return e.id
    return nasce, nati


def righe_creature(db: Session, righe: list[CreatureIn]) -> list[dict]:
    """Le righe scritte dal Master, completate dal Bestiario (D68, `creature.riga_incontro`): livello e rarità omessi
    sono quelli della specie; se nemmeno la specie li ha, livello 1 e Comune come prima."""
    out = []
    for c in righe:
        try:
            r = creature.riga_incontro(db, c.model_dump())
        except creature.CreaturaNonValida as e:
            raise HTTPException(404, str(e)) from None
        if r.get("level") is None:
            r["level"] = 1
        if r.get("rarity") is None:
            r["rarity"] = rules.RARITA_CHIAVI[0]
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
    """Combattenti che l'utente controlla: il Master tutti, il giocatore i propri PG e le loro evocazioni."""
    cs = state.get("combattenti") or {}
    if user.role == "master":
        return list(cs)
    own = {f"pg:{cid}" for cid in db.scalars(select(Character.id).where(Character.owner_id == user.id))}
    mine = [k for k, c in cs.items() if c.get("rif") in own]
    mine += [k for k, c in cs.items() if (c.get("evocazione") or {}).get("fonte") in mine]
    return mine


def _check_version(s: Scontro, v: int):
    if s.version != v:
        raise HTTPException(409, "Lo scontro è cambiato nel frattempo: ricarica e riprova.")


def _pcs(db: Session, state: dict) -> dict[int, Character]:
    ids = [int(c["rif"].split(":")[1]) for c in state["combattenti"].values() if str(c.get("rif", "")).startswith("pg:")]
    return {c.id: c for c in db.scalars(select(Character).where(Character.id.in_(ids)))} if ids else {}


def resource_values(cb: dict) -> dict:
    """Valori attuali delle risorse che un combattente possiede, con la chiave delle API ({"hp": …, "ki": …}).
    Esatti (D38): quello che lo scontro lascia è ciò che la scheda salva, senza arrotondare ai centesimi."""
    out = {}
    for e in (cb.get("risorse") or {}).values():
        box, att, _ = E.dove(cb, e)
        out[str(e["codice"]).lower()] = rules.clean(rules.num(box.get(att)))
    return out


def pull(db: Session, state: dict):
    """Risorse attuali dei PG nello stato (il giocatore può averle cambiate dalla sua plancia). Aggiorna anche la
    tabella dei codici delle risorse, che il motore usa per trovare quella indicata da una meccanica, e gli status
    del catalogo (definizioni, flag, regole di combinazione): il motore non tocca il database.
    Passo 6b: rilegge dalle tabelle anche gli status che PG e creature hanno addosso (il Master può averne applicati
    o tolti fuori dallo scontro, e il tempo può essere passato) e i PV degli esemplari di creatura."""
    state["codici_risorse"] = risorse.codici(db)
    state["catalogo_status"] = status.per_scontro(db)
    for cid, ch in _pcs(db, state).items():
        cb = state["combattenti"].get(f"p{cid}")
        if not cb:
            continue
        # Le abilità si rileggono dal catalogo (D1: se la definizione cambia, cambia subito per chi la conosce; il
        # Master può averne data o tolta una a scontro aperto), con gli usi degli oggetti che ha adesso (un'arma
        # impugnata, una pozione bevuta). L'attacco base c'è finché non ha un'arma pronta (D165).
        cb["abilita"] = _con_attacco_base(cb, abilities_of(ch))
        ri = rules_input(ch)
        _aggiorna_valori(db, cb, ri)
        r = resources_of(ri)
        for e in (cb.get("risorse") or {}).values():
            k = str(e["codice"]).lower()
            box, att, mx = E.dove(cb, e)
            if k in r:
                box[att] = min(rules.num(box.get(mx)), rules.num(r[k]))
        if cb["hp"] > 0 and not cb.get("vivo", True) and not ch.death:
            cb["vivo"] = True  # rialzato fuori dallo scontro (cura manuale)
    for cb in state["combattenti"].values():
        e = creature.esemplare(db, cb.get("creatura_id"))
        if e is None:
            continue
        salvati = risorse.leggi_esemplare(db, e)
        for codice, campo in E.CAMPI_SISTEMA.items():
            v = salvati.get(state["codici_risorse"].get(codice))
            if v is not None and min(rules.num(cb.get(f"{campo}_max")), v) != rules.num(cb.get(campo)):
                cb[campo] = min(rules.num(cb.get(f"{campo}_max")), v)
    SI.carica(db, state)


def push(db: Session, state: dict, utente: int | None = None):
    """Riporta sulle tabelle ciò che l'azione ha cambiato: risorse dei PG, status di PG e creature (con le tre
    operazioni di app/status_istanze.py; `utente` = chi ha agito), PV e «a terra» degli esemplari di creatura.
    Scrive nello stato l'id delle istanze nuove: va chiamata prima di salvare lo stato."""
    SI.salva(db, state, utente)
    codici = state.get("codici_risorse") or {}
    for cb in state["combattenti"].values():
        e = creature.esemplare(db, cb.get("creatura_id"))
        if e is None:
            continue
        sue = [(codici[codice], campo) for codice, campo in E.CAMPI_SISTEMA.items()
               if codice in codici and rules.num(cb.get(f"{campo}_max")) > 0]
        # D15, D29, D125: anche il massimo, che fuori dallo scontro nessuna formula sa dare a un esemplare
        risorse.scrivi_esemplare(db, e, {rid: cb.get(campo) for rid, campo in sue},
                                 {rid: cb.get(f"{campo}_max") for rid, campo in sue})
        creature.segna(e, cb.get("vivo", True))
    for cid, ch in _pcs(db, state).items():
        cb = state["combattenti"].get(f"p{cid}")
        if not cb:
            continue
        risorse.scrivi(ch, resource_values(cb), rules_input(ch))
        # D73: le ricariche lunghe si contano sul tempo di gioco e restano al personaggio dopo lo scontro, per
        # abilità (D86, app/ricariche.py), con gli usi già fatti da quando sono partite (D96). Nessun uso dell'ora
        # reale, nessun nome. Vale anche per un'abilità persa durante lo scontro (D97)
        lunghe = {USO.abilita_di_chiave(k): rules.num(v) for k, v in (cb.get("ricarica_lunga") or {}).items()}
        usi = {USO.abilita_di_chiave(k): n for k, n in E.usi_lunghi(cb).items()}
        ricariche.dallo_scontro(db, ch, {a: s for a, s in lunghe.items() if a is not None},
                                {a: n for a, n in usi.items() if a is not None})
        # quelle arrivate a zero sono state tolte dal personaggio: escono anche dallo stato
        cb["ricarica_lunga"] = {k: v for k, v in (cb.get("ricarica_lunga") or {}).items() if rules.num(v) > 0}


def out(s: Scontro, user: User, db: Session, result: dict | None = None) -> dict:
    # solo il Master riceve gli status nascosti e le righe di registro che li nominano (D53)
    st = E.public(s.state or {}, master=user.role == "master")
    st.pop("seq", None)
    st.pop("usi_abilita", None)
    mine = _mine(s.state or {}, user, db)
    if user.role != "master":  # i giocatori non vedono i tiri e le abilità dei nemici
        for k, c in st["combattenti"].items():
            if k not in mine and c["lato"] != "alleati":
                c["abilita"] = []
    if result is not None:
        result = {**result, "eventi": E.per_chi(result.get("eventi") or [], user.role == "master")}
    return {"id": s.id, "name": s.name, "version": s.version, "active": s.active, "encounter_id": s.encounter_id,
            "state": st, "mine": mine, "master": user.role == "master", "can_undo": bool(s.history),
            **({"result": result} if result is not None else {})}


def _salva(db: Session, s: Scontro, state: dict, before: dict | None, utente: int | None = None):
    """Scrive lo scontro e, nella stessa transazione, ciò che sta sui portatori. Prima i portatori (`push` scrive
    nello stato gli id delle istanze nuove), poi lo scontro, con una sola scrittura: la sua versione avanza di uno e,
    se nel frattempo è cambiata (blocco ottimistico), non resta scritto nulla, nemmeno sulle tabelle degli status."""
    push(db, state, utente)
    # Le combinazioni di status riconosciute dal motore diventano richieste di decisione (D12): non bloccano nulla
    status.proponi_combinazioni(db, s.id, state)
    SI.avvisa_scadenze(db, state)  # uno status scaduto a fine turno che lo chiede avvisa il Master (D9)
    if before is not None:
        hist = list(s.history or [])
        hist.append(before)
        s.history = hist[-HISTORY_MAX:]
        flag_modified(s, "history")
    s.state = tidy(state)
    flag_modified(s, "state")


def _commit(db: Session, s: Scontro, state: dict, before: dict | None, utente: int | None = None):
    _salva(db, s, state, before, utente)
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
            durata = definizione["durata_suggerita_s"] or rules.TURNO_SECONDI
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
    pull(db, state)
    try:
        E.combina(state, cid, presente_id, c.in_arrivo_id, risultato_id, durata_s=durata, valore=c.valore)
    except E.EngineError as ex:
        raise decisioni.DecisioneNonValida(str(ex)) from None
    _salva(db, s, state, before)  # il risultato può a sua volta combinarsi con altro: nasce un'altra richiesta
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


def _paradigma(db: Session, state: dict, cid: str | None, abilita: str | None, nodi: list[int]):
    """L'istanza del catalogo che il combattente sta per usare e il paradigma verificato (D10): (istanza, paradigma).
    (None, None) se l'abilità non è un'istanza del catalogo (l'attacco base, la passiva di un titolo): lì non c'è un
    albero, e indicare dei nodi è un errore. L'istanza deve essere del personaggio che agisce."""
    iid = USO.istanza_di_chiave(abilita)
    cb = (state.get("combattenti") or {}).get(str(cid or ""))
    if iid is None or cb is None:
        if nodi:
            raise HTTPException(422, "Il paradigma si sceglie solo per le abilità del catalogo.")
        return None, None
    r = PA.istanza(db, iid)
    p = PA.portatore_di(db, r) if r is not None else None
    if r is None or p is None or PA.chiave_di(p) != status.portatore_di(cb):
        raise HTTPException(422, f"{cb['nome']} non conosce questa abilità.")
    try:
        par = USO.paradigma(db, p, r, nodi)
    except USO.UsoNonValido as ex:
        raise HTTPException(422, str(ex)) from None
    par["_uso"] = uso_azione(db, p, par)  # ciò che va al motore, con i valori di chi agisce nel contesto (D100)
    return r, par


def _consuma(db: Session, state: dict, abilita: str | None) -> None:
    """D166: l'azione era l'uso di un oggetto che consuma: se ne toglie una copia (a zero l'istanza sparisce, e lo
    scontro non la offre più dall'azione dopo)."""
    iid = oggetti.istanza_di_chiave(abilita)
    if iid is not None:
        oggetti.consuma(db, iid)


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
    ogni fine turno del portatore passano 6 secondi (`rules.TURNO_SECONDI`), come per le sue ricariche lunghe."""
    for cid in chi:
        cb = (state.get("combattenti") or {}).get(cid)
        p = SI.portatore(db, status.portatore_di(cb)) if cb is not None and status.portatore_di(cb) else None
        if p is not None:
            oggetti.passa_cariche(db, p, rules.TURNO_SECONDI)


def _bersagli(state: dict, ids: list[str]) -> list[dict]:
    """Su chi: il portatore di ogni bersaglio per id, oppure il nome per chi non è un portatore salvato."""
    out = []
    for cid in ids:
        cb = (state.get("combattenti") or {}).get(cid)
        if cb is not None:
            out.append(status.portatore_di(cb) or {"nome": cb.get("nome")})
    return out


def _esito(res: dict) -> str:
    """L'esito di un uso come si salva nello storico: le righe del registro che i giocatori leggono."""
    return " ".join(str(ev.get("t")) for ev in E.per_chi(res.get("eventi") or [], False))


def _registra(db: Session, s: Scontro, state: dict, r, par, bersagli: list[str], res: dict, utente: int):
    """Scrive l'uso nello storico (D2) e ne tiene l'id nello stato dello scontro: «Annulla» toglie gli usi che lo
    stato tornato indietro non conosce."""
    u = USO.registra(db, r, par, scontro_id=s.id, turno=int(rules.num(state.get("round")) or 1),
                     bersagli=_bersagli(state, bersagli), esito=_esito(res), usata_da=utente)
    state.setdefault("usi_abilita", []).append(u.id)
    return u


# ---------- Endpoint ----------

@router.get("/attivo")
def active(user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = _active(db)
    return {"scontro": out(s, user, db) if s else None}


@router.post("")
def start(data: StartIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    if _active(db):
        raise HTTPException(409, "C'è già uno scontro in corso: chiudilo prima di iniziarne un altro.")
    combattenti: list[dict] = []
    nasce, nati = esemplari(db, user)
    name = data.name.strip()
    pg_ids = list(dict.fromkeys(data.pg_ids))
    if data.tutti:
        pg_ids = list(db.scalars(select(Character.id).order_by(Character.id)))
    if data.encounter_id is not None:
        e = libreria_forgia.voce(db, data.encounter_id, "encounters")
        if e is None:
            raise HTTPException(404, "Incontro non trovato.")
        if e.closed:
            raise HTTPException(409, "Incontro già chiuso.")
        combattenti += creature_combatants((e.data or {}).get("creatures") or [], e.id, esemplare=nasce)
        name = name or e.name
        if not pg_ids:
            pg_ids = [int(x) for x in (e.data or {}).get("party") or [] if str(x).isdigit()]
    if data.creature:
        combattenti += creature_combatants(righe_creature(db, data.creature), "manuale", len(combattenti),
                                           esemplare=nasce)
    chars = list(db.scalars(select(Character).where(Character.id.in_(pg_ids)))) if pg_ids else []
    if len(chars) != len(pg_ids):
        raise HTTPException(404, "Personaggio non trovato.")
    combattenti = [pg_combatant(c) for c in chars] + combattenti
    if not any(c["lato"] == "alleati" for c in combattenti):
        raise HTTPException(422, "Serve almeno un personaggio: i nemici si possono aggiungere dopo.")
    state = E.new_state(combattenti, risorse.codici(db), status.per_scontro(db))
    SI.carica(db, state)  # gli status che i PG hanno già addosso entrano nello scontro con loro (D4)
    _engine(E.start, state, _rng(), data.tiri)
    pendenti = state.pop("combinazioni", None)  # le passive di inizio scontro possono già proporre una combinazione
    push(db, state, user.id)  # prima di salvare lo stato: vi scrive gli id delle istanze nuove
    s = Scontro(name=name or "Scontro", encounter_id=data.encounter_id, state=tidy(state), history=[], active=True,
                created_at=now())
    db.add(s)
    db.flush()  # serve l'id dello scontro
    creature.entra_in_scontro(db, nati, s.id)
    if pendenti:
        status.proponi_combinazioni(db, s.id, {**state, "combinazioni": pendenti})
    db.commit()
    db.refresh(s)
    return out(s, user, db)


@router.post("/{sid}/anteprima")
def preview(sid: int, data: PreviewIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = _get(db, sid)
    state = copy.deepcopy(s.state)
    _owns(state, user, db, data.attore)
    pull(db, state)
    _, par = _paradigma(db, state, data.attore, data.abilita, data.nodi)
    p = _engine(E.preview, state, {"attore": data.attore, "abilita": data.abilita, "bersagli": data.bersagli,
                                   "forza": user.role == "master", **({"uso": par["_uso"]} if par else {})})
    # le righe che nominano uno status nascosto le legge solo il Master (D53), anche in anteprima
    return {**p, "eventi": E.per_chi(p.get("eventi") or [], user.role == "master"),
            "paradigma": USO.per_anteprima(par) if par else None}


@router.post("/{sid}/azione")
def action(sid: int, data: ActionIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = _get(db, sid)
    if not s.active:
        raise HTTPException(409, "Lo scontro è chiuso.")
    _check_version(s, data.version)
    state = copy.deepcopy(s.state)
    _owns(state, user, db, data.attore)
    if data.forza and user.role != "master":
        raise HTTPException(403, "Solo il Master può forzare un'azione.")
    before = copy.deepcopy(s.state)
    pull(db, state)
    _cariche(db, data.abilita)
    r, par = _paradigma(db, state, data.attore, data.abilita, data.nodi)
    res = _engine(E.act, state, {"attore": data.attore, "abilita": data.abilita, "bersagli": data.bersagli,
                                 "forza": data.forza, **({"uso": par["_uso"]} if par else {})}, _rng(), data.tiri)
    if par is not None:
        u = _registra(db, s, state, r, par, data.bersagli, res, user.id)
        if res.get("esito") == "reazione":  # l'abilità è stata pagata ma non ancora eseguita: l'esito arriva dopo
            res["finestra"]["uso_id"] = u.id
    _consuma(db, state, data.abilita)
    _commit(db, s, state, before, user.id)
    return out(s, user, db, _result(res))


def _result(res: dict) -> dict:
    return {"esito": res.get("esito"), "eventi": res.get("eventi") or [], "passi": res.get("passi") or [],
            "tiri": res.get("tiri_usati") or {},
            # la finestra come la riceve un client: senza i valori di chi agisce calcolati per l'azione (D100)
            "finestra": E.finestra_pubblica(res["finestra"]) if res.get("finestra") else None}


@router.post("/{sid}/reazione")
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
    before = copy.deepcopy(s.state)
    pull(db, state)
    if data.attore:
        _cariche(db, data.abilita)
    r, par = _paradigma(db, state, data.attore, data.abilita, data.nodi) if data.attore else (None, None)
    react = {"attore": data.attore, "abilita": data.abilita, "bersagli": data.bersagli,
             **({"uso": par["_uso"]} if par else {})} if data.attore else None
    res = _engine(E.react, state, data.finestra, react, _rng(), data.tiri)
    if par is not None:
        _registra(db, s, state, r, par, data.bersagli or [w["attore"]], res, user.id)
    if data.attore:
        _consuma(db, state, data.abilita)
    in_sospeso = USO.uso(db, w.get("uso_id"))  # l'uso che aveva aperto la finestra: ora ha il suo esito
    if in_sospeso is not None:
        USO.aggiungi_esito(db, in_sospeso, _esito(res))
    _commit(db, s, state, before, user.id)
    return out(s, user, db, _result(res))


@router.post("/{sid}/mantenuto/stop")
def stop_maintained(sid: int, data: StopIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    s = _get(db, sid)
    _check_version(s, data.version)
    state = copy.deepcopy(s.state)
    _owns(state, user, db, data.attore)
    before = copy.deepcopy(s.state)
    pull(db, state)
    _engine(E.toggle_off, state, data.attore, data.abilita)
    _commit(db, s, state, before, user.id)
    return out(s, user, db)


@router.post("/{sid}/fine-turno")
def end_turn(sid: int, data: VersionIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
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
    pull(db, state)
    res = _engine(E.next_turn, state, _rng())
    _cariche_a_fine_turno(db, state, _turni_finiti(before, state))
    _commit(db, s, state, before, user.id)
    return out(s, user, db, _result(res))


@router.post("/{sid}/combattenti/{cid}")
def adjust(sid: int, cid: str, data: AdjustIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    s = _get(db, sid)
    _check_version(s, data.version)
    state = copy.deepcopy(s.state)
    c = state["combattenti"].get(cid)
    if c is None:
        raise HTTPException(404, "Combattente non trovato.")
    before = copy.deepcopy(s.state)
    pull(db, state)
    parts = []
    riservate = []  # le parti che nominano uno status nascosto: il registro le mostra solo al Master (D53)
    for k in ("hp", "mp", "sp"):
        v = getattr(data, k)
        if v is not None:
            c[k] = min(rules.num(c.get(f"{k}_max")), v)
            parts.append(f"{k.upper()} {rules.fmt_res(c[k])}")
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
    if data.vivo is not None:
        if not data.vivo and c.get("vivo", True):  # D124: chi cade smette di mantenere ciò che manteneva
            c["mantenuti"] = []
            E.lascia_mantenuti(E.Ctx(state, None, None), c, su_se=True)
        c["vivo"] = data.vivo
        if data.vivo and rules.num(c.get("hp")) <= 0:
            c["hp"] = 1
        parts.append("in piedi" if data.vivo else "a terra")
    if parts:
        riga = {"r": state.get("round", 1), "k": "master", "t": f"Master: {c['nome']} — {', '.join(parts)}."}
        pubbliche = [x for x in parts if x not in riservate]
        if riservate:
            state.setdefault("registro", []).append({**riga, "per": "master"})
            if pubbliche:
                state["registro"].append({**riga, "t": f"Master: {c['nome']} — {', '.join(pubbliche)}.", "per": "giocatori"})
        else:
            state.setdefault("registro", []).append(riga)
    _commit(db, s, state, before, user.id)
    return out(s, user, db)


class AddIn(VersionIn):
    creature: list[CreatureIn] = Field(default_factory=list, max_length=12)
    encounter_id: int | None = None
    pg_ids: list[int] = Field(default_factory=list, max_length=20)


@router.post("/{sid}/aggiungi")
def add(sid: int, data: AddIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    """Il Master aggiunge creature (a mano o da un incontro della Forgia) o PG a uno scontro in corso."""
    s = _get(db, sid)
    if not s.active:
        raise HTTPException(409, "Lo scontro è chiuso.")
    _check_version(s, data.version)
    state = copy.deepcopy(s.state)
    taken = set(state["combattenti"])
    new: list[dict] = []
    rows = righe_creature(db, data.creature)
    if data.encounter_id is not None:
        e = libreria_forgia.voce(db, data.encounter_id, "encounters")
        if e is None:
            raise HTTPException(404, "Incontro non trovato.")
        rows += (e.data or {}).get("creatures") or []
    if rows:
        new += creature_combatants(rows, data.encounter_id or "manuale", 0, taken, esemplare=esemplari(db, user, s.id)[0])
    for cid in dict.fromkeys(data.pg_ids):
        if f"p{cid}" in taken:
            continue
        ch = db.get(Character, cid)
        if ch is None:
            raise HTTPException(404, "Personaggio non trovato.")
        new.append(pg_combatant(ch))
    if not new:
        raise HTTPException(422, "Niente da aggiungere.")
    before = copy.deepcopy(s.state)
    pull(db, state)
    # chi entra porta con sé gli status che ha già addosso
    SI.carica(db, {"combattenti": {c["id"]: c for c in new}, "catalogo_status": state["catalogo_status"]})
    _engine(E.add_combatants, state, new, _rng())
    _commit(db, s, state, before, user.id)
    return out(s, user, db)


@router.post("/{sid}/annulla")
def undo(sid: int, data: VersionIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    s = _get(db, sid)
    _check_version(s, data.version)
    hist = list(s.history or [])
    if not hist:
        raise HTTPException(409, "Niente da annullare.")
    state = copy.deepcopy(hist.pop())
    state.setdefault("registro", []).append({"r": state.get("round", 1), "k": "master", "t": "Master: ultima azione annullata."})
    # Lo stato di prima torna anche sui portatori: status e PV come erano, e via gli esemplari aggiunti dopo
    push(db, state, user.id)
    creature.togli_estranei(db, s.id, {c["creatura_id"] for c in state["combattenti"].values()
                                       if c.get("creatura_id") is not None})
    USO.annulla(db, s.id, state.get("usi_abilita") or [])  # gli usi registrati dopo non sono mai avvenuti
    s.history = hist
    flag_modified(s, "history")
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


@router.post("/{sid}/combattenti/{cid}/esce")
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
    pull(db, state)
    res = _engine(E.esce, state, cid)
    _commit(db, s, state, before, user.id)
    return out(s, user, db, _result(res))


@router.post("/{sid}/mantenuti/smetti")
def stop_keeping(sid: int, data: StopIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Il combattente smette volontariamente di mantenere gli status di una sua abilità (D124, `abilita` = la sua
    chiave nello stato): si tolgono da tutti. Il giocatore lo fa per i propri combattenti."""
    s = _get(db, sid)
    _check_version(s, data.version)
    state = copy.deepcopy(s.state)
    _owns(state, user, db, data.attore)
    before = copy.deepcopy(s.state)
    pull(db, state)
    _engine(E.smetti_di_mantenere, state, data.attore, data.abilita)
    _commit(db, s, state, before, user.id)
    return out(s, user, db)


@router.post("/{sid}/chiudi")
def close(sid: int, data: VersionIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    s = _get(db, sid)
    _check_version(s, data.version)
    if not s.active:
        raise HTTPException(409, "Lo scontro è già chiuso.")
    state = copy.deepcopy(s.state)
    pull(db, state)
    # Gli status restano addosso a PG e creature (D4, D49), tranne quelli che hanno senso solo fra i combattenti di
    # questo scontro (flag `termina_con_scontro`, D51): il motore li toglie dalla copia e `_salva` dalle righe.
    # D126: degli status «finché l'origine lo mantiene» restano quelli la cui origine è nel gruppo di chi li porta
    E.fine_scontro(state, _insieme_fuori(db, state))
    state.setdefault("registro", []).append({"r": state.get("round", 1), "k": "round", "t": "Scontro chiuso."})
    _salva(db, s, state, None, user.id)
    s.active = False
    s.closed_at = now()
    s.history = []
    flag_modified(s, "history")
    db.commit()
    db.refresh(s)
    return out(s, user, db)


@router.get("/candidati")
def candidates(user: User = Depends(require_master), db: Session = Depends(get_db)) -> dict[str, Any]:
    """Per avviare uno scontro: incontri aperti della Forgia e PG (con quante abilità meccaniche hanno).
    Di ogni PG anche gli status che ha già addosso, con la durata che resta (D52): è solo un'informazione per il
    Master, che decide se toglierli o far passare il tempo prima di cominciare. Nulla si toglie da solo."""
    encs = reversed(libreria_forgia.voci(db, "encounters"))
    chars = db.scalars(select(Character).order_by(Character.id))
    return {
        "encounters": [{"id": e.id, "name": e.name, "summary": e.summary, "party": (e.data or {}).get("party") or [],
                        "creatures": sum(int(rules.num(c.get("count")) or 1) for c in (e.data or {}).get("creatures") or [])}
                       for e in encs if not e.closed],
        "characters": [{"id": c.id, "name": c.name, "level": c.level, "classe": classi.nome_attuale(db, c),
                        "abilities": len(abilities_of(c)),
                        "status": [{k: x[k] for k in ("id", "nome", "polarita", "durata_s", "turni", "stack", "visibile")}
                                   for x in SI.di(db, c, nascosti=True)]} for c in chars],
        # D68: ciò che ogni specie del Bestiario propone a una riga di creature, e la scala delle rarità
        "bestiario": creature.per_incontro(db), "rarita": rules.rarita_vocabolario(),
    }

