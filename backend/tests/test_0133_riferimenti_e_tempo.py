"""D533: i riferimenti tipati e il tempo (revisione 0133; temi T3 e T7 della mappa A001).

- i capi di un legame e i nodi della mappa sono chiavi esterne: tolto ciò che indicano, se ne vanno;
- ogni colonna che indica una voce dice di che tipo;
- un momento è una data nel database e un testo ISO nelle risposte; ogni registro ha la forma `Quando`;
- la revisione 0133 avanti, indietro e di nuovo avanti, con dati veri e riferimenti rotti.
"""
import re
from datetime import datetime

import pytest
import sqlalchemy as sa
from alembic import command
from sqlalchemy import func, select
from sqlalchemy.schema import CreateTable

from app import config, creature, derivate, estremi, modificatori, quando, sessioni, tipi_voce
from app.db import SessionLocal, engine
from app.models import (Base, Character, CreaturaIstanza, Derivata, Legame, MappaPersona, MappaPosizione, Modificatore,
                        Regno, SessioneTavolo, Voce)
from conftest import tipo_legame
from migrations.runner import _config, prepara, verifica

KELVIN = 1


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json() if r.content else None


def _esemplare(nome: str = "Lupo A") -> int:
    with SessionLocal() as db:
        e = creature.nuovo_esemplare(db, creature.trova_o_crea(db, "Lupo"), nome=nome, livello=4)
        db.commit()
        return e.id


def _legame(client, h, da, a, **kw) -> int:
    return _ok(client.post("/api/legami", json={"da": da, "a": a, "tipo_id": tipo_legame("amicizia"), **kw}, headers=h),
               201)["id"]


def _png(client, master) -> int:
    return _ok(client.get("/api/npcs", headers=master))[0]["id"]


# ---------------------------------------------------------------- T3: i riferimenti

def test_un_legame_con_ogni_genere_di_capo_se_ne_va_con_lui(client, master):
    eid, npc = _esemplare(), _png(client, master)
    pos = _ok(client.get("/api/legami", headers=master))["scelte"]
    chiavi = {s["key"].split(":")[0]: s["key"] for s in pos}
    per = _ok(client.post("/api/legami/persone", json={"nome": "Il fabbro"}, headers=master), 201)["key"]
    assert set(chiavi) >= {"pg", "png", "ese", "org", "pos"}
    capi = [f"pg:{KELVIN}", f"png:{npc}", f"ese:{eid}", chiavi["org"], chiavi["pos"], per]
    ids = {k: _legame(client, master, k, "png:%d" % npc if k != f"png:{npc}" else "pg:2") for k in capi}
    m = _ok(client.get("/api/legami", headers=master))
    assert {l["id"]: l["da"] for l in m["legami"]} == {i: k for k, i in ids.items()}
    assert next(n for n in m["nodi"] if n["key"] == f"ese:{eid}") | {"sotto": ""} == {
        "key": f"ese:{eid}", "tipo": "ese", "id": eid, "nome": "Lupo A", "sotto": "", "mio": False, "morto": False}
    with SessionLocal() as db:  # una colonna sola per capo, secondo il genere
        l = db.get(Legame, ids[f"ese:{eid}"])
        assert (l.da_creatura_id, l.da_pg_id, l.a_npc_id) == (eid, None, npc)
        l.da = f"pg:{KELVIN}"
        db.flush()
        assert (l.da, l.da_pg_id) == (f"pg:{KELVIN}", KELVIN)
        db.rollback()
        db.delete(db.get(CreaturaIstanza, eid))
        db.commit()
    _ok(client.delete(f"/api/legami/persone/{per[4:]}", headers=master), 204)
    _ok(client.delete(f"/api/regni/possedimenti/{chiavi['pos'][4:]}", headers=master), 204)
    _ok(client.delete(f"/api/characters/{KELVIN}", headers=master), 204)
    restano = {l["id"] for l in _ok(client.get("/api/legami", headers=master))["legami"]}
    assert restano == {ids[f"png:{npc}"], ids[chiavi["org"]]}


