"""Pacchetto B (flussi): il tempo per PNG e creature fuori dagli scontri (D15, D29, D125), ogni voce del catalogo si
propone con la stessa richiesta (D6), la variante come fonte (D113), la carica sull'istanza che si ricarica (D166,
D73), e la revisione 0053 avanti e indietro. Le richieste di incantesimo nel canale unico (D6, D13) sono in
test_incanti.py."""
import logging

import pytest
from alembic import command
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, select

from app import config, creature, gruppi, risorse
from app import status_istanze as SI
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Character, CreaturaIstanza, Npc, Oggetto, OggettoIstanza, Particolarita, PgAbilita, PgRisorsa, Titolo
from migrations.runner import _config, prepara, verifica
from test_oggetti_a import dai as dai_oggetto, nuovo
from test_oggetti_b import BERE, PG, comportamenti, copia
from test_passo7a import cat, sfera
from test_passo7b import INSEGUE, DARDO, dai, nodo, nuova, particolare

T = "/api/tickets"
RC = "/api/richieste-catalogo"


def _hp(db) -> int:
    return risorse.per_codice(db, "HP")["id"]


def _creatura(db, nome="Lupo grigio", attuale=100.0, massimo=300.0) -> CreaturaIstanza:
    """Un esemplare uscito da uno scontro: HP attuali e massimo scritti dallo scontro (`scrivi_esemplare`)."""
    e = creature.nuovo_esemplare(db, creature.trova_o_crea(db, nome))
    risorse.scrivi_esemplare(db, e, {_hp(db): attuale}, {_hp(db): massimo})
    return e


def _nel_gruppo(db, *chi) -> None:
    g = gruppi.tutti(db)[0]
    gruppi.imposta_membri(db, g, [*gruppi.membri(db, g), *chi])


def _hp_di(db, p) -> float:
    return next(r.attuale for r in risorse._righe(db, p) if r.risorsa_id == _hp(db))


# ================================================================ D15, D29, D125 — il tempo per ogni portatore

def test_time_passes_out_of_fights_for_the_npcs_and_creatures_of_the_group(client, master):
    """D15, D29, D125: «Il tempo passa» propone i membri del gruppo, anche PNG e creature, e per loro il tempo fa ciò
    che fa per un PG: danni a turno, status che scadono. Il massimo di una creatura è quello del suo scontro."""
    with SessionLocal() as db:
        oste = Npc(name="Oste", level=3)
        db.add(oste)
        db.flush()
        risorse.assegna(db, oste, _hp(db), attuale=40)
        lupo = _creatura(db)
        SI.applica_con_regole(db, oste, "Veleno", durata_s=12, valore=6)
        SI.applica_con_regole(db, lupo, "Veleno", durata_s=12, valore=5)
        _nel_gruppo(db, oste, lupo)
        db.commit()
        oid, lid = oste.id, lupo.id
    r = client.get("/api/tempo/contesti", headers=master).json()
    proposti = [(p["tipo"], p["id"]) for p in r["portatori_proposti"]]
    assert ("npc", oid) in proposti and ("creatura", lid) in proposti and set(r["proposti"]) <= {i for t, i in proposti if t == "pg"}
    turno = next(c["id"] for c in r["contesti"] if c["turno_scontro"])
    r = client.post("/api/tempo/avanza", json={"portatori": [{"tipo": "npc", "id": oid}, {"tipo": "creatura", "id": lid}],
                                               "secondi": 12, "contesto_id": turno}, headers=master)
    assert r.status_code == 200, r.text
    esiti = {(p["tipo"], p["id"]): p for p in r.json()["personaggi"]}
    assert esiti[("npc", oid)]["scaduti"] == ["Veleno"] and esiti[("creatura", lid)]["scaduti"] == ["Veleno"]
    assert [x["hp"] for x in esiti[("creatura", lid)]["scatti"]] == [-10]
    with SessionLocal() as db:
        assert _hp_di(db, db.get(Npc, oid)) == 28 and _hp_di(db, db.get(CreaturaIstanza, lid)) == 90  # mai tagliato al massimo di una formula
        assert SI.di(db, db.get(CreaturaIstanza, lid)) == []
    assert esiti[("creatura", lid)]["maxes"]["hp"] == 300
    r = client.post("/api/tempo/avanza", json={"portatori": [{"tipo": "creatura", "id": 99999}], "secondi": 6,
                                               "contesto_id": turno}, headers=master)
    assert r.status_code == 404


