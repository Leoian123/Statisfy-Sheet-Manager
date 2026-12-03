"""Correzioni dopo l'audit «entità, non stringhe» dei passi 7a–7d (docs/migrazione/archivio/AUDIT_7.md).

- A1: la libreria della Forgia indica dio, sfere e categoria per id e non tiene copie di ciò che è della definizione:
  cambiando il catalogo, la libreria mostra subito i valori nuovi;
- A2: un solo punto in cui il nome di un dio diventa un id (`dei.per_nome`), solo per ciò che è stato scritto prima;
- A3: `forge_entries.abilita_id`, `assigned_to` e `npc_id` hanno la loro foreign key; la revisione 0016 avanti e indietro;
- A6: il destinatario di una richiesta lo scrive `decisioni.proponi`;
- A7: nessun servizio importa una rotta, e `forge_entries` è scritta solo da app/libreria_forgia.py;
- il dio di un miracolo è un'etichetta derivata (per riferimento), non il suo nome scritto nella meccanica.
"""
import re
from pathlib import Path

import pytest
from alembic import command
from sqlalchemy import MetaData, Table, func, inspect, select
from sqlalchemy.exc import IntegrityError

from app import abilita, catalogo, config, decisioni, dei, libreria_forgia, rules, sfere, uso
from app import tipi_danno as TD
from app.db import SessionLocal, engine
from app.models import Abilita, Character, ForgeEntry, Npc, Ticket, User
from migrations.runner import _config, prepara, testa as ultima_revisione, verifica
from test_forge import save
from test_passo7a import MIRACLE, SKILL, SPELL, cat, dio, una

APP = Path(__file__).resolve().parent.parent / "app"


def libreria(client, h, kind=None) -> list[dict]:
    return client.get("/api/forge/library" + (f"?kind={kind}" if kind else ""), headers=h).json()


# ---------------------------------------------------------------- A1: id nella voce, nomi letti dal catalogo

def test_library_entries_store_ids_and_no_copies(client, master):
    sk = save(client, master, "skills", {**SKILL, "charId": 1}).json()["entry"]
    sp = save(client, master, "spells", SPELL).json()["entry"]
    mi = save(client, master, "miracles", MIRACLE).json()["entry"]
    c = cat(client, master)
    with SessionLocal() as db:
        vis = sfere.per_codice(db, "Vis").voce_id
        righe = {e.kind: e for e in db.scalars(select(ForgeEntry))}
        assert {k: e.abilita_id for k, e in righe.items()} == {"skills": sk["abilita_id"], "spells": sp["abilita_id"],
                                                               "miracles": mi["abilita_id"]}
        for e in righe.values():  # nulla di ciò che è della definizione, e nessun riepilogo salvato
            assert not set(libreria_forgia.COPIE) & set(e.data), (e.kind, sorted(e.data))
            assert e.summary == "" and "abilita_id" not in e.data
        assert righe["spells"].data["spheres"] == [{"sfera_id": vis, "role": "forma", "traverso": False}]
        assert righe["skills"].data["assignments"][0].keys() == {"char_id", "at", "session"}
        assert righe["skills"].assigned_to == 1
    # ciò che esce dalle API ha i nomi, letti adesso
    assert (mi["data"]["god"], mi["data"]["domain"], mi["data"]["dio_id"]) == ("Luxor", "Luce", dio(c, "Luxor"))
    assert mi["summary"].startswith("Luxor · Guarigione · Lv 1")
    assert sp["data"]["spheres"] == [{"sfera_id": vis, "sphere": "Vis", "role": "forma", "traverso": False}]
    assert sp["summary"].startswith("Lv 1 · Vis · ")
    assert (sk["data"]["categoria"], sk["assigned_name"], sk["data"]["assignments"][0]["name"]) == ("Combattimento", "Kelvin", "Kelvin")
    assert "assegnata a" not in sk["summary"] and sk["summary"].startswith("Combat · ")