def test_un_capo_non_e_mai_di_due_generi(client, master):
    with SessionLocal() as db:
        kw = dict(autore_id=1, tipo_id=tipo_legame("amicizia"), created_at=quando.adesso(), updated_at=quando.adesso())
        regno = db.scalar(select(Regno.voce_id).limit(1))
        pid = db.get(Character, KELVIN).portatore_id
        for campi in ({"da_portatore_id": pid, "da_regno_id": regno, "a_regno_id": regno}, {"a_regno_id": regno}):
            with pytest.raises(sa.exc.IntegrityError):
                db.add(Legame(**kw, **campi))
                db.flush()
            db.rollback()
        with pytest.raises(ValueError):
            Legame(da="pg:boh")
        assert estremi.leggi("per:1٠") is None


def test_la_disposizione_della_mappa_ha_i_nodi_tipati(client, master, p1):
    npc = _png(client, master)
    per = _ok(client.post("/api/legami/persone", json={"nome": "Il fabbro"}, headers=master), 201)["key"]
    pos = {f"pg:{KELVIN}": {"x": 1.5, "y": 2.0}, per: {"x": -3.0, "y": 4.0}}
    for vista in ("master", f"come:{KELVIN}"):
        _ok(client.put("/api/legami/disposizione", json={"vista": vista, "pos": {**pos, "png:999999": {"x": 0, "y": 0}}},
                       headers=master), 204)
    m = _ok(client.get("/api/legami", headers=master))
    assert (m["disposizione"], m["chiave_disposizione"]) == (pos, "master")  # un nodo che non c'è non si ricorda
    come = _ok(client.get(f"/api/legami?come={KELVIN}", headers=master))
    assert (come["disposizione"], come["chiave_disposizione"]) == (pos, f"come:{KELVIN}")
    assert _ok(client.get(f"/api/legami?char_id={KELVIN}", headers=p1))["disposizione"] == {}  # di chi guarda
    _ok(client.put("/api/legami/disposizione", json={"vista": "master", "pos": {f"png:{npc}": {"x": 1, "y": 1}}},
                   headers=master), 204)
    assert _ok(client.get("/api/legami", headers=master))["disposizione"] == {f"png:{npc}": {"x": 1, "y": 1}}
    _ok(client.delete(f"/api/legami/persone/{per[4:]}", headers=master), 204)
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(MappaPosizione)) == 2


def test_ogni_colonna_verso_una_voce_dice_di_che_tipo():
    # una chiave primaria è la voce stessa (la sua tabella di tipo); le chiavi verso una tabella di tipo si bastano
    attese = {f"{t.name}.{c.name}" for t in Base.metadata.tables.values() for c in t.columns
              if not (c.primary_key and len(t.primary_key.columns) == 1)
              and any(f.target_fullname == "voce.id" and len(f.constraint.columns) == 1 for f in c.foreign_keys)}
    assert attese == {*tipi_voce.TIPI, *tipi_voce.OGNI_TIPO} and not {*tipi_voce.TIPI} & {*tipi_voce.OGNI_TIPO}


def test_una_voce_del_tipo_sbagliato_non_si_salva(client):
    with SessionLocal() as db:
        regno = db.scalar(select(Regno).limit(1))
        db.execute(select(Voce.id).where(Voce.tipo == "status").limit(1))
        regno.forma_governo_id = db.scalar(select(Voce.id).where(Voce.tipo == "status").limit(1))
        with pytest.raises(tipi_voce.TipoSbagliato, match="regno.forma_governo_id"):
            db.flush()