def test_the_group_rest_regenerates_a_creature_up_to_the_max_of_its_fight(client, master):
    """D56, D125: il riposo del gruppo è tempo che passa per tutti i membri; una creatura rigenera con le regole del
    contesto del riposo (il seed: un ottavo del massimo all'ora) fino al massimo che lo scontro le ha scritto."""
    with SessionLocal() as db:
        lupo = _creatura(db, attuale=100, massimo=300)
        _nel_gruppo(db, lupo)
        db.commit()
        lid = lupo.id
    r = client.post("/api/forge/party/rest", json={"secondi": 3600}, headers=master)
    assert r.status_code == 200, r.text
    assert ("creatura", lid) in {(x["tipo"], x["id"]) for x in r.json()["rested"]}
    with SessionLocal() as db:
        assert _hp_di(db, db.get(CreaturaIstanza, lid)) == pytest.approx(100 + 300 / 8)
    r = client.post("/api/forge/party/rest", json={"secondi": 10 * 3600, "portatori": [{"tipo": "creatura", "id": lid}]},
                    headers=master)
    assert [x["id"] for x in r.json()["rested"]] == [lid]
    with SessionLocal() as db:
        assert _hp_di(db, db.get(CreaturaIstanza, lid)) == 300


def test_a_creature_without_a_written_max_is_never_cut_by_time(client, master):
    """Un esemplare di prima della revisione 0053 non ha il massimo scritto: vale il valore attuale, e il tempo non lo
    taglia (scelta 3353)."""
    with SessionLocal() as db:
        e = creature.nuovo_esemplare(db, creature.trova_o_crea(db, "Orso"))
        db.add(PgRisorsa(creatura_id=e.id, risorsa_id=_hp(db), attuale=250))
        db.flush()
        from app import tempo
        fuori = next(c["id"] for c in risorse.contesti(db) if not c["turno_scontro"] and not c.get("riposo"))
        tempo.avanza_tempo(db, [e], 3600, fuori)
        assert _hp_di(db, e) == 250


# ================================================================ D6 — ogni voce del catalogo si propone

def test_every_catalog_entry_type_is_proposed_with_the_same_request(client, master, p1):
    """D6: la richiesta `voce_catalogo` vale per ogni voce del catalogo, senza casi per tipo: un titolo, una
    statistica con il suo codice, un oggetto per il proprio PG; una specie per il solo catalogo. Le abilità e il dio
    hanno la loro via."""
    tipi = {t["tipo"]: t for t in client.get(f"{RC}/tipi", headers=p1).json()["tipi"]}
    assert {"classe", "razza", "titolo", "talento", "statistica", "oggetto", "status", "creatura"} <= set(tipi)
    assert "abilita" not in tipi and "dio" not in tipi and tipi["statistica"]["codice"] and not tipi["creatura"]["si_da"]

    def proponi(**corpo):
        r = client.post(RC, json=corpo, headers=p1)
        assert r.status_code == 201, r.text
        return r.json()

    def accetta(t):
        r = client.post(f"{T}/{t['id']}/decisione", json={"esito": "accettata"}, headers=master)
        assert r.status_code == 200, r.text
        return r.json()["esito"]["risultato"]

    titolo = accetta(proponi(tipo="titolo", nome="Ammazzadraghi", pg_id=1, motivazione="Il drago del passo"))
    stat = accetta(proponi(tipo="statistica", nome="Coraggio", codice="COR", pg_id=1))
    ogg = accetta(proponi(tipo="oggetto", nome="Zanna del drago", descrizione="Un trofeo", pg_id=1))
    specie = accetta(proponi(tipo="creatura", nome="Drago del passo"))
    assert all(x["creata"] for x in (titolo, stat, ogg, specie)) and specie["pg_id"] is None
    with SessionLocal() as db:
        assert db.scalar(select(Titolo.voce_id).where(Titolo.voce_id == titolo["voce_id"])) is not None
    sch = client.get("/api/characters/1", headers=master).json()
    assert "Ammazzadraghi" in [x["nome"] for x in sch["titoli"]] and any(s.get("code") == "COR" or s.get("codice") == "COR"
                                                                         for s in sch["stats"])
    assert any(o["oggetto_id"] == ogg["voce_id"] for o in client.get(f"/api/oggetti/pg/1", headers=master).json()["istanze"])
    # i pezzi del tipo valgono per tutti: senza codice una statistica nuova non si propone, una specie non si dà a un PG
    assert client.post(RC, json={"tipo": "statistica", "nome": "Paura", "pg_id": 1}, headers=p1).status_code == 422
    assert client.post(RC, json={"tipo": "creatura", "nome": "Viverna", "pg_id": 1}, headers=p1).status_code == 422
    # un nome già nel catalogo si sceglie, per qualunque tipo
    r = client.post(RC, json={"tipo": "titolo", "nome": "ammazzadraghi", "pg_id": 1}, headers=p1)
    assert r.status_code == 422 and "va scelta" in r.json()["detail"]
    assert "ha già" in client.post(RC, json={"tipo": "titolo", "voce_id": titolo["voce_id"], "pg_id": 1},
                                   headers=p1).json()["detail"]


