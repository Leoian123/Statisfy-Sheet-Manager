import copy
import re

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from fastapi import APIRouter, Body, Depends, HTTPException, Response
from sqlalchemy import delete, or_, select, update
from sqlalchemy.orm import Session
from sqlalchemy.orm.attributes import flag_modified

from .. import classi, modificatori, risorse, rules, statistiche, status
from .. import mech as MECH
from ..auth import current_user
from ..db import get_db
from ..errors import validate
from ..models import Character, JournalEntry, Legame, MappaDisposizione, MappaPersona, Roll, SegretoLegame, RollRequest, Ticket, User
from ..schemas import (LOCKED_FIELDS, MASTER_FIELDS, MAX_LEVEL, PLAYER_FIELDS, CharacterCreate, CharacterPatch,
                       DistributeIn)
from ..serialize import character_out, maxes_of, rules_input, summary_out

router = APIRouter(prefix="/api/characters", tags=["characters"])

NAME_RE = re.compile(r"^[A-Za-z0-9À-ÖØ-öø-ÿ]+$")


def get_char(char_id: int, user: User, db: Session) -> Character:
    c = db.get(Character, char_id)
    if c is None or (user.role != "master" and c.owner_id != user.id):
        raise HTTPException(404, "Personaggio non trovato.")
    return c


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


def starting_inventory(equip: list[dict], stats: list[dict], level: int) -> list[dict]:
    """Equipaggiamento iniziale della classe (`classe.equip_iniziale`, Comune) + 20 Corone; indossa subito ciò che ha
    i requisiti soddisfatti."""
    items = [{"rarity": "Comune", "qty": 1, **copy.deepcopy(e)} for e in equip or []]
    items.append({"name": "Corone d'Oro", "stats_text": "Moneta di Valeria", "rarity": "Comune", "type": "Monete",
                  "qty": 20, "weight": 0})
    inv = rules.normalize_inventory(items)
    rules.ensure_item_ids(inv)
    return rules.starting_equipment({"stats": stats, "level": level, "inventory": inv})


def save(db: Session, c: Character, user: User | None = None) -> dict:
    """Conferma e ritorna la scheda. `user` = chi la riceve: senza, o se non è il Master, la scheda non contiene gli
    status nascosti al giocatore (D53)."""
    db.commit()
    db.refresh(c)
    return character_out(c, master=user is not None and user.role == "master")


