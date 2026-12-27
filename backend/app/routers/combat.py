"""La plancia di combattimento di un PG: fine turno, nuovo scontro, morte.

D225: la plancia non dà danni, cure e spese a mano. Un colpo è un'abilità (il gesto unico, D224: routers/gesto.py e
routers/ability_use.py), un numero deciso al tavolo è una rettifica del Master (routers/rettifiche.py). Ciò che un
personaggio ha addosso sono gli status (app/status_istanze.py), gli stessi di uno scontro; un danno o una cura a turno
agiscono quando passa il tempo (D48), quindi anche alla «Fine turno». Gli «effetti» scritti a mano prima del passo
6c-2 non ci sono più (revisione 0058).
"""
import copy
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import ricariche, risorse, rules, tempo
from .. import libro_aperto as LA
from .. import status_istanze as SI
from .. import studio_al_tavolo as SAT
from .. import pg_abilita as PA
from .. import risposte as RISP
from ..accesso import pg_visibile
from ..auth import current_user, require_master
from ..db import get_db
from ..models import User
from ..schemas import DeathIn
from ..serialize import maxes_of, resources_of, rules_input
from .characters import save, set_json, tidy

router = APIRouter(prefix="/api/characters/{char_id}", tags=["combat"])
log = logging.getLogger("statisfy.combat")

n = rules.fmt_n


def _state(c):
    combat = {"position": "Mischia", "turn": 1, "log": [], **copy.deepcopy(c.combat or {})}
    return combat, resources_of(rules_input(c))


def _store(c, combat, resources, clear_death=True):
    set_json(c, "combat", tidy(combat))
    risorse.scrivi(c, resources, rules_input(c))
    if clear_death:
        c.death = None  # l'esito della morte resta visibile solo fino all'azione successiva


def _righe_status(esito: dict) -> list[str]:
    """Ciò che gli status addosso hanno fatto in questo turno, per il registro della plancia (che legge anche il
    giocatore): gli HP tolti o dati da ogni danno o cura a turno (D48), «inerme», gli status terminati. Uno status
    nascosto non viene nominato (D53): i suoi HP compaiono senza il nome, la sua fine non si scrive."""
    righe = []
    altro = 0.0
    for t in esito.get("scatti") or []:
        if not t["hp"]:
            continue
        if t["nascosto"]:
            altro += t["hp"]
        else:
            righe.append(f"{t['nome']}: {rules.fmt_delta(t['hp'])} HP.")
    if altro:
        righe.append(f"{rules.fmt_delta(altro)} HP.")
    if esito.get("a_terra"):
        righe.append("HP a zero: il personaggio è inerme.")
    finiti = [x["nome"] for x in esito.get("scaduti") or [] if not x.get("nascosto")]
    if finiti:
        righe.append(f"Status terminati: {', '.join(finiti)}.")
    # D214, pacchetto F: ciò che hanno fatto gli inneschi delle passive, nella forma che legge il giocatore
    righe += list(esito.get("registro_pubblico") or [])
    return righe


def _occupato(db: Session, user: User, c) -> bool:
    """D531, D532: chi combatte nello scontro aperto non agisce dalla plancia, salvo il Master o chi ha una capacità
    che lo fa essere in più luoghi (il flag `ubiquita` su un'abilità che possiede)."""
    return (user.role != "master" and SI.in_scontro(SI.scontro_attivo(db), c) is not None
            and not PA.ha_flag(db, c, "ubiquita"))