# ================================================================ D113 — la variante è una fonte

def test_a_variant_grants_a_catalog_ability_that_another_character_can_receive(client, master):
    """D113: accettata, una variante concede un'abilità del catalogo con un nome suo; la meccanica non sta più
    sull'istanza. La stessa abilità si dà anche a un altro personaggio, e una variante può concederne una del
    catalogo. Tolta la variante, se ne va ciò che concedeva."""
    c = cat(client, master)
    dardo = nuova(client, master, "incantesimo", "Saetta Arcana", sfere=[sfera(c, "Vis")], mech=DARDO)
    iid = dai(client, master, dardo)["id"]
    r = particolare(client, master, iid, "varianti", INSEGUE, nome="Dardo che insegue il bersaglio")
    concessa = r["abilita_id"]
    with SessionLocal() as db:
        part = db.scalar(select(Particolarita).where(Particolarita.abilita_id == concessa))
        assert part.tipo == "variante" and part.mech["effetti"] == []
        assert db.scalar(select(PgAbilita.particolarita_id).where(PgAbilita.abilita_id == concessa)) == part.id
    # un'altra variante, su un altro personaggio, concede la stessa abilità del catalogo
    iid2 = dai(client, master, dardo, pid=2)["id"]
    r = client.post(f"/api/abilita/istanze/{iid2}/varianti", json={"abilita_id": concessa}, headers=master)
    assert r.status_code == 201, r.text
    assert any(x["abilita_id"] == concessa and x["particolarita_id"] for x in r.json()["abilita"])
    # una sola fra le tre vie
    assert client.post(f"/api/abilita/istanze/{iid2}/varianti", json={"abilita_id": concessa, "mech": INSEGUE},
                       headers=master).status_code == 422


def test_a_miracle_variant_using_its_power_is_a_source_too(client, master):
    """D113 con D199, D200 (la scelta 3391 è superata dalla 3460): anche la variante di un miracolo che usa la potenza
    o infligge danno concede un'abilità passiva; la meccanica non sta più sull'istanza. Il resto in
    test_pacchetto_c.py."""
    from test_passo7a import dio
    c = cat(client, master)
    mid = nuova(client, master, "miracolo", "Raggio sacro", dio_id=dio(c, "Luxor"), potenza_a=50, potenza_b=0.1,
                mech={"v": 1, "tipo": "miracolo", "effetti": [{"azione": {"op": "danno"}, "formula": {"base": "potenza", "pct": 100}}]})
    iid = dai(client, master, mid)["id"]
    r = particolare(client, master, iid, "varianti",
                    {"effetti": [{"azione": {"op": "danno"}, "formula": {"base": "potenza", "pct": 20}}]})
    v = nodo(r, iid)["varianti"][0]
    assert r["abilita_id"] is not None and v["abilita_id"] == r["abilita_id"] and len(nodo(r, iid)["mech"]["effetti"]) == 1


# ================================================================ D166 — la carica sull'istanza

def test_an_item_charge_is_spent_and_comes_back_like_every_recharge(client, master, p1):
    """D166 con D73, D96: una bacchetta da 2 cariche che tornano in un minuto. La ricarica parte al primo uso fatto con
    tutte le cariche; senza cariche non si usa; il tempo che passa le fa tornare tutte, anche in più volte."""
    pid = 1
    bere = nuova(client, master, "attiva", "Scintilla della bacchetta", mech=BERE)
    oid = nuovo(client, master, nome="Bacchetta delle scintille")["id"]
    r = comportamenti(client, master, oid, uso={"abilita_id": bere, "cariche": 2, "ricarica_s": 60})
    assert next(o for o in r["oggetti"] if o["id"] == oid)["uso"]["cariche"] == 2
    iid = dai_oggetto(client, master, oid, "pg", pid)["ids"][0]
    assert copia(client, master, pid, iid)["uso"]["cariche_istanza"] == {"max": 2, "disponibili": 2, "spese": 0,
                                                                          "ricarica_s": None, "ricarica_tot_s": 60}
    r = client.post(f"{PG}/{pid}/oggetti/{iid}/usa", json={}, headers=p1)
    assert r.status_code == 200 and "Bacchetta delle scintille: restano 1/2 cariche." in r.json()["note"]  # dopo l'uso
    assert copia(client, master, pid, iid)["uso"]["cariche_istanza"]["ricarica_s"] == 60  # parte al primo uso
    assert client.post(f"{PG}/{pid}/oggetti/{iid}/usa", json={}, headers=p1).status_code == 200
    r = client.post(f"{PG}/{pid}/oggetti/{iid}/usa", json={}, headers=p1)
    assert r.status_code == 422 and "non ha più cariche" in r.json()["detail"]
    fuori = next(c["id"] for c in client.get("/api/tempo/contesti", headers=master).json()["contesti"] if not c["turno_scontro"])
    for _ in range(2):  # 30 + 30 secondi: il risultato non dipende da come si divide il tempo
        r = client.post("/api/tempo/avanza", json={"char_ids": [pid], "secondi": 30, "contesto_id": fuori}, headers=master)
        assert r.status_code == 200, r.text
    assert "Bacchetta delle scintille (cariche)" in r.json()["personaggi"][0]["pronte"]
    assert copia(client, master, pid, iid)["uso"]["cariche_istanza"]["disponibili"] == 2
    # la ricarica c'è solo con le cariche
    assert "solo un uso con le cariche" in comportamenti(client, master, oid, atteso=422,
                                                         uso={"abilita_id": bere, "ricarica_s": 60})["detail"]