def test_una_derivata_si_indica_per_id(client, master):
    with SessionLocal() as db:
        ab = db.scalar(select(Voce.id).where(Voce.tipo == "abilita", Voce.sottotipo == "passiva").limit(1))
        [m] = modificatori.imposta_di_voce(db, ab, [{"bersaglio_tipo": "derivata", "derivata": "evasione",
                                                     "tipo": "somma", "valore": 2}])
        assert m.derivata_id == derivate.id_di(db, "evasione") and m.derivata == "evasione"
        [m] = modificatori.imposta_di_voce(db, ab, [{"id": m.id, "bersaglio_tipo": "derivata", "derivata": "critico",
                                                     "tipo": "somma", "valore": 2}])
        assert m.derivata == "critico"
        assert modificatori.di_voci(db, [ab])[ab][0]["derivata"] == "critico"  # nei JSON resta la chiave


def test_le_statistiche_arrivano_con_il_loro_id(client, master, p1):
    righe = _ok(client.get(f"/api/characters/{KELVIN}", headers=p1))["stats"]
    with SessionLocal() as db:
        nomi = dict(db.execute(select(Voce.id, Voce.nome).where(Voce.tipo == "statistica")).all())
    assert righe and all(r["stat_id"] in nomi for r in righe)
    _ok(client.patch(f"/api/characters/{KELVIN}", json={"stats": righe}, headers=master))  # come il client le rimanda


# ---------------------------------------------------------------- T7: il tempo

def test_un_momento_e_una_data_nel_database_e_un_testo_nel_codice():
    i = quando.Istante("")
    assert i.process_bind_param("2026-12-11T12:00:00+02:00", None) == datetime(2026, 12, 11, 10)
    assert i.process_result_value(datetime(2026, 12, 11, 10), None) == "2026-12-11T10:00:00+00:00"
    assert i.process_bind_param("", None) is None and i.process_result_value(None, None) == ""
    assert quando.Istante().process_result_value(None, None) is None
    ora = quando.adesso()
    dopo = quando.diverso_da(ora)
    assert dopo != ora and quando.diverso_da("") == quando.adesso() and quando.diverso_da(dopo) not in (ora, dopo)
    for t in Base.metadata.tables.values():  # nessun momento resta un testo
        for c in t.columns:
            if c.name == "at" or c.name.endswith("_at"):
                assert isinstance(c.type, quando.Istante), f"{t.name}.{c.name}"


def test_ogni_registro_dice_quando_allo_stesso_modo(client, master, p1):
    for nome in ("uso_abilita", "regola_cambio", "ricompensa", "contatto_tempo", "rolls", "journal_entries", "novita",
                 "reputazione_evento", "regno_evento", "missione_report", "roll_rettifica"):
        assert {"sessione_id", "ora_gioco", "at"} <= set(Base.metadata.tables[nome].c.keys()), nome
    assert [t.name for t in Base.metadata.tables.values() if "sessione_numero" in t.c or "session" in t.c] == ["campaigns"]
    r = _ok(client.post(f"/api/table/characters/{KELVIN}/rolls", json={"reason": "Prova", "call": "sopra"}, headers=p1),
            201)
    _ok(client.post(f"/api/table/rolls/{r['id']}/rettifiche", json={"mod": 5, "motivo": "Aiuto"}, headers=master), 201)
    _ok(client.put("/api/regole/turno_secondi", json={"valore": 10}, headers=master))
    with SessionLocal() as db:
        corrente = db.scalar(select(SessioneTavolo.id).where(SessioneTavolo.numero == sessioni.corrente(db)))
        for nome in ("rolls", "roll_rettifica", "regola_cambio"):
            t = Base.metadata.tables[nome]
            [(sid, ora, at)] = db.execute(select(t.c.sessione_id, t.c.ora_gioco, t.c.at).order_by(t.c.id.desc()).limit(1))
            assert sid == corrente and ora is not None and at.endswith("+00:00"), nome
    assert datetime.fromisoformat(r["created_at"]).tzinfo is not None


