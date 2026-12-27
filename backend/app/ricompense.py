"""**La chiusura di uno scontro con l'EXP e il bottino come dati** (D408, revisione 0100).

Alla fine di uno scontro (aperto dall'incontro della Forgia o direttamente) il Master assegna, una volta:
- **l'EXP** ai PG che hanno combattuto, con la regola del canone (Progressione §2, `rules.exp_gain`: i numeri sono
  regole, D26, `regole.exp`): per ogni nemico sconfitto il suo livello contro quello del PG, la rarità × grado³ come
  per gli incontri della Forgia, «intera» a ognuno o «divisa» fra loro. I nemici contati sono quelli inermi (non
  usciti); il Master ne toglie o ne aggiunge e segna gli inermi (la metà). Ogni 100% è un livello, con il level up
  della Forgia (`dai_exp`);
- **il bottino**: oggetti del catalogo (monete comprese, D161) dati ai PG al tavolo (D406). Vengono dalla borsa degli
  esemplari sconfitti (ciò che la specie concede ai suoi esemplari, D407: la pelle, la carne) oppure dal catalogo.

Ogni cosa data è una riga di `ricompensa` (il PG, l'EXP o l'oggetto con la quantità, l'esemplare da cui viene, la
sessione e l'ora di gioco): la lettura della sessione la racconta (app/racconto.py). Uno scontro nato da un incontro
della Forgia ancora aperto chiude anche l'incontro, così l'EXP non si dà due volte; se l'incontro è già chiuso (l'EXP
l'ha data la Forgia) lo scontro dà solo il bottino.

**D506** (tavolo simulato del 7 dicembre, risposte dell'8 dicembre): **catturato o arreso vale come abbattuto, chi
fugge non dà EXP** (la regola `exp_fuggiti_fattore` ha il seme 0). Ogni nemico ha un **esito** (`ESITI`): abbattuto
(inerme), catturato (chi chiude lo scontro privo di sensi, colpito «per stordire»: parte già così), arreso, fuggito
(uscito in piedi), oppure nessuno (ancora in piedi). Il Master lo cambia alla chiusura. Il bottino viene dalle borse
degli abbattuti e dei catturati o arresi.

Nessuna funzione qui fa `commit`.
"""
from __future__ import annotations

import copy
from datetime import datetime, timezone
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import avvisi
from . import libreria_forgia as LF
from . import modificatori, oggetti, registro, regole, risorse, rules, serialize, sessioni, statistiche
from . import status as ST
from . import status_istanze as SI
from .models import Character, CreaturaIstanza, Npc, Oggetto, Ricompensa, Scontro, User

MODI = tuple(rules.EXP_MODES)  # «intera», «divisa»
# D506: come finisce un nemico. Abbattuto e catturato valgono per intero; «arreso», «fuggito» e (D553) «allenamento»
# valgono la parte della loro regola (`rules.FATTORE_ESITO`). Vince il gruppo che ha almeno un nemico in `VINTI`.
ESITI = ("abbattuto", "catturato", "arreso", "fuggito", "allenamento")
VINTI = frozenset(("abbattuto", "catturato", "arreso"))
ESITI_NOMI = {"abbattuto": "Abbattuto", "catturato": "Catturato", "arreso": "Si è arreso", "fuggito": "Fuggito",
              "allenamento": "Allenamento"}


class RicompensaNonValida(ValueError):
    """Una richiesta che non si può soddisfare (422)."""


class GiaAssegnata(RuntimeError):
    """Le ricompense di questo scontro sono già state date (409)."""


def _ora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ---------------------------------------------------------------- D557: il promemoria del talento

