"""D113, pacchetto A — lo status agisce in proprio (docs/migrazione/archivio/PIANO_D113.md §4 e §14.2,
docs/migrazione/archivio/D113_A.md).

- la revisione 0036 su un database nato dalle revisioni fino alla 0035 con il seed: flag e righe tornano sugli
  status, le passive e le concessioni della 0033 spariscono, i conti di §4.2;
- ciò che è stato cambiato dopo la 0033 resta: una passiva rinominata, una passiva concessa anche da un titolo, una
  passiva indicata dalla condizione d'uso di un'altra abilità;
- avanti e indietro, idempotente, schema uguale, `voce` con AUTOINCREMENT: un id cancellato non si riusa;
- in scontro: Stordito salta il turno, Veleno fa danno a ogni turno anche su una creatura, Marchio al 30% dà 130;
  due «Debolezza post-mortem» → −20%, e la spiegazione nomina lo status;
- l'API: `modificatori` accettati; `comportamenti` e `bonus` → 422 con il messaggio (D118);
- uno status che concede un'attiva e una passiva: il personaggio le ha finché lo status è addosso; il comportamento
  agisce in scontro; una riga senza valore prende l'intensità dell'istanza; una concessione non vincolata si
  consegna a ogni applicazione, con un limite una volta (D90);
- uno status nascosto che concede una passiva e un'attiva: il giocatore le vede tutte e due, senza il nome dello
  status (scelta 2380 corretta);
- seed e revisioni danno lo stesso catalogo."""
import random

import pytest
from alembic.script import ScriptDirectory
from sqlalchemy import create_engine, func, pool, select

from app import catalogo, config, creature, seed, status, titoli
from app import engine as E
from app import modificatori as MOD
from app import status_istanze as SI
from app import uso as USO
from app.db import Base, SessionLocal, engine
from app.models import Abilita, Character, Concessione, Consegna, Modificatore, Status, VoceFlag
from migrations.runner import _config, prepara, verifica
from test_d112_b import c as combattente
from test_d112_b import scontro as scontro_pg
from test_d112_c import dello_status, sid
from test_passo7b import nuova, scheda
from test_passo8 import applica, pg_id, riga, stat_id, status_di, togli
from test_status import ctx, stato

S = "/api/status"
A = "/api/abilita"
PASSIVE_0033 = 30            # §4.2: le passive che la 0033 ha creato (27 comportamenti + 3 dei modificatori)
CONCESSIONI_0033 = 36        # 33 comportamenti + 3 modificatori
FLAG_0033 = 33               # i comportamenti che tornano sugli status


# ---------------------------------------------------------------- aiuti

def revisione(n: str = "0036"):
    return ScriptDirectory.from_config(_config()).get_revision(n).module


def su() -> None:
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0035"
    assert verifica(engine) == []


def conti(db) -> dict:
    """I conti di §4.2."""
    ids = list(db.scalars(select(Status.voce_id)))
    flag = db.execute(select(VoceFlag.voce_id).where(VoceFlag.voce_id.in_(ids))).scalars().all()
    passive = db.scalars(select(Abilita.voce_id).where(Abilita.sottotipo == "passiva")).all()
    return {"flag": len(flag), "status_con_flag": len(set(flag)),
            "righe_su_status": db.scalar(select(func.count()).select_from(Modificatore).where(Modificatore.voce_id.in_(ids))),
            "righe_su_passive": db.scalar(select(func.count()).select_from(Modificatore).where(Modificatore.voce_id.in_(passive))),
            "concessioni_da_status": db.scalar(select(func.count()).select_from(Concessione).where(Concessione.fonte_id.in_(ids)))}


def autoincrement(conn) -> bool:
    return revisione().ha_autoincrement(conn)


# ================================================================ la revisione 0036


def test_the_models_create_voce_with_autoincrement(tmp_path):
    eng = create_engine(f"sqlite:///{(tmp_path / 'modelli.db').as_posix()}", poolclass=pool.NullPool)
    try:
        Base.metadata.create_all(eng)
        with eng.connect() as c:
            assert autoincrement(c)
    finally:
        eng.dispose()