@router.get("")
def list_characters(user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = select(Character).order_by(Character.id)
    if user.role != "master":
        q = q.where(Character.owner_id == user.id)
    return [summary_out(c) for c in db.scalars(q).unique()]


@router.get("/{char_id}")
def get_character(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return character_out(get_char(char_id, user, db), master=user.role == "master")


@router.post("", status_code=201)
def create_character(data: CharacterCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    name = data.name.strip()
    cr = rules.CREATION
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
    regno = next((k for k in rules.KINGDOMS if k["id"] == data.regno_id), None)
    if regno is None:
        raise HTTPException(422, "Regno inesistente.")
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
        owner_id=owner_id, name=name, name_key=name.lower(), classe="", level=1, exp_pct=0,
        regno=regno["name"], pvp="Bianco", corone=20, scellini=0, gilda={"nome": "—", "ruolo": "Nessuna gilda"},
        item_bonus={}, equip={"difesa": 0, "difesaMagica": 0, "blocco": 0},
        magia={"nucleo": 0, "talenti": 0},
        titles=[], skills=[], talents=[], pets=[], curses=[], quests=[], reputation=[], active_skills=[],
        inventory=starting_inventory(classe.equip_iniziale, stats, 1),
        combat={"position": "Mischia", "turn": 1, "cooldowns": [], "log": []},
        death=None,
    )
    db.add(c)
    statistiche.salva(db, c, stats)
    db.flush()
    # la classe scelta è la prima del suo elenco (`pg_classe`), ottenuta al livello 1: le sue dotazioni (le abilità
    # che la classe concede «una volta») arrivano adesso, i suoi tratti valgono da subito
    classi.dai(db, c, classe.voce_id, livello=1, applicata_da=user.id)
    ri = rules_input(c)
    risorse.scrivi(c, maxes_of(ri), ri)  # un personaggio nuovo parte con le risorse al massimo
    return save(db, c, user)


IGNORATE = ("titoli", "titoli_vecchi", "modificatori")  # campi di una riga di statistica che si leggono soltanto


def merge_stats(old: list[dict], rows: list[dict]) -> list[dict]:
    """Righe di statistica dal Master: tiene le colonne calcolate (oggetti) già salvate, scarta `total`.
    Una riga che c'era già conserva l'id della sua statistica e i flag (campi interni di app/statistiche.py).
    `titoli` (calcolata in lettura dai titoli posseduti, D21), `titoli_vecchi` (dato di prima) e la spiegazione
    `modificatori` non si scrivono: si scartano."""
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


LIST_LABELS = {"titles": "Titoli", "skills": "Skill", "active_skills": "Skill attive", "talents": "Talenti",
               "inventory": "Inventario", "pets": "Famigli", "curses": "Maledizioni", "quests": "Missioni",
               "reputation": "Reputazione"}


def merge_list(field: str, old: list, new: list[dict], removed: list[str]) -> list[dict]:
    """Lista inviata dal Master (D35): gli elementi esistenti si riconoscono dall'id e lo conservano, quelli senza id
    sono nuovi (l'id lo assegna il salvataggio). Togliere un elemento è esplicito: il suo id va in «rimossi»."""
    label = LIST_LABELS[field]
    old_ids = {x["id"]: x for x in old or [] if isinstance(x, dict) and x.get("id")}
    seen: set[str] = set()
    for it in new:
        i = it.get("id")
        if not i:
            continue
        if i not in old_ids:
            raise HTTPException(422, f"{label}: elemento sconosciuto ({i}). Gli elementi nuovi si inviano senza id.")
        if i in seen:
            raise HTTPException(422, f"{label}: l'elemento {i} compare due volte.")
        seen.add(i)
    rem = set(removed or [])
    if rem - set(old_ids):
        raise HTTPException(422, f"{label}: «rimossi» contiene id che non ci sono: {', '.join(sorted(rem - set(old_ids)))}.")
    if rem & seen:
        raise HTTPException(422, f"{label}: un elemento non può essere sia inviato sia rimosso.")
    missing = [i for i in old_ids if i not in seen and i not in rem]
    if missing:
        names = ", ".join(str(old_ids[i].get("name") or old_ids[i].get("target") or i) for i in missing[:5])
        raise HTTPException(422, f"{label}: mancano {len(missing)} elementi ({names}). "
                                 "Per toglierli indicali in «rimossi».")
    return new


@router.patch("/{char_id}")
def patch_character(char_id: int, body: dict = Body(...), user: User = Depends(current_user),
                    db: Session = Depends(get_db)):
    c = get_char(char_id, user, db)
    locked = sorted(k for k in body if k in LOCKED_FIELDS)
    if locked:
        raise HTTPException(422, f"Campo non modificabile: {', '.join(locked)}.")
    if user.role != "master":
        denied = sorted(k for k in body if k in MASTER_FIELDS)
        if denied:
            raise HTTPException(403, f"Solo il Master può modificare: {', '.join(denied)}.")
    rimossi = body.get("rimossi") if isinstance(body.get("rimossi"), dict) else {}
    if "classe" in body:
        # passo 11 (D59): il testo della classe scritto prima del catalogo è un dato di prima, solo da leggere
        raise HTTPException(422, "La classe scritta sulla scheda prima del catalogo non si modifica più: "
                                 "dai o togli una classe del catalogo (Classi, sulla scheda).")
    prof = body.get("profile")
    if isinstance(prof, dict) and "razza" in prof and str(prof["razza"] or "").strip() != str((c.profile or {}).get("razza") or "").strip():
        raise HTTPException(422, "La razza scritta sulla scheda prima del catalogo non si modifica più: "
                                 "scegli una razza del catalogo (Razza, sulla scheda).")
    if "titles" in body or "titles" in rimossi:
        # passo 9 (D59): i titoli scritti sulla scheda prima del catalogo sono un dato di prima, solo da leggere
        raise HTTPException(422, "I titoli scritti sulla scheda prima del catalogo non si modificano più: "
                                 "dai o togli un titolo del catalogo (Titoli, sulla scheda).")
    if "talents" in body or "talents" in rimossi:
        # passo 10 (D18, D59): lo stesso per i talenti scritti sulla scheda prima del catalogo
        raise HTTPException(422, "I talenti scritti sulla scheda prima del catalogo non si modificano più: "
                                 "dai o togli un talento del catalogo (Talenti, sulla scheda).")
    data = validate(CharacterPatch, body)
    fields = {k: v for k, v in data.model_dump(exclude_unset=True).items() if v is not None}
    removed = fields.pop("rimossi", None) or {}
    for f in removed:
        if f not in fields:
            raise HTTPException(422, f"«rimossi» indica {LIST_LABELS[f]}, ma la lista non è stata inviata.")
    for f in rules.LIST_FIELDS:
        if f in fields:
            fields[f] = merge_list(f, getattr(c, f) or [], fields[f], removed.get(f, []))
    combat_patch = fields.pop("combat", None)
    if combat_patch is not None and combat_patch["position"] not in rules.POSITIONS:
        raise HTTPException(422, f"Posizione non valida: {combat_patch['position']}.")
    stats_now = statistiche.righe(c)
    if "stats" in fields:
        fields["stats"] = statistiche.annota(db, merge_stats(stats_now, fields["stats"]))
    fields = {k: tidy(v) for k, v in fields.items() if k in PLAYER_FIELDS or k in MASTER_FIELDS}
    if "profile" in fields:  # la razza scritta prima resta com'è: non si scrive più (passo 11)
        fields["profile"] = {**{k: v.strip() for k, v in fields["profile"].items()},
                             "razza": str((c.profile or {}).get("razza") or "").strip()}
    if "inventory" in fields:
        # Inventario MMORPG: id agli oggetti e slot coerenti (i requisiti no: il Master può forzare)
        inv = rules.normalize_inventory(fields["inventory"])
        rules.ensure_item_ids(inv)
        problem = rules.validate_equipment(inv)
        if problem:
            raise HTTPException(422, problem)
        fields["inventory"] = inv

    # Regole: controlla lo stato risultante prima di toccare il personaggio
    errs = rules.sheet_errors({**fields, "stats": fields.get("stats", stats_now), "_changed": set(fields)})
    # Il costo di una meccanica indica una risorsa che esiste nel catalogo, e ogni formula un tipo di danno che esiste
    # (codici e nomi si controllano qui, dove c'è il DB)
    codici, tipi = risorse.codici(db), None
    nomi_status: list[str] = []
    for f in ("active_skills", "skills", "talents", "titles"):
        for x in fields.get(f) or []:
            m = MECH.parse(x["mech"])[0] if isinstance(x, dict) and x.get("mech") else None
            if m is not None:
                tipi = tipi if tipi is not None else status.tipi_danno(db)
                errs += [f"Meccanica di «{x.get('name')}»: {e}" for e in MECH.catalog_errors(m, codici, tipi)]
                nomi_status += MECH.status_names(m)
    if nomi_status:  # uno status non nel catalogo resta un'etichetta senza meccanica: si annota, non si crea (D4)
        status.nomi_liberi(db, nomi_status)
    after = {"stats": fields.get("stats", stats_now), "equip": fields.get("equip", c.equip or {}),
             "magia": fields.get("magia", c.magia or {}), "item_bonus": fields.get("item_bonus", c.item_bonus or {}),
             "inventory": fields.get("inventory", c.inventory or [])}
    # Le risorse che la scheda possiederà dopo la modifica (una statistica nuova può portarne una, es. il KI)
    after["risorse"] = risorse.possedute(c, after["stats"])
    # … e ciò che status e specializzazioni cambiano ai suoi numeri (passo 8): i massimi sono quelli di adesso
    after = rules.con_modificatori(rules.apply_equipment(after), modificatori.del_portatore(db, c))
    new_max = maxes_of(after)  # massimi con gli oggetti indossati
    res_now = rules.resource_values(after)
    new_res = None
    if "resources" in fields:
        errs += rules.resource_errors(fields["resources"], new_max)
        if not errs:  # una risorsa non inviata resta quella salvata
            new_res = rules.clamp_resources({**res_now, **{k: v for k, v in fields["resources"].items() if v is not None}}, new_max)
        del fields["resources"]
    if errs:
        raise HTTPException(422, " ".join(errs[:3]) + (f" (e altri {len(errs) - 3})" if len(errs) > 3 else ""))

    before = {f: copy.deepcopy(getattr(c, f) or []) for f in ("skills", "active_skills")}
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
    if new_res is None and {"stats", "equip", "magia", "item_bonus", "inventory"} & set(fields):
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
    c = get_char(char_id, user, db)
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
    # …e da chi poteva vedere un legame o conosceva un segreto: un PG nuovo con lo stesso id non eredita nulla
    for l in db.scalars(select(Legame)):
        if c.id in (l.visibile_a or []):
            l.visibile_a = [i for i in l.visibile_a if i != c.id]
            if l.visibilita == "alcuni" and not l.visibile_a:
                l.visibilita = "nessuno"
    for s in db.scalars(select(SegretoLegame)):
        if c.id in (s.rivelato_a or []):
            s.rivelato_a = [i for i in s.rivelato_a if i != c.id]
    db.delete(c)
    db.commit()
    return Response(status_code=204)


@router.post("/{char_id}/level-up")
def level_up(char_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = get_char(char_id, user, db)
    old = c.level
    if old >= MAX_LEVEL:
        raise HTTPException(422, f"Livello massimo raggiunto ({rules.fmt_n(MAX_LEVEL)}).")
    c.level = old + 1
    c.exp_pct = 0
    stats = statistiche.righe(c)
    for r in stats:
        r["levelup"] = rules.clean(rules.num(r.get("levelup")) + rules.LEVEL["auto_per_level"])
    statistiche.salva(db, c, stats)
    combat = copy.deepcopy(c.combat or {})
    rules.add_log(combat, f"Level up: livello {rules.fmt_n(old)} → {rules.fmt_n(c.level)}. "
                          f"+{rules.LEVEL['auto_per_level']} a ogni statistica, "
                          f"+{rules.LEVEL['free_per_level']} punti liberi.")
    if c.level % rules.LEVEL["talent_every"] == 0:
        rules.add_log(combat, f"Nuovo talento disponibile (livello {rules.fmt_n(c.level)}) — "
                              "scelto dal Master in base allo stile di gioco.")
    set_json(c, "combat", combat)
    return save(db, c, user)


@router.post("/{char_id}/distribute")
def distribute(char_id: int, data: DistributeIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = get_char(char_id, user, db)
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
