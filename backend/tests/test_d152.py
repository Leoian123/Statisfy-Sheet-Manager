"""D152: il dominio è un albero come le sfere, un dominio per dio (docs/migrazione/archivio/D152.md).

- l'albero: un dominio deriva da un altro (`genitore_id`); ogni dio ha il suo dominio e ogni dominio è di un dio solo,
  e lo garantisce il database;
- i dei di partenza, per chiave: Luxor «Luce», Umbranis «Ombra», i figli con i domini derivati;
- la derivazione (D41): il danno del Sole è anche Luce, e una resistenza alla Luce lo riduce; una all'Ombra no;
- un dio nuovo nasce con il suo dominio, derivato da Luce; il Master cambia il nome e da chi deriva; il dominio di un
  dio non si toglie;
- seed e revisioni danno lo stesso albero; la revisione 0047 avanti e indietro."""
import logging
import random

import pytest
from alembic import command
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, create_engine, insert, inspect, pool, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import config, dei, seed, status, tipi_danno as TD
from app import engine as E
from app.db import Base, SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Dio, Dominio
from migrations.runner import _config, prepara, verifica

pytestmark = pytest.mark.usefixtures("client")  # il DB di prova, in testa alle revisioni
C = "/api/catalogo"
FIGLI = {"solaria": ("Sole", "luxor"), "verdania": ("Natura", "luxor"), "ferrum": ("Forgia", "luxor"),
         "morteus": ("Morte", "umbranis"), "tempestus": ("Tempesta", "umbranis"), "venenum": ("Sussurro", "umbranis")}


def chiedi(client, h, metodo, percorso, atteso, **corpo):
    r = client.request(metodo, percorso, headers=h, json=corpo)
    assert r.status_code == atteso, f"{metodo} {percorso}: {r.status_code} {r.text}"
    return r.json()


def una(lista, **criteri):
    return next(x for x in lista if all(x[k] == v for k, v in criteri.items()))


def albero(db) -> list[tuple]:
    """(chiave del dio, nome del suo dominio, chiave del dio del dominio genitore) per ogni dio, per chiave."""
    dd = list(db.scalars(select(Dio).order_by(Dio.voce_id)))
    di = {g.dominio_id: g.chiave for g in dd}
    return [(g.chiave, g.dominio_rif.voce.nome, di.get(g.dominio_rif.genitore_id)) for g in dd]


ALBERO = [("luxor", "Luce", None), ("solaria", "Sole", "luxor"), ("verdania", "Natura", "luxor"),
          ("ferrum", "Forgia", "luxor"), ("umbranis", "Ombra", None), ("morteus", "Morte", "umbranis"),
          ("tempestus", "Tempesta", "umbranis"), ("venenum", "Sussurro", "umbranis")]


def dominio_di(db, chiave: str) -> int:
    return dei.per_chiave(db, chiave).dominio_id


# ---------------------------------------------------------------- l'albero e un dominio per dio

def test_every_starting_god_has_its_own_domain_found_by_key():
    with SessionLocal() as db:
        assert albero(db) == ALBERO
        assert len({g.dominio_id for g in db.scalars(select(Dio))}) == 8
        # le catene dei tipi di danno: il dominio e quelli da cui deriva
        luce, sole = dominio_di(db, "luxor"), dominio_di(db, "solaria")
        assert next(d for d in dei.domini(db) if d["id"] == sole)["catena"] == [sole, luce]
        tab = status.tipi_danno(db)
        assert TD.catena(tab, TD.rif_voce(sole)) == [TD.rif_voce(sole), TD.rif_voce(luce)]
        assert TD.copre(tab, TD.rif_voce(luce), TD.rif_voce(sole)) and not TD.copre(tab, TD.rif_voce(sole), TD.rif_voce(luce))
        # nessun dominio ha il nome di un altro tipo di danno («Sussurro», non «Veleno»)
        nomi = [tab["tipi"][r]["nome"].casefold() for r in tab["ordine"]]
        assert len(nomi) == len(set(nomi))