def test_una_sessione_mai_scritta_nasce_quando_serve(client):
    with SessionLocal() as db:
        db.execute(sa.delete(SessioneTavolo))
        a = sessioni.quando(db)
        assert sessioni.numero_di(db, a["sessione_id"]) == sessioni.corrente(db)
        assert sessioni.quando(db)["sessione_id"] == a["sessione_id"]


# ---------------------------------------------------------------- la revisione 0133

def _vecchio(conn):
    md = sa.MetaData()
    md.reflect(conn)
    return md.tables


# ciò che lo schema di prima non diceva, e un giro all'indietro perde
NUOVE = {**{n: ("sessione_id",) for n in ("rolls", "novita", "reputazione_evento", "missione_report", "regno_evento")},
         "roll_rettifica": ("sessione_id", "ora_gioco"), "contatto_tempo": ("ora_gioco",), "mappa_posizione": ("id",)}


def _righe() -> dict[str, list]:
    """{tabella: le sue righe}, come sono scritte, senza le colonne che un giro all'indietro perde."""
    with engine.connect() as conn:
        return {n: sorted(str(sorted(r.items())) for r in conn.execute(sa.select(*(
                    sa.type_coerce(c, sa.String).label(c.name) for c in t.c if c.name not in NUOVE.get(n, ())))).mappings())
                for n, t in _vecchio(conn).items() if n != "alembic_version"}


def _checks(conn) -> dict[str, set]:
    insp = sa.inspect(conn)
    return {n: {(c["name"], re.sub(r"\s+", " ", c["sqltext"])) for c in insp.get_check_constraints(n)}
            for n in insp.get_table_names()}


def _dati(client, master, p1) -> None:
    """Un po' di ogni tabella che la revisione tocca."""
    npc = _png(client, master)
    m = _ok(client.get("/api/legami", headers=master))["scelte"]
    org, pos = (next(s["key"] for s in m if s["key"].startswith(x)) for x in ("org:", "pos:"))
    per = _ok(client.post("/api/legami/persone", json={"nome": "Il fabbro", "char_id": KELVIN}, headers=p1), 201)["key"]
    lid = _legame(client, master, f"pg:{KELVIN}", f"png:{npc}", nota="un debito")
    _legame(client, master, org, pos)
    _legame(client, p1, f"pg:{KELVIN}", per, char_id=KELVIN)
    _ok(client.post("/api/legami/segreti", json={"legame_id": lid, "tipo_id": tipo_legame("ostilita"), "nota": "lo odia"},
                    headers=master), 201)
    for h, vista in ((master, "master"), (master, f"come:{KELVIN}"), (p1, f"pg:{KELVIN}")):
        _ok(client.put("/api/legami/disposizione", json={"vista": vista, "pos": {f"png:{npc}": {"x": 1.5, "y": 2}}},
                       headers=h), 204)
    r = _ok(client.post(f"/api/table/characters/{KELVIN}/rolls", json={"reason": "Prova", "call": "sopra"}, headers=p1),
            201)
    _ok(client.post(f"/api/table/rolls/{r['id']}/rettifiche", json={"mod": 5, "motivo": "Aiuto"}, headers=master), 201)
    _ok(client.post("/api/journal", json={"title": "Pagina", "body": "x", "char_id": KELVIN}, headers=p1), 201)
    _ok(client.put("/api/regole/turno_secondi", json={"valore": 10}, headers=master))
    _ok(client.post("/api/calendario/porzioni", json={"nome": "La 15", "sessione": 15}, headers=master), 201)
    _ok(client.post("/api/calendario/porzioni", json={"nome": "L'ultima", "sessione_ultima": True}, headers=master), 201)


def _a(revisione: str, verso) -> None:
    engine.dispose()
    with engine.connect() as conn:
        verso(_config(conn), revisione)
    engine.dispose()


