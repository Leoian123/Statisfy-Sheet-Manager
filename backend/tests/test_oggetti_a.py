"""Oggetti, pacchetto A: le fondamenta (docs/migrazione/archivio/OGGETTI_A.md; D159–D163, D168, D169; D59).

- le categorie sono un albero di voci con più genitori, con la tassonomia dell'autore come seed (D159, D160, D169);
- la definizione è una voce del catalogo con categorie, slot (alternative di insiemi di slot), requisiti per id,
  valore in corone, peso, durabilità massima, se si impila (D161, D163); il denaro è un oggetto (D161);
- l'istanza ha un portatore (PG, PNG o esemplare di creatura), una quantità, la durabilità attuale (D163);
- il Master dà e sposta, il giocatore no (D168); le copie impilabili si uniscono;
- la revisione 0049 toglie inventario, bonus a mano e monete dalla scheda, avanti e indietro (D161, D59)."""
import logging

import pytest
from alembic import command
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError

from app import config, rules
from app import oggetti as OG
from app.db import SessionLocal, engine
from app.models import _SLOT, Character, CreaturaIstanza, OggettoIstanza
from migrations.runner import _config, prepara, verifica
from test_passo7b import npc_id
from test_passo8 import pg_id

CAT = "/api/catalogo/oggetti"
CATEGORIE = "/api/catalogo/categorie-oggetti"
O = "/api/oggetti"


# ---------------------------------------------------------------- aiuti