def talento_spetta(db: Session, c: Character, combat: dict, livelli: Iterable[int]) -> list[int]:
    """D557, D570: i livelli appena raggiunti a cui spetta un talento, quelli della scala dei talenti, che ne dice la
    rarità. Il talento lo sceglie il Master: il programma glielo ricorda con un avviso, e lo scrive nel registro del
    PG."""
    scala = {r["livello"]: r["rarita"] for r in rules.scala_talenti()}
    spetta = [lv for lv in livelli if lv in scala]
    if spetta:
        quali = ", ".join(f"{rules.fmt_n(lv)}: {scala[lv]}" for lv in spetta)
        rules.add_log(combat, f"Nuovo talento disponibile (livello {quali}) — scelto dal Master in base allo stile di "
                              "gioco.")
        avvisi.avvisa_master(db, f"Talento per {c.name}"[:120],
                             f"{c.name} è salito di livello: gli spett{'a' if len(spetta) == 1 else 'ano'} "
                             + " e ".join(f"un talento {scala[lv]} (livello {rules.fmt_n(lv)})" for lv in spetta)
                             + ", da scegliere in base a come ha giocato.",
                             char_id=c.id)
    return spetta


# ---------------------------------------------------------------- l'EXP data a un PG (anche dalla Forgia)

def dai_exp(db: Session, c: Character, pct: float, intestazione: str | None) -> dict:
    """Il PG riceve `pct` di EXP: ogni 100% è un livello (+1 automatico a ogni statistica per livello, come il level up
    della Forgia), con le righe nel registro della plancia. Senza `intestazione` la riga dell'EXP non si scrive (una preda di
    una routine: la somma la scrive chi chiama), quella del livello sì. Ritorna {pct, prima, dopo, livello, saliti, riga}."""
    old = c.level
    g = rules.gain_exp(c.level, c.exp_pct, pct, regole.exp(db))
    c.exp_pct = g["exp_pct"]
    combat = copy.deepcopy(c.combat or {})
    if intestazione is not None:
        rules.add_log(combat, f"{intestazione}: +{rules.fmt_it(pct)}% EXP.")
    riga = f"{c.name}: +{rules.fmt_it(pct)}% EXP"
    if g["ups"]:
        c.level = g["level"]
        stats = statistiche.righe(c)
        for s in stats:
            s["levelup"] = rules.clean(rules.num(s.get("levelup")) + rules.level_up()["auto_per_level"] * g["ups"])
        statistiche.salva(db, c, stats)
        rules.add_log(combat, f"Level up: livello {old} → {c.level}. +{rules.level_up()['auto_per_level'] * g['ups']} a ogni "
                              f"statistica, +{rules.level_up()['free_per_level'] * g['ups']} punti liberi.")
        talento_spetta(db, c, combat, range(old + 1, c.level + 1))
        riga += f" · LEVEL UP → Lv {c.level}"
        risorse.piene(c)  # D431: si sale con le risorse piene al massimo nuovo
    c.combat = combat
    return {"pct": pct, "livello": c.level, "saliti": g["ups"], "riga": riga}


def registra_exp(db: Session, c: Character, pct: float, *, scontro_id: int | None = None,
                 incontro_id: int | None = None, partecipazione_id: int | None = None,
                 utente: int | None = None) -> Ricompensa:
    """La riga di ricompensa dell'EXP; `partecipazione_id` (D509) = viene dalla chiusura di una missione."""
    r = Ricompensa(pg_id=c.id, scontro_id=scontro_id, incontro_id=incontro_id, partecipazione_id=partecipazione_id,
                   exp_pct=float(pct), assegnata_da=utente, **sessioni.quando_di(db, c.id))  # D540
    db.add(r)
    return r


# ---------------------------------------------------------------- chi ha combattuto, chi è stato sconfitto

def _combattenti(s: Scontro) -> list[dict]:
    return list(((s.state or {}).get("combattenti") or {}).values())


def _pg_di(db: Session, cb: dict) -> Character | None:
    p = SI.portatore(db, ST.portatore_di(cb))
    return p if isinstance(p, Character) else None


def partecipanti(db: Session, s: Scontro) -> list[Character]:
    """I PG che hanno combattuto nello scontro (dalla parte degli alleati), in ordine di id."""
    out = {c.id: c for c in (_pg_di(db, cb) for cb in _combattenti(s) if cb.get("lato") == "alleati") if c is not None}
    return [out[k] for k in sorted(out)]