def test_library_shows_the_catalog_as_it_is_now(client, master):
    """Il Master rinomina il dio, la sfera, il miracolo e il PG: la libreria mostra subito i nomi nuovi, perché non
    ne ha mai tenuta una copia."""
    sp = save(client, master, "spells", SPELL).json()["entry"]
    mi = save(client, master, "miracles", {**MIRACLE, "charId": 1, "assign": True}).json()["entry"]
    c = cat(client, master)
    luxor = dio(c, "Luxor")
    assert client.patch(f"/api/catalogo/dei/{luxor}", json={"nome": "Lumen"}, headers=master).status_code == 200
    r = client.patch(f"/api/abilita/{mi['abilita_id']}", json={"nome": "Luce Nuova", "descrizione": "Risana molto",
                                                               "potenza_a": 70, "potenza_b": 0.2}, headers=master)
    assert r.status_code == 200, r.text
    with SessionLocal() as db:
        vis = sfere.per_codice(db, "Vis").voce_id
        ignis = sfere.per_codice(db, "Ignis").voce_id
        db.get(Character, 1).name = "Kelvin il Grande"
        db.commit()
    r = client.patch(f"/api/abilita/{sp['abilita_id']}", json={"sfere": [vis, ignis]}, headers=master)
    assert r.status_code == 200, r.text
    dopo = {e["id"]: e for e in libreria(client, master)}
    m = dopo[mi["id"]]
    assert (m["name"], m["data"]["god"], m["data"]["effect"], m["data"]["potenza_a"]) == ("Luce Nuova", "Lumen", "Risana molto", 70.0)
    assert m["summary"].startswith("Lumen · Guarigione · Lv 1") and "potenza 70 + 0,2 × Fede" in m["summary"]
    assert (m["assigned_name"], m["data"]["assignments"][0]["name"]) == ("Kelvin il Grande", "Kelvin il Grande")
    s = dopo[sp["id"]]
    assert [(x["sphere"], x["role"]) for x in s["data"]["spheres"]] == [("Vis", "forma"), ("Ignis", "")]
    assert " · Vis+Ignis · " in s["summary"]
    # la plancia e l'anteprima dell'assegnazione leggono la stessa voce
    board = client.get("/api/forge/board", headers=master).json()
    assert next(e for e in board["library"] if e["id"] == mi["id"])["data"]["god"] == "Lumen"
    pv = client.get(f"/api/forge/entries/{sp['id']}/assign-preview?char_id=1", headers=master).json()
    assert pv["error"] == "" and len(pv["info"]) == 2


def test_forge_builders_emit_ids(client, master):
    """`forge.build` non mette nomi né codici nella voce: `dio_id`, `sfera_id`, `categoria_id`."""
    from app import forge
    from app.routers.forge import _ctx
    with SessionLocal() as db:
        ctx = _ctx(db)
        luxor, vis = dei.per_chiave(db, "luxor").voce_id, sfere.per_codice(db, "Vis").voce_id
        combattimento = abilita.categoria_per_nome(db, "Combat").voce_id
    m, _ = forge.build("miracles", MIRACLE, ctx)
    assert m["dio_id"] == luxor and not {"god", "domain"} & set(m)
    assert m["mech"]["etichette"] == []                       # il dio non si scrive fra le etichette: si deriva all'uso
    s, _ = forge.build("spells", SPELL, ctx)
    assert s["spheres"] == [{"sfera_id": vis, "role": "forma", "traverso": False}]
    k, _ = forge.build("skills", SKILL, ctx)
    assert k["categoria_id"] == combattimento
    assert ctx["categorie_skill"]["Combat"] == combattimento


# ---------------------------------------------------------------- A2: un solo risolutore del nome di un dio

def test_god_names_are_resolved_in_one_place_only(client, master):
    c = cat(client, master)
    with SessionLocal() as db:
        assert dei.per_nome(db, "  LUXOR ").voce_id == dio(c, "Luxor")       # forma di confronto del catalogo
        assert dei.per_nome(db, "Umbris").voce_id == dio(c, "Umbranis")     # un altro nome (alias)
        assert dei.per_nome(db, "Nessuno") is None and dei.per_nome(db, "") is None
        with pytest.raises(TypeError):                                      # `god_of` non cerca più per nome
            rules.god_of(dei.definizioni(db), name="Luxor")
        assert rules.god_of(dei.definizioni(db), key="luxor")["id"] == dio(c, "Luxor")
        # una voce scritta prima: il nome diventa id in `riferimenti`, e `da_forgia` vuole l'id
        vecchia = {"name": "Vecchia Grazia", "god": "Umbris", "domain": "Ombra", "effect": "Vela", "level": 1}
        assert libreria_forgia.riferimenti(db, "miracles", vecchia)["dio_id"] == dio(c, "Umbranis")
        assert "dio_id" not in libreria_forgia.riferimenti(db, "miracles", {**vecchia, "god": "Nessuno"})
        db.rollback()
    for f in APP.rglob("*.py"):  # nessun altro modulo cerca un dio confrontandone il nome
        testo = f.read_text(encoding="utf-8")
        assert not re.search(r"""\[["']name["']\]\s*==\s*entry|g\[["']name["']\]\s*==\s*name""", testo), f.name


