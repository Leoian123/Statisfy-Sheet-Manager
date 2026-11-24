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
"""
from __future__ import annotations

import copy
import random
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session, object_session
from sqlalchemy.orm.attributes import flag_modified

from .. import engine as E
from .. import mech as MECH
from .. import creature, decisioni, risorse, rules, statistiche, status
from .. import status_istanze as SI
from ..auth import current_user, require_master
from ..db import get_db
from ..catalogo import norm as catalogo_norm
from ..models import Character, CreaturaIstanza, ForgeEntry, Scontro, User
from ..mech_templates import CLASS_MECH
from ..serialize import maxes_of, resources_of, rules_input
from .characters import tidy

router = APIRouter(prefix="/api/scontri", tags=["scontri"])

HISTORY_MAX = 10
ABILITY_SOURCES = ("active_skills", "skills", "talents", "titles")
Id = Field(min_length=1, max_length=40)


class CreatureIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=60)
    count: int = Field(1, ge=1, le=20)
    level: int = Field(1, ge=0, le=9999)
    rarity: str = Field("Comune", max_length=20)
    size: str = Field("Normale", max_length=20)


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
    abilita: str = Field(min_length=1, max_length=120)
    bersagli: list[str] = Field(default_factory=list, max_length=20)
    tiri: dict[str, float] = Field(default_factory=dict, max_length=200)
    forza: bool = False


class PreviewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    attore: str = Id
    abilita: str = Field(min_length=1, max_length=120)
    bersagli: list[str] = Field(default_factory=list, max_length=20)


class ReactIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    version: int
    finestra: str = Id
    attore: str | None = Field(None, max_length=40)
    abilita: str | None = Field(None, max_length=120)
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

COST_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*([A-Za-z][A-Za-z0-9]{0,9})\b")
COST_ALIAS = {"PM": "MP", "PS": "SP"}  # sigle italiane scritte a mano sulle schede
KIND_OF = {"Incantesimo": "incantesimo", "Miracolo": "miracolo"}


def text_mech(x: dict, codici: dict | None = None) -> dict:
    """Abilità attiva senza meccanica: si usa lo stesso (costo e ricarica dalla scheda), l'effetto è il testo
    e lo applica il Master a mano. `codici` = codici delle risorse del catalogo (risorse.codici): nel testo del
    costo («20 MP», «5 KI») conta solo ciò che è una risorsa."""
    costi = []
    for v, k in COST_RE.findall(str(x.get("cost") or "")):
        k = COST_ALIAS.get(k.upper(), k.upper())
        if k in (codici or {}):
            costi.append({"risorsa": k, "valore": float(v.replace(",", ".")), "per": "lancio"})
    cd = int(rules.num(x.get("cd")) or 0)
    text = str(x.get("effect") or "").strip() or "Effetto descritto nella scheda."
    return {"v": 1, "tipo": KIND_OF.get(str(x.get("kind") or ""), "skill"), "costi": costi[:4],
            "cooldown": {"valore": min(999, max(0, cd)), "unita": "turni"}, "tiro_colpire": False,
            "etichette": [str(s) for s in x.get("spheres") or []][:12],
            "effetti": [{"bersaglio": {"lato": "se"}, "azione": {"op": "narrativo", "testo": text[:600]}}]}


def divine_power(c: Character, x: dict, level: int) -> dict | None:
    """Miracolo (decisione 19 di docs/PROPOSTE.md): potenza × (1 + Fede/100) × molt. favore del dio.
    Il favore richiesto è quello del wizard (`favor`), altrimenti quello del livello; se il PG non ha il favore
    registrato nella reputazione cosmica il moltiplicatore del favore non si applica (×1): lo decide il Master."""
    if str(x.get("kind") or "") != "Miracolo":
        return None
    god = str(x.get("god") or "").strip()
    fede = rules.char_fede(statistiche.righe(c))
    need = x.get("favor")
    need = int(rules.num(need)) if need is not None else rules.favor_required(level, True)
    fav = rules.char_favor(c.reputation or [], god) if god else {"v": 0, "recorded": False}
    fm = rules.favor_mult(fav["v"], need) if fav["recorded"] else {"mult": 1.0, "state": "non registrato"}
    return {"mult": round((1 + fede / 100) * fm["mult"], 4), "fede": fede, "favore": fm["mult"], "stato": fm["state"],
            "dio": god}


def abilities_of(c: Character) -> list[dict]:
    """Abilità di un PG per lo scontro. Con meccanica: skill attive, incantesimi, miracoli, skill passive, talenti,
    titoli. Senza meccanica: le skill di classe hanno quella di default (es. Dardo Magico), le altre abilità attive
    si usano come «solo testo» (costo e ricarica dalla scheda, effetto applicato dal Master)."""
    out, seen = [], set()
    codici = risorse.codici(object_session(c))
    for field in ABILITY_SOURCES:
        for x in getattr(c, field) or []:
            if not isinstance(x, dict):
                continue
            raw = x.get("mech")
            name = str(x.get("name") or "").strip()
            if not name or name.lower() in seen:
                continue
            testo = False
            if not raw and field == "active_skills":
                raw = CLASS_MECH.get(name.lower())
                if raw is None:
                    raw, testo = text_mech(x, codici), True
            if not raw:
                continue
            m, errs = MECH.parse(raw)
            if errs:
                continue
            seen.add(name.lower())
            lvl = int(rules.num(x.get("lvl")) or 1)
            eff = int(rules.num(x.get("efficacia")) or lvl)
            div = divine_power(c, x, eff) if field == "active_skills" else None
            out.append({"nome": name, "grado": lvl, "efficacia": eff,
                        "mech": MECH.dump(m), "descrizione": str(x.get("effect") or "")[:300], "fonte": field,
                        **({"testo": True} if testo else {}), **({"divino": div} if div else {})})
    return out


def pg_combatant(c: Character) -> dict:
    ri = rules_input(c)
    d = {x["key"]: x["value"] for x in rules.derived(ri)}
    mx = maxes_of(ri)
    res = rules.clamp_resources(resources_of(ri), mx)
    weapon = next((it for it in rules.equipped_items(ri.get("inventory") or []) if rules.num(it.get("weapon_base")) > 0),
                  None)
    base = rules.num(weapon["weapon_base"]) if weapon else rules.weapon_base_mid(rules.rarity_for_level(c.level))
    stat_vals = {k: rules.num(d.get(k)) for k in ("precisione", "evasione", "critico", "blocco", "difesa", "difesaMag",
                                                  "moltFis", "moltMag", "iniziativa")}
    stat_vals["moltFis"] = stat_vals["moltFis"] or 1
    stat_vals["moltMag"] = stat_vals["moltMag"] or 1
    combat = c.combat or {}
    cb = E.combatant(f"p{c.id}", c.name, "alleati", mx["hp"], mp=mx["mp"], sp=mx["sp"],
                     risorse=risorse.per_scontro(object_session(c), ri), stat_vals=stat_vals, arma=[base, base],
                     abilita=abilities_of(c), rif=f"pg:{c.id}", tipo="pg",
                     posizione=combat.get("position") or "Mischia",
                     hp_cur=res.get("hp"), mp_cur=res.get("mp"), sp_cur=res.get("sp"))
    cb["ricarica_reale"] = active_recharges(c)
    return cb


def active_recharges(c: Character) -> dict:
    out = {}
    t = now()
    for name, until in ((c.combat or {}).get("ricariche") or {}).items():
        if str(until) > t:
            out[name] = str(until)[:16].replace("T", " ")
    return out


def creature_combatants(rows: list[dict], ref: Any = "x", k: int = 0, taken: set | None = None,
                        esemplare: Callable[[str, str, int], int] | None = None) -> list[dict]:
    """Combattenti dalle righe di creature. `taken` = id già usati (scontro in corso): si salta oltre.
    `esemplare(specie, nome, livello)` = chi salva l'esemplare e ne ritorna l'id (`esemplari`): in uno scontro ogni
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
                cb["creatura_id"] = esemplare(specie, name, int(lv))
            out.append(cb)
    return out