def test_the_database_enforces_one_domain_per_god_and_a_real_parent():
    with SessionLocal() as db:
        luce = dominio_di(db, "luxor")
        solaria = dei.per_chiave(db, "solaria").voce_id
    for cambia in (lambda db: setattr(db.get(Dio, solaria), "dominio_id", luce),  # due dei, un dominio
                   lambda db: setattr(db.get(Dio, solaria), "dominio_id", None),  # un dio senza dominio
                   lambda db: setattr(db.get(Dominio, luce), "genitore_id", 10 ** 6)):  # un genitore che non c'è
        with SessionLocal() as db, pytest.raises(IntegrityError):
            cambia(db)
            db.commit()


# ---------------------------------------------------------------- la derivazione (D41)

def _aura(db, tipo_aura: str, resiste_a: str) -> float:
    """10 danni a turno del tipo `tipo_aura` (un dominio, per chiave del dio) a chi resiste al 50% a `resiste_a`."""
    s = E.new_state([E.combatant("a", "A", "alleati", 1000)], status=status.per_scontro(db))
    a = s["combattenti"]["a"]
    a["resistenze"] = {TD.rif_voce(dominio_di(db, resiste_a)): 50}
    a["abilita"].append({"nome": "Aura", "mech": {"v": 1, "tipo": "passiva"}, "comportamenti": {
        "flags": ["tick_danno"], "valore": 10, "dati": {"tick_danno": [TD.rif_voce(dominio_di(db, tipo_aura))]}}})
    E.start_turn(E.Ctx(s, None, random.Random(0)), a)
    return 1000 - a["hp"]


def test_sun_damage_is_light_damage_and_a_shadow_resistance_does_not_cover_it():
    with SessionLocal() as db:
        assert _aura(db, "solaria", "luxor") == 5      # resistenza alla Luce: copre il Sole
        assert _aura(db, "solaria", "umbranis") == 10  # resistenza all'Ombra: no
        assert _aura(db, "luxor", "solaria") == 10     # resistenza al Sole: non copre la Luce
        assert _aura(db, "venenum", "umbranis") == 5   # il Sussurro è Ombra


def test_a_miracle_of_a_child_god_deals_the_damage_of_its_own_domain(client, master):
    with SessionLocal() as db:
        solaria = dei.per_chiave(db, "solaria").voce_id
    ab = chiedi(client, master, "POST", "/api/abilita", 201, tipo="miracolo", nome="Raggio", dio_id=solaria,
                mech=M(EFF("danno", F("fissa", tipo="Sole", min=10))))
    a = una(client.get("/api/abilita", headers=master).json()["abilita"], id=ab["id"])
    with SessionLocal() as db:  # D368: all'editor il tipo arriva per id
        assert a["tipi_danno"] == ["Sole"] and TD.nome(status.tipi_danno(db), a["mech_nomi"]["effetti"][0]["formula"]["tipo"]) == "Sole"
    # D200: il dominio genitore («Luce») non è del ramo di Solaria: non si sceglie
    chiedi(client, master, "POST", "/api/abilita", 422, tipo="miracolo", nome="Raggio di Luce", dio_id=solaria,
           mech=M(EFF("danno", F("fissa", tipo="Luce", min=10))))


# ---------------------------------------------------------------- un dio nuovo, il genitore, il nome