def sezione(client, h) -> dict:
    r = client.get(CAT, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def cat_id(dati: dict, nome: str) -> int:
    return next(c["id"] for c in dati["categorie"] if c["nome"] == nome)


def ogg(dati: dict, oid: int) -> dict:
    return next(o for o in dati["oggetti"] if o["id"] == oid)


def nuovo(client, h, atteso=201, **campi) -> dict:
    r = client.post(CAT, json=campi, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def dai(client, h, oggetto_id, tipo, pid, quantita=1, atteso=200) -> dict:
    r = client.post(f"{O}/dai", json={"oggetto_id": oggetto_id, "portatore": {"tipo": tipo, "id": pid},
                                      "quantita": quantita}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def sposta(client, h, istanza_id, tipo, pid, quantita=None, atteso=200) -> dict:
    corpo = {"portatore": {"tipo": tipo, "id": pid}, **({"quantita": quantita} if quantita is not None else {})}
    r = client.post(f"{O}/istanze/{istanza_id}/sposta", json=corpo, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def istanze(client, h, tipo, pid) -> list[dict]:
    r = client.get(f"{O}/{tipo}/{pid}", headers=h)
    assert r.status_code == 200, r.text
    return r.json()["istanze"]


def moneta(client, h, nome="Corona") -> dict:
    return next(o for o in sezione(client, h)["oggetti"] if o["nome"] == nome)


# ---------------------------------------------------------------- categorie (D159, D160, D169)

def test_seed_taxonomy_is_the_authors_tree(client, master):
    dati = sezione(client, master)
    per_id = {c["id"]: c for c in dati["categorie"]}
    radici = sorted(c["nome"] for c in dati["categorie"] if not c["genitori"])
    assert radici == sorted(m for m, _ in OG.TASSONOMIA)
    assert "Libri" in radici  # D169: macro categoria Libri
    sotto = lambda nome: sorted(per_id[g]["nome"] for g in next(c for c in dati["categorie"] if c["nome"] == nome)["genitori"])
    assert sotto("Munizioni") == ["Equipaggiamento"]  # D169
    assert sotto("Armi magiche") == ["Armi"] and sotto("Armi") == ["Equipaggiamento"]
    assert sotto("Monete") == ["Valori"]
    attese = sum(1 + len(f) for _, f in OG.TASSONOMIA) + sum(len(f) for _, f in OG.SOTTO)
    assert len(dati["categorie"]) == attese


def test_a_category_can_have_more_parents_and_no_cycles(client, master):
    dati = sezione(client, master)
    armi, reliquie = cat_id(dati, "Armi"), cat_id(dati, "Reliquie")
    r = client.post(CATEGORIE, json={"nome": "Armi leggendarie", "genitori": [armi, reliquie]}, headers=master)
    assert r.status_code == 201, r.text
    nuova = next(c for c in r.json()["categorie"] if c["id"] == r.json()["id"])
    assert nuova["genitori"] == sorted([armi, reliquie])
    eq = cat_id(dati, "Equipaggiamento")
    # Equipaggiamento sotto Armi leggendarie: Armi leggendarie sta già sotto Equipaggiamento (via Armi)
    r = client.patch(f"{CATEGORIE}/{eq}", json={"genitori": [nuova["id"]]}, headers=master)
    assert r.status_code == 422 and "cicli" in r.json()["detail"]
    r = client.patch(f"{CATEGORIE}/{armi}", json={"genitori": [armi]}, headers=master)
    assert r.status_code == 422
    with SessionLocal() as db:
        assert {eq, armi, reliquie} <= OG.antenati(db, nuova["id"])


def test_categories_carry_no_behaviour(client, master):
    """D159: un oggetto sotto «Monete» non diventa denaro e uno sotto «Armi a due mani» non occupa due slot: lo dicono i
    pezzi dell'oggetto. Lo stesso oggetto sotto altre categorie si dà e si impila allo stesso modo."""
    dati = sezione(client, master)
    a = nuovo(client, master, nome="Gettone", categorie=[cat_id(dati, "Monete")], impilabile=False)["id"]
    b = nuovo(client, master, nome="Lancia", categorie=[cat_id(dati, "Armi a due mani")])["id"]
    assert ogg(sezione(client, master), b)["slot"] == []
    pid = pg_id(client, master, "Kelvin")
    assert len(dai(client, master, a, "pg", pid, 3)["ids"]) == 3  # non si impila: tre istanze, categoria o no


def test_player_cannot_touch_the_item_catalog(client, p1):
    assert client.get(CAT, headers=p1).status_code == 403
    assert client.post(CATEGORIE, json={"nome": "X"}, headers=p1).status_code == 403
    assert client.post(CAT, json={"nome": "X"}, headers=p1).status_code == 403


# ---------------------------------------------------------------- definizione (D163, D161)

def test_coins_are_stackable_items_under_values_coins(client, master):
    dati = sezione(client, master)
    monete = cat_id(dati, "Monete")
    corona, scellino = moneta(client, master, "Corona"), moneta(client, master, "Scellino")
    assert corona["categorie"] == [monete] and scellino["categorie"] == [monete]
    assert corona["impilabile"] and scellino["impilabile"]
    assert corona["valore"] == 1  # D161: una Corona vale 1, l'unità di conto
    assert 0 < scellino["valore"] < corona["valore"]  # una frazione di corona (seed provvisorio, D26)


def test_definition_holds_slots_requirements_and_numbers(client, master):
    dati = sezione(client, master)
    stat = {s["codice"]: s["id"] for s in dati["statistiche"]}
    r = nuovo(client, master, nome="Lancia di Thanatos", descrizione="Una promessa.",
              categorie=[cat_id(dati, "Armi a due mani"), cat_id(dati, "Armi magiche")],
              slot=[["manoPrincipale", "manoSecondaria"]],
              requisiti=[{"statistica_id": stat["DEX"], "valore": 300}], livello_richiesto=70,
              valore=1200, peso=6, durabilita_max=200, alias=["Promessa"])
    o = ogg(r, r["id"])
    assert o["slot"] == [["manoPrincipale", "manoSecondaria"]]  # un'alternativa di due slot: nessun caso «due mani»
    assert o["requisiti"] == [{"statistica_id": stat["DEX"], "codice": "DEX", "valore": 300}]
    assert (o["livello_richiesto"], o["valore"], o["peso"], o["durabilita_max"]) == (70, 1200, 6, 200)
    assert len(o["categorie"]) == 2 and o["alias"] == ["Promessa"] and not o["impilabile"]
    r = nuovo(client, master, nome="Anello d'ottone", slot=[["anello1"], ["anello2"], ["anello1"]])
    assert ogg(r, r["id"])["slot"] == [["anello1"], ["anello2"]]  # due alternative, la doppia si conta una volta
    # bastano id e nome (D6): il resto vuoto = non definito
    r = nuovo(client, master, nome="Cosa")
    o = ogg(r, r["id"])
    assert (o["valore"], o["peso"], o["durabilita_max"], o["livello_richiesto"], o["slot"], o["categorie"]) == \
        (None, None, None, None, [], [])


@pytest.mark.parametrize("campi", [
    {"slot": [["coda"]]}, {"slot": [[]]}, {"slot": [["testa", "testa"]]},
    {"requisiti": [{"statistica_id": 999999, "valore": 5}]}, {"valore": -1}, {"durabilita_max": 0},
    {"categorie": [999999]},
])
def test_invalid_definitions_are_refused(client, master, campi):
    r = client.post(CAT, json={"nome": "Sbagliato", **campi}, headers=master)
    assert r.status_code in (404, 422), r.text


def test_changing_slots_takes_a_worn_copy_off(client, master):
    r = nuovo(client, master, nome="Elmo", slot=[["testa"]])
    oid = r["id"]
    pid = pg_id(client, master, "Kelvin")
    iid = dai(client, master, oid, "pg", pid)["ids"][0]
    with SessionLocal() as db:  # indossare arriva con il pacchetto B: qui si scrive l'alternativa a mano
        db.get(OggettoIstanza, iid).alternativa = 1
        db.commit()
    assert next(x for x in istanze(client, master, "pg", pid) if x["id"] == iid)["indossata"] == ["testa"]
    client.patch(f"{CAT}/{oid}", json={"descrizione": "Di ferro."}, headers=master)
    assert next(x for x in istanze(client, master, "pg", pid) if x["id"] == iid)["alternativa"] == 1
    client.patch(f"{CAT}/{oid}", json={"slot": [["collo"]]}, headers=master)
    assert next(x for x in istanze(client, master, "pg", pid) if x["id"] == iid)["alternativa"] is None


def test_slot_keys_match_the_database_vocabulary():
    assert tuple(rules.SLOT_KEYS) == _SLOT == OG.SLOT


def test_an_item_definition_is_a_catalog_entry_that_can_be_a_source(client, master):
    """D163, D113: la definizione è una voce del catalogo, quindi può essere la fonte di una concessione
    (`concessione.fonte_id` → `voce.id`). Ciò che concede arriva con il pacchetto B."""
    r = nuovo(client, master, nome="Amuleto")
    from app.models import Concessione, Voce
    with SessionLocal() as db:
        v = db.get(Voce, r["id"])
        assert v.tipo == "oggetto"
        fk = {(f.column.table.name, f.column.name) for f in Concessione.__table__.c.fonte_id.foreign_keys}
        assert fk == {("voce", "id")}


# ---------------------------------------------------------------- istanze: dare, spostare, togliere (D168)

def test_master_gives_stackable_items_into_one_instance(client, master):
    pid = pg_id(client, master, "Kelvin")
    c = moneta(client, master)["id"]
    # D459 (revisione 0105): i PG d'esempio hanno già le corone del kit comune
    prima = next(o for o in sezione(client, master)["oggetti"] if o["id"] == c)["copie"]
    a = dai(client, master, c, "pg", pid, 20)
    b = dai(client, master, c, "pg", pid, 5)
    assert a["ids"] == b["ids"]
    pila = next(x for x in istanze(client, master, "pg", pid) if x["oggetto_id"] == c)
    assert pila["quantita"] == 20 + 5 and pila["nome"] == "Corona" and pila["indossata"] == []
    # nel catalogo le copie nel mondo sono le quantità, non le pile
    assert next(o for o in sezione(client, master)["oggetti"] if o["id"] == c)["copie"] == prima + 25
    # la scheda mostra le istanze, per id
    sch = client.get(f"/api/characters/{pid}", headers=master).json()
    assert [x["id"] for x in sch["oggetti"]] == [x["id"] for x in istanze(client, master, "pg", pid)]


def test_non_stackable_items_give_one_instance_per_copy_with_full_durability(client, master):
    oid = nuovo(client, master, nome="Spada", slot=[["manoPrincipale"], ["manoSecondaria"]], durabilita_max=80)["id"]
    pid = pg_id(client, master, "Kelvin")
    ids = dai(client, master, oid, "pg", pid, 2)["ids"]
    assert len(ids) == 2
    mie = [x for x in istanze(client, master, "pg", pid) if x["oggetto_id"] == oid]
    assert [(x["quantita"], x["durabilita"], x["durabilita_max"]) for x in mie] == [(1, 80, 80), (1, 80, 80)]


def test_move_part_of_a_stack_and_merge_at_destination(client, master):
    kel, cor = pg_id(client, master, "Kelvin"), pg_id(client, master, "Corax")
    c = moneta(client, master)["id"]
    pila = dai(client, master, c, "pg", kel, 30)["ids"][0]
    dai(client, master, c, "pg", cor, 4)
    r = sposta(client, master, pila, "pg", cor, quantita=10)
    assert [x["quantita"] for x in r["da"]["istanze"] if x["oggetto_id"] == c] == [30 - 10]
    assert [x["quantita"] for x in r["a"]["istanze"] if x["oggetto_id"] == c] == [4 + 10]
    r = sposta(client, master, pila, "pg", cor)  # tutta: si unisce alla pila di Corax e la sua istanza sparisce
    assert not [x for x in r["da"]["istanze"] if x["oggetto_id"] == c]
    assert [x["quantita"] for x in r["a"]["istanze"] if x["oggetto_id"] == c] == [4 + 30]
    sposta(client, master, r["id"], "pg", cor, atteso=422)  # già sua
    sposta(client, master, r["id"], "pg", kel, quantita=10 ** 6, atteso=422)  # più di quante ne ha


def test_items_move_to_an_npc_and_to_a_creature(client, master):
    oid = nuovo(client, master, nome="Chiave del faro")["id"]
    kel = pg_id(client, master, "Kelvin")
    iid = dai(client, master, oid, "pg", kel)["ids"][0]
    png = npc_id()
    r = sposta(client, master, iid, "npc", png)
    assert iid in [x["id"] for x in r["a"]["istanze"]] and iid not in [x["id"] for x in r["da"]["istanze"]]
    from app import creature
    with SessionLocal() as db:
        es = creature.nuovo_esemplare(db, creature.trova_o_crea(db, "Lupo"), livello=3)
        db.commit()
        eid = es.id
    r = sposta(client, master, iid, "creatura", eid)
    assert [x["nome"] for x in r["a"]["istanze"]] == ["Chiave del faro"]
    with SessionLocal() as db:  # tolto il portatore, le sue istanze se ne vanno con lui
        db.delete(db.get(CreaturaIstanza, eid))
        db.commit()
        assert db.get(OggettoIstanza, iid) is None


def test_remove_part_of_a_stack_or_the_whole_instance(client, master):
    pid = pg_id(client, master, "Kelvin")
    c = moneta(client, master, "Scellino")["id"]
    iid = dai(client, master, c, "pg", pid, 12)["ids"][0]
    r = client.delete(f"{O}/istanze/{iid}?quantita=5", headers=master)
    assert r.status_code == 200 and next(x for x in r.json()["da"]["istanze"] if x["id"] == iid)["quantita"] == 12 - 5
    assert client.delete(f"{O}/istanze/{iid}?quantita=8", headers=master).status_code == 422
    r = client.delete(f"{O}/istanze/{iid}?quantita=7", headers=master)  # a zero l'istanza sparisce
    assert r.status_code == 200 and iid not in [x["id"] for x in r.json()["da"]["istanze"]]
    assert client.delete(f"{O}/istanze/{iid}", headers=master).status_code == 404


def test_player_cannot_give_from_the_catalog_or_use_the_master_routes(client, master, p1):
    """D168, D180: dare dal catalogo e spostare o togliere gli oggetti di qualunque portatore sono rotte del Master.
    Il giocatore passa e butta gli oggetti del suo PG dalla scheda (`test_oggetti_d.py`)."""
    pid = pg_id(client, master, "Kelvin")
    c = moneta(client, master)["id"]
    iid = dai(client, master, c, "pg", pid, 3)["ids"][0]
    assert client.post(f"{O}/dai", json={"oggetto_id": c, "portatore": {"tipo": "pg", "id": pid}}, headers=p1).status_code == 403
    assert client.post(f"{O}/istanze/{iid}/sposta", json={"portatore": {"tipo": "pg", "id": pid}}, headers=p1).status_code == 403
    assert client.delete(f"{O}/istanze/{iid}", headers=p1).status_code == 403
    assert client.get(f"{O}/pg/{pid}", headers=p1).status_code == 403
    altro = next(x for x in client.get("/api/characters", headers=master).json() if x["name"] == "Eric")["id"]
    sua = dai(client, master, c, "pg", altro, 2)["ids"][0]  # di un altro giocatore: nemmeno dalla scheda
    assert client.post(f"/api/characters/{altro}/oggetti/{sua}/butta", headers=p1).status_code == 404
    # ma vede le copie del suo PG sulla scheda
    sch = client.get(f"/api/characters/{pid}", headers=p1)
    assert sch.status_code == 200 and [x["id"] for x in sch.json()["oggetti"]] == [iid]


def test_archived_items_are_not_given_but_copies_stay(client, master):
    pid = pg_id(client, master, "Kelvin")
    oid = nuovo(client, master, nome="Vecchia mappa")["id"]
    iid = dai(client, master, oid, "pg", pid)["ids"][0]
    assert client.post(f"{CAT}/{oid}/archivia", headers=master).status_code == 200
    dai(client, master, oid, "pg", pid, atteso=422)
    assert next(x for x in istanze(client, master, "pg", pid) if x["id"] == iid)["archiviato"] is True


def test_database_allows_exactly_one_holder(client, master):
    oid = nuovo(client, master, nome="Sasso")["id"]
    with SessionLocal() as db:
        db.add(OggettoIstanza(oggetto_id=oid, quantita=1))
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()
        kel = db.scalar(select(Character.id).where(Character.name == "Kelvin"))
        db.add(OggettoIstanza(oggetto_id=oid, quantita=1, pg_id=kel, npc_id=npc_id()))
        with pytest.raises(IntegrityError):
            db.flush()


# ---------------------------------------------------------------- la scheda senza inventario (D161, D59)

@pytest.mark.parametrize("campo,valore", [("inventory", []), ("corone", 5), ("scellini", 1), ("item_bonus", {}),
                                          ("equip", {"difesa": 1})])
def test_removed_sheet_fields_answer_422(client, master, p1, campo, valore):
    pid = pg_id(client, master, "Kelvin")
    for h in (master, p1):
        r = client.patch(f"/api/characters/{pid}", json={campo: valore}, headers=h)
        assert r.status_code == 422 and "non esiste più" in r.json()["detail"], r.text


def test_sheet_has_no_written_inventory_or_coins(client, master):
    pid = pg_id(client, master, "Kelvin")
    sch = client.get(f"/api/characters/{pid}", headers=master).json()
    for k in ("inventory", "equipped", "item_previews", "corone", "scellini", "item_bonus", "equip"):
        assert k not in sch
    # gli oggetti che ha sono istanze del catalogo (dal pacchetto B, D170, quelli che la sua classe gli ha consegnato)
    assert all(isinstance(x["oggetto_id"], int) for x in sch["oggetti"])


def test_new_character_starts_with_the_class_items_only(client, p2):
    from conftest import KIT_COMUNE, id_classe, id_regno
    body = {"name": "Brina", "classe_id": id_classe("Guerriero"), "stats": {"STR": 20, "DEX": 15, "VIT": 15, "INT": 10},
            "regno_id": id_regno("valeria")}
    r = client.post("/api/characters", json=body, headers=p2)
    assert r.status_code == 201, r.text
    # D170 (pacchetto B): solo l'equipaggiamento iniziale della classe, che è una concessione di oggetti; dalla
    # revisione 0105 (D459) anche il kit comune, con le sue 20 corone
    assert sorted(x["nome"] for x in r.json()["oggetti"]) == sorted(["Armatura di Cuoio Rinforzato", "Scudo di Legno",
                                                                      "Spada di Ferro", *KIT_COMUNE])


def test_preview_refuses_item_fields(client, master):
    righe = [{"code": k, "iniziale": 10} for k in rules.BASE_STATS]
    for extra in ({"inventory": []}, {"item_bonus": {}}, {"equip": {}}, {"classe_id": 1}):
        assert client.post("/api/rules/preview", json={"stats": righe, **extra}, headers=master).status_code == 422
    assert client.post("/api/rules/preview", json={"stats": righe}, headers=master).status_code == 200


# ---------------------------------------------------------------- revisione 0049

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0049").module


def test_revision_0049_goes_back_and_forth(client, master, caplog):
    rev = revisione()
    assert (rev.revision, rev.down_revision) == ("0049", "0048")
    testo = open(rev.__file__, encoding="utf-8").read()
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo
    pid = pg_id(client, master, "Kelvin")
    dai(client, master, moneta(client, master)["id"], "pg", pid, 7)
    with SessionLocal() as db:  # dal pacchetto B anche l'equipaggiamento iniziale che le classi hanno consegnato (D170)
        n = db.scalar(select(func.count()).select_from(OggettoIstanza))
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0048")
    assert f"{n} istanze di oggetti si perdono" in caplog.text
    with engine.connect() as conn:
        nomi = inspect(conn).get_table_names()
        assert not {"oggetto", "oggetto_istanza", "categoria_oggetto"} & set(nomi)
        colonne = {c["name"]: c for c in inspect(conn).get_columns("characters")}
        assert {"inventory", "item_bonus", "equip", "corone", "scellini"} <= set(colonne)
        assert not colonne["corone"]["nullable"] and colonne["corone"]["default"] is None
    engine.dispose()
    caplog.clear()
    with caplog.at_level(logging.INFO, logger="alembic.runtime.migration"):
        assert prepara(config.DATABASE_URL, copia=False)["da"] == "0048"
    assert verifica(engine) == []
    with SessionLocal() as db:
        nomi = [c["nome"] for c in OG.categorie(db)]
        assert "Monete" in nomi and len(nomi) == len(set(nomi))
        # più le definizioni dell'equipaggiamento iniziale delle classi, che la revisione 0050 riscrive (D170)
        nomi = sorted(o["nome"] for o in OG.definizioni(db))
        assert {"Corona", "Scellino"} <= set(nomi) and len(nomi) == len(set(nomi))
    with engine.connect() as conn:  # rieseguita: tutto c'è già, nulla da fare
        with Operations.context(MigrationContext.configure(conn)):
            rev.upgrade()
    engine.dispose()
    assert verifica(engine) == []


def test_revision_0049_logs_what_the_sheets_lose(client, master, caplog):
    """D161, D59: inventari e monete scritti sulla scheda non si convertono; il registro dice quante schede ne
    avevano."""
    kelvin = pg_id(client, master, "Kelvin")  # prima di tornare indietro: la scheda di oggi legge le tabelle di oggi
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0048")
    import sqlalchemy as sa
    t = sa.Table("characters", sa.MetaData(), sa.Column("id", sa.Integer, primary_key=True),
                 sa.Column("inventory", sa.JSON), sa.Column("corone", sa.Integer))
    with engine.begin() as conn:
        conn.execute(t.update().values(corone=0, inventory=[]))
        conn.execute(t.update().where(t.c.id == kelvin).values(corone=25,
                                                                                       inventory=[{"name": "Spada"}]))
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        prepara(config.DATABASE_URL, copia=False)
    assert "characters.inventory aveva un valore su 1 schede" in caplog.text
    assert "characters.corone aveva un valore su 1 schede" in caplog.text
    assert verifica(engine) == []
