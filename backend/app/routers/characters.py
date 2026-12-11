import copy
import re

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from fastapi import APIRouter, Body, Depends, HTTPException, Response
from sqlalchemy import delete, or_, select, update
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from .. import classi, fonti_mondo, modificatori, regni, regole, risorse, rules, serialize, sessioni, statistiche
from .. import risposte as RISP
from ..accesso import pg_visibile, pg_visibili
from ..auth import current_user
from ..db import get_db
from ..errors import validate
from ..models import Character, JournalEntry, Legame, MappaDisposizione, MappaPersona, Roll, RollRequest, Ticket, User
from ..schemas import (CAMPI_TOLTI, LOCKED_FIELDS, MASTER_FIELDS, MAX_LEVEL, PLAYER_FIELDS, CharacterCreate, CharacterPatch,
                       DistributeIn)
from ..serialize import character_out, maxes_of, rules_input, summary_out

router = APIRouter(prefix="/api/characters", tags=["characters"])

NAME_RE = re.compile(r"^[A-Za-z0-9À-ÖØ-öø-ÿ]+$")


def set_json(c: Character, field: str, value) -> None:
    setattr(c, field, value)
    flag_modified(c, field)


def tidy(v):
    """Converte i float interi in int (2410.0 → 2410), ricorsivamente."""
    if isinstance(v, float):
        return rules.clean(v)
    if isinstance(v, dict):
        return {k: tidy(x) for k, x in v.items()}
    if isinstance(v, list):
        return [tidy(x) for x in v]
    return v


def save(db: Session, c: Character, user: User | None = None) -> dict:
    """Conferma e ritorna la scheda. `user` = chi la riceve: senza, o se non è il Master, la scheda non contiene gli
    status nascosti al giocatore (D53)."""
    db.commit()
    db.refresh(c)
    return character_out(c, master=user is not None and user.role == "master")