@router.post("/combat/end-turn", responses=RISP.forma(RISP.Character))
def combat_end_turn(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = pg_visibile(db, user, char_id)
    if _occupato(db, user, c):
        raise HTTPException(409, f"{c.name} è in uno scontro: il turno lo fa passare lo scontro.")
    # Il turno sulla scheda è tempo che passa (D15): i secondi di un turno, nel contesto del turno di scontro.
    # Risorse, status (durate, danni e cure a turno: D48) e ricariche reagiscono lì (app/tempo.py).
    ctx = risorse.contesto_turno(db)
    if ctx is not None:
        try:
            # D469: il turno della plancia sta nel round che conta l'orologio del tavolo: il presente non si muove
            esito = tempo.avanza_tempo(db, [c], rules.turno_secondi(), ctx, muove_presente=False)[0]
        except tempo.TempoNonValido as e:
            raise HTTPException(422, str(e)) from None
        pronte = (esito.get("ricariche") or {}).get("pronte") or []
    else:  # nessun contesto del turno: nulla si rigenera, ma il turno passa lo stesso per le ricariche
        esito = {}
        pronte = ricariche.passa(db, c, rules.turno_secondi())
    combat, _ = _state(c)
    regen = esito.get("rigenerazione") or {}
    ri = rules_input(c)
    r = resources_of(ri)
    rules.end_turn(r, combat, maxes_of(ri), regen, pronte, _righe_status(esito.get("durata_status") or {}))
    _store(c, combat, r)
    return save(db, c, user)


@router.post("/combat/reset", responses=RISP.forma(RISP.Character))
def combat_reset(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """«Nuovo scontro»: turno 1, ricariche a turni e registro svuotati. Gli status non si toccano (D50): vivono sul
    personaggio e scadono con il tempo. Nemmeno le ricariche lunghe (D73): le consuma solo il tempo di gioco."""
    c = pg_visibile(db, user, char_id)
    if _occupato(db, user, c):
        raise HTTPException(409, f"{c.name} è in uno scontro: le ricariche le consuma lo scontro.")
    combat, r = _state(c)
    combat.update({"turn": 1, "log": []})
    ricariche.azzera_turni(db, c)
    _store(c, combat, r)
    return save(db, c, user)


def _status_della_morte(db: Session, c, user: User) -> list[dict]:
    """D50: il malus e il bonus della morte sono due status del catalogo, trovati dal flag (`malus_morte`,
    `bonus_morte`) e applicati per la durata che la loro definizione suggerisce. Sui numeri agiscono con i loro
    modificatori (passo 8, app/modificatori.py): il malus toglie il 10% a ogni statistica per ogni stack, il bonus
    aggiunge 50 al Bonus EXP. Ritorna ciò che è stato applicato: [{flag, id, nome, descrizione, polarita,
    durata_s, stack}].
    **Morire di nuovo (D57)**: chi ha già addosso il malus lo riceve un'altra volta e gli stack si sommano (due morti
    in un'ora = due stack, −20%); la durata torna quella piena per tutti gli stack, come per ogni status che si somma.
    Lo decide la definizione (il malus non ha un limite di stack): qui non c'è nessuna regola in più. Il bonus ha un
    solo stack e si rinnova soltanto. `stack` = quanti ne ha addosso dopo questa morte.
    L'origine scritta sull'istanza è `sistema` (D55): li applica il programma, chiunque abbia segnato la morte."""
    out = []
    for flag in ("malus_morte", "bonus_morte"):
        d = SI.di_base(db, flag)
        if d is None:
            log.warning("Nel catalogo manca lo status con il flag «%s»: la morte non lo applica.", flag)
            continue
        try:
            esito = SI.applica_con_regole(db, c, d["id"], durata_s=d["durata_suggerita_s"], applicata_da=user.id,
                                          veicolo="sistema")
        except SI.IstanzaNonValida as e:  # archiviato dal Master: non si applica più
            log.warning("La morte non applica «%s»: %s", d["nome"], e)
            continue
        addosso = next((x for x in esito["status"] if x["status_id"] == d["id"]), None)
        out.append({"flag": flag, "id": d["id"], "nome": d["nome"], "descrizione": d["descrizione"] or "",
                    "polarita": d["polarita"], "durata_s": addosso["durata_s"] if addosso else d["durata_suggerita_s"],
                    "stack": addosso["stack"] if addosso else 1})
    return out


def _testo(st: dict | None) -> str:
    """«−10% a tutte le statistiche per 1 ora»: la descrizione dello status e la sua durata, in una frase. Se ne ha
    addosso più di uno stack lo dice (D57): «−10% a tutte le statistiche (×2) per 1 ora»."""
    if st is None:
        return ""
    testo = (st["descrizione"] or st["nome"]).strip().rstrip(".")
    if st.get("stack", 1) > 1:
        testo += f" (×{st['stack']})"
    return testo + (f" per {rules.durata_testo(st['durata_s'])}" if st["durata_s"] else "")


@router.post("/death", responses=RISP.forma(RISP.Character))
def death(char_id: int, data: DeathIn, user: User = Depends(require_master), db: Session = Depends(get_db)):
    """La morte di un PG: la segna il Master (D531)."""
    c = pg_visibile(db, user, char_id)
    combat, r = _state(c)
    from_level, from_exp = c.level, rules.num(c.exp_pct)
    p = rules.death_penalty(from_level, from_exp, data.hubris)
    if not p["protected"]:
        c.level = p["level"]
        c.exp_pct = p["exp_pct"]
    # D50: chi muore perde gli status che ha addosso, tranne quelli che persistono alla morte; poi, se il livello non
    # è protetto, riceve i due status della morte. «Nuovo scontro» invece non tocca gli status.
    if LA.riga(db, c.portatore_id) is not None:  # D719: chi muore non studia più
        SAT.chiudi(db, c, forza=True)
    persi = SI.alla_morte(db, c)
    applicati = [] if p["protected"] else _status_della_morte(db, c, user)
    # I massimi si leggono **dopo**: gli status persi e la penalità appena ricevuta cambiano le statistiche (passo 8),
    # e chi rinasce indebolito rinasce con i massimi di adesso
    db.flush()
    mx = maxes_of(rules_input(c))
    if data.respawn == "checkpoint":
        quota = rules.regola("morte_rinascita_checkpoint")  # D528: in % del massimo
        r = {k: rules.js_round(mx[k] * quota / 100) for k in mx}
        parts = " · ".join(f"{rules.resource_label(k)} {n(r[k])}" for k in r)
        res_line = f"Rinascita al checkpoint: {parts} ({n(quota)}%)."
    else:
        hp = max(1, rules.clean(min(rules.regola("morte_rinascita_sul_posto"), mx.get("hp", 1))))  # D528
        r = {**rules.clamp_resources(r, mx), "hp": hp}  # le altre risorse restano come sono (entro il massimo)
        res_line = f"Rinascita sul posto: {n(hp)} HP."
    combat.update({"turn": 1, "log": []})
    ricariche.azzera_turni(db, c)  # le ricariche lunghe restano (D73)
    visti = [x["nome"] for x in persi if not x["nascosto"]]  # il registro lo legge anche il giocatore (D53)
    if p["protected"]:
        rules.add_log(combat, f"Morte: livello {n(from_level)} protetto, nessuna perdita di livello.")
        outcome = {"lost": 0, "malus": "", "bonus": "", "protected": True, "status": [], "persi": visti}
    else:
        hub = " (Hubris)" if data.hubris else ""
        rules.add_log(combat, f"Morte{hub}: livello {n(from_level)} · {n(from_exp)}% → "
                              f"{n(c.level)} · {n(c.exp_pct)}%.")
        per_flag = {s["flag"]: s for s in applicati}
        # `malus` e `bonus` sono il testo di sempre, ora ricavato dai due status; `status` li elenca per intero
        outcome = {"lost": p["lost"], "malus": _testo(per_flag.get("malus_morte")),
                   "bonus": _testo(per_flag.get("bonus_morte")), "protected": False,
                   "status": [{k: v for k, v in s.items() if k != "flag"} for s in applicati], "persi": visti}
    if visti:
        rules.add_log(combat, f"Status persi con la morte: {', '.join(visti)}.")
    if applicati:
        rules.add_log(combat, "Status ricevuti: " + ", ".join(
            s["nome"] + (f" ×{s['stack']}" if s["stack"] > 1 else "")
            + (f" ({rules.durata_testo(s['durata_s'])})" if s["durata_s"] else "") for s in applicati) + ".")
    rules.add_log(combat, res_line)
    _store(c, combat, r, clear_death=False)
    c.death = outcome
    return save(db, c, user)
