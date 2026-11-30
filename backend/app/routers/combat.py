"""La plancia di combattimento di un PG: danno, cura, spese, fine turno, nuovo scontro, morte.

Dal passo 6c-2 la plancia non ha più un suo elenco di «effetti» (D52): ciò che un personaggio ha addosso sono gli
status (app/status_istanze.py), gli stessi di uno scontro. Uno scudo è lo status con il flag `scudo` e assorbe il
danno dato a mano; un danno o una cura a turno agiscono quando passa il tempo (D48), quindi anche alla «Fine turno»;
uno status si applica dal catalogo (`/api/status/portatori/pg/{id}`, solo Master).
"""
import copy
import logging

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from .. import ricariche, risorse, rules, tempo
from .. import status_istanze as SI
from ..auth import current_user
from ..db import get_db
from ..models import User
from ..schemas import CombatActionIn, DeathIn
from ..serialize import maxes_of, resources_of, rules_input
from .characters import get_char, save, set_json, tidy

router = APIRouter(prefix="/api/characters/{char_id}", tags=["combat"])
log = logging.getLogger("statisfy.combat")

n = rules.fmt_n
res = rules.fmt_res  # il valore attuale di una risorsa si mostra per difetto (D54)


def _state(c):
    combat = {"position": "Mischia", "turn": 1, "cooldowns": [], "log": [], **copy.deepcopy(c.combat or {})}
    return combat, resources_of(rules_input(c))


def _store(c, combat, resources, clear_death=True):
    set_json(c, "combat", tidy(combat))
    risorse.scrivi(c, resources, rules_input(c))
    if clear_death:
        c.death = None  # l'esito della morte resta visibile solo fino all'azione successiva


def _risorsa(db: Session, c, data: CombatActionIn, ri: dict) -> tuple[str, dict]:
    """La risorsa di «spendi» o «ripristina»: per id, oppure dal codice scritto nel tipo (forma di prima).
    Ritorna (verbo, risorsa posseduta)."""
    verbo, _, codice = data.type.partition("_")
    if codice:
        d = risorse.per_codice(db, codice)
        if d is None:
            raise HTTPException(422, f"Risorsa sconosciuta: {codice.upper()}.")
    else:
        d = next((x for x in risorse.definizioni(db) if x["id"] == data.risorsa_id), None)
        if d is None:
            raise HTTPException(422, "Indica la risorsa (risorsa_id).")
    sua = next((x for x in ri["risorse"] if x["id"] == d["id"]), None)
    if sua is None:
        raise HTTPException(422, f"{c.name} non possiede la risorsa {d['codice']}.")
    return verbo, sua


@router.post("/combat/action")
def combat_action(char_id: int, data: CombatActionIn, user: User = Depends(current_user),
                  db: Session = Depends(get_db)):
    c = get_char(char_id, user, db)
    combat, r = _state(c)
    ri = rules_input(c)
    mx = maxes_of(ri)
    amt = data.amount
    if data.type == "damage":
        # Il danno consuma prima gli scudi: sono status addosso al personaggio (flag `scudo`, D52)
        resto, scudi = SI.assorbi(db, c, amt)
        for x in scudi:
            chi = "Uno scudo" if x["nascosto"] else x["nome"]  # il registro lo legge anche il giocatore (D53)
            rules.add_log(combat, f"{chi} assorbe {n(x['assorbito'])} danni" + (" e si dissolve." if x["finito"] else "."))
        rules.apply_damage(r, combat, resto)
    elif data.type == "heal":
        cur = rules.num(r.get("hp"))
        gain = max(0, min(amt, mx["hp"] - cur))
        r["hp"] = min(mx["hp"], cur + amt) if cur < mx["hp"] else cur
        rules.add_log(combat, f"Cura: +{n(gain)} HP. HP {res(r['hp'])}.")
    else:
        verbo, sua = _risorsa(db, c, data, ri)
        k, L = sua["code"], sua["codice"]
        cur = rules.num(r.get(k, mx[k]))
        if verbo == "restore":
            r[k] = max(cur, min(mx[k], cur + amt))
            _store(c, combat, r)
            return save(db, c, user)
        if cur < amt:  # il confronto è sul valore esatto; ciò che si mostra è per difetto (D54)
            raise HTTPException(422, f"{L} insufficienti: servono {n(amt)}, disponibili {res(cur)}.")
        r[k] = cur - amt
        rules.add_log(combat, f"Spesi {n(amt)} {L}. {L} {res(r[k])}.")
    _store(c, combat, r)
    return save(db, c, user)