def test_old_miracle_entry_is_assigned_through_the_legacy_resolver(client, master):
    with SessionLocal() as db:
        e = ForgeEntry(kind="miracles", name="Vecchia Grazia", summary="Umbranis · Lv 1", session=1, created_at="",
                       data={"name": "Vecchia Grazia", "type": "Miracolo", "god": "Umbris", "domain": "Ombra", "nature": "protezione",
                             "effect": "Un velo d'ombra", "level": 1, "cost": 0, "cd": 0, "vows": ["Taci"],
                             "mech": {"v": 1, "tipo": "miracolo", "tiro_colpire": False,
                                      "effetti": [{"bersaglio": {"lato": "se"}, "azione": {"op": "scudo"},
                                                   "formula": {"base": "fissa", "min": 30}}]}})
        db.add(e)
        db.commit()
        eid = e.id
    prima = next(x for x in libreria(client, master) if x["id"] == eid)
    assert (prima["abilita_id"], prima["summary"]) == (None, "Umbranis · Lv 1")   # senza definizione resta com'è
    r = client.post(f"/api/forge/entries/{eid}/assign", json={"char_id": 1}, headers=master)
    assert r.status_code == 200, r.text
    voce = r.json()["entry"]
    c = cat(client, master)
    assert una(c, voce["abilita_id"])["dio"] == "Umbranis" and voce["data"]["god"] == "Umbranis"
    with SessionLocal() as db:
        e = db.get(ForgeEntry, eid)
        assert e.abilita_id == voce["abilita_id"] and not {"god", "domain", "mech", "dio_id"} & set(e.data)
        # un dio che non c'è: la definizione non nasce, e il messaggio dice che cosa manca
        orfana = ForgeEntry(kind="miracles", name="Senza Dio", summary="", session=1, created_at="",
                            data={"name": "Senza Dio", "god": "Nessuno", "effect": "Nulla", "level": 1})
        db.add(orfana)
        db.commit()
        oid = orfana.id
    r = client.post(f"/api/forge/entries/{oid}/assign", json={"char_id": 1}, headers=master)
    assert r.status_code == 422 and "il dio si indica per id" in r.json()["detail"]


# ---------------------------------------------------------------- il dio come etichetta derivata

def test_miracle_carries_its_god_as_a_derived_label(client, master):
    mi = save(client, master, "miracles", {**MIRACLE, "charId": 1, "assign": True}).json()["entry"]
    c = cat(client, master)
    luxor = dio(c, "Luxor")
    assert una(c, mi["abilita_id"])["mech"]["etichette"] == []        # nella definizione non c'è il nome del dio
    with SessionLocal() as db:
        sue = uso.per_motore(db, db.get(Character, 1))
        mia = next(a for a in sue if a["abilita_id"] == mi["abilita_id"])
        assert mia["mech"]["etichette"] == [TD.rif_voce(luxor)] and mia["mostra"]["etichette"] == ["Luxor"]
        # un'etichetta scritta a mano con il nome di un dio diventa il suo riferimento, come per le sfere
        m = abilita.mech_da_nomi(db, {"v": 1, "tipo": "passiva", "etichette": ["luxor", "Libera"],
                                      "rider": [{"etichetta": "#Umbris", "grado": 1}]}, "skill")
        # D368: un nome che non è una sfera né un dio è un'etichetta del catalogo (nata abbozzo)
        libera = catalogo.trova(db, "etichetta", "Libera").id
        assert m["etichette"] == [TD.rif_voce(luxor), TD.rif_voce(libera)] and m["rider"][0]["etichetta"] == TD.rif_voce(dio(c, "Umbranis"))
        assert abilita.mech_con_nomi(abilita.tabella(db), m)["etichette"] == ["Luxor", "Libera"]
        with pytest.raises(abilita.AbilitaNonValida, match="una sfera o un dio"):
            abilita.mech_da_nomi(db, {"v": 1, "tipo": "passiva", "etichette": [TD.rif_voce(mi["abilita_id"])]}, "skill")


