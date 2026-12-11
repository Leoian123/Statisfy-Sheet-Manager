"""D107 — Contrazione: i dati scritti prima del catalogo si buttano (docs/migrazione/archivio/D107.md; DECISIONI.md D107, D5, D59).

- le colonne `characters.skills`, `active_skills`, `stats`, `resources`, `titles`, `talents`, `classe`, la colonna
  `npcs.race` e la chiave `razza` di `characters.profile` non esistono più: né nel database, né nei modelli, né nelle
  risposte delle API;
- un PATCH che invia un campo tolto riceve un 422 che dice dove si fa adesso la stessa cosa;
- il diario allega le abilità e i titoli del catalogo che il personaggio possiede, per id; gli allegati di prima
  sono fotografie e restano com'erano;
- la revisione 0031 avanti e indietro, su un database vuoto, rieseguita."""
from pathlib import Path

from alembic.script import ScriptDirectory
from sqlalchemy import inspect

from app import rules, statistiche
from app.db import SessionLocal, engine
from app.models import Character, JournalEntry, Npc, PgStatistica
from conftest import dai_abilita, id_classe, id_regno
from migrations.runner import _config
from test_journal import J
from test_journal import new as pagina
from test_passo8 import pg_id
from test_passo9 import dai as dai_titolo
from test_passo9 import titolo, togli_titolo

TOLTE_PG = {"classe", "stats", "resources", "titles", "skills", "active_skills", "talents"}
TOLTE_PNG = {"race"}


# ================================================================ lo schema, i modelli, le risposte

def test_the_old_columns_are_gone_from_models_and_database(client):
    assert not TOLTE_PG & {c.name for c in Character.__table__.columns}
    assert not TOLTE_PNG & {c.name for c in Npc.__table__.columns}
    for attr in ("stats_vecchie", "resources_vecchie", "titles", "skills", "active_skills", "talents", "classe"):
        assert not hasattr(Character, attr), attr
    assert not hasattr(Npc, "race")
    with engine.connect() as c:
        assert not TOLTE_PG & {x["name"] for x in inspect(c).get_columns("characters")}
        assert not TOLTE_PNG & {x["name"] for x in inspect(c).get_columns("npcs")}
    assert not hasattr(rules, "LIST_FIELDS")  # D344 (revisione 0074): la scheda non ha più liste con id


def test_the_sheet_has_none_of_the_removed_keys(client, master, p1):
    kid = pg_id(client, master, "Kelvin")
    for h in (master, p1):
        c = client.get(f"/api/characters/{kid}", headers=h).json()
        assert not {"titles", "skills", "active_skills", "talents", "classe_vecchia"} & set(c), sorted(c)
        assert "razza" not in c["profile"]
        # ciò che ha preso il loro posto c'è: statistiche e risorse dalle loro tabelle, il resto dal catalogo
        assert c["stats"] and c["resources"] and c["classe"] == "Domatore"
        assert {"abilita", "titoli", "talenti", "classi", "razza"} <= set(c)
        assert len(c["titoli"]) == 3  # i titoli dell'esempio sono titoli del catalogo
    for riga in client.get("/api/characters", headers=master).json():
        assert "classe_vecchia" not in riga
    for n in client.get("/api/npcs", headers=master).json():
        assert "race_vecchia" not in n and {"race", "razza"} <= set(n)


def test_a_new_character_has_only_catalog_data(client, master, p1):
    r = client.post("/api/characters", json={"name": "Nuovo", "classe_id": id_classe("Guerriero"), "regno_id": id_regno("valeria"),
                                             "stats": {"STR": 20, "DEX": 15, "VIT": 15, "INT": 10}}, headers=p1)
    assert r.status_code == 201, r.text
    c = r.json()
    assert c["classe"] == "Guerriero" and c["razza"]["nome"] == "Umano" and "razza" not in c["profile"]
    assert not {"titles", "skills", "active_skills", "talents", "classe_vecchia"} & set(c)


# ================================================================ il PATCH