def _livello_rarita(db: Session, cb: dict) -> tuple[int, str]:
    p = SI.portatore(db, ST.portatore_di(cb))
    if isinstance(p, CreaturaIstanza):
        from .creature import rarita_della_specie  # D466: senza rarità, la tipica del livello
        della_specie = rarita_della_specie(p.creatura, p.livello) if p.creatura else None
        return p.livello, cb.get("rarita") or p.rarita or della_specie or rules.rarita_chiavi()[0]
    if isinstance(p, Npc):  # D525: un PNG nemico vale una creatura del suo livello, di rarità quella del livello
        lv = int(p.level or 1)
        return lv, cb.get("rarita") or rules.rarita_chiave(rules.rarity_for_level(lv)) or rules.rarita_chiavi()[0]
    if isinstance(p, Character):
        return int(p.level or 1), cb.get("rarita") or rules.rarita_chiavi()[0]
    return 1, cb.get("rarita") or rules.rarita_chiavi()[0]


def nemici(db: Session, s: Scontro) -> list[dict]:
    """I combattenti dall'altra parte: [{cid, nome, livello, rarita, sconfitto (inerme, anche se poi è uscito: chi
    è inerme non fugge, prova «Serata» del 05/12, B3), uscito, creatura_id}]."""
    out = []
    for cb in _combattenti(s):
        if cb.get("lato") == "alleati" or cb.get("padrone"):
            continue
        lv, rar = _livello_rarita(db, cb)
        n = {"cid": cb["id"], "nome": cb.get("nome") or cb["id"], "livello": lv, "rarita": rar,
             "sconfitto": not cb.get("vivo", True), "uscito": bool(cb.get("uscito")),
             "privo_di_sensi": bool(cb.get("privo_di_sensi")) and cb.get("vivo", True),
             "creatura_id": ST.portatore_di(cb).get("creatura_id")}
        n["esito"] = esito_di(n)
        out.append(n)
    return out


def esito_di(n: dict) -> str | None:
    """D506: come lo scontro dice che è finito un nemico: abbattuto (inerme), catturato (privo di sensi alla
    chiusura), fuggito (uscito in piedi), altrimenti nessuno (ancora in piedi)."""
    if n["sconfitto"]:
        return "abbattuto"
    if n.get("privo_di_sensi"):
        return "catturato"
    if n["uscito"]:
        return "fuggito"
    return None


def _fuggito(n: dict) -> bool:
    """D430: un nemico uscito dallo scontro senza essere inerme è fuggito (dà una parte dell'EXP)."""
    return n["uscito"] and not n["sconfitto"]


def _contati(db: Session, s: Scontro, scelti: list[dict] | None) -> list[dict]:
    """I nemici che danno EXP: senza scelta quelli con un esito (D506: abbattuti, catturati, fuggiti; i fuggiti con la
    regola `exp_fuggiti_fattore`, 0 nel seme); con la scelta del Master [{cid, inerme, esito?, fuggito?}] quelli, con
    l'esito scritto (D506) o, se non detto, con «fuggito» (D430) o come lo dice lo scontro."""
    tutti = {n["cid"]: n for n in nemici(db, s)}
    if scelti is None:
        return [{**n, "inerme": False, "fuggito": n["esito"] == "fuggito"} for n in tutti.values()
                if n["esito"] is not None]
    out = []
    for x in scelti:
        n = tutti.get(str(x.get("cid")))
        if n is None:
            raise RicompensaNonValida(f"«{x.get('cid')}» non è un nemico di questo scontro.")
        esito = x.get("esito")
        if esito is not None and esito not in ESITI:
            raise RicompensaNonValida(f"L'esito di un nemico è uno fra {', '.join(ESITI)}.")
        if esito is None:
            if x.get("fuggito") is not None:
                esito = "fuggito" if x.get("fuggito") else (n["esito"] if n["esito"] in VINTI else "abbattuto")
            else:
                esito = n["esito"] or "abbattuto"
        out.append({**n, "inerme": bool(x.get("inerme")), "esito": esito, "fuggito": esito == "fuggito"})
    return out


def bonus_exp(c: Character) -> float:
    """Il Bonus EXP del PG, in % (D527): la derivata della sua scheda, con i modificatori di adesso. 0 se non c'è."""
    d = next((x for x in rules.derived(serialize.rules_input(c)) if x["key"] == modificatori.DERIVATA_EXP), None)
    return rules.num(d["value"]) if d is not None else 0.0


