"""«Usa abilità» dalla plancia di combattimento, senza aprire uno scontro.

Il motore (`engine.py`) calcola su uno stato temporaneo con due combattenti (chi usa l'abilità e il bersaglio);
poi il risultato si applica alle schede:
  - chi usa: risorse spese, ricarica dell'abilità (app/ricariche.py: una per abilità, non per istanza, D86), status
    su di sé;
  - bersaglio PG: vita e status;
  - bersaglio creatura dell'incontro in corso (Forgia): vita della riga dell'incontro;
  - bersaglio «a voce»: niente da applicare, il risultato va nel registro.
Un giocatore usa solo le abilità dei suoi PG e non può danneggiare un altro PG.

**Un solo elenco di status (D52).** Gli status che l'abilità applica finiscono addosso ai PG con la stessa operazione
degli scontri: prima del calcolo lo stato temporaneo riceve gli status che chi usa e il bersaglio PG hanno già
(`status_istanze.carica`), dopo le differenze tornano sulle righe con applica, rimuovi e modifica
(`status_istanze.salva`). Quindi anche qui valgono le regole di uno scontro: gli stack si sommano, uno Scudo addosso
al bersaglio assorbe, chi è stordito non agisce, una combinazione riconosciuta apre la richiesta al Master. La
plancia non ha più un suo elenco di «effetti».

**Solo le abilità del catalogo (D59, passo 7c).** Si usa un'istanza (`pg_abilita`) del PG, indicata con il suo id;
le abilità scritte sulla scheda non sono offerte e non c'è modo di indicarle. Il giocatore sceglie il paradigma
(`nodi`, D10); l'overcast si calcola qui, al lancio (D30); ogni uso si registra in `uso_abilita`. La ricarica nella
lista del pannello porta l'id dell'istanza: il nome accanto serve solo a mostrarla.
"""
from __future__ import annotations

import copy
import random
import re
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from .. import engine as E
from .. import pg_abilita as PA
from .. import libreria_forgia, ricariche, risorse, rules, status
from .. import status_istanze as SI
from .. import uso as USO
from .. import tipi_danno as TD
from ..auth import current_user
from ..db import get_db
from ..models import Character, User
from .characters import get_char, save, set_json, tidy
from ..serialize import rules_input
from .scontri import creature_combatants, pg_combatant, resource_values, uso_azione

router = APIRouter(prefix="/api/characters/{char_id}/abilita", tags=["abilita"])

SELF = "io"
TARGET = "bersaglio"


class TargetIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["nessuno", "pg", "creatura", "voce"] = "nessuno"
    id: int | None = None  # pg: id del PG; creatura: id dell'incontro della Forgia
    index: int | None = Field(None, ge=0, le=200)  # creatura: riga dell'incontro
    nome: str = Field("Bersaglio", max_length=60)  # voce
    difesa: float = Field(0, ge=0, le=1e9, allow_inf_nan=False)
    resistenza: float = Field(0, ge=0, le=100, allow_inf_nan=False)  # % a tutti i danni non puri


class UseIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    istanza_id: int  # l'abilità del catalogo che il PG conosce (`pg_abilita.id`)
    nodi: list[int] = Field(default_factory=list, max_length=USO.MAX_NODI)  # il paradigma (D10); vuoto = predefinito
    bersaglio: TargetIn = Field(default_factory=TargetIn)
    tiri: dict[str, float] = Field(default_factory=dict, max_length=200)