def test_patching_a_removed_field_is_a_clear_422(client, master, p1):
    kid = pg_id(client, master, "Kelvin")
    url = f"/api/characters/{kid}"
    for campo, valore, dove in (("titles", [], "Titoli"), ("talents", [], "Talenti"), ("skills", [], "Abilità"),
                                ("active_skills", [], "Abilità"), ("classe", "Mago", "Classi")):
        for h in (master, p1):  # non esiste per nessuno: nemmeno il giocatore riceve più «solo il Master»
            r = client.patch(url, json={campo: valore}, headers=h)
            assert r.status_code == 422 and f"«{campo}» non esiste più" in r.json()["detail"] and dove in r.json()["detail"], r.text
    r = client.patch(url, json={"rimossi": {"titles": ["el-1"]}}, headers=master)
    assert r.status_code == 422 and "«rimossi» non esiste più" in r.json()["detail"]
    r = client.patch(url, json={"profile": {"razza": "Elfo"}}, headers=master)
    assert r.status_code == 422 and "«profile.razza» non esiste più" in r.json()["detail"]
    r = client.patch(url, json={"profile": {"razza": ""}}, headers=master)  # nemmeno vuota: il campo non c'è
    assert r.status_code == 422
    # il resto del profilo si scrive come prima, e nel database non entra nessuna `razza`
    r = client.patch(url, json={"profile": {"eta": "27", "capelli": " neri "}}, headers=master)
    assert r.status_code == 200 and r.json()["profile"]["eta"] == "27" and r.json()["profile"]["capelli"] == "neri"
    with SessionLocal() as db:
        assert "razza" not in db.get(Character, kid).profile
    # D344 (revisione 0074): nemmeno i famigli sono una lista della scheda
    r = client.patch(url, json={"pets": [{"name": "Brina", "species": "Volpe", "lvl": 1}]}, headers=master)
    assert r.status_code == 422 and "«pets» non esiste più" in r.json()["detail"]


# ================================================================ il diario

def test_the_journal_attaches_a_held_catalog_title_by_id(client, master, p1):
    kid = pg_id(client, master, "Kelvin")
    tid = titolo(client, master, "Amico dei Wyrm", rarita="epico", descrizione="I Wyrm non lo attaccano per primi.")["id"]
    prima = client.get(f"{J}/attachables?char_id={kid}", headers=p1).json()["title"]
    assert str(tid) not in {x["ref"] for x in prima}
    assert all(x["ref"].isdigit() for x in prima) and len(prima) == 3  # i titoli del catalogo che ha, per id
    assert pagina(client, p1, char_id=kid, attachments=[{"kind": "title", "ref": str(tid)}]).status_code == 422  # non lo ha
    dai_titolo(client, master, kid, tid)
    scelta = next(x for x in client.get(f"{J}/attachables?char_id={kid}", headers=p1).json()["title"] if x["ref"] == str(tid))
    assert scelta == {"ref": str(tid), "label": "Amico dei Wyrm", "rarity": "Epico", "detail": "I Wyrm non lo attaccano per primi."}
    r = pagina(client, p1, char_id=kid, attachments=[{"kind": "title", "ref": str(tid)}])
    assert r.status_code == 201, r.text
    assert r.json()["attachments"] == [{"kind": "title", "ref": str(tid), "label": "Amico dei Wyrm",
                                        "detail": "I Wyrm non lo attaccano per primi.", "rarity": "Epico"}]
    # un nome non è un riferimento
    for ref in ("Amico dei Wyrm", "Artigiano Talentuoso", "999999", "1e3"):
        assert pagina(client, p1, char_id=kid, attachments=[{"kind": "title", "ref": ref}]).status_code == 422, ref
    assert pagina(client, p1, attachments=[{"kind": "title", "ref": str(tid)}]).status_code == 422  # senza personaggio


def test_the_journal_attaches_a_known_catalog_ability_by_instance_id(client, master, p1, p2):
    kid = pg_id(client, master, "Kelvin")
    # le abilità che ha già: nessuna. I bonus dei suoi tre titoli di esempio sono statistiche dei titoli (D113 §3)
    prima = client.get(f"{J}/attachables?char_id={kid}", headers=p1).json()["skill"]
    assert prima == []
    a = dai_abilita(client, master, kid, "Domare", grado=6, descrizione="Calma una creatura selvatica.")
    iid = a["istanza_id"]
    [s] = [x for x in client.get(f"{J}/attachables?char_id={kid}", headers=p1).json()["skill"] if x not in prima]
    assert s == {"ref": str(iid), "label": "Domare", "rarity": None, "detail": "Skill · Grado 6 · Calma una creatura selvatica."}
    r = pagina(client, p1, char_id=kid, attachments=[{"kind": "skill", "ref": str(iid)}])
    assert r.status_code == 201, r.text
    assert r.json()["attachments"] == [{"kind": "skill", "ref": str(iid), "label": "Domare", "rarity": None,
                                        "detail": "Skill · Grado 6 · Calma una creatura selvatica."}]
    # né il nome, né l'id della definizione del catalogo, né l'istanza di un altro personaggio
    eid = pg_id(client, master, "Eric")
    altra = dai_abilita(client, master, eid, "Domare")["istanza_id"]
    refs = ["Domare", "999999", str(altra)] + ([str(a["abilita_id"])] if a["abilita_id"] != iid else [])
    for ref in refs:
        assert pagina(client, p1, char_id=kid, attachments=[{"kind": "skill", "ref": ref}]).status_code == 422, ref
    assert pagina(client, p1, attachments=[{"kind": "skill", "ref": str(iid)}]).status_code == 422  # senza personaggio