def con_bonus(c: Character, pct: float) -> float:
    """L'EXP che il PG prende davvero: quella guadagnata, moltiplicata dal suo Bonus EXP (D527)."""
    return rules.clean(round(max(0.0, pct * (1 + bonus_exp(c) / 100)), 6))


def righe_exp(db: Session, pcs: Iterable[Character], contati: list[dict], modo: str) -> list[dict]:
    """L'EXP di ogni PG (ricalcolata sul suo livello di adesso), intera o divisa, con chi sale di livello."""
    if modo not in MODI:
        raise RicompensaNonValida(f"Il modo dell'EXP è uno fra {', '.join(MODI)}.")
    pcs = list(pcs)
    reg = regole.exp(db)
    righe = [{"name": n["nome"], "level": n["livello"], "rarity": n["rarita"], "count": 1, "inerme": n["inerme"],
              "fuggito": n.get("fuggito", False), "esito": n.get("esito")} for n in contati]
    full = {c.id: rules.exp_for(c.level, righe, reg) for c in pcs}
    share = rules.exp_share({k: v["pct"] for k, v in full.items()}, modo)
    share = {c.id: con_bonus(c, share[c.id]) for c in pcs}
    out = []
    for c in pcs:
        g = rules.gain_exp(c.level, c.exp_pct, share[c.id], reg)
        out.append({"pg_id": c.id, "nome": c.name, "livello": c.level, "exp_pct": rules.clean(rules.num(c.exp_pct)),
                    "piena": full[c.id]["pct"], "parti": full[c.id]["parts"], "pct": share[c.id], "bonus_exp": bonus_exp(c),
                    "livello_dopo": g["level"], "exp_dopo": g["exp_pct"], "saliti": g["ups"]})
    return out


# ---------------------------------------------------------------- il bottino

def _bottino_disponibile(db: Session, s: Scontro) -> list[dict]:
    """Ciò che hanno in borsa gli esemplari sconfitti: [{istanza_id, oggetto_id, nome, quantita, da: {cid, nome,
    creatura_id}}]."""
    out = []
    for n in nemici(db, s):
        # D506: anche chi è catturato (privo di sensi alla chiusura) lascia la sua borsa
        vinto = n["sconfitto"] or n["esito"] == "catturato"
        e = db.get(CreaturaIstanza, n["creatura_id"]) if vinto and n["creatura_id"] else None
        if e is None:
            continue
        for x in oggetti.di(db, e):
            out.append({"istanza_id": x["id"], "oggetto_id": x["oggetto_id"], "nome": x["nome"],
                        "quantita": x["quantita"], "da": {"cid": n["cid"], "nome": n["nome"], "creatura_id": e.id}})
    return out


def bottino_incontro(db: Session, s: Scontro) -> list[dict]:
    """D553: gli oggetti che l'incontro della Forgia da cui nasce lo scontro dà alla vittoria: [{oggetto_id, nome,
    quantita}]. Il Master li dà ai PG nella chiusura, come gli oggetti del catalogo."""
    if s.encounter_id is None:
        return []
    return LF.bottini(db, [s.encounter_id]).get(s.encounter_id, [])


def esiti(db: Session) -> list[dict]:
    """Gli esiti di un nemico con il nome e la parte dell'EXP che vale (D506, D553): [{esito, nome, fattore, vinto}]."""
    reg = regole.exp(db)
    return [{"esito": k, "nome": ESITI_NOMI[k], "vinto": k in VINTI,
             "fattore": rules.clean(reg[rules.FATTORE_ESITO[k]]) if k in rules.FATTORE_ESITO else 1}
            for k in ESITI]


def destinatari(db: Session, s: Scontro) -> list[Character]:
    """A chi il Master dà il bottino (D406): i PG al tavolo e (D434, l'autore 05/12) chi ha combattuto, anche se
    assente; se la sessione non dice chi c'è, quelli che hanno combattuto."""
    al_tavolo = sessioni.presenti(db)
    if al_tavolo is None:
        return partecipanti(db, s)
    tutti = {c.id: c for c in [*al_tavolo, *partecipanti(db, s)]}
    return [tutti[k] for k in sorted(tutti)]