# ---------------------------------------------------------------- A3: foreign key e revisione 0016

def test_forge_entries_foreign_keys(client, master):
    with engine.connect() as conn:
        fk = {f["name"]: f for f in inspect(conn).get_foreign_keys("forge_entries")}
        indici = {i["name"] for i in inspect(conn).get_indexes("forge_entries")}
    assert fk["fk_forge_entries_assigned_to_characters"]["options"].get("ondelete") == "SET NULL"
    assert fk["fk_forge_entries_npc_id_npcs"]["options"].get("ondelete") == "SET NULL"
    assert fk["fk_forge_entries_abilita_id_abilita"]["referred_columns"] == ["voce_id"]
    assert "ondelete" not in fk["fk_forge_entries_abilita_id_abilita"]["options"]
    assert indici >= {"ix_forge_entries_assigned_to", "ix_forge_entries_npc_id", "ix_forge_entries_abilita_id", "ix_forge_entries_kind"}
    for campi in ({"abilita_id": 999999}, {"assigned_to": 999999}, {"npc_id": 999999}):
        with SessionLocal() as db:
            db.add(ForgeEntry(kind="skills", name="X", summary="", session=1, created_at="", data={}, **campi))
            with pytest.raises(IntegrityError):
                db.commit()
    # il PG eliminato: la voce resta e perde il collegamento, da sola
    titolo = {"name": "Eroe del Borgo", "rarity": "Raro", "how": "Ha salvato il borgo", "bonus": [{"code": "STR", "val": 1}],
              "effType": "nessuno", "trigger": "Ha difeso il ponte", "charId": 2}
    r = save(client, master, "titles", titolo)
    assert r.status_code == 201 and r.json()["entry"]["assigned_to"] == 2, r.text
    eid = r.json()["entry"]["id"]
    assert client.delete("/api/characters/2", headers=master).status_code == 204
    voce = next(e for e in libreria(client, master) if e["id"] == eid)
    assert (voce["assigned_to"], voce["assigned_name"]) == (None, None)
    assert voce["data"]["assignments"][0]["name"] == libreria_forgia.PG_ELIMINATO
    # il PNG eliminato: lo stesso
    with SessionLocal() as db:
        n = Npc(name="Comparsa")
        db.add(n)
        db.flush()
        e = ForgeEntry(kind="npcs", name="Comparsa", summary="", session=1, created_at="", data={}, npc_id=n.id)
        db.add(e)
        db.commit()
        eid = e.id
        db.delete(n)
        db.commit()
        db.expire_all()
        assert db.get(ForgeEntry, eid).npc_id is None


def _tabella(conn, nome: str) -> Table:
    return Table(nome, MetaData(), autoload_with=conn)


