"""Conversione dei modelli in risposte JSON, con i valori calcolati da rules.py."""
from sqlalchemy.orm import object_session

from . import insight as insight_personaggi
from . import calcolo, classi, modificatori, pg_abilita, razze, ricariche, risorse, rules, statistiche, status_istanze, talenti, titoli
from .models import Character, Npc, Issue, Campaign
from .schemas import PROFILE_KEYS

LIST_FIELDS = ["titles", "skills", "active_skills", "talents", "inventory", "pets", "curses", "quests", "reputation"]


def raw_input(c: Character) -> dict:
    """Dati salvati del PG per le regole (equip e item_bonus = soli valori manuali del Master)."""
    stats = statistiche.righe(c)
    # i modificatori che valgono per lui adesso (passo 8): da qui ogni totale, derivata, massimo e potenza ne tiene conto
    return rules.con_modificatori(
        {"stats": stats, "equip": c.equip or {}, "magia": c.magia or {},
         "item_bonus": c.item_bonus or {}, "inventory": c.inventory or [], "level": c.level,
         "risorse": risorse.possedute(c, stats)}, modificatori.del_portatore(object_session(c), c))


def npc_input(n: Npc) -> dict:
    """Dati per le regole di un PNG portatore di risorse (D29): le sue righe di statistica e le risorse che ha."""
    db = object_session(n)
    stats = statistiche.righe_png(db, n.id)
    return rules.con_modificatori({"stats": stats, "risorse": risorse.possedute(n, stats)},
                                  modificatori.del_portatore(db, n))


def bearer_input(p: Character | Npc) -> dict:
    return rules_input(p) if isinstance(p, Character) else npc_input(p)


def rules_input(c: Character) -> dict:
    """Dati per le regole, con l'equipaggiamento già applicato (colonna Oggetti, equip, item_bonus)."""
    return rules.apply_equipment(raw_input(c))


def maxes_of(ri: dict) -> dict:
    """Massimi delle risorse che la scheda possiede, con la chiave delle API: hp, mp, sp e le altre (es. ki)."""
    return rules.resource_maxes(ri)


def maxes(c: Character) -> dict:
    return maxes_of(rules_input(c))


def resources_of(ri: dict) -> dict:
    """Valori attuali delle risorse possedute, con la chiave delle API (una risorsa mai toccata vale il massimo)."""
    return rules.resource_values(ri)


def resources(c: Character) -> dict:
    return resources_of(rules_input(c))


def inventory_out(ri: dict) -> list[dict]:
    t = rules.totals(ri["stats"])
    return [{**it, "unmet": rules.unmet_requirements(ri, it, t)} for it in ri["inventory"]]


def stats_out(stats: list[dict], master: bool = True) -> list[dict]:
    """Righe di statistica per le risposte: senza i campi interni (`stat_id`, `flags`, `mods`), con il totale.
    Una statistica toccata da un modificatore porta in `modificatori` la spiegazione del calcolo (D17): base, valore,
    applicati e scartati con il motivo."""
    out = []
    for r in stats:
        riga = {**statistiche.pubblica(r), "note": r.get("note"), "total": rules.stat_total(r)}
        sp = rules.stat_spiegazione(r)
        if sp:
            riga["modificatori"] = spiegazione_per(sp, master)
        out.append(riga)
    return out


def spiegazione_per(sp: dict | None, master: bool) -> dict | None:
    return calcolo.spiegazione_per(sp, master)


def derived_out(ri: dict, master: bool = True) -> list[dict]:
    """Le derivate per le risposte, con la spiegazione dei modificatori adatta a chi legge."""
    out = rules.derived(ri)
    for d in out:
        if d.get("modificatori"):
            d["modificatori"] = spiegazione_per(d["modificatori"], master)
    return out


def num_out(v):
    return rules.clean(rules.num(v))


def profile_out(p: dict | None) -> dict:
    p = p or {}
    return {k: str(p.get(k) or "").strip() for k in PROFILE_KEYS}