def gia_assegnate(db: Session, scontro_id: int) -> bool:
    return db.scalar(select(Ricompensa.id).where(Ricompensa.scontro_id == scontro_id).limit(1)) is not None


def _exp_gia_data(db: Session, s: Scontro) -> bool:
    """Lo scontro nasce da un incontro della Forgia già chiuso: l'EXP l'ha data la Forgia."""
    if s.encounter_id is None:
        return False
    e = LF.voce(db, s.encounter_id, "encounters")
    return e is not None and bool(e.closed)


def anteprima(db: Session, s: Scontro, *, modo: str = "intera", scelti: list[dict] | None = None,
              pg_ids: list[int] | None = None) -> dict:
    """Ciò che la chiusura darebbe: {scontro_id, attivo, gia_assegnate, exp_gia_data, modo, nemici (tutti, con
    `contato`), exp (le righe per PG), bottino (nelle borse degli sconfitti), destinatari [{id, nome}]}."""
    contati = _contati(db, s, scelti)
    pcs = _pg(db, pg_ids) if pg_ids is not None else partecipanti(db, s)
    ids_contati = {n["cid"] for n in contati}
    return {"scontro_id": s.id, "nome": s.name, "attivo": bool(s.active), "gia_assegnate": gia_assegnate(db, s.id),
            "exp_gia_data": _exp_gia_data(db, s), "modo": modo,
            "nemici": [{**n, "contato": n["cid"] in ids_contati,
                        "inerme": next((c["inerme"] for c in contati if c["cid"] == n["cid"]), False),
                        "fuggito": next((c["fuggito"] for c in contati if c["cid"] == n["cid"]), _fuggito(n)),
                        "esito": next((c["esito"] for c in contati if c["cid"] == n["cid"]), n["esito"])}
                       for n in nemici(db, s)],
            "exp": righe_exp(db, pcs, contati, modo),
            "bottino": _bottino_disponibile(db, s),
            # D553: il bottino dell'incontro, che arriva alla vittoria (un nemico abbattuto, catturato o arreso)
            "bottino_incontro": bottino_incontro(db, s), "vittoria": any(c["esito"] in VINTI for c in contati),
            "esiti": esiti(db),
            "destinatari": [{"id": c.id, "nome": c.name} for c in destinatari(db, s)]}


def _pg(db: Session, ids: list[int]) -> list[Character]:
    out = []
    for i in dict.fromkeys(ids):
        c = db.get(Character, i)
        if c is None:
            raise RicompensaNonValida(f"Personaggio {i} non trovato.")
        out.append(c)
    return out


def assegna(db: Session, s: Scontro, user: User, *, modo: str = "intera", exp: bool = True,
            scelti: list[dict] | None = None, pg_ids: list[int] | None = None,
            bottino: list[dict] | None = None) -> dict:
    """**Chiude lo scontro con l'EXP e il bottino** (D408), una volta sola e a scontro chiuso.
    `bottino` = [{a (id del PG), istanza_id (dalla borsa di un esemplare sconfitto) | oggetto_id (dal catalogo),
    quantita}]. Ritorna {exp: [righe], bottino: [{pg_id, nome, oggetto_id, oggetto, quantita, da}], messaggi}."""
    if s.active or s.closed_at is None:  # in corso, o in attesa di essere giocato (D706)
        raise RicompensaNonValida("Chiudi prima lo scontro: l'EXP e il bottino si danno alla fine.")
    if gia_assegnate(db, s.id):
        raise GiaAssegnata("Le ricompense di questo scontro sono già state date.")
    messaggi: list[str] = []
    righe: list[dict] = []
    if exp and _exp_gia_data(db, s):
        messaggi.append("L'incontro della Forgia da cui nasce lo scontro è già chiuso: l'EXP l'ha già data lui.")
        exp = False
    if exp:
        pcs = _pg(db, pg_ids) if pg_ids is not None else partecipanti(db, s)
        righe = righe_exp(db, pcs, _contati(db, s, scelti), modo)
        for r in righe:
            c = db.get(Character, r["pg_id"])
            if r["pct"] <= 0:
                continue
            messaggi.append(dai_exp(db, c, r["pct"], f"Scontro «{s.name}» chiuso")["riga"])
            registra_exp(db, c, r["pct"], scontro_id=s.id, utente=user.id)
        if s.encounter_id is not None:  # l'incontro della Forgia da cui nasce si chiude con lo stesso esito
            e = LF.voce(db, s.encounter_id, "encounters")
            if e is not None and not e.closed:
                LF.chiudi(db, e, {"mode": modo, "at": _ora(), "session": LF.sessione(db), "scontro_id": s.id,
                                  "results": righe, "text": "\n".join(messaggi)})
                LF.evento(db, e, f"Incontro «{e.name}» chiuso dallo scontro, EXP {modo}.")
    dati = _bottino(db, s, user, bottino or [])
    messaggi += [f"{d['nome']} riceve «{d['oggetto']}»" + (f" × {d['quantita']}" if d["quantita"] > 1 else "") + "."
                 for d in dati]
    return {"exp": righe, "bottino": dati, "messaggi": messaggi}