@pytest.mark.revisione
def test_revisione_0133_avanti_indietro_avanti(client, master, p1):
    _dati(client, master, p1)
    _a("0133", command.downgrade)  # la 0134 rifà voci con id nuovi: qui si guarda la 0133 sola
    testa = _righe()
    with engine.connect() as conn:
        checks_nuovi = _checks(conn)
    _a("0132", command.downgrade)
    with engine.connect() as conn:
        t = _vecchio(conn)
        tipi = {(n, c.name): c.type for n, x in t.items() for c in x.c if c.name == "at" or c.name.endswith("_at")}
        assert tipi and all(isinstance(x, sa.String) for x in tipi.values())
        assert conn.scalar(select(t["rolls"].c.created_at)).endswith("+00:00")
        assert {r.da for r in conn.execute(select(t["legami"].c.da))} >= {f"pg:{KELVIN}"}
        assert {r.chiave for r in conn.execute(select(t["mappa_disposizioni"].c.chiave))} == {
            "master", f"come:{KELVIN}", f"pg:{KELVIN}"}
        assert conn.scalar(select(t["journal_entries"].c.session)) == 15
        assert "derivata" in t["modificatore"].c and "mappa_posizione" not in t
        assert not conn.exec_driver_sql("PRAGMA foreign_key_check").all()
    indietro = _righe()
    _a("0133", command.upgrade)
    assert _righe() == testa                                      # gli stessi dati…
    with engine.connect() as conn:
        assert _checks(conn) == checks_nuovi                      # …e gli stessi vincoli,
    _a("0132", command.downgrade)
    assert _righe() == indietro
    _a("head", command.upgrade)
    with engine.connect() as conn:
        checks_nuovi = _checks(conn)
        modelli = {n: {c.name for c in x.constraints if isinstance(c, sa.CheckConstraint)}
                   for n, x in Base.metadata.tables.items() if n in checks_nuovi}
        assert {n: {c[0] for c in v} for n, v in checks_nuovi.items() if n in modelli} == modelli  # quelli dei modelli
    assert verifica(engine, schema=False) == []
    _a("0132", command.downgrade)
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0132"
    assert verifica(engine) == []