def esemplari(db: Session, user: User, scontro_id: int | None = None) -> tuple[Callable[[str, str, int], int], list[int]]:
    """Per `creature_combatants`: salva un esemplare per ogni creatura che entra in uno scontro. La riga di un incontro
    porta un nome libero: diventa una voce del bestiario in un punto solo (`creature.trova_o_crea`), che la trova per
    nome o alias oppure la crea come abbozzo (D6). Ritorna la funzione e l'elenco degli id nati."""
    nati: list[int] = []

    def nasce(specie: str, nome: str, livello: int) -> int:
        c = creature.trova_o_crea(db, specie, creata_da=user.id)
        e = creature.nuovo_esemplare(db, c, nome=nome if catalogo_norm(nome) != c.voce.nome_norm else None,
                                     livello=livello, scontro_id=scontro_id)
        nati.append(e.id)
        return e.id
    return nasce, nati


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
        r = resources_of(rules_input(ch))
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
        risorse.scrivi_esemplare(db, e, {codici[codice]: cb.get(campo) for codice, campo in E.CAMPI_SISTEMA.items()
                                         if codice in codici and rules.num(cb.get(f"{campo}_max")) > 0})
        creature.segna(e, cb.get("vivo", True))
    for cid, ch in _pcs(db, state).items():
        cb = state["combattenti"].get(f"p{cid}")
        if not cb:
            continue
        risorse.scrivi(ch, resource_values(cb), rules_input(ch))
        rr = cb.get("ricarica_reale") or {}
        if rr:
            combat = dict(ch.combat or {})
            ric = dict(combat.get("ricariche") or {})
            for name, txt in rr.items():
                if name in ric:
                    continue
                n, _, unit = str(txt).partition(" ")
                hours = {"ore": 1, "giorni": 24, "settimana": 24 * 7}.get(unit, 24) * max(1, int(rules.num(n) or 1))
                ric[name] = (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat(timespec="seconds")
            combat["ricariche"] = ric
            ch.combat = combat
            flag_modified(ch, "combat")


def out(s: Scontro, user: User, db: Session, result: dict | None = None) -> dict:
    # solo il Master riceve gli status nascosti e le righe di registro che li nominano (D53)
    st = E.public(s.state or {}, master=user.role == "master")
    st.pop("seq", None)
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
    presenti, nessuna alternativa scelta, evocazione di uno scontro chiuso) la richiesta resta aperta e nulla cambia."""
    if c.presente_id is None or c.risultato_id is None:
        raise decisioni.DecisioneNonValida("Le combinazioni possibili sono più di una: accettala «con modifiche» "
                                           "indicando quale (presente_id e risultato_id).")
    definizione = next((d for d in status.definizioni(db) if d["id"] == c.risultato_id), None)
    if definizione is None:
        raise decisioni.DecisioneNonValida("Il risultato non è uno status del catalogo.")
    durata = c.durata_s
    if durata is None:  # la durata suggerita dello status, altrimenti un turno come la trasformazione a soglia
        durata = definizione["durata_suggerita_s"] or rules.TURNO_SECONDI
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
            SI.combina(db, p, c.presente_id, c.in_arrivo_id, c.risultato_id, durata_s=durata, valore=c.valore)
        except SI.IstanzaNonValida as ex:
            raise decisioni.DecisioneNonValida(str(ex)) from None
        return {**chi, "applicato_id": c.risultato_id, "durata_s": durata}
    before = copy.deepcopy(s.state)
    state = copy.deepcopy(s.state)
    pull(db, state)
    try:
        E.combina(state, cid, c.presente_id, c.in_arrivo_id, c.risultato_id, durata_s=durata, valore=c.valore)
    except E.EngineError as ex:
        raise decisioni.DecisioneNonValida(str(ex)) from None
    _salva(db, s, state, before)  # il risultato può a sua volta combinarsi con altro: nasce un'altra richiesta
    return {**chi, "scontro_id": s.id, "combattente_id": cid, "applicato_id": c.risultato_id, "durata_s": durata}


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
        e = db.get(ForgeEntry, data.encounter_id)
        if e is None or e.kind != "encounters":
            raise HTTPException(404, "Incontro non trovato.")
        if e.closed:
            raise HTTPException(409, "Incontro già chiuso.")
        combattenti += creature_combatants((e.data or {}).get("creatures") or [], e.id, esemplare=nasce)
        name = name or e.name
        if not pg_ids:
            pg_ids = [int(x) for x in (e.data or {}).get("party") or [] if str(x).isdigit()]
    if data.creature:
        combattenti += creature_combatants([c.model_dump() for c in data.creature], "manuale", len(combattenti),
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
    p = _engine(E.preview, state, {"attore": data.attore, "abilita": data.abilita, "bersagli": data.bersagli,
                                   "forza": user.role == "master"})
    # le righe che nominano uno status nascosto le legge solo il Master (D53), anche in anteprima
    return {**p, "eventi": E.per_chi(p.get("eventi") or [], user.role == "master")}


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
    res = _engine(E.act, state, {"attore": data.attore, "abilita": data.abilita, "bersagli": data.bersagli,
                                 "forza": data.forza}, _rng(), data.tiri)
    _commit(db, s, state, before, user.id)
    return out(s, user, db, _result(res))


def _result(res: dict) -> dict:
    return {"esito": res.get("esito"), "eventi": res.get("eventi") or [], "passi": res.get("passi") or [],
            "tiri": res.get("tiri_usati") or {}, "finestra": res.get("finestra")}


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
    react = {"attore": data.attore, "abilita": data.abilita, "bersagli": data.bersagli} if data.attore else None
    res = _engine(E.react, state, data.finestra, react, _rng(), data.tiri)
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
    rows = [c.model_dump() for c in data.creature]
    if data.encounter_id is not None:
        e = db.get(ForgeEntry, data.encounter_id)
        if e is None or e.kind != "encounters":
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
    s.history = hist
    flag_modified(s, "history")
    s.state = tidy(state)
    flag_modified(s, "state")
    db.commit()
    db.refresh(s)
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
    E.fine_scontro(state)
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
    encs = db.scalars(select(ForgeEntry).where(ForgeEntry.kind == "encounters").order_by(ForgeEntry.id.desc()))
    chars = db.scalars(select(Character).order_by(Character.id))
    return {
        "encounters": [{"id": e.id, "name": e.name, "summary": e.summary, "party": (e.data or {}).get("party") or [],
                        "creatures": sum(int(rules.num(c.get("count")) or 1) for c in (e.data or {}).get("creatures") or [])}
                       for e in encs if not e.closed],
        "characters": [{"id": c.id, "name": c.name, "level": c.level, "classe": c.classe,
                        "abilities": len([a for a in abilities_of(c) if not a.get("testo")]),
                        "status": [{k: x[k] for k in ("id", "nome", "polarita", "durata_s", "turni", "stack", "visibile")}
                                   for x in SI.di(db, c, nascosti=True)]} for c in chars],
    }