@router.get("", responses=RISP.forma(list[RISP.CharacterSummary]))
def list_characters(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [summary_out(c, master=user.role == "master") for c in pg_visibili(db, user)]


@router.get("/{char_id}", responses=RISP.forma(RISP.Character))
def get_character(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return character_out(pg_visibile(db, user, char_id), master=user.role == "master")


@router.post("", status_code=201, responses=RISP.forma(RISP.Character, 201))
def create_character(data: CharacterCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    name = data.name.strip()
    cr = rules.creation()
    if not (cr["name_min"] <= len(name) <= cr["name_max"]):
        raise HTTPException(422, f"Il nome deve avere da {cr['name_min']} a {cr['name_max']} caratteri.")
    if not NAME_RE.match(name):
        raise HTTPException(422, "Il nome può contenere solo lettere e numeri, senza spazi.")
    if db.scalar(select(Character).where(Character.name_key == name.lower())):
        raise HTTPException(422, f"Esiste già un personaggio di nome {name}.")
    values = data.stats.model_dump()
    low = [k for k, v in values.items() if v < cr["min"]]
    if low:
        raise HTTPException(422, f"Ogni statistica deve valere almeno {cr['min']} ({', '.join(low)}).")
    spent = sum(v - cr["base"] for v in values.values())
    if spent != cr["bonus_points"]:
        raise HTTPException(422, f"Vanno distribuiti esattamente {cr['bonus_points']} punti bonus (ora {spent}).")
    # passo 11: la classe è una voce del catalogo, indicata per id, fra quelle che si scelgono alla creazione
    classe = classi.di_creazione(db, data.classe_id)
    if classe is None:
        raise HTTPException(422, "Classe inesistente.")
    # D291: il regno di partenza è un regno del catalogo, per id (un'indicazione: nessun bonus); è anche la prima
    # cittadinanza (D298), che poi può cambiare. D489: un regno chiuso o nascosto dal Master non si sceglie (un regno
    # nascosto risponde come uno che non c'è). D527: oppure un luogo da cui il Master dice che si parte; allora regno
    # di partenza e cittadinanza restano vuoti
    if (data.regno_id is None) == (data.luogo_id is None):
        raise HTTPException(422, "Scegli da dove parti: un regno oppure un luogo.")
    try:
        regno_id = regni.sceglibile_alla_creazione(db, data.regno_id) if data.regno_id is not None else None
        luogo_id = regni.luogo_di_partenza(db, data.luogo_id) if data.luogo_id is not None else None
    except regni.RegnoNonValido as e:
        raise HTTPException(422, str(e)) from None
    owner_id = user.id
    if data.owner_id is not None and data.owner_id != user.id:
        if user.role != "master":
            raise HTTPException(403, "Solo il Master può creare personaggi per altri giocatori.")
        if db.get(User, data.owner_id) is None:
            raise HTTPException(422, "Proprietario inesistente.")
        owner_id = data.owner_id

    stats = [{"code": code, "name": rules.STAT_NAMES[code], "kind": "base", "iniziale": cr["base"],
              "creazione": values[code] - cr["base"], "investiti": 0, "levelup": 0, "altro": 0, "titoli": 0,
              "note": None} for code in rules.BASE_STATS]
    c = Character(
        owner_id=owner_id, name=name, name_key=name.lower(), level=1, exp_pct=0,
        regno_di_partenza_id=regno_id, cittadinanza_id=regno_id, luogo_di_partenza_id=luogo_id, pvp="Bianco",
        combat={"position": "Mischia", "turn": 1, "log": []},
        death=None,
    )
    db.add(c)
    statistiche.salva(db, c, stats)
    db.flush()
    # Nessun oggetto alla nascita (revisione 0049): l'equipaggiamento iniziale della classe diventa una concessione di
    # oggetti con il pacchetto B (D170), e il denaro un oggetto del catalogo (D161) che il Master dà.
    # la classe scelta è la prima del suo elenco (`pg_classe`), ottenuta al livello 1: le sue dotazioni (le abilità
    # che la classe concede «una volta») arrivano adesso, i suoi tratti valgono da subito
    classi.dai(db, c, classe.voce_id, livello=1, applicata_da=user.id)
    classi.indossa_la_dotazione(db, c, classe.voce_id)  # D485: la dotazione di partenza nasce indossata
    fonti_mondo.alla_nascita(db, c, applicata_da=user.id)  # D527: ciò che ogni PG ha dalla nascita
    ri = rules_input(c)
    risorse.scrivi(c, maxes_of(ri), ri)  # un personaggio nuovo parte con le risorse al massimo
    sessioni.entra(db, c.id)  # D444: un PG creato a sessione aperta è al tavolo
    return save(db, c, user)


# campi di una riga di statistica che si leggono soltanto: «Titoli» (D21) e, dal pacchetto B degli oggetti, «Oggetti»
# (D164) si calcolano in lettura dai modificatori, come la spiegazione
IGNORATE = ("titoli", "oggetti", "modificatori")


def merge_stats(old: list[dict], rows: list[dict]) -> list[dict]:
    """Righe di statistica dal Master: tiene le colonne calcolate (oggetti) già salvate, scarta `total`.
    Una riga che c'era già conserva l'id della sua statistica e i flag (campi interni di app/statistiche.py).
    `titoli` (calcolata in lettura dai titoli posseduti, D21) e la spiegazione `modificatori` non si scrivono: si
    scartano."""
    prev = {r.get("code"): r for r in old}
    out = []
    for r in rows:
        before = prev.get(r["code"], {})
        for k in IGNORATE:
            r.pop(k, None)
        for k in rules.COMPUTED_SOURCES - set(IGNORATE):
            sent = r.pop(k, None)
            stored = rules.num(before.get(k))
            if sent is not None and rules.num(sent) != stored:
                raise HTTPException(422, f"{r['code']}: la colonna «{k.capitalize()}» è calcolata e non si modifica.")
            if k in before:
                r[k] = before[k]
        for k in statistiche.INTERNI:
            if k in before:
                r[k] = before[k]
        r.pop("total", None)
        r["note"] = (r.get("note") or "").strip() or None
        out.append(r)
    return out




@router.patch("/{char_id}", responses=RISP.forma(RISP.Character))
def patch_character(char_id: int, body: dict = Body(...), user: User = Depends(current_user),
                    db: Session = Depends(get_db)):
    c = pg_visibile(db, user, char_id)
    locked = sorted(k for k in body if k in LOCKED_FIELDS)
    if locked:
        raise HTTPException(422, f"Campo non modificabile: {', '.join(locked)}.")
    # D107: ciò che era scritto sulla scheda prima del catalogo non esiste più. Chiunque lo invii riceve un 422 che
    # dice dove si fa adesso (per la razza, anche dentro «profile»)
    tolti = [k for k in CAMPI_TOLTI if k in body]
    if tolti:
        raise HTTPException(422, f"Il campo «{tolti[0]}» non esiste più: {CAMPI_TOLTI[tolti[0]]}.")
    if isinstance(body.get("profile"), dict) and "razza" in body["profile"]:
        raise HTTPException(422, "Il campo «profile.razza» non esiste più: la razza si sceglie dal catalogo "
                                 "(Razza, sulla scheda).")
    if user.role != "master":
        denied = sorted(k for k in body if k in MASTER_FIELDS)
        if denied:
            raise HTTPException(403, f"Solo il Master può modificare: {', '.join(denied)}.")
    data = validate(CharacterPatch, body)
    # D291, D298: partenza e cittadinanza sono regni per id; null = nessuno (anche vuoti si applicano)
    campi_regno = {k: body[k] for k in ("cittadinanza_id", "regno_di_partenza_id") if k in body}
    try:
        campi_regno = {k: regni.regno_sceglibile(db, v, "Cittadinanza" if k == "cittadinanza_id" else
                                                 "Regno di partenza") for k, v in campi_regno.items()}
    except regni.RegnoNonValido as ex:
        raise HTTPException(422, str(ex)) from None
    fields = {k: v for k, v in data.model_dump(exclude_unset=True).items()
              if v is not None and k not in campi_regno}
    combat_patch = fields.pop("combat", None)
    if combat_patch is not None and combat_patch["position"] not in rules.POSITIONS:
        raise HTTPException(422, f"Posizione non valida: {combat_patch['position']}.")
    stats_now = statistiche.righe(c)
    if "stats" in fields:
        fields["stats"] = statistiche.annota(db, merge_stats(stats_now, fields["stats"]))
    fields = {k: tidy(v) for k, v in fields.items() if k in PLAYER_FIELDS or k in MASTER_FIELDS}
    if "profile" in fields:
        fields["profile"] = {k: v.strip() for k, v in fields["profile"].items()}
    # Regole: controlla lo stato risultante prima di toccare il personaggio
    errs = rules.sheet_errors({**fields, "stats": fields.get("stats", stats_now), "_changed": set(fields)})
    after = {"stats": fields.get("stats", stats_now), "magia": serialize.magia_di(db, c), "regole_magia": regole.magia(db)}
    # Le risorse che la scheda possiederà dopo la modifica (una statistica nuova può portarne una, es. il KI)
    after["risorse"] = risorse.possedute(c, after["stats"])
    # … e ciò che status e specializzazioni cambiano ai suoi numeri (passo 8): i massimi sono quelli di adesso
    after = rules.con_modificatori(after, modificatori.del_portatore(db, c))
    new_max = maxes_of(after)
    res_now = rules.resource_values(after)
    new_res = None
    if "resources" in fields:
        errs += rules.resource_errors(fields["resources"], new_max)
        if not errs:  # una risorsa non inviata resta quella salvata
            new_res = rules.clamp_resources({**res_now, **{k: v for k, v in fields["resources"].items() if v is not None}}, new_max)
        del fields["resources"]
    if errs:
        raise HTTPException(422, " ".join(errs[:3]) + (f" (e altri {len(errs) - 3})" if len(errs) > 3 else ""))

    for k, v in fields.items():
        if k == "stats":  # le statistiche stanno nelle loro tabelle: un codice nuovo crea la voce del catalogo (D6)
            try:
                statistiche.salva(db, c, v, creata_da=user.id)
            except statistiche.StatisticaNonValida as e:
                raise HTTPException(422, str(e)) from None
            continue
        setattr(c, k, v)
        if isinstance(v, (dict, list)):
            flag_modified(c, k)
    for k, v in campi_regno.items():
        setattr(c, k, v)
    if new_res is None and "stats" in fields:
        # Se i massimi scendono, le risorse correnti non li superano
        new_res = rules.clamp_resources(res_now, new_max)
    if new_res is not None:  # le risorse stanno nelle loro righe (passo 4)
        risorse.scrivi(c, new_res, rules_input(c))
    if combat_patch is not None:
        pos = combat_patch["position"]
        combat = copy.deepcopy(c.combat or {})
        if combat.get("position") != pos:
            combat["position"] = pos
            rules.add_log(combat, f"Posizione: {pos}.")
        set_json(c, "combat", combat)
    return save(db, c, user)


@router.delete("/{char_id}", status_code=204)
def delete_character(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if user.role != "master":
        raise HTTPException(403, "Solo il Master può eliminare un personaggio.")
    c = pg_visibile(db, user, char_id)
    # Le tabelle collegate usano l'id del PG senza chiave esterna e SQLite può riusare l'id dell'ultimo PG eliminato:
    # tiri e richieste di tiro spariscono con lui; diario e richieste al Master perdono solo il collegamento. Le
    # voci della libreria della Forgia lo perdono da sole: `forge_entries.assigned_to` ha la foreign key (SET NULL).
    db.execute(delete(Roll).where(Roll.char_id == c.id))
    db.execute(delete(RollRequest).where(RollRequest.char_id == c.id))
    db.execute(update(JournalEntry).where(JournalEntry.char_id == c.id).values(char_id=None, version=JournalEntry.version + 1))
    db.execute(update(Ticket).where(Ticket.char_id == c.id).values(char_id=None, version=Ticket.version + 1))
    # Mappa dei legami: via la mappa del PG, le sue persone e le frecce che lo toccano (l'id potrebbe tornare)…
    from .legami import togli_legami
    keys = [f"pg:{c.id}"] + [f"per:{i}" for i in db.scalars(select(MappaPersona.id).where(MappaPersona.char_id == c.id))]
    togli_legami(db, or_(Legame.char_id == c.id, Legame.da.in_(keys), Legame.a.in_(keys)))
    db.execute(delete(MappaPersona).where(MappaPersona.char_id == c.id))
    db.execute(delete(MappaDisposizione).where(MappaDisposizione.chiave.in_([f"pg:{c.id}", f"come:{c.id}"])))
    # …chi poteva vedere un legame o conosceva un segreto sono righe di visione (D373): se ne vanno con il PG (FK)
    # D263: le sue missioni aperte se ne vanno, le chiuse restano come storia con il suo nome (app/missioni.py, al
    # salvataggio)
    db.delete(c)
    db.commit()
    return Response(status_code=204)


@router.post("/{char_id}/level-up", responses=RISP.forma(RISP.Character))
def level_up(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Il level up. **Il Master sempre; il giocatore solo quando l'EXP lo permette** (prova «Serata» del 05/12, B1):
    ogni livello vale 100% (Progressione §2, `rules.EXP_PER_LIVELLO`), e l'EXP che arriva a 100% fa già salire da sé
    (`ricompense.dai_exp`). D431 (l'autore, 05/12): l'avanzo oltre il 100% resta, ricontestualizzato al livello nuovo;
    le risorse tornano piene al massimo nuovo."""
    c = pg_visibile(db, user, char_id)
    old = c.level
    if old >= MAX_LEVEL:
        raise HTTPException(422, f"Livello massimo raggiunto ({rules.fmt_n(MAX_LEVEL)}).")
    if user.role != "master" and rules.num(c.exp_pct) < rules.EXP_PER_LIVELLO:
        raise HTTPException(403, f"Si sale di livello con l'EXP ({rules.fmt_n(rules.EXP_PER_LIVELLO)}%: "
                                 f"{c.name} ne ha {rules.fmt_it(rules.num(c.exp_pct))}%) o per decisione del Master.")
    c.level = old + 1
    c.exp_pct = rules.clean(round(rules.avanzo_al_livello(max(0.0, rules.num(c.exp_pct) - rules.EXP_PER_LIVELLO), old,
                                                          regole.exp(db)), 2))
    risorse.piene(c)
    stats = statistiche.righe(c)
    for r in stats:
        r["levelup"] = rules.clean(rules.num(r.get("levelup")) + rules.level_up()["auto_per_level"])
    statistiche.salva(db, c, stats)
    combat = copy.deepcopy(c.combat or {})
    rules.add_log(combat, f"Level up: livello {rules.fmt_n(old)} → {rules.fmt_n(c.level)}. "
                          f"+{rules.level_up()['auto_per_level']} a ogni statistica, "
                          f"+{rules.level_up()['free_per_level']} punti liberi.")
    if c.level % rules.level_up()["talent_every"] == 0:
        rules.add_log(combat, f"Nuovo talento disponibile (livello {rules.fmt_n(c.level)}) — "
                              "scelto dal Master in base allo stile di gioco.")
    set_json(c, "combat", combat)
    return save(db, c, user)


@router.post("/{char_id}/distribute", responses=RISP.forma(RISP.Character))
def distribute(char_id: int, data: DistributeIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = pg_visibile(db, user, char_id)
    stats = statistiche.righe(c)
    codes = {r["code"] for r in stats}
    unknown = sorted(k for k in data.alloc if k not in codes)
    if unknown:
        raise HTTPException(422, f"Statistica inesistente: {', '.join(unknown)}.")
    neg = sorted(k for k, v in data.alloc.items() if v < 0)
    if neg:
        raise HTTPException(422, f"I punti non possono essere negativi ({', '.join(neg)}).")
    total = sum(data.alloc.values())
    if total <= 0:
        raise HTTPException(422, "Nessun punto da distribuire.")
    left = rules.free_points(c.level, stats)["left"]
    if total > left:
        raise HTTPException(422, f"Punti insufficienti: richiesti {total}, disponibili {left}.")
    parts = []
    for r in stats:
        p = data.alloc.get(r["code"], 0)
        if p > 0:
            r["investiti"] = rules.clean(rules.num(r.get("investiti")) + p)
            parts.append(f"{r['code']} +{p}")
    statistiche.salva(db, c, stats)
    combat = copy.deepcopy(c.combat or {})
    rules.add_log(combat, f"Distribuzione confermata: {' · '.join(parts)}.")
    set_json(c, "combat", combat)
    return save(db, c, user)