def character_out(c: Character, master: bool = False) -> dict:
    """La scheda di un PG. `master` = chi la riceve è il Master: solo lui riceve gli status nascosti al giocatore
    (D53). Senza indicarlo vale la forma per i giocatori."""
    ri = rules_input(c)
    combat = {"position": "Mischia", "turn": 1, "cooldowns": [], "log": [], **(c.combat or {})}
    # le ricariche delle abilità del catalogo sono righe per abilità (app/ricariche.py; D86: non per istanza; D73:
    # anche lunghe mesi o anni, in tempo di gioco), con il nome letto adesso dal catalogo; dopo, i promemoria scritti
    # a mano di prima
    combat["cooldowns"] = [*ricariche.di(object_session(c), c),
                           *(x for x in combat.get("cooldowns") or []
                             if not isinstance(x.get("istanza_id"), int) and not isinstance(x.get("abilita_id"), int))]
    le_classi = classi.di(object_session(c), c)
    out = {
        "id": c.id, "owner_id": c.owner_id, "owner_name": c.owner.display_name if c.owner else "",
        # passo 11: `classe` = il nome della classe attuale, letto dal catalogo (`classi` = tutte quelle acquisite,
        # per id); `razza` = la razza del catalogo. `classe_vecchia` e `profile.razza` sono i testi scritti prima
        # del catalogo: dato di prima, solo da leggere (D59)
        "name": c.name, "classe": le_classi[-1]["nome"] if le_classi else "", "classe_vecchia": c.classe or "",
        "classi": le_classi, "razza": razze.di(object_session(c), c),
        "level": c.level, "exp_pct": num_out(c.exp_pct),
        "regno": c.regno, "pvp": c.pvp, "gilda": {"nome": "", "ruolo": "", **(c.gilda or {})},
        "profile": profile_out(c.profile), "corone": c.corone, "scellini": c.scellini,
        "stats": stats_out(ri["stats"], master), "item_bonus": c.item_bonus or {},
        "equip": rules.equip({"equip": c.equip}), "magia": rules.magic(ri),
        "resources": resources_of(ri), "risorse": risorse.pubbliche(object_session(c), ri),
        "status": status_istanze.di(object_session(c), c, nascosti=master),
        # le abilità che conosce dal catalogo (passo 7b): l'albero, con l'abilità effettiva di ogni nodo. Quelle
        # scritte sulla scheda prima del catalogo restano in `skills` e `active_skills` (D59)
        "abilita": pg_abilita.di(object_session(c), c, nascosti=master),
        # gli insight applicati (D88): ciò che il programma ha dato da solo quando ha ricevuto di nuovo un'abilità
        # che aveva già; il giocatore può preferire riapprenderla da zero
        "insight": insight_personaggi.di(object_session(c), c, master=master),
        # i titoli del catalogo che possiede (passo 9): nome, rarità, bonus e concessioni letti adesso dal catalogo.
        # Quelli scritti sulla scheda prima del catalogo restano in `titles`, dato di prima solo da leggere (D59)
        "titoli": titoli.di(object_session(c), c),
        # i talenti del catalogo che possiede (passo 10), con la rarità a cui li possiede. Quelli scritti sulla scheda
        # prima del catalogo restano in `talents`, dato di prima solo da leggere (D18, D59)
        "talenti": talenti.di(object_session(c), c),
        **{f: getattr(c, f) or [] for f in LIST_FIELDS},
        "inventory": inventory_out(ri),
        "equipped": rules.equipped_map(ri["inventory"]),
        "item_previews": rules.item_previews(raw_input(c)),
        "combat": combat, "death": c.death,
        "derived": derived_out(ri, master), "totals": rules.totals(ri["stats"]),
        "free_points": rules.free_points(c.level, ri["stats"]),
        "power_rank": rules.power_rank(c.level), "next_talent_level": rules.next_talent_level(c.level),
    }
    return out


def summary_out(c: Character) -> dict:
    ri = rules_input(c)
    return {
        "id": c.id, "owner_id": c.owner_id, "owner_name": c.owner.display_name if c.owner else "",
        "name": c.name, "classe": classi.nome_attuale(object_session(c), c), "classe_vecchia": c.classe or "",
        "level": c.level, "exp_pct": num_out(c.exp_pct),
        "regno": c.regno, "pvp": c.pvp, "gilda": {"nome": "", "ruolo": "", **(c.gilda or {})},
        "power_rank": rules.power_rank(c.level),
        "hp": resources_of(ri).get("hp", 0), "hp_max": maxes_of(ri)["hp"],
    }


def npc_out(n: Npc) -> dict:
    """`razza` = la razza del catalogo ({id, nome}, o null); `race` = il suo nome, per mostrarlo. `race_vecchia` = il
    testo scritto prima del catalogo: dato di prima, solo da leggere (passo 11, D59)."""
    nome = razze.nome_di(object_session(n), n) if n.razza_id is not None else ""
    return {k: getattr(n, k) for k in ("id", "name", "level", "place", "role", "trust",
                                        "knows", "debts", "last", "secret")} | {
        "race": nome, "razza": {"id": n.razza_id, "nome": nome} if n.razza_id is not None else None,
        "race_vecchia": n.race or "",
        "history": n.history or [], "dettaglio": n.dettaglio or "completa", "scheda": scheda_di(n)}


def scheda_di(n: Npc) -> dict | None:
    """La scheda della sezione PNG con nome e livello presi dalle colonne (stanno in un posto solo)."""
    if not n.scheda:
        return None
    return {**n.scheda, "nome": n.name, "livello": n.level, "dettaglio": n.dettaglio, "db_id": n.id}


def issue_out(i: Issue) -> dict:
    return {"id": i.id, "title": i.title, "text": i.text, "sev": i.sev, "resolved": bool(i.resolved),
            "decision": i.decision}


def quest_out(q: dict, names: dict[int, str]) -> dict:
    """Quest della campagna (passo 0c): i PG assegnati sono id; `pg` aggiunge i nomi solo per mostrarli."""
    ids = [i for i in q.get("pg_ids") or [] if isinstance(i, int)]
    return {"id": q.get("id"), "name": q.get("name", ""), "rarity": q.get("rarity", ""), "due": q.get("due", ""),
            "pg_ids": ids, "pg": [{"id": i, "name": names[i]} for i in ids if i in names]}


def quests_out(quests: list, names: dict[int, str]) -> list[dict]:
    return [quest_out(q, names) for q in quests or [] if isinstance(q, dict) and q.get("name")]


def campaign_out(c: Campaign, names: dict[int, str]) -> dict:
    """`names` = {id del PG: nome}, per mostrare a chi è assegnata ogni quest."""
    return {"id": c.id, "name": c.name, "session": c.session, "master_name": c.master_name,
            "open_quests": quests_out(c.open_quests, names)}