def test_a_new_god_is_born_with_its_own_domain_derived_from_light(client, master):
    m = chiedi(client, master, "POST", f"{C}/dei", 201, nome="Aurora", dominio="Alba")
    g, luce = una(m["dei"], id=m["id"]), una(m["domini"], nome="Luce")
    d = una(m["domini"], id=g["dominio_id"])
    assert (g["dominio"], d["genitore_id"], d["dio"]) == ("Alba", luce["id"], "Aurora")
    # con un nome e senza genitore
    m = chiedi(client, master, "POST", f"{C}/dei", 201, nome="Nox", dominio="Crepuscolo", dominio_genitore_id=None)
    assert una(m["domini"], nome="Crepuscolo")["genitore_id"] is None
    # Luce si trova per chiave del dio: rinominata, i dei nuovi derivano ancora da lei
    chiedi(client, master, "PATCH", f"{C}/domini/{luce['id']}", 200, nome="Splendore")
    m = chiedi(client, master, "POST", f"{C}/dei", 201, nome="Lucore", dominio="Bagliore")
    assert una(m["domini"], id=una(m["dei"], id=m["id"])["dominio_id"])["genitore"] == "Splendore"
    with SessionLocal() as db:  # e il servizio fa lo stesso
        g = dei.crea(db, "alba", "Alba", dominio="Albore")
        assert (g.dominio_rif.voce.nome, g.dominio_rif.genitore_id) == ("Albore", luce["id"])
        db.rollback()


def test_the_master_changes_the_parent_and_the_name_of_a_domain(client, master):
    m = chiedi(client, master, "GET", f"{C}/magia", 200)
    luce, ombra, sole = (una(m["domini"], nome=n)["id"] for n in ("Luce", "Ombra", "Sole"))
    m = chiedi(client, master, "PATCH", f"{C}/domini/{sole}", 200, genitore_id=ombra, nome="Eclisse")
    d = una(m["domini"], id=sole)
    assert (d["nome"], d["genitore"], d["alias"], una(m["dei"], nome="Solaria")["dominio"]) == ("Eclisse", "Ombra", ["Sole"], "Eclisse")
    with SessionLocal() as db:  # ora è Ombra, non più Luce
        assert _aura(db, "solaria", "umbranis") == 5 and _aura(db, "solaria", "luxor") == 10
    # niente giri: Luce non deriva da se stessa né da un suo discendente
    chiedi(client, master, "PATCH", f"{C}/domini/{sole}", 200, genitore_id=luce)
    assert "deriva da lui" in chiedi(client, master, "PATCH", f"{C}/domini/{luce}", 422, genitore_id=sole)["detail"]
    assert "deriva da lui" in chiedi(client, master, "PATCH", f"{C}/domini/{luce}", 422, genitore_id=luce)["detail"]
    assert "non è nel catalogo" in chiedi(client, master, "PATCH", f"{C}/domini/{luce}", 422, genitore_id=10 ** 6)["detail"]
    m = chiedi(client, master, "PATCH", f"{C}/domini/{sole}", 200, genitore_id=None)
    assert una(m["domini"], id=sole)["genitore_id"] is None
    with SessionLocal() as db:
        assert _aura(db, "solaria", "luxor") == 10


def test_the_domain_of_a_god_cannot_be_removed_or_swapped(client, master):
    m = chiedi(client, master, "GET", f"{C}/magia", 200)
    solaria, luce = una(m["dei"], nome="Solaria"), una(m["domini"], nome="Luce")["id"]
    assert "vuoto" in chiedi(client, master, "PATCH", f"{C}/dei/{solaria['id']}", 422, dominio_id=None)["detail"]
    assert "è suo" in chiedi(client, master, "PATCH", f"{C}/dei/{solaria['id']}", 422, dominio_id=luce)["detail"]
    m = chiedi(client, master, "PATCH", f"{C}/dei/{solaria['id']}", 200, tono="Calda", dominio_id=solaria["dominio_id"])
    assert una(m["dei"], id=solaria["id"])["dominio"] == "Sole"
    with SessionLocal() as db, pytest.raises(dei.DioNonValido, match="è suo"):
        dei.modifica(db, solaria["id"], dominio_id=None)
    # D340: un dominio può nascere senza dio (avere un dio è un pezzo che può mancare); il dominio di un altro dio non
    # si prende
    caos = next(d for d in chiedi(client, master, "POST", f"{C}/domini", 201, nome="Caos")["domini"] if d["nome"] == "Caos")
    assert (caos["dio_id"], caos["genitore_id"]) == (None, None)
    with SessionLocal() as db, pytest.raises(dei.DioNonValido, match="già il dominio di Luxor"):
        dei.crea(db, "altro", "Altro", dominio="Luce")