def _target(db: Session, user: User, c: Character, t: TargetIn) -> tuple[dict | None, object]:
    """Combattente bersaglio (id TARGET) e la cosa a cui riapplicare il risultato."""
    if t.tipo == "nessuno":
        return None, None
    if t.tipo == "pg":
        if t.id is None:
            raise HTTPException(422, "Scegli il personaggio.")
        if t.id == c.id:
            return None, None  # su di sé: il motore usa chi lancia
        other = db.get(Character, t.id)
        if other is None:
            raise HTTPException(404, "Personaggio non trovato.")
        cb = pg_combatant(other)
        cb.update({"id": TARGET})
        return cb, other
    if t.tipo == "creatura":
        e = libreria_forgia.voce(db, t.id, "encounters")
        if e is None:
            raise HTTPException(404, "Incontro non trovato.")
        rows = (e.data or {}).get("creatures") or []
        if t.index is None or not 0 <= t.index < len(rows):
            raise HTTPException(422, "Creatura non valida.")
        row = dict(rows[t.index], count=1)
        cb = creature_combatants([row], e.id)[0]
        count = int(rules.num(rows[t.index].get("count")) or 1)
        live = dict((e.data or {}).get("live") or {})
        hp_all = list(live.get("hp") or [])
        mx = rules.num(cb["hp_max"]) * count
        cur = rules.num(hp_all[t.index]) if t.index < len(hp_all) else mx
        cb.update({"id": TARGET, "nome": str(rows[t.index].get("name") or "Creatura"), "hp": cur, "hp_max": mx,
                   "vivo": cur > 0})
        return cb, (e, t.index)
    # a voce: bersaglio immaginario con vita alta (non muore), difesa e resistenza indicate
    cb = E.combatant(TARGET, t.nome.strip() or "Bersaglio", "nemici", 1e9,
                     stat_vals={"evasione": 0, "difesa": t.difesa, "difesaMag": 0},
                     # resistenza a ogni tipo di danno del catalogo tranne il puro, per riferimento (D41)
                     resistenze={k: t.resistenza for k in TD.tutti(status.tipi_danno(db), senza_puro=True)}
                     if t.resistenza else None)
    return cb, None


def _ricariche(db: Session, c: Character, me: dict) -> None:
    """Mette sul combattente le ricariche in corso delle abilità del catalogo, per chiave d'uso del motore: quelle a
    turni (`cooldown`: {chiave: turni}), quelle lunghe, in tempo di gioco (`ricarica_lunga`: {chiave: secondi}, D73)
    e gli usi già fatti da quando sono partite (`usi_ricarica`, D96). Sono righe per abilità, non per istanza (D86,
    app/ricariche.py): la chiave è la stessa per tutte le istanze. Un promemoria scritto a mano sulla plancia non
    blocca nulla."""
    a_turni, lunghe, usi = ricariche.per_motore(db, c)
    me["cooldown"] = {USO.chiave_uso(a): t for a, t in a_turni.items()}
    me["ricarica_lunga"] = {USO.chiave_uso(a): s for a, s in lunghe.items()}
    me["usi_ricarica"] = {USO.chiave_uso(a): n for a, n in usi.items()}


def stato_temporaneo(db: Session, user: User, c: Character, bersaglio: TargetIn) -> tuple[dict, dict, object, dict | None]:
    """Lo stato temporaneo con chi usa (id SELF) e il bersaglio (id TARGET), con le ricariche e gli status che hanno
    addosso adesso (D52). Lo usano anche gli oggetti (routers/oggetti_pg.py, D166). Ritorna (stato, chi usa,
    a che cosa riapplicare il risultato, bersaglio)."""
    me = pg_combatant(c)
    me["id"] = SELF
    _ricariche(db, c, me)
    tgt, ref = _target(db, user, c, bersaglio)
    if tgt is not None:
        hostile_side = bersaglio.tipo != "pg"
        tgt["lato"] = "nemici" if hostile_side else "alleati"
    st = E.new_state([me] + ([tgt] if tgt else []), risorse.codici(db), status.per_scontro(db))
    st["ordine"] = [SELF] + ([TARGET] if tgt else [])
    SI.carica(db, st)  # gli status che i PG hanno addosso adesso valgono anche qui (D52)
    return st, me, ref, tgt