def test_revision_0016_back_and_forth(client, master):
    sk = save(client, master, "skills", {**SKILL, "charId": 1}).json()["entry"]
    sp = save(client, master, "spells", SPELL).json()["entry"]
    mi = save(client, master, "miracles", {**MIRACLE, "potenzaA": 50, "potenzaB": 0.1}).json()["entry"]
    c = cat(client, master)
    luxor = dio(c, "Luxor")
    with SessionLocal() as db:
        vis = sfere.per_codice(db, "Vis").voce_id
        # un rider con l'etichetta di un dio: riferimento adesso, nome per il programma di prima
        con_rider = abilita.crea(db, "skill", "Zelo", mech={"v": 1, "tipo": "passiva", "etichette": ["Luxor"],
                                                           "rider": [{"etichetta": "Luxor", "grado": 1}]}).voce_id
        db.commit()
        salvate = {e.id: (e.abilita_id, dict(e.data), e.summary) for e in db.scalars(select(ForgeEntry))}
        mech_rider = db.get(Abilita, con_rider).mech
        assert mech_rider["etichette"] == [TD.rif_voce(luxor)]
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0015")
    engine.dispose()
    with engine.connect() as conn:
        assert "abilita_id" not in {x["name"] for x in inspect(conn).get_columns("forge_entries")}
        assert inspect(conn).get_foreign_keys("forge_entries") == []
        assert {i["name"] for i in inspect(conn).get_indexes("forge_entries")} == {"ix_forge_entries_kind"}
        fe = _tabella(conn, "forge_entries")
        ab = _tabella(conn, "abilita")
        prima = {r.id: r for r in conn.execute(select(fe))}
        # per il programma di prima: l'id della definizione dentro `data`, i nomi, i codici, un riepilogo
        m = prima[mi["id"]]
        assert (m.data["abilita_id"], m.data["god"], m.data["domain"]) == (mi["abilita_id"], "Luxor", "Luce")
        assert (m.data["potenza_a"], m.data["potenza_b"], m.data["effect"]) == (50.0, 0.1, MIRACLE["effect"])
        assert "dio_id" not in m.data and m.summary.startswith("Luxor · Lv 1")
        s = prima[sp["id"]]
        assert s.data["spheres"] == [{"sphere": "Vis", "role": "forma", "traverso": False}] and s.summary.startswith("Lv 1 · Vis")
        k = prima[sk["id"]]
        assert k.data["abilita_id"] == sk["abilita_id"] and "categoria_id" not in k.data
        assert k.data["assignments"][0]["name"] == "Kelvin" and k.summary
        vecchia = conn.execute(select(ab.c.mech).where(ab.c.voce_id == con_rider)).scalar()
        assert vecchia["etichette"] == ["Luxor"] and vecchia["rider"][0]["etichetta"] == "Luxor"
        # una voce scritta dal programma di prima, senza definizione, e una con collegamenti che non esistono più
        conn.execute(fe.insert().values(kind="miracles", name="Antica", summary="Umbranis · Lv 2", session=1, created_at="", version=1,
                                        data={"name": "Antica", "god": "Umbris", "domain": "Ombra", "level": 2,
                                              "mech": {"v": 1, "tipo": "miracolo"}}))
        conn.execute(fe.insert().values(kind="titles", name="Orfana", summary="", session=1, created_at="", version=1,
                                        assigned_to=987654, npc_id=987655,
                                        data={"name": "Orfana", "abilita_id": 5, "assignments": [{"char_id": 987654, "name": "Chi era"}]}))
        conn.execute(fe.insert().values(kind="skills", name="Persa", summary="x", session=1, created_at="", version=1,
                                        data={"name": "Persa", "type": "Combat", "abilita_id": 987656}))
        conn.commit()
    engine.dispose()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == ("0015", ultima_revisione()) and verifica(engine) == []
    with SessionLocal() as db:
        for eid, (aid, dati, riepilogo) in salvate.items():  # identiche a prima del giro
            e = db.get(ForgeEntry, eid)
            assert (e.abilita_id, e.data, e.summary) == (aid, dati, riepilogo), e.kind
        assert db.get(Abilita, con_rider).mech == mech_rider
        antica = db.scalar(select(ForgeEntry).where(ForgeEntry.name == "Antica"))
        assert antica.abilita_id is None and antica.data["dio_id"] == dio(c, "Umbranis") and "god" not in antica.data
        assert antica.summary == "Umbranis · Lv 2" and antica.data["mech"] == {"v": 1, "tipo": "miracolo"}  # senza definizione: resta sua
        orfana = db.scalar(select(ForgeEntry).where(ForgeEntry.name == "Orfana"))
        assert (orfana.assigned_to, orfana.npc_id, orfana.abilita_id) == (None, None, None)
        assert "abilita_id" not in orfana.data and orfana.data["assignments"] == [{"char_id": 987654, "name": "Chi era"}]
        persa = db.scalar(select(ForgeEntry).where(ForgeEntry.name == "Persa"))
        assert persa.abilita_id is None and "abilita_id" not in persa.data and persa.data["categoria_id"] is not None
    engine.dispose()
    from alembic.script import ScriptDirectory
    rev = ScriptDirectory.from_config(_config()).get_revision("0016").module
    with engine.begin() as conn:  # eseguita due volte non cambia nulla
        assert rev.traduci_etichette(conn) == 0
        prima = [tuple(r) for r in conn.execute(select(_tabella(conn, "forge_entries")).order_by("id"))]
        cat_ = rev._catalogo(conn)  # la trasformazione dei dati, riprovata su ciò che è già stato trasformato
        for r in conn.execute(select(rev.forge_entries)).all():
            assert rev._avanti(r.kind, r.data, r.abilita_id, cat_, [], "") == r.data
        assert [tuple(r) for r in conn.execute(select(_tabella(conn, "forge_entries")).order_by("id"))] == prima
    engine.dispose()
    assert vis  # la sfera resta la stessa per tutto il giro