def test_saved_attachments_are_snapshots_and_stay(client, master, p1):
    """Un allegato di prima (per nome) o di un titolo che il PG non ha più resta com'era quando la pagina si modifica;
    non se ne può però aggiungere uno che non si possiede."""
    kid = pg_id(client, master, "Kelvin")
    tid = titolo(client, master, "Di passaggio", rarita="raro", descrizione="Lo ha per poco.")["id"]
    dai_titolo(client, master, kid, tid)
    e = pagina(client, p1, char_id=kid, attachments=[{"kind": "title", "ref": str(tid)}]).json()
    vecchi = [{"kind": "skill", "ref": "Cooking", "label": "Cooking", "detail": "Grado 10 · Craft", "rarity": None},
              {"kind": "title", "ref": "Artigiano Talentuoso", "label": "Artigiano Talentuoso", "detail": "DEX +5", "rarity": "Raro"}]
    with SessionLocal() as db:  # una pagina scritta prima della contrazione: allegati per nome
        riga = db.get(JournalEntry, e["id"])
        riga.attachments = [*riga.attachments, *vecchi]
        db.commit()
    togli_titolo(client, master, kid, tid)
    letta = client.get(f"{J}/{e['id']}", headers=p1).json()
    assert len(letta["attachments"]) == 3  # si leggono tutti, com'erano
    inviati = [{"kind": a["kind"], "ref": a["ref"]} for a in letta["attachments"]]
    r = client.patch(f"{J}/{e['id']}", json={"version": letta["version"], "body": "Riscritta.", "attachments": inviati}, headers=p1)
    assert r.status_code == 200, r.text
    assert r.json()["attachments"] == letta["attachments"]
    # ciò che non era già sulla pagina e non si possiede non si aggiunge
    r = client.patch(f"{J}/{e['id']}", json={"attachments": [*inviati, {"kind": "skill", "ref": "Crafting"}]}, headers=p1)
    assert r.status_code == 422
    # e su una pagina nuova quelle fotografie non si possono ricreare
    assert pagina(client, p1, char_id=kid, attachments=[{"kind": "skill", "ref": "Cooking"}]).status_code == 422


# ================================================================ la revisione 0031

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0031").module


def _colonne(conn, tabella: str) -> dict[str, dict]:
    return {c["name"]: c for c in inspect(conn).get_columns(tabella)}


# ================================================================ la revisione 0035: `pg_statistica.titoli`

FILE_0035 = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0035_contrazione_titoli_scritti.py"


def test_the_hand_written_titles_number_is_gone(client, master, p1):
    """Il numero «Titoli» scritto a mano prima del passo 9 non c'è più: modello, database, scheda, PATCH."""
    assert "titoli" not in {c.name for c in PgStatistica.__table__.columns} and not hasattr(PgStatistica, "titoli_vecchi")
    with engine.connect() as c:
        assert "titoli" not in _colonne(c, "pg_statistica")
    kid = pg_id(client, master, "Kelvin")
    for h in (master, p1):
        c = client.get(f"/api/characters/{kid}", headers=h).json()
        assert c["stats"] and all("titoli_vecchi" not in r and "titoli" in r for r in c["stats"])
    with SessionLocal() as db:
        assert all("titoli_vecchi" not in r for r in statistiche.righe(db.get(Character, kid)))
    # la scheda rimanda le righe com'erano: si salvano. Il campo tolto non esiste più: 422
    stats = client.get(f"/api/characters/{kid}", headers=master).json()["stats"]
    assert client.patch(f"/api/characters/{kid}", json={"stats": stats}, headers=master).status_code == 200
    r = client.patch(f"/api/characters/{kid}", json={"stats": [{**stats[0], "titoli_vecchi": 5}, *stats[1:]]}, headers=master)
    assert r.status_code == 422
    for nome in ("models.py", "statistiche.py", "schemas.py", "rules.py", "serialize.py", "routers/characters.py"):
        assert "titoli_vecchi" not in (Path(__file__).resolve().parent.parent / "app" / nome).read_text(encoding="utf-8"), nome


def test_no_code_reads_the_removed_columns():
    """Nessun modulo dell'app nomina più i dati di prima come attributi di un personaggio o di un PNG."""
    app = Path(__file__).resolve().parent.parent / "app"
    vietati = ("stats_vecchie", "resources_vecchie", "classe_vecchia", "race_vecchia", ".active_skills", "c.skills", "char.skills",
               "char.titles", "c.titles", "c.talents", "n.race", "titoli_vecchi")
    for f in app.rglob("*.py"):
        testo = f.read_text(encoding="utf-8")
        for v in vietati:
            assert v not in testo, f"{f.name}: {v}"