def _state(db: Session, user: User, c: Character, data: UseIn) -> tuple[dict, dict, object, dict | None, object, dict]:
    r = PA.istanza(db, data.istanza_id)
    if r is None or r.pg_id != c.id:
        raise HTTPException(404, f"{c.name} non conosce questa abilità.")
    try:
        par = USO.paradigma(db, c, r, data.nodi)
    except USO.UsoNonValido as ex:
        raise HTTPException(422, str(ex)) from None
    r = PA.nodo_di(db, r)  # D100: un percorso fuso si usa come il suo nodo
    par["_uso"] = uso_azione(db, c, par)  # con i bonus alla scheda dei nodi in uso (D100)
    st, me, ref, tgt = stato_temporaneo(db, user, c, data.bersaglio)
    if E.ability(me, USO.chiave(r.id)) is None:
        raise HTTPException(422, "Questa abilità non ha una meccanica: non c'è nulla da calcolare.")
    return st, me, ref, tgt, r, par


def _azione(st: dict, r, par: dict) -> dict:
    return {"attore": SELF, "abilita": USO.chiave(r.id), "bersagli": _chosen(st), "forza": True,
            "uso": par.get("_uso") or USO.per_azione(par)}


def _chosen(st: dict) -> list[str]:
    return [TARGET] if TARGET in st["combattenti"] else [SELF]