def test_revision_0016_on_an_empty_db(tmp_path):
    from sqlalchemy import create_engine
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)
    with eng.connect() as conn:
        assert "abilita_id" in {x["name"] for x in inspect(conn).get_columns("forge_entries")}
        # più `titolo_id` (passo 9, revisione 0018), `classe_id` e `razza_id` (passo 11, revisione 0020)
        assert len(inspect(conn).get_foreign_keys("forge_entries")) == 6
    assert verifica(eng) == []
    eng.dispose()


# ---------------------------------------------------------------- A6: il destinatario di una richiesta

def test_proponi_writes_the_recipient(client, master, p1):
    """`contenuto` rispetta lo schema della specializzazione (un id): qui conta solo chi riceve la richiesta."""
    with SessionLocal() as db:
        m = db.scalar(select(User).where(User.role == "master"))
        g = db.scalar(select(User).where(User.role != "master").order_by(User.id))
        contenuto = {"istanza_id": 1}
        tipo = "specializzazione"
        try:
            a = decisioni.proponi(db, tipo, contenuto, autore_tipo="master", autore_id=m.id, titolo="A", destinatario_id=g.id)
            b = decisioni.proponi(db, tipo, contenuto, autore_tipo="master", autore_id=m.id, titolo="B", destinatario_id=m.id)
            c = decisioni.proponi(db, tipo, contenuto, autore_tipo="master", autore_id=m.id, titolo="C")
            assert (a.recipient_id, a.seen_by_recipient) == (g.id, False)
            assert b.recipient_id is None and c.recipient_id is None   # a sé stessi non si scrive
            assert all(isinstance(t, Ticket) and t.kind == decisioni.KIND for t in (a, b, c))
        finally:
            db.rollback()


# ---------------------------------------------------------------- A7: chi scrive che cosa

def test_services_do_not_import_routers_and_only_one_module_touches_forge_entries():
    for f in APP.glob("*.py"):
        if f.name == "main.py":  # il programma che monta le rotte: non è un servizio
            continue
        testo = f.read_text(encoding="utf-8")
        assert not re.search(r"^\s*from \.routers\b|^\s*from \. import routers\b|^\s*import app\.routers\b", testo, re.M), \
            f"{f.name} importa una rotta"
    for f in APP.rglob("*.py"):
        if f.name in ("libreria_forgia.py", "models.py"):
            continue
        testo = f.read_text(encoding="utf-8")
        # altrove `ForgeEntry` compare solo come tipo: mai costruita, interrogata, letta per id o cancellata
        assert not re.search(r"ForgeEntry\(|select\(ForgeEntry|update\(ForgeEntry|delete\(ForgeEntry|db\.get\(ForgeEntry", testo), f.name
    # e richieste_abilita non scrive `tickets`: il destinatario passa da `decisioni.proponi`
    testo = (APP / "richieste_abilita.py").read_text(encoding="utf-8")
    assert "recipient_id" not in testo and "seen_by_recipient" not in testo
    assert "select(Abilita" not in testo and "db.get(Dio" not in testo and "catalogo.trova" not in testo


def test_library_service_refuses_an_unknown_ability_or_kind(client, master):
    """La richiesta di miracolo accettata che scrive la libreria è provata in test_passo7d
    (test_player_forge_wizard_sends_a_miracle_request); qui il servizio rifiuta ciò che non esiste."""
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(ForgeEntry)) == 0
        with pytest.raises(libreria_forgia.VoceNonValida):
            libreria_forgia.crea(db, "miracles", {"name": "X"}, abilita_id=999999)
        with pytest.raises(libreria_forgia.VoceNonValida):
            libreria_forgia.crea(db, "tappeti", {"name": "X"})
        db.rollback()