def _righe_status(esito: dict) -> list[str]:
    """Ciò che gli status addosso hanno fatto in questo turno, per il registro della plancia (che legge anche il
    giocatore): gli HP tolti o dati da ogni danno o cura a turno (D48), «a terra», gli status terminati. Uno status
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
        righe.append("HP a zero: il personaggio è a terra.")
    finiti = [x["nome"] for x in esito.get("scaduti") or [] if not x.get("nascosto")]
    if finiti:
        righe.append(f"Status terminati: {', '.join(finiti)}.")
    # D214, pacchetto F: ciò che hanno fatto gli inneschi delle passive, nella forma che legge il giocatore
    righe += list(esito.get("registro_pubblico") or [])
    return righe


@router.post("/combat/end-turn")
def combat_end_turn(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = get_char(char_id, user, db)
    # Il turno sulla scheda è tempo che passa (D15): i secondi di un turno, nel contesto del turno di scontro.
    # Risorse, status (durate, danni e cure a turno: D48) e ricariche reagiscono lì (app/tempo.py).
    ctx = risorse.contesto_turno(db)
    if ctx is not None:
        try:
            esito = tempo.avanza_tempo(db, [c], rules.TURNO_SECONDI, ctx)[0]
        except tempo.TempoNonValido as e:
            raise HTTPException(422, str(e)) from None
        pronte = (esito.get("ricariche") or {}).get("pronte") or []
    else:  # nessun contesto del turno: nulla si rigenera, ma il turno passa lo stesso per le ricariche
        esito = {}
        cd = copy.deepcopy(c.combat or {})
        pronte = ricariche.passa(db, c, rules.TURNO_SECONDI) + rules.passa_ricariche(cd, rules.TURNO_SECONDI)
        set_json(c, "combat", cd)
    combat, _ = _state(c)
    regen = esito.get("rigenerazione") or {}
    ri = rules_input(c)
    r = resources_of(ri)
    rules.end_turn(r, combat, maxes_of(ri), regen, pronte, _righe_status(esito.get("durata_status") or {}))
    _store(c, combat, r)
    return save(db, c, user)


@router.delete("/combat/effects/{index}")
def combat_remove_effect(char_id: int, index: int, name: str | None = Query(None, max_length=200),
                         user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Toglie uno degli «effetti» scritti a mano prima del passo 6c-2 (D52). Non se ne creano più e non agiscono più:
    restano elencati sulla plancia finché qualcuno non li toglie da qui. Uno status si applica dal catalogo
    (`POST /api/status/portatori/pg/{id}`)."""
    c = get_char(char_id, user, db)
    combat, r = _state(c)
    effetti = list(combat.get("effects") or [])
    if not (0 <= index < len(effetti)):
        raise HTTPException(404, "Effetto non trovato.")
    # Con `name` il client dice quale effetto vede in quella posizione: se un'altra sessione ha cambiato la lista, 409
    if name is not None and effetti[index].get("name") != name:
        raise HTTPException(409, "Gli effetti sono cambiati in un'altra sessione: ricarica e riprova.")
    e = effetti.pop(index)
    combat["effects"] = effetti
    if not effetti:
        combat.pop("effects")
    rules.add_log(combat, f"Effetto rimosso: {e.get('name', '')}.")
    _store(c, combat, r)
    return save(db, c, user)


@router.post("/combat/reset")
def combat_reset(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """«Nuovo scontro»: turno 1, ricariche a turni e registro svuotati. Gli status non si toccano (D50): vivono sul
    personaggio e scadono con il tempo. Nemmeno le ricariche lunghe (D73): le consuma solo il tempo di gioco."""
    c = get_char(char_id, user, db)
    combat, r = _state(c)
    combat.update({"turn": 1, "cooldowns": [], "log": []})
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


@router.post("/death")
def death(char_id: int, data: DeathIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = get_char(char_id, user, db)
    combat, r = _state(c)
    from_level, from_exp = c.level, rules.num(c.exp_pct)
    p = rules.death_penalty(from_level, from_exp, data.hubris)
    if not p["protected"]:
        c.level = p["level"]
        c.exp_pct = p["exp_pct"]
    # D50: chi muore perde gli status che ha addosso, tranne quelli che persistono alla morte; poi, se il livello non
    # è protetto, riceve i due status della morte. «Nuovo scontro» invece non tocca gli status.
    persi = SI.alla_morte(db, c)
    applicati = [] if p["protected"] else _status_della_morte(db, c, user)
    # I massimi si leggono **dopo**: gli status persi e la penalità appena ricevuta cambiano le statistiche (passo 8),
    # e chi rinasce indebolito rinasce con i massimi di adesso
    db.flush()
    mx = maxes_of(rules_input(c))
    if data.respawn == "checkpoint":
        r = {k: rules.js_round(mx[k] / 2) for k in mx}
        parts = " · ".join(f"{rules.resource_label(k)} {n(r[k])}" for k in r)
        res_line = f"Rinascita al checkpoint: {parts} (50%)."
    else:
        r = {**rules.clamp_resources(r, mx), "hp": 1}  # le altre risorse restano come sono (entro il massimo)
        res_line = "Rinascita sul posto: 1 HP."
    combat.update({"turn": 1, "cooldowns": [], "log": []})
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