def _bottino(db: Session, s: Scontro, user: User, righe: list[dict]) -> list[dict]:
    if not righe:
        return []
    al_tavolo = sessioni.presenza(db)
    if al_tavolo is not None:  # D434: chi ha combattuto prende il bottino anche se non era al tavolo
        al_tavolo = [*al_tavolo, *(c.id for c in partecipanti(db, s))]
    disponibili = {x["istanza_id"]: x for x in _bottino_disponibile(db, s)}
    causa = registro.Causa("ricompensa", scontro_id=s.id, autore_id=user.id)  # D609
    out = []
    for x in righe:
        c = db.get(Character, x.get("a")) if isinstance(x.get("a"), int) else None
        if c is None:
            raise RicompensaNonValida(f"Personaggio {x.get('a')} non trovato.")
        if al_tavolo is not None and c.id not in al_tavolo:
            raise RicompensaNonValida(f"{c.name} non è al tavolo in questa sessione né ha combattuto: il bottino va "
                                      "ai presenti e a chi ha combattuto.")
        q = x.get("quantita")
        da = None
        try:
            if x.get("istanza_id") is not None:
                d = disponibili.get(x["istanza_id"])
                if d is None:
                    raise RicompensaNonValida("Quell'oggetto non è nella borsa di un nemico sconfitto in questo scontro.")
                oid, da = d["oggetto_id"], d["da"]
                oggetti.sposta(db, x["istanza_id"], c, q, causa=causa)
                q = q or d["quantita"]
                if q == d["quantita"]:
                    disponibili.pop(x["istanza_id"])
                else:
                    disponibili[x["istanza_id"]] = {**d, "quantita": d["quantita"] - q}
            elif x.get("oggetto_id") is not None:
                oid, q = x["oggetto_id"], q or 1
                oggetti.dai(db, c, oid, q, causa=causa)
            else:
                raise RicompensaNonValida("Una riga del bottino indica un oggetto della borsa o del catalogo.")
        except oggetti.OggettoNonValido as e:
            raise RicompensaNonValida(str(e)) from None
        nome = db.get(Oggetto, oid).voce.nome
        db.add(Ricompensa(pg_id=c.id, scontro_id=s.id, oggetto_id=oid, quantita=int(q),
                          da_creatura_id=da["creatura_id"] if da else None, assegnata_da=user.id,
                          **sessioni.quando_di(db, c.id)))  # D540
        combat = copy.deepcopy(c.combat or {})
        rules.add_log(combat, f"Bottino di «{s.name}»: «{nome}»" + (f" × {q}" if q > 1 else "") + ".")
        c.combat = combat
        out.append({"pg_id": c.id, "nome": c.name, "oggetto_id": oid, "oggetto": nome, "quantita": int(q), "da": da})
    db.flush()
    return out


def di_scontro(db: Session, scontro_id: int) -> list[Ricompensa]:
    return list(db.scalars(select(Ricompensa).where(Ricompensa.scontro_id == scontro_id).order_by(Ricompensa.id)))