# ---------------------------------------------------------------- seed e revisioni

def test_the_seed_and_the_revisions_give_the_same_tree(tmp_path):
    with SessionLocal() as db:
        dalle_revisioni = albero(db), [(d["nome"], d["catena"] and len(d["catena"])) for d in dei.domini(db)]
    dal_seed = create_engine(f"sqlite:///{(tmp_path / 'dal_seed.db').as_posix()}", poolclass=pool.NullPool)
    try:
        Base.metadata.create_all(dal_seed)
        with Session(dal_seed) as db:
            seed.seed(db)
            assert (albero(db), [(d["nome"], len(d["catena"])) for d in dei.domini(db)]) == dalle_revisioni
    finally:
        dal_seed.dispose()


def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0047").module


def test_revision_0047_constants_are_the_seed():
    rev = revisione()
    assert (rev.revision, rev.down_revision) == ("0047", "0046")
    testo = open(rev.__file__, encoding="utf-8").read()
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo
    assert rev.GENITORI == dei.SEED_GENITORI and rev.DIO_DI_PARTENZA == dei.DIO_DI_PARTENZA
    assert rev.NOMI == {g["key"]: g["domain"] for g in dei.SEED_DEI if g["key"] in dei.SEED_GENITORI}
    assert {k: (n, p) for k, n in rev.NOMI.items() for p in [rev.GENITORI[k]]} == FIGLI


def test_revision_0047_goes_back_and_forth(client, master, caplog):
    rev = revisione()
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0046")
    assert "6 domini perdono il genitore" in caplog.text
    assert "genitore_id" not in {c["name"] for c in inspect(engine).get_columns("dominio")}
    # a 0046: un dio nuovo nel dominio «Luce» (D141) e uno senza dominio, come li lasciava il programma di prima
    md = MetaData()
    voce, dio, dominio = (Table(n, md, autoload_with=engine) for n in ("voce", "dio", "dominio"))
    with engine.begin() as c:
        luce = c.scalar(select(dio.c.dominio_id).where(dio.c.chiave == "luxor"))
        assert c.scalar(select(dominio.c.voce_id).where(dominio.c.voce_id == luce)) == luce
        for chiave, nome, dom in (("aurora", "Aurora", luce), ("nox", "Nox", None)):
            vid = c.execute(insert(voce).values(tipo="dio", sottotipo="", nome=nome, nome_norm=nome.lower(),
                                                stato="definita", created_at="", updated_at="", version=1)).inserted_primary_key[0]
            c.execute(insert(dio).values(voce_id=vid, chiave=chiave, dominio="", epiteto="", tono="", voti=[],
                                         originario=False, affini=[], dominio_id=dom))
    engine.dispose()
    with caplog.at_level(logging.INFO, logger="alembic.runtime.migration"):
        assert prepara(config.DATABASE_URL, copia=False)["da"] == "0046" and verifica(engine) == []
    with SessionLocal() as db:
        # l'albero dei dei di partenza torna com'era; Luxor tiene Luce; i due nuovi hanno un dominio loro, da Luce
        assert albero(db) == ALBERO + [("aurora", "Dominio di Aurora", "luxor"), ("nox", "Dominio di Nox", "luxor")]
    with engine.connect() as conn:  # rieseguita (anche dopo la 0048, senza `originario`): nulla da fare
        with Operations.context(MigrationContext.configure(conn)):
            rev.upgrade()
        conn.commit()
    with SessionLocal() as db:
        assert len(albero(db)) == 10 and len(dei.domini(db)) == 10 + 1  # D340: più il Maleficium, che nessun dio ha