@router.get("")
def list_abilities(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Abilità usabili dal pannello: solo quelle del catalogo che il PG conosce e che hanno una meccanica (D59).
    Di ognuna: `istanza_id` (con cui la si usa), nome, tipo, costi, ricarica, bersaglio tipico e `paradigma`, gli
    alberi fra cui scegliere il nodo (D10). La ricarica è dell'abilità (D86): tutte le sue istanze mostrano la stessa.
    `usi_per_ricarica` = quante volte si usa per ricarica (1, salvo un modificatore che lo dichiari), `usi_fatti` =
    quante ne ha già usate nella ricarica che sta scorrendo, `usi_disponibili` = quante ne restano adesso (D96: la
    ricarica parte dal primo uso, e finché restano usi l'abilità si usa anche mentre scorre)."""
    c = get_char(char_id, user, db)
    me = pg_combatant(c)
    _ricariche(db, c, me)
    st = E.new_state([me], risorse.codici(db), status.per_scontro(db))
    SI.carica(db, st)  # gli status addosso possono cambiare gli usi per ricarica (D86)
    # il conto degli usi lo fa il motore (`usi_per_ricarica`, `usi_disponibili` di ogni abilità con una ricarica)
    pub = E.public(st)["combattenti"][me["id"]]["abilita"]
    cds, lunghe = me["cooldown"], me["ricarica_lunga"]

    def usi(a: dict) -> dict:
        per = a.get("usi_per_ricarica", 1)
        restano = a.get("usi_disponibili", per)
        return {"usi_per_ricarica": per, "usi_fatti": per - restano, "usi_disponibili": restano}
    # Bersagli possibili: i PG del gruppo e le creature dell'incontro in corso (Forgia, «Avvia»)
    pcs = [{"id": x.id, "nome": x.name} for x in db.scalars(select(Character).order_by(Character.id))]
    creature = []
    for e in libreria_forgia.voci(db, "encounters"):
        live = (e.data or {}).get("live") or {}
        if not live.get("active") or e.closed:
            continue
        rows = (e.data or {}).get("creatures") or []
        hp = list(live.get("hp") or [])
        for i, row in enumerate(rows):
            mx = rules.num(row.get("hp")) * (int(rules.num(row.get("count"))) or 1)
            cur = rules.num(hp[i]) if i < len(hp) else mx
            creature.append({"encounter_id": e.id, "index": i, "nome": str(row.get("name") or "Creatura"),
                             "count": int(rules.num(row.get("count")) or 1), "hp": rules.clean(cur), "max": rules.clean(mx)})
    # `ricarica` = i turni che mancano; `ricarica_secondi` = il tempo di gioco che manca a una ricarica lunga (D73)
    return {"abilita": [{**a, "ricarica": cds.get(a["uso"], 0), "ricarica_secondi": lunghe.get(a["uso"], 0), **usi(a)}
                        for a in pub if a["tipo"] != "passiva" and a.get("istanza_id") is not None],
            "bersagli": {"pg": pcs, "creature": creature}}


@router.post("/{istanza_id}/riapprendi", status_code=201)
def riapprendi(char_id: int, istanza_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """**Torna ai fondamentali** (D62): il giocatore (per il suo PG) o il Master fa nascere una **nuova istanza**
    della stessa abilità, al grado I, accanto a quella indicata. Quella di prima resta com'è, con ciò che ha
    prodotto. Nessun limite, nessuna penalità, nessuna approvazione: ramo e passiva nasceranno alla chiusura della
    nuova istanza, dal suo storico d'uso. Ritorna la scheda e l'id dell'istanza nata."""
    c = get_char(char_id, user, db)
    r = PA.istanza(db, istanza_id)
    if r is None or r.pg_id != c.id:
        raise HTTPException(404, f"{c.name} non conosce questa abilità.")
    try:
        nuova = PA.riapprendi(db, r)
    except PA.IstanzaNonValida as ex:
        raise HTTPException(422, str(ex)) from None
    return {"character": save(db, c, user), "istanza_id": nuova.id}


def anteprima_di(st: dict, azione: dict, c: Character) -> dict:
    """La stima di un'azione sullo stato temporaneo: {stima, passi, richieste, colpire}."""
    try:
        p = E.preview(st, azione)
    except E.EngineError as ex:
        raise HTTPException(422, str(ex)) from None
    hit = next((r["soglia"] for r in p["richieste"] if r["key"].startswith("colpo:")), None)
    names = {SELF: c.name, TARGET: st["combattenti"].get(TARGET, {}).get("nome", "")}
    return {"stima": {names.get(k, k): v for k, v in p["stima"].items()}, "passi": p["passi"],
            "richieste": [x for x in p["richieste"] if not x["key"].startswith("ini:")], "colpire": hit}


@router.post("/anteprima")
def preview(char_id: int, data: UseIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = get_char(char_id, user, db)
    st, _, _, _, r, par = _state(db, user, c, data)
    return {**anteprima_di(st, _azione(st, r, par), c), "paradigma": USO.per_anteprima(par)}


@router.post("")
def use(char_id: int, data: UseIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = get_char(char_id, user, db)
    st, me, ref, tgt, r, par = _state(db, user, c, data)
    res, m, lines = esegui(db, user, c, st, me, ref, tgt, _azione(st, r, par), r.abilita_id, data.bersaglio, data.tiri)

    # Lo storico d'uso (D2): su chi, con quale paradigma, con che esito; l'istanza conta un uso in più
    su = [{"pg_id": ref.id}] if isinstance(ref, Character) else \
        [{"nome": tgt["nome"]}] if tgt is not None else [{"pg_id": c.id}]
    registrato = USO.registra(db, r, par, bersagli=su, esito=" ".join(lines["giocatori"]), usata_da=user.id)
    out = save(db, c, user)
    return {"character": out, "eventi": lines["chi_usa"], "passi": res.get("passi") or [],
            "tiri": res.get("tiri_usati") or {}, "uso": USO.uso_out(db, registrato)}


def esegui(db: Session, user: User, c: Character, st: dict, me: dict, ref, tgt: dict | None, azione: dict,
           abilita_id: int, bersaglio: TargetIn, tiri: dict) -> tuple[dict, dict, dict]:
    """**Esegue l'azione sullo stato temporaneo e ne riporta il risultato sulle schede** (senza confermare): status
    con le tre operazioni (D52), ricarica dell'abilità (D86, D96), risorse e registro di chi usa, vita del bersaglio.
    È la stessa strada per un'abilità che il PG conosce e per l'uso di un suo oggetto (D166). Ritorna (risultato del
    motore, l'abilità nel motore, {giocatori: righe del registro per i giocatori, chi_usa: quelle per chi ha agito})."""
    # D86: quante volte l'abilità si usa per ricarica, con gli status che ha addosso adesso
    per_ricarica = E.usi_per_ricarica(st, me, E.ability(me, azione["abilita"]))
    try:
        res = E.act(st, azione, random.SystemRandom(), tiri, reactions=False)
    except E.EngineError as ex:
        raise HTTPException(422, str(ex)) from None
    after_me = st["combattenti"][SELF]
    after_t = st["combattenti"].get(TARGET)
    if isinstance(ref, Character) and user.role != "master" and ref.owner_id != user.id \
            and rules.num(after_t["hp"]) < rules.num(tgt["hp"]):
        raise HTTPException(403, "Non puoi ferire il personaggio di un altro giocatore.")

    # Status di chi usa e del bersaglio PG: sulle loro righe, con le tre operazioni (D52). Una combinazione
    # riconosciuta diventa una richiesta al Master, come quando uno status arriva in uno scontro (D12).
    SI.salva(db, st, user.id)
    status.proponi_combinazioni(db, None, st)

    # Chi usa: risorse, ricarica (lista del pannello), registro
    combat = {"position": "Mischia", "turn": 1, "cooldowns": [], "log": [], **copy.deepcopy(c.combat or {})}
    m = E.ability(me, azione["abilita"])
    # la ricarica è dell'abilità, non dell'istanza (D86, app/ricariche.py): a turni oppure lunga, in tempo di gioco
    # (D73). Parte al primo uso fatto con tutti gli usi disponibili (D96)
    ricariche.usa(db, c, abilita_id, m["mech"].get("cooldown"), per_ricarica)

    def righe(master: bool) -> list[str]:
        out = [str(ev.get("t")) for ev in E.per_chi(res.get("eventi") or [], master)]
        if bersaglio.tipo == "voce":  # la vita del bersaglio a voce è fittizia: non va nel registro
            out = [re.sub(r"\. HP [\d.]+\.$", ".", x) for x in out]
        return out
    lines = righe(user.role == "master")  # ciò che legge chi ha usato l'abilità
    for line in righe(False):  # il registro del PG lo legge il giocatore: niente che nomini uno status nascosto (D53)
        rules.add_log(combat, line[:200])
    set_json(c, "combat", tidy(combat))
    risorse.scrivi(c, resource_values(after_me), rules_input(c))
    c.death = None

    # Bersaglio: PG (vita; gli status sono già sulle sue righe) o creatura dell'incontro (vita della riga)
    if isinstance(ref, Character) and after_t is not None:
        oc = {"position": "Mischia", "turn": 1, "cooldowns": [], "log": [], **copy.deepcopy(ref.combat or {})}
        rules.add_log(oc, f"{c.name} usa {m['nome']} su {ref.name}.")
        set_json(ref, "combat", tidy(oc))
        risorse.scrivi(ref, {"hp": rules.clean(rules.num(after_t["hp"]))}, rules_input(ref))
    elif isinstance(ref, tuple) and after_t is not None:
        e, i = ref
        data_ = dict(e.data or {})
        live = dict(data_.get("live") or {})
        rows = data_.get("creatures") or []
        hp = list(live.get("hp") or [rules.num(x.get("hp")) * (int(rules.num(x.get("count"))) or 1) for x in rows])
        while len(hp) < len(rows):
            hp.append(rules.num(rows[len(hp)].get("hp")) * (int(rules.num(rows[len(hp)].get("count"))) or 1))
        hp[i] = rules.clean(max(0, round(rules.num(after_t["hp"]))))
        live["hp"] = hp
        data_["live"] = live
        e.data = data_
        flag_modified(e, "data")
    return res, m, {"giocatori": righe(False), "chi_usa": lines}