@pytest.mark.revisione
def test_revisione_0133_i_riferimenti_rotti(client, master, p1):
    _dati(client, master, p1)
    _a("0132", command.downgrade)
    at = "2026-01-02T03:04:05+00:00"
    with engine.begin() as conn:
        t = _vecchio(conn)

        def metti(tabella, **campi):
            return conn.execute(t[tabella].insert().values(**campi)).inserted_primary_key[0]
        leg = dict(autore_id=1, tipo_id=conn.scalar(select(t["legami"].c.tipo_id)), nota="", reciproco=False,
                   created_at=at, updated_at=at, version=1)
        rotto = metti("legami", da="pg:1", a="pg:777", **leg)                # un capo che non c'è
        metti("segreti_legami", legame_id=rotto, tipo_id=leg["tipo_id"], nota="", created_at=at, updated_at=at, version=1)
        metti("segreti_legami", legame_id=888, tipo_id=leg["tipo_id"], nota="", created_at=at, updated_at=at, version=1)
        metti("legami", da="pg:1", a="png:1", **leg, char_id=777)            # nella mappa di un PG che non c'è
        via = metti("mappa_persone", char_id=777, nome="Sparita", nota="", created_at=at, version=1)
        metti("legami", da="pg:1", a=f"per:{via}", **leg)                    # una persona che se ne va
        resta = metti("mappa_persone", char_id=None, nome="Resta", nota="", npc_id=999, created_at="boh", version=1)
        senza_autore = metti("legami", da="pg:1", a=f"per:{resta}", **{**leg, "autore_id": 999})
        tiro = dict(reason="", tens=1, units=1, natural=11, mods=[], total=11, secret=False)
        morto = metti("rolls", char_id=777, author_id=2, created_at=at, **tiro)
        libero = metti("rolls", char_id=1, author_id=999, request_id=555, created_at="2026-01-02T04:04:05.5+01:00", **tiro)
        abil = conn.scalar(select(t["pg_abilita"].c.id))
        metti("roll_nodo", roll_id=morto, istanza_id=abil, mod=1)
        metti("roll_requests", char_id=777, what="x", note="", status="aperta", created_at=at)
        pagina = metti("journal_entries", author_id=2, char_id=777, title="x", body="", tags=[], attachments=[],
                       visibility="privato", pinned=False, session=42, created_at=at, updated_at=at, version=1)
        zero = metti("regola_cambio", chiave="turno_secondi", dopo=1.0, at="", sessione=0, ora_gioco=0)
        for chiave, dopo in (("pg:1", "2026-01-01T00:00:00+00:00"), ("pg:777", at), ("boh", at)):
            metti("mappa_disposizioni", user_id=1, chiave=chiave, pos={"pg:1": {"x": 0, "y": 0}}, updated_at=dopo)
        metti("mappa_disposizioni", user_id=999, chiave="master", pos={}, updated_at=at)
        scontro = metti("scontri", name="x", state={}, history=[], active=False, version=1, encounter_id=999, sessione=3,
                        created_at=at)
        conn.execute(t["novita_vista"].delete())
        metti("novita_vista", user_id=2, pg_id=1, istantanea={}, at=at + "~")
        disposizioni = conn.scalar(select(func.count()).select_from(t["mappa_disposizioni"])) - 4
        legami = conn.scalar(select(func.count()).select_from(t["legami"])) - 3
    _a("0133", command.upgrade)
    assert verifica(engine, schema=False) == []
    with engine.connect() as conn:
        t = Base.metadata.tables
        conta = lambda n: conn.scalar(select(func.count()).select_from(t[n]))  # noqa: E731
        una = lambda n, i, *c: tuple(conn.execute(select(*(t[n].c[x] for x in c)).where(t[n].c.id == i)).one())  # noqa: E731
        assert conta("legami") == legami and conta("segreti_legami") == 1
        assert una("legami", senza_autore, "autore_id", "a_persona_id") == (None, resta)
        assert una("mappa_persone", resta, "npc_id", "created_at") == (None, "")
        assert una("rolls", libero, "author_id", "request_id", "at") == (None, None, "2026-01-02T03:04:05.500000+00:00")
        assert conn.scalar(select(func.count()).select_from(t["rolls"]).where(t["rolls"].c.id == morto)) == 0
        assert conn.scalar(select(func.count()).select_from(t["roll_nodo"]).where(t["roll_nodo"].c.roll_id == morto)) == 0
        assert conta("roll_requests") == 0
        sid = dict(conn.execute(select(t["sessione_tavolo"].c.id, t["sessione_tavolo"].c.numero)).all())
        char, s, quando_ = una("journal_entries", pagina, "char_id", "sessione_id", "at")
        assert (char, sid[s], quando_) == (None, 42, at)
        assert una("regola_cambio", zero, "sessione_id", "at") == (None, "")
        enc, s = una("scontri", scontro, "encounter_id", "sessione_id")
        assert (enc, sid[s]) == (None, 3)
        assert conta("mappa_disposizioni") == disposizioni
        assert conn.scalar(select(t["novita_vista"].c.at)) == at


def test_lo_schema_dei_modelli_si_scrive():
    """Le tabelle con i capi tipati hanno il loro vincolo «uno solo»."""
    for m, quanti in ((Legame, 2), (MappaPosizione, 1)):
        ddl = str(CreateTable(m.__table__))
        assert ddl.count(" = 1)") == quanti
    assert {c.name for c in MappaPersona.__table__.columns} >= {"char_id", "npc_id"}
    assert Derivata.__table__.c.id.primary_key and Modificatore.__table__.c.derivata_id.foreign_keys
