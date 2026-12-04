"""D137: il dio è una fonte; la devozione (docs/migrazione/archivio/D137.md).

- il dio dà come ogni fonte: le statistiche che dà e le concessioni (miracoli, abilità, status), vincolate o no;
- la devozione: il Master rende un PG o un PNG devoto di un dio, anche di più dei; il giocatore no;
- con le regole di ogni concessione: una vincolata va e viene con la devozione e non si toglie a mano (D136); una non
  vincolata si consegna una volta e resta; una concessione aggiunta dopo al dio vale per tutti i devoti (D135);
- la revisione 0046 avanti e indietro."""
import logging
from pathlib import Path

from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import func, inspect, select

from app import config
from app import devozione as DV
from app.db import SessionLocal, engine
from app.models import Devozione, DonoStatistica, Npc
from migrations.runner import _config, prepara, verifica
from test_passo7a import cat as cat_abilita
from test_passo7b import conosciute, npc_id, nuova, scheda
from test_passo8 import pg_id, stat_id

D = "/api/devozione"
MAGIA = "/api/catalogo/magia"
DEI = "/api/catalogo/dei"
A = "/api/abilita"
S = "/api/status"


# ---------------------------------------------------------------- aiuti

def magia(client, h) -> dict:
    r = client.get(MAGIA, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def dio_id(client, h, nome: str) -> int:
    return next(g["id"] for g in magia(client, h)["dei"] if g["nome"] == nome)


def def_dio(risposta: dict, gid: int) -> dict:
    return next(g for g in risposta["dei"] if g["id"] == gid)


def concedi(client, h, gid, atteso=200, **campi) -> dict:
    """Ciò che il dio dà, dall'editor degli dei (Mondo → Magia → Dei)."""
    r = client.patch(f"{DEI}/{gid}", json=campi, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def devoto(client, h, pid, gid, atteso=201, tipo="pg") -> dict:
    r = client.post(f"{D}/{tipo}/{pid}", json={"dio_id": gid}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def non_devoto(client, h, pid, gid, atteso=200, tipo="pg") -> dict:
    r = client.delete(f"{D}/{tipo}/{pid}/{gid}", headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def passiva(client, h, nome, sid, valore) -> int:
    r = client.post(A, json={"tipo": "passiva", "nome": nome, "modificatori": [
        {"bersaglio_tipo": "statistica", "statistica_id": sid, "tipo": "somma", "valore": valore}]}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def status_nuovo(client, h, nome) -> int:
    r = client.post(S, json={"nome": nome, "polarita": "buono"}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def istanze(c: dict, abilita_id: int) -> list[dict]:
    return [a for a in c["abilita"] if a["abilita_id"] == abilita_id]


def cura(client, h) -> int:
    return next(a["id"] for a in cat_abilita(client, h)["abilita"] if a["nome"] == "Cura" and a["tipo"] == "miracolo")


# ---------------------------------------------------------------- la devozione: solo il Master

def test_only_the_master_makes_a_character_devoted_and_takes_it_away(client, master, p1):
    did = pg_id(client, master, "Dante")
    luxor = dio_id(client, master, "Luxor")
    assert client.post(f"{D}/pg/{did}", json={"dio_id": luxor}, headers=p1).status_code == 403
    assert client.post(f"{D}/pg/{did}", json={"dio_id": 999999}, headers=master).status_code == 404
    c = devoto(client, master, did, luxor)["character"]
    assert [(d["dio_id"], d["nome"], d["dominio"]) for d in c["devozioni"]] == [(luxor, "Luxor", "Luce")]
    assert "già devoto" in devoto(client, master, did, luxor, 422)["detail"]
    assert client.delete(f"{D}/pg/{did}/{luxor}", headers=p1).status_code == 403
    # il giocatore vede la devozione sulla sua scheda, ma non la cambia
    assert [d["dio_id"] for d in scheda(client, master, did)["devozioni"]] == [luxor]
    assert non_devoto(client, master, did, luxor)["character"]["devozioni"] == []
    assert "non è devoto" in non_devoto(client, master, did, luxor, 422)["detail"]
    # un dio archiviato non riceve devoti nuovi
    assert client.post(f"{DEI}/{luxor}/archivia", headers=master).status_code == 200
    assert "archiviato" in devoto(client, master, did, luxor, 422)["detail"]
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Devozione)) == 0


# ---------------------------------------------------------------- ciò che il dio dà, con le regole di ogni concessione

def test_a_bound_grant_of_a_god_comes_with_devotion_and_goes_with_it(client, master):
    """Il dio come una classe: un miracolo, una passiva, uno status e una riga di «Statistiche che dà», vincolati,
    valgono finché il personaggio è devoto e se ne vanno con la devozione."""
    did = pg_id(client, master, "Dante")
    luxor, s_dex = dio_id(client, master, "Luxor"), stat_id(client, master, "DEX")
    miracolo, luce = cura(client, master), passiva(client, master, "Luce interiore", s_dex, 4)
    aura = status_nuovo(client, master, "Aura di Luxor")
    prima = scheda(client, master, did)
    assert not istanze(prima, miracolo)
    out = concedi(client, master, luxor, statistiche=[{"statistica_id": s_dex, "valore": 6, "vincolata": True}],
                  concessioni=[{"oggetto_id": miracolo, "vincolata": True, "parametri": {"grado": 2}},
                               {"oggetto_id": luce, "vincolata": True},
                               {"oggetto_id": aura, "vincolata": True}])
    g = def_dio(out, luxor)
    assert [(x["oggetto_id"], x["vincolata"]) for x in g["concessioni"]] == [(miracolo, True), (luce, True), (aura, True)]
    assert [(x["statistica_id"], x["valore"], x["vincolata"]) for x in g["statistiche"]] == [(s_dex, 6.0, True)]
    c = devoto(client, master, did, luxor)["character"]
    [m] = istanze(c, miracolo)
    assert m["grado"] == 2 and m["concessa_da"]["fonte_tipo"] == "dio" and m["concessa_da"]["fonte"] == "Luxor"
    assert istanze(c, luce) and [s for s in c["status"] if s["status_id"] == aura and s["tratto"]["fonte"] == "Luxor"]
    assert c["totals"]["DEX"] == prima["totals"]["DEX"] + 6 + 4
    assert def_dio(magia(client, master), luxor)["devoti"] == [{"tipo": "pg", "id": did, "nome": "Dante"}]
    c = non_devoto(client, master, did, luxor)["character"]
    assert not istanze(c, miracolo) and not istanze(c, luce) and not [s for s in c["status"] if s["status_id"] == aura]
    assert c["totals"] == prima["totals"]


def test_an_unbound_grant_of_a_god_is_delivered_once_and_stays(client, master):
    did = pg_id(client, master, "Dante")
    ferrum, s_str = dio_id(client, master, "Ferrum"), stat_id(client, master, "STR")
    forgiare = nuova(client, master, "skill", "Forgiare")
    concedi(client, master, ferrum, statistiche=[{"statistica_id": s_str, "valore": 2}],
            concessioni=[{"oggetto_id": forgiare, "parametri": {"grado": 3}}])
    prima = scheda(client, master, did)
    out = devoto(client, master, did, ferrum)
    [ab] = istanze(out["character"], forgiare)
    assert (ab["grado"], ab["concessione_id"]) == (3, None) and any("Forgiare" in n for n in out["note"])
    assert ab["concessa_da"]["fonte"] == "Ferrum" and ab["concessa_da"]["vincolata"] is False
    c = non_devoto(client, master, did, ferrum)["character"]
    [ab] = istanze(c, forgiare)
    assert ab["grado"] == 3 and ab["concessa_da"] is None                        # consegnata: resta, ed è solo sua
    assert c["totals"]["STR"] == prima["totals"]["STR"] + 2                      # il dono della statistica resta
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(DonoStatistica).where(DonoStatistica.pg_id == did)) == 1


def test_two_gods_at_once_each_give_their_grants(client, master):
    did = pg_id(client, master, "Dante")
    luxor, solaria = dio_id(client, master, "Luxor"), dio_id(client, master, "Solaria")
    legge, scudo = nuova(client, master, "skill", "Legge"), nuova(client, master, "skill", "Scudo solare")
    concedi(client, master, luxor, concessioni=[{"oggetto_id": legge, "vincolata": True}])
    concedi(client, master, solaria, concessioni=[{"oggetto_id": scudo, "vincolata": True}])
    devoto(client, master, did, luxor)
    c = devoto(client, master, did, solaria)["character"]
    assert [d["nome"] for d in c["devozioni"]] == ["Luxor", "Solaria"]
    assert istanze(c, legge)[0]["concessa_da"]["fonte"] == "Luxor"
    assert istanze(c, scudo)[0]["concessa_da"]["fonte"] == "Solaria"
    c = non_devoto(client, master, did, luxor)["character"]                     # una devozione sola se ne va
    assert not istanze(c, legge) and istanze(c, scudo) and [d["nome"] for d in c["devozioni"]] == ["Solaria"]


def test_a_grant_added_later_to_a_god_reaches_existing_devotees(client, master):
    """D135: è la fonte che cambia. Una vincolata vale subito; una non vincolata si consegna subito a chi è già devoto."""
    did = pg_id(client, master, "Dante")
    morteus = dio_id(client, master, "Morteus")
    devoto(client, master, did, morteus)
    giudizio, pesare = nuova(client, master, "skill", "Giudizio"), nuova(client, master, "skill", "Pesare le anime")
    out = concedi(client, master, morteus, concessioni=[{"oggetto_id": giudizio, "vincolata": True},
                                                       {"oggetto_id": pesare, "parametri": {"grado": 2}}])
    assert any("Pesare le anime" in n for n in out["note"])
    c = scheda(client, master, did)
    assert istanze(c, giudizio)[0]["concessione_id"] is not None
    assert (istanze(c, pesare)[0]["grado"], istanze(c, pesare)[0]["concessione_id"]) == (2, None)
    # tolta dal dio, la vincolata sparisce; la consegnata resta
    concedi(client, master, morteus, concessioni=[])
    c = scheda(client, master, did)
    assert not istanze(c, giudizio) and istanze(c, pesare)


def test_the_faith_a_god_gives_counts_without_a_row_on_the_sheet(client, master):
    """Prova «Serata», B4: la Fede che un dio dà al devoto conta anche se il PG non aveva la riga della statistica: la
    riga nasce a zero (D16: la Fede «si sblocca quando crede»), da devoto e quando il dio la dà a chi è già devoto."""
    r = client.post("/api/catalogo/statistiche", json={"codice": "FED", "nome": "Fede", "flags": ["fede"]}, headers=master)
    assert r.status_code == 201, r.text
    fed = r.json()["id"]
    did, eric = pg_id(client, master, "Dante"), pg_id(client, master, "Eric")
    luxor, morteus = dio_id(client, master, "Luxor"), dio_id(client, master, "Morteus")
    assert "FED" not in scheda(client, master, did)["totals"]
    concedi(client, master, luxor, statistiche=[{"statistica_id": fed, "valore": 30, "vincolata": True}])
    out = devoto(client, master, did, luxor)
    assert out["character"]["totals"]["FED"] == 30 and any("statistica FED" in n for n in out["note"])
    with SessionLocal() as db:
        from app import pg_abilita as PA
        from app.models import Character
        assert PA.fede_di(db, db.get(Character, did)) == 30
    # già devoto, il dio comincia a dare la Fede dopo
    devoto(client, master, eric, morteus)
    out = concedi(client, master, morteus, statistiche=[{"statistica_id": fed, "valore": 12, "vincolata": True}])
    assert scheda(client, master, eric)["totals"]["FED"] == 12 and any("statistica FED" in n for n in out["note"])
    # persa la devozione la riga resta, a zero
    assert non_devoto(client, master, did, luxor)["character"]["totals"]["FED"] == 0


def test_a_bound_ability_from_a_god_cannot_be_removed_by_hand_while_devoted(client, master):
    """D136: si toglie la devozione, o si cambia la concessione sul dio."""
    did = pg_id(client, master, "Dante")
    venenum = dio_id(client, master, "Venenum")
    sussurro = nuova(client, master, "skill", "Sussurro")
    concedi(client, master, venenum, concessioni=[{"oggetto_id": sussurro, "vincolata": True}])
    [ab] = istanze(devoto(client, master, did, venenum)["character"], sussurro)
    r = client.delete(f"{A}/istanze/{ab['id']}", headers=master)
    assert r.status_code == 409 and "Venenum" in r.json()["detail"]
    assert istanze(scheda(client, master, did), sussurro)


def test_an_npc_can_be_devoted_and_receives_the_grants(client, master):
    nid = npc_id()
    tempestus = dio_id(client, master, "Tempestus")
    furia = nuova(client, master, "skill", "Furia della tempesta")
    concedi(client, master, tempestus, concessioni=[{"oggetto_id": furia, "vincolata": True}])
    out = devoto(client, master, nid, tempestus, tipo="png")
    assert [d["nome"] for d in out["npc"]["devozioni"]] == ["Tempestus"]
    assert [a["abilita_id"] for a in conosciute(client, master, "npc", nid) if a["abilita_id"] == furia] == [furia]
    assert def_dio(magia(client, master), tempestus)["devoti"][0]["tipo"] == "png"
    assert non_devoto(client, master, nid, tempestus, tipo="png")["npc"]["devozioni"] == []
    assert not [a for a in conosciute(client, master, "npc", nid) if a["abilita_id"] == furia]


def test_a_god_is_a_source_like_the_others_and_carries_no_direct_modifiers(client, master):
    luxor, s_str = dio_id(client, master, "Luxor"), stat_id(client, master, "STR")
    m = magia(client, master)
    assert {"concedibili", "statistiche_catalogo"} <= set(m) and {"concessioni", "statistiche", "devoti"} <= set(def_dio(m, luxor))
    r = concedi(client, master, luxor, 422, modificatori=[{"bersaglio_tipo": "statistica", "statistica_id": s_str,
                                                          "tipo": "somma", "valore": 1}])
    assert "non porta modificatori diretti" in r["detail"]
    # il gesto «bonus» crea la passiva e la concessione, come per ogni fonte (D82)
    g = def_dio(concedi(client, master, luxor, bonus=[{"modificatori": [{"bersaglio_tipo": "statistica",
                                                                            "statistica_id": s_str, "tipo": "somma",
                                                                            "valore": 1}]}]), luxor)
    assert [(x["oggetto"], x["vincolata"]) for x in g["concessioni"]] == [("Luxor", False)]


def test_only_the_devotion_module_writes_the_table():
    app = Path(__file__).resolve().parent.parent / "app"
    for f in app.rglob("*.py"):
        if f.name not in ("models.py", "devozione.py"):
            assert "Devozione(" not in f.read_text(encoding="utf-8") and "select(Devozione" not in f.read_text(encoding="utf-8"), f.name


# ---------------------------------------------------------------- la revisione 0046

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0046").module


def test_revision_0046_goes_back_and_forth(client, master, caplog):
    rev = revisione()
    assert (rev.revision, rev.down_revision) == ("0046", "0045")
    testo = open(rev.__file__, encoding="utf-8").read()
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo
    did = pg_id(client, master, "Dante")
    devoto(client, master, did, dio_id(client, master, "Luxor"))
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0045")
    assert "1 devozioni si perdono" in caplog.text
    with engine.connect() as conn:
        assert "devozione" not in inspect(conn).get_table_names()
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0045" and verifica(engine) == []
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Devozione)) == 0
        n = db.scalars(select(Npc).order_by(Npc.id)).first()
        DV.dai(db, n, dio_id(client, master, "Luxor"))
        db.commit()
        assert [d["nome"] for d in DV.di(db, n)] == ["Luxor"]
    with engine.connect() as conn:  # rieseguita: la tabella c'è già, nulla da fare
        from alembic.migration import MigrationContext
        from alembic.operations import Operations
        with Operations.context(MigrationContext.configure(conn)):
            rev.upgrade()