# ================================================================ in scontro e sulla scheda: come prima

def test_stun_poison_and_a_thirty_percent_mark_act_from_the_status(client):
    # Stordito: il lupo salta il turno
    with SessionLocal() as db:
        s = stato(db)
    eric, lupo = s["combattenti"]["p1"], s["combattenti"]["n1"]
    st = E.add_status(ctx(s), eric, lupo, "Stordito", turni=2)
    assert st["mod"] == {"salta_turno": True} and E.has(lupo, "salta_turno")
    E.next_turn(s, random.Random(1))
    assert E.current(s)["id"] == "p1"  # il turno del lupo è stato saltato
    # Veleno: il lupo è una creatura, senza abilità del catalogo; 7 danni a inizio turno per ogni stack
    with SessionLocal() as db:
        s = stato(db)
    eric, lupo = s["combattenti"]["p1"], s["combattenti"]["n1"]
    assert E.add_status(ctx(s), eric, lupo, "Veleno", stack=2, turni=3, valore=7)["mod"] == {"tick_danno": True}
    E.next_turn(s, random.Random(1))
    assert E.current(s)["id"] == "n1" and lupo["hp"] == 1000 - 14
    # Marchio al 30%: il lupo subisce il 30% in più, una volta sola
    with SessionLocal() as db:
        senza, con = stato(db), stato(db)
    E.act(senza, {"attore": "p1", "abilita": "Attacco", "bersagli": ["n1"]}, random.Random(1))
    assert E.add_status(ctx(con), con["combattenti"]["p1"], con["combattenti"]["n1"], "Marchio", turni=3,
                        valore=30)["mod"] == {"marchio": True}
    E.act(con, {"attore": "p1", "abilita": "Attacco", "bersagli": ["n1"]}, random.Random(1))
    base = 1000 - senza["combattenti"]["n1"]["hp"]
    assert base > 0 and 1000 - con["combattenti"]["n1"]["hp"] == pytest.approx(base * 1.3)
    # la tabella del motore: flag e righe dello status, nient'altro
    with SessionLocal() as db:
        tab = status.per_scontro(db)
        d = lambda nome: status.definizione(tab, status.id_di(db, nome))  # noqa: E731
        assert d("Invisibile")["flags"] == ["invisibilita", "non_bersagliabile", "si_rompe_agisce"]
        assert len(d("Debolezza post-mortem")["modificatori"]) == 11 and "condizioni" not in d("Veleno")
        assert set(d("All In")["modificatori"][0]) == set(status.MOD_CAMPI)


def test_two_death_weaknesses_lower_every_stat_by_twenty_percent_and_the_explanation_names_the_status(client, master, p1):
    kid = pg_id(client, master, "Kelvin")
    prima = scheda(client, p1, kid)
    deb = sid("Debolezza post-mortem")
    applica(client, master, kid, deb, stack=2)
    due = scheda(client, p1, kid)
    for codice, v in prima["totals"].items():
        assert due["totals"][codice] == pytest.approx(v * 0.8), codice
    [x] = dello_status(due)
    assert (x["nome"], x["origine_id"], x["effetto"], x["tipo"]) == ("Debolezza post-mortem ×2", deb, "−20%", "aumenta")
    assert "concessa_da" not in x
    # nessuna abilità per lo status: il personaggio non riceve «Corpo provato dalla morte»
    assert not [a for a in due["abilita"] if (a["concessa_da"] or {}).get("fonte_tipo") == "status"]
    # su una creatura: le stesse undici righe, lette dalla definizione
    with SessionLocal() as db:
        esemplare = creature.nuovo_esemplare(db, creature.trova_o_crea(db, "Lupo"), nome="Lupo A", livello=4)
        db.flush()
        SI.applica(db, esemplare, deb, stack=2)
        mods = MOD.del_portatore(db, esemplare)
        assert len(mods) == 11 and {(m["effetto"], m["tipo"], m["valore"]) for m in mods} == {("in_corso", "aumenta", -20.0)}
        db.rollback()