def test_in_a_fight_the_charge_recharges_six_seconds_at_each_turn_end_of_its_bearer(client, master):
    """D166 con D73: in scontro la carica sull'istanza scala di 6 secondi a ogni fine turno di chi la porta. Una
    bacchetta da 1 carica che torna in 12 secondi, usata nello scontro: dopo un giro mancano 6 secondi, dopo due la
    carica è tornata."""
    from test_d224_d228 import agisci, avvia
    bere = nuova(client, master, "attiva", "Scintilla in scontro", mech=BERE)
    oid = nuovo(client, master, nome="Bacchetta da scontro")["id"]
    comportamenti(client, master, oid, uso={"abilita_id": bere, "cariche": 1, "ricarica_s": 12})
    iid = dai_oggetto(client, master, oid, "pg", 1)["ids"][0]
    carica = lambda: copia(client, master, 1, iid)["uso"]["cariche_istanza"]  # noqa: E731
    sc = avvia(client, master)
    sc = agisci(client, master, sc, f"ogg:{iid}", ["p1"])
    assert (carica()["disponibili"], carica()["ricarica_s"]) == (0, 12)
    assert "non ha più cariche" in agisci(client, master, sc, f"ogg:{iid}", ["p1"], atteso=422)["detail"]

    def giro(sc):  # un giro intero: finisce una volta il turno del portatore
        for _ in range(len(sc["state"]["ordine"])):
            r = client.post(f"/api/scontri/{sc['id']}/fine-turno", json={"version": sc["version"]}, headers=master)
            assert r.status_code == 200, r.text
            sc = r.json()
        return sc
    sc = giro(sc)
    assert (carica()["disponibili"], carica()["ricarica_s"]) == (0, 6)
    giro(sc)
    assert (carica()["disponibili"], carica()["ricarica_s"]) == (1, None)


# ================================================================ la revisione

def test_revision_0053_goes_back_and_forth(client, master, caplog):
    rev = ScriptDirectory.from_config(_config()).get_revision("0053").module
    assert (rev.revision, rev.down_revision) == ("0053", "0052")
    testo = open(rev.__file__, encoding="utf-8").read()
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo
    c = cat(client, master)
    dardo = nuova(client, master, "incantesimo", "Dardo 0053", sfere=[sfera(c, "Vis")], mech=DARDO)
    iid = dai(client, master, dardo)["id"]
    concessa = particolare(client, master, iid, "varianti", INSEGUE)["abilita_id"]
    oid = nuovo(client, master, nome="Bacchetta 0053")["id"]
    comportamenti(client, master, oid, uso={"abilita_id": nuova(client, master, "attiva", "Uso 0053", mech=BERE),
                                            "cariche": 3})
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0052")
    assert "tornano una meccanica sull'istanza" in caplog.text
    with engine.connect() as conn:
        assert "uso_cariche" not in {x["name"] for x in inspect(conn).get_columns("oggetto")}
        assert "massimo" not in {x["name"] for x in inspect(conn).get_columns("pg_risorsa")}
    engine.dispose()
    with SessionLocal() as db:
        part = db.scalar(select(Particolarita).where(Particolarita.istanza_id == iid))
        assert part.abilita_id is None and part.mech["effetti"]  # di nuovo la meccanica sull'istanza
    caplog.clear()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        assert prepara(config.DATABASE_URL, copia=False)["da"] == "0052"
    assert "convertite in abilità concesse" in caplog.text
    assert verifica(engine) == []
    with SessionLocal() as db:
        part = db.scalar(select(Particolarita).where(Particolarita.istanza_id == iid))
        assert part.abilita_id is not None and part.mech["effetti"] == [] and part.abilita_id != concessa
        assert db.get(Oggetto, oid).uso_cariche is None
    with engine.connect() as conn:  # rieseguita: tutto c'è già, nulla da fare
        with Operations.context(MigrationContext.configure(conn)):
            rev.upgrade()
    engine.dispose()
    assert verifica(engine) == []