# ================================================================ l'API degli status

def test_status_api_accepts_modifiers_and_rejects_the_removed_fields(client, master):
    s_str = stat_id(client, master, "STR")
    piu5 = {"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "somma", "valore": 5}
    r = client.post(S, json={"nome": "Furia", "polarita": "buono", "modificatori": [piu5]}, headers=master)
    assert r.status_code == 201, r.text
    furia = status_di(r.json())
    assert [(m["testo"], m["effetto"]) for m in furia["modificatori"]] == [("STR +5", "in_corso")] and furia["concessioni"] == []
    for campo, valore in (("comportamenti", ["salta_turno"]), ("bonus", [{"modificatori": [piu5]}]), ("comportamenti", [])):
        r = client.post(S, json={"nome": "Altra", "polarita": "buono", campo: valore}, headers=master)
        assert r.status_code == 422 and "Lo status agisce in proprio (D113)" in r.json()["detail"], campo
        assert "`flags`" in r.json()["detail"] and "`modificatori`" in r.json()["detail"]
        r = client.patch(f"{S}/{furia['id']}", json={campo: valore}, headers=master)
        assert r.status_code == 422 and "Lo status agisce in proprio (D113)" in r.json()["detail"], campo
    with SessionLocal() as db:
        assert catalogo.trova(db, "status", "Altra") is None
        # il servizio dei modificatori scrive le righe di uno status; una fonte di concessioni resta rifiutata
        assert len(MOD.imposta_di_voce(db, status.id_di(db, "Veleno"), [piu5])) == 1
        tid = titoli.per_nome(db, "Re dei Giochi").voce_id
        with pytest.raises(MOD.ModificatoreNonValido, match="non porta modificatori diretti"):
            MOD.imposta_di_voce(db, tid, [piu5])
        db.rollback()
    cat = client.get(S, headers=master).json()
    assert "comportamenti" not in cat and all("flags_propri" not in s and "comportamenti" not in s for s in cat["status"])


# ================================================================ uno status che concede

def test_a_status_grants_an_active_and_a_passive_with_the_rules_of_every_grant(client, master, p1):
    """D113 §1: «Campione degli Dei» concede l'attiva «Smite» e una passiva con un comportamento e una riga senza
    valore. Il personaggio le ha finché lo status è addosso; la riga e il comportamento prendono l'intensità
    dell'istanza (non scalano con gli stack); non vincolata = consegnata a ogni applicazione, salvo il limite."""
    kid = pg_id(client, master, "Kelvin")
    s_str = stat_id(client, master, "STR")
    smite = nuova(client, master, "attiva", "Smite")
    aura = nuova(client, master, "passiva", "Aura sacra", flags=["danno_bonus"], modificatori=[
        {"bersaglio_tipo": "statistica", "statistica_id": s_str, "tipo": "somma", "valore": None}])
    r = client.post(S, json={"nome": "Campione degli Dei", "polarita": "buono", "concessioni": [
        {"oggetto_id": smite, "vincolata": True}, {"oggetto_id": aura, "vincolata": True}]}, headers=master)
    assert r.status_code == 201, r.text
    campione = r.json()["id"]
    assert status_di(r.json())["flags"] == [] and status_di(r.json())["modificatori"] == []
    prima = scheda(client, p1, kid)["totals"]["STR"]
    ist = applica(client, master, kid, campione, valore=20, stack=3)
    c = scheda(client, p1, kid)
    assert {a["nome"] for a in c["abilita"] if (a["concessa_da"] or {}).get("fonte_tipo") == "status"} == {"Smite", "Aura sacra"}
    assert c["totals"]["STR"] == prima + 20                                      # l'intensità dell'istanza, non × 3
    [x] = [x for x in riga(c, "STR")["modificatori"]["applicati"] if x["nome"] == "Aura sacra"]
    assert (x["concessa_da"], x["concessa_da_tipo"], x["effetto"]) == ("Campione degli Dei", "status", "+20")
    # in scontro il comportamento della passiva agisce, con la stessa intensità
    with SessionLocal() as db:
        [p] = [x for x in USO.per_motore(db, db.get(Character, kid)) if x.get("comportamenti")]
    assert p["comportamenti"] == {"flags": ["danno_bonus"], "valore": 20.0}
    s = scontro_pg(kid)
    assert [x["valore"] for x in E.statuses(combattente(s), "danno_bonus")] == [20.0]
    togli(client, master, ist)
    c = scheda(client, p1, kid)
    assert c["totals"]["STR"] == prima and not [a for a in c["abilita"] if a["nome"] in ("Smite", "Aura sacra")]
    # non vincolata: consegnata a ogni applicazione (D90); con un limite, una volta sola
    dono, unico = nuova(client, master, "passiva", "Dono del campione"), nuova(client, master, "passiva", "Dono unico")
    r = client.post(S, json={"nome": "Benedizione", "polarita": "buono", "concessioni": [
        {"oggetto_id": dono, "vincolata": False}, {"oggetto_id": unico, "vincolata": False, "limite_consegne": 1}]},
        headers=master)
    assert r.status_code == 201, r.text
    benedizione = status_di(r.json())
    conc = {x["oggetto"]: x["id"] for x in benedizione["concessioni"]}
    for _ in range(2):
        togli(client, master, applica(client, master, kid, benedizione["id"]))
    nomi = {a["nome"] for a in scheda(client, p1, kid)["abilita"]}
    assert {"Dono del campione", "Dono unico"} <= nomi                           # restano sue, tolto lo status
    with SessionLocal() as db:
        quante = {n: db.scalar(select(Consegna.quante).where(Consegna.concessione_id == i, Consegna.pg_id == kid))
                  for n, i in conc.items()}
    assert quante == {"Dono del campione": 2, "Dono unico": 1}


def test_a_hidden_status_shows_what_it_grants_without_its_name(client, master, p1):
    """Scelta 2380 corretta: un'abilità avuta da uno status nascosto si vede, passiva o attiva, senza il nome dello
    status. Una regola per ogni tipo di abilità."""
    kid = pg_id(client, master, "Kelvin")
    smite = nuova(client, master, "attiva", "Smite")
    aura = nuova(client, master, "passiva", "Aura sacra", flags=["danno_bonus"])
    r = client.post(S, json={"nome": "Presenza celata", "polarita": "buono", "concessioni": [
        {"oggetto_id": smite, "vincolata": True}, {"oggetto_id": aura, "vincolata": True}]}, headers=master)
    celata = r.json()["id"]
    applica(client, master, kid, celata, visibile=False)
    del_giocatore, del_master = scheda(client, p1, kid), scheda(client, master, kid)
    for c, fonte in ((del_giocatore, "un effetto nascosto"), (del_master, "Presenza celata")):
        da = {a["nome"]: a["concessa_da"]["fonte"] for a in c["abilita"] if a["nome"] in ("Smite", "Aura sacra")}
        assert da == {"Smite": fonte, "Aura sacra": fonte}
    assert "Presenza celata" not in str(del_giocatore)
    # e la passiva arriva al motore, con il suo comportamento
    with SessionLocal() as db:
        assert [x["comportamenti"]["flags"] for x in USO.per_motore(db, db.get(Character, kid)) if x.get("comportamenti")] == [
            ["danno_bonus"]]


# ================================================================ seed e revisioni: lo stesso catalogo


def test_the_seed_catalog_of_the_engine_tests_matches(client):
    """Il catalogo che i test del motore usano senza database (conftest.status_seed) ha gli stessi flag."""
    from conftest import STATUS_AGGIUNTI, senza_passo9_status, status_seed
    with SessionLocal() as db:
        tab = status.per_scontro(db)
    # D341, D344: il ramo delle maledizioni e il legame non sono fra gli status di partenza del motore (li seminano
    # app/maledizioni.py e app/famigli.py)
    flags = {d["nome"]: d["flags"] for d in senza_passo9_status(tab)["def"].values() if d["nome"] not in STATUS_AGGIUNTI}
    assert flags == {d["nome"]: d["flags"] for d in status_seed()["def"].values()}
