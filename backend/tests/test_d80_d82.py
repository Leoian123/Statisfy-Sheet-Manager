"""Concessioni vincolate e bonus come passive (docs/migrazione/archivio/D80_D82.md; D69, D76, D80, D82, scelta tecnica 1000).

- D69: il tetto di critico e blocco è il parametro `tetto` di quelle due derivate; D116: lo cambia un modificatore su
  quel parametro, chiunque lo porti e chiunque conceda l'abilità (tests/test_d113_b.py lo prova con titolo, status e
  specializzazione);
- D82: una fonte non porta modificatori diretti (i test delle fonti sono in test_passo9/10/11);
- la revisione 0021: `vincolata` al posto di `modo`, i modificatori delle fonti diventano passive concesse, la rarità
  minima dei talenti; andata, ritorno, DB vuoto, idempotenza.
Che cosa dà una classe, un titolo, un talento, una razza (D80) e la rarità dei talenti (D76) sono provati dove quelle
fonti sono provate: test_passo9.py, test_passo10.py, test_passo11.py.
"""
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, func, inspect, select

from app import concessioni, config, rules
from app import engine as E
from app import modificatori as MOD
from app.db import SessionLocal, engine
from app.models import Abilita, Character, Concessione, Modificatore, PgAbilita, PgTalento, Voce
from app.routers import scontri
from migrations.runner import _config, prepara, verifica
from migrations.runner import testa as ultima_revisione
from test_passo7b import nuova, scheda
from test_passo8 import applica, derivata, imposta_stat, pg_id, stat_id
from test_passo9 import nuovo_status, somma_stat

A = "/api/abilita"
TAL = "/api/talenti"
TIT = "/api/titoli"


def tetto(valore, tipo="imposta", derivata_="critico") -> dict:
    return {"bersaglio_tipo": "derivata", "derivata": derivata_, "parametro": "tetto", "tipo": tipo, "valore": valore}


def crit(valore) -> dict:
    return {"bersaglio_tipo": "derivata", "derivata": "critico", "tipo": "somma", "valore": valore}


def talento(client, h, nome, atteso=201, **campi) -> dict:
    r = client.post(TAL, json={"nome": nome, "rarita": "epico", **campi}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def dai_talento(client, h, pid, tid) -> dict:
    r = client.post(f"{TAL}/pg/{pid}", json={"talento_id": tid}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["character"]


# ---------------------------------------------------------------- D69: il tetto

def test_the_cap_is_a_declared_parameter_of_two_derived_values_only():
    con_tetto = {k for k, d in rules.derivate_vocabolario().items() if "tetto" in d["parametri"]}
    assert con_tetto == {"critico", "blocco"}
    assert rules.derivate_vocabolario()["critico"]["parametri"]["tetto"] == rules.derivate_vocabolario()["blocco"]["parametri"]["tetto"] == 75
    assert "tetto" not in rules.derivate_vocabolario()["bonusFortuna"]["parametri"]  # le altre derivate restano senza tetto (D9, D17)
    voc = {d["chiave"]: [p["nome"] for p in d["parametri"]] for d in MOD.vocabolario()["derivate"]}
    assert voc["critico"] == ["tetto"] and voc["bonusFortuna"] == ["divisore"]


def test_d69_crit_90_is_cut_to_75_and_a_cap_modifier_lifts_it(client, master):
    """D69 come la corregge D116: critico 90% → 75; con un talento che porta il tetto a 100 → 90. Il test «uno status
    che prova a cambiare il tetto → rifiutato» non c'è più: chi lo porta non conta (D116)."""
    did = pg_id(client, master, "Dante")
    imposta_stat(client, master, did, "DEX", 3400)  # 5 + 3400/40 = 90
    d = derivata(scheda(client, master, did), "critico")
    assert (d["value"], d["cap"]) == (75, 75)
    assert d["tetto"] == {"predefinito": 75, "valore": 75, "tagliato": True, "prima": 90, "cambiato_da": []}
    assert "modificatori" not in d  # nessun modificatore: lo dice il tetto
    # un talento: con D82 è una passiva che il talento concede
    t = talento(client, master, "Colpo perfetto", bonus=[{"nome": "Mano ferma", "vincolata": True, "modificatori": [tetto(100)]}])
    tid = t["id"]
    passiva = next(x for x in t["talenti"] if x["id"] == tid)["concessioni"][0]["oggetto_id"]
    c = dai_talento(client, master, did, tid)
    d = derivata(c, "critico")
    assert (d["value"], d["cap"]) == (90, 100)
    assert d["tetto"] == {"predefinito": 75, "valore": 100, "tagliato": False, "prima": 90,
                          "cambiato_da": [{"id": tid, "nome": "Colpo perfetto", "passiva": "Mano ferma", "origine": "abilita"}]}
    [x] = d["modificatori"]["applicati"]
    assert (x["nome"], x["parametro"], x["effetto"], x["concessa_da"], x["concessa_da_tipo"]) == \
        ("Mano ferma", "tetto", "= 100", "Colpo perfetto", "talento")
    # le altre derivate e il blocco non cambiano
    assert derivata(c, "blocco")["cap"] == 75
    # D116: la stessa passiva la può concedere ogni fonte, e una già concessa da un titolo può portare il tetto
    assert client.post(TIT, json={"nome": "Cecchino", "concessioni": [{"oggetto_id": passiva}]}, headers=master).status_code == 201
    altra = client.post(A, json={"tipo": "passiva", "nome": "Vista"}, headers=master).json()["id"]
    assert client.post(TIT, json={"nome": "Vedetta", "concessioni": [{"oggetto_id": altra}]}, headers=master).status_code == 201
    assert client.patch(f"{A}/{altra}", json={"modificatori": [tetto(100)]}, headers=master).status_code == 200
    # resta la regola del numero: un tetto è maggiore di 0
    assert client.patch(f"{A}/{passiva}", json={"modificatori": [tetto(0)]}, headers=master).status_code == 422
    # tolto il talento il tetto torna 75
    r = client.delete(f"{TAL}/pg/{did}/{tid}", headers=master)
    assert derivata(r.json()["character"], "critico")["value"] == 75


def test_cap_modifiers_follow_d17_whoever_grants_them(client, master):
    did = pg_id(client, master, "Dante")
    imposta_stat(client, master, did, "DEX", 3400)
    # due talenti: `imposta` 80 e `aumenta` +10% → 88; il valore (90) è tagliato a 88
    a = talento(client, master, "Preciso", bonus=[{"vincolata": True, "modificatori": [tetto(80)]}])["id"]
    b = talento(client, master, "Più preciso", bonus=[{"vincolata": True, "modificatori": [tetto(10, "aumenta")]}])["id"]
    dai_talento(client, master, did, a)
    d = derivata(dai_talento(client, master, did, b), "critico")
    assert d["value"] == 88 and d["tetto"]["valore"] == 88 and d["tetto"]["tagliato"]
    assert [x["nome"] for x in d["tetto"]["cambiato_da"]] == ["Preciso", "Più preciso"]
    # ciò che uno status aggiunge al valore non supera il tetto: è l'ultimo passo
    sid = nuovo_status(client, master, "Mira", [crit(50)])
    applica(client, master, did, sid)
    d = derivata(scheda(client, master, did), "critico")
    assert d["value"] == 88 and d["tetto"]["prima"] == 140
    # D116: una passiva che porta il tetto, data a mano (nessuna fonte la concede): vale come ogni altra
    kid = pg_id(client, master, "Kelvin")
    imposta_stat(client, master, kid, "DEX", 3400)
    passiva = next(x for x in client.get(TAL, headers=master).json()["talenti"] if x["id"] == a)["concessioni"][0]["oggetto_id"]
    r = client.post(f"{A}/portatori/pg/{kid}", json={"abilita_id": passiva}, headers=master)
    assert r.status_code == 201, r.text
    d = derivata(scheda(client, master, kid), "critico")
    assert d["value"] == 80 and d["tetto"]["valore"] == 80
    assert d["tetto"]["cambiato_da"] == [{"id": None, "nome": None, "passiva": "Preciso", "origine": "abilita"}]
    assert not d["modificatori"]["scartati"]
    # un talento NON vincolato consegna la passiva: perso il talento la passiva resta del personaggio, e il tetto con lei
    c_ = talento(client, master, "Fortunato", bonus=[{"nome": "Buona stella", "modificatori": [tetto(100, derivata_="blocco")]}])["id"]
    assert derivata(dai_talento(client, master, kid, c_), "blocco")["cap"] == 100
    r = client.delete(f"{TAL}/pg/{kid}/{c_}", headers=master).json()["character"]
    assert derivata(r, "blocco")["cap"] == 100 and any(x["nome"] == "Buona stella" for x in r["abilita"])


def test_the_cap_is_the_last_step_in_a_fight_too(client, master):
    did = pg_id(client, master, "Dante")
    imposta_stat(client, master, did, "DEX", 2000)  # 5 + 50 = 55
    with SessionLocal() as db:
        cb = scontri.pg_combatant(db.get(Character, did))
    assert cb["stat"]["critico"] == 55 and cb["tetti"] == {"critico": 75, "blocco": 75}
    # uno status «Modifica» arrivato nello scontro alza il critico del 100%: 110, tagliato a 75
    cb["status"] = [{"nome": "Modifica", "stack": 1, "turni": 3, "valore": 100, "stat": "critico", "mod": {"stat_mod": True}}]
    assert E.stat(cb, "critico") == 75
    cb["tetti"] = {"critico": 100}
    assert E.stat(cb, "critico") == 100
    del cb["tetti"]  # un combattente senza scheda ha il tetto per la stessa via (D69): 75
    assert E.stat(cb, "critico") == 75


# ---------------------------------------------------------------- la revisione 0021

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0021").module


def test_revision_0021_has_no_app_imports_and_no_textual_sql():
    from app import fonti_mondo
    testo = (Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0021_concessioni_vincolate.py").read_text(encoding="utf-8")
    assert "from app" not in testo and "import app" not in testo
    assert "text(" not in testo and "exec_driver_sql" not in testo
    rev = revisione()
    assert (rev.revision, rev.down_revision) == ("0021", "0020") and rev.RARITA == rules.rarita_chiavi()
    # D81: dopo la 0021 anche lo status è una fonte di concessioni; dalla 0033 (D112) nemmeno lui porta modificatori suoi
    # D137 (0046): anche il dio è una fonte, e non porta modificatori suoi
    # oggetti pacchetto B (D164): anche l'oggetto è una fonte, senza modificatori suoi
    # D264 (0061): anche la missione è una fonte, fuori dal catalogo; D273 (0063): anche una sola partecipazione
    assert set(rev.FONTI) == set(MOD.SENZA_MODIFICATORI) - {"dio", "oggetto"} \
        == set(concessioni._fonti_registrate()) - {"status", "dio", "oggetto", "missione", "partecipazione", "creatura"}         - set(fonti_mondo.TIPI)  # D515: le fonti del mondo nascono dopo, con la 0127


def test_revision_0021_on_an_empty_db(tmp_path):
    from sqlalchemy import create_engine
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)
    with eng.connect() as c:
        colonne = {x["name"]: x for x in inspect(c).get_columns("concessione")}
        assert "modo" not in colonne and colonne["vincolata"]["nullable"] is False
        assert {x["name"] for x in inspect(c).get_check_constraints("concessione")} == {"ck_concessione_non_se_stessa",  # D413 (0101): la rarità è una foreign key, non più un CHECK
                                                                                           "ck_concessione_limite_consegne",  # D90, revisione 0024
                                                                                           "ck_concessione_vale_se",  # D164, revisione 0050
                                                                                           "ck_concessione_fonte"}  # D264, revisione 0061
        assert any(fk["referred_table"] == "rarita" and fk["constrained_columns"] == ["rarita_id"]  # D464 (0107): per id
                   for fk in inspect(c).get_foreign_keys("concessione"))
        co, v = Table("concessione", MetaData(), autoload_with=c), Table("voce", MetaData(), autoload_with=c)
        # «Re dei Giochi» nasce con la 0018 anche qui: le sue due abilità sono vincolate al titolo (D80)
        # … e «Mago» concede «Incantatore», non vincolata (D83, revisione 0026)
        # (gli status concedono le loro abilità passive: revisione 0033, tests/test_d112_c.py)
        # (l'equipaggiamento iniziale delle classi, oggetti concessi dalla revisione 0050, D170, è a parte)
        o = v.alias("o")
        righe = c.execute(select(v.c.nome, co.c.vincolata).join(v, v.c.id == co.c.fonte_id).join(o, o.c.id == co.c.oggetto_id)
                          .where(v.c.tipo != "status", o.c.tipo != "oggetto").order_by(co.c.id)).all()
        # … e, dalla revisione 0098 (D397), la conoscenza di Vis e «Dardo arcano»
        # … e, dalla revisione 0100 (D407), l'abilità di partenza di Guerriero, Ladro e Chierico
        # … e, dalla revisione 0105 (D455), le passive dei bonus della dotazione, vincolate a chi la indossa
        assert righe == [("Re dei Giochi", True), ("Re dei Giochi", True), ("Mago", False), ("Mago", False), ("Mago", False),
                         ("Guerriero", False), ("Ladro", False), ("Chierico", False),
                         ("Armatura di Cuoio Rinforzato", True), ("Vesti Sacre", True), ("Scudo di Legno", True),
                         ("Armatura di Cuoio Morbido", True), ("Daga Affilata", True), ("Bastone di Frassino", True),
                         ("Vesti di Stoffa", True), ("Mazza Benedetta", True)]  # … e dalla 0109 (D476, D477)
    assert verifica(eng) == []
    eng.dispose()


def _a_0020(client, master) -> dict:
    """Porta il DB dei test alla 0020 e ci scrive, com'erano allora, modificatori diretti sulle fonti e concessioni
    `tratto` / `dotazione`. Ritorna gli id che servono a guardare che cosa ne fa la 0021."""
    did, kid, eid = (pg_id(client, master, n) for n in ("Dante", "Kelvin", "Eric"))
    s_str = stat_id(client, master, "STR")
    spada, lancia = nuova(client, master, "skill", "Spada"), nuova(client, master, "skill", "Lancia")
    rdg = next(t for t in client.get(TIT, headers=master).json()["titoli"] if t["nome"] == "Re dei Giochi")["id"]
    marchio = nuovo_status(client, master, "Sigillo di guardia", [])
    r = client.post(TIT, json={"nome": "Guardiano", "concessioni": [{"oggetto_id": spada, "vincolata": True},
                                                                   {"oggetto_id": lancia}, {"oggetto_id": marchio, "vincolata": True}]}, headers=master)
    guardiano = r.json()["id"]
    assert client.post(f"{TIT}/pg/{did}", json={"titolo_id": guardiano}, headers=master).status_code == 201
    assert client.post(f"{TIT}/pg/{did}", json={"titolo_id": rdg}, headers=master).status_code == 201
    madre = client.post("/api/classi", json={"nome": "Combattente"}, headers=master).json()["id"]
    figlia = client.post("/api/classi", json={"nome": "Furioso", "parent_id": madre}, headers=master).json()["id"]
    assert client.post(f"/api/classi/pg/{kid}", json={"classe_id": figlia}, headers=master).status_code == 201
    scudo = client.post(TAL, json={"nome": "Scudo", "rarita": "raro"}, headers=master).json()["id"]
    assert client.post(f"{TAL}/pg/{eid}", json={"talento_id": scudo, "rarita": "epico"}, headers=master).status_code == 201
    assert client.post(f"{TAL}/pg/{kid}", json={"talento_id": scudo}, headers=master).status_code == 201
    nano = next(x for x in client.get("/api/razze", headers=master).json()["razze"] if x["nome"] == "Nano")["id"]
    assert client.put(f"/api/razze/pg/{eid}", json={"razza_id": nano}, headers=master).status_code == 200
    prima = {p: scheda(client, master, p)["totals"]["STR"] for p in (did, kid, eid)}
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0020")
    engine.dispose()
    with engine.begin() as conn:
        co, mo = Table("concessione", MetaData(), autoload_with=conn), Table("modificatore", MetaData(), autoload_with=conn)
        pt = Table("pg_talento", MetaData(), autoload_with=conn)
        assert "vincolata" not in co.c and {"ck_concessione_modo"} <= {x["name"] for x in inspect(conn).get_check_constraints("concessione")}
        # tornando indietro: vincolata → tratto, il resto → dotazione
        modi = dict(conn.execute(select(co.c.oggetto_id, co.c.modo).where(co.c.fonte_id == guardiano)).all())
        assert modi == {spada: "tratto", lancia: "dotazione", marchio: "tratto"}
        # com'erano prima di D82: modificatori scritti direttamente sulle fonti
        for fonte, valore in ((guardiano, 5), (rdg, 7), (madre, 10), (scudo, 2), (nano, 3)):
            conn.execute(mo.insert().values(voce_id=fonte, bersaglio_tipo="statistica", statistica_id=s_str, tipo="somma",
                                            fonte="passiva", valore=valore))
        # e com'erano prima di D76: un talento posseduto senza rarità, e uno sotto la rarità della definizione
        conn.execute(pt.update().where(pt.c.pg_id == kid).values(rarita=None))
        conn.execute(pt.update().where(pt.c.pg_id == eid).values(rarita="comune"))
    engine.dispose()
    return {"did": did, "kid": kid, "eid": eid, "s_str": s_str, "spada": spada, "lancia": lancia, "marchio": marchio,
            "rdg": rdg, "guardiano": guardiano, "madre": madre, "figlia": figlia, "scudo": scudo, "nano": nano, "prima": prima}


def test_revision_0021_turns_modes_into_bound_and_direct_modifiers_into_passives(client, master):
    x = _a_0020(client, master)
    esito = prepara(config.DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == ("0020", ultima_revisione()) and verifica(engine) == []
    with SessionLocal() as db:
        # D80: tutte non vincolate, tranne le abilità di «Re dei Giochi»
        vincolate = {(db.get(Voce, c.fonte_id).nome, db.get(Voce, c.oggetto_id).nome)
                     for c in db.scalars(select(Concessione).where(Concessione.vincolata.is_(True)))
                     if db.get(Voce, c.fonte_id).tipo != "status"}  # D112: gli status concedono le loro passive, vincolate
        assert vincolate == {("Re dei Giochi", "Re dei Giochi"), ("Re dei Giochi", "All In")}
        # l'istanza della concessione che non è più vincolata è del personaggio; quelle di «Re dei Giochi» restano vincolate
        ist = {db.get(Voce, r.abilita_id).nome: r.concessione_id
               for r in db.scalars(select(PgAbilita).where(PgAbilita.pg_id == x["did"]))}
        assert ist["Spada"] is None and ist["All In"] is not None and ist["Re dei Giochi"] is not None
        # D82: nessuna fonte ha più modificatori; ognuna concede una passiva che li porta, con il nome proposto
        fonti = select(Voce.id).where(Voce.tipo.in_(MOD.SENZA_MODIFICATORI))
        assert db.scalar(select(func.count()).select_from(Modificatore).where(Modificatore.voce_id.in_(fonti))) == 0
        nate = {}
        for nome_fonte, chiave in (("Guardiano", "guardiano"), ("Re dei Giochi", "rdg"), ("Combattente", "madre"), ("Scudo", "scudo"), ("Nano", "nano")):
            c = db.scalars(select(Concessione).join(Voce, Voce.id == Concessione.oggetto_id)
                           .where(Concessione.fonte_id == x[chiave], Voce.descrizione == f"Bonus di «{nome_fonte}».")).one()
            v = db.get(Voce, c.oggetto_id)
            assert (v.tipo, v.sottotipo, v.stato, c.vincolata, db.get(Abilita, v.id).mech) == ("abilita", "passiva", "definita", False, None)
            nate[nome_fonte] = v.nome
            [m] = db.scalars(select(Modificatore).where(Modificatore.voce_id == v.id)).all()
            assert (m.bersaglio_tipo, m.statistica_id, m.tipo) == ("statistica", x["s_str"], "somma")
        # il nome della fonte, o «… (bonus)» se una passiva si chiama già così
        assert nate == {"Guardiano": "Guardiano", "Re dei Giochi": "Re dei Giochi (bonus)", "Combattente": "Combattente",
                        "Scudo": "Scudo", "Nano": "Nano"}
        # D76: chi era senza rarità o sotto la minima è salito alla rarità della definizione
        assert {r.pg_id: r.rarita for r in db.scalars(select(PgTalento).where(PgTalento.talento_id == x["scudo"]))} == \
            {x["kid"]: "raro", x["eid"]: "raro"}
        conteggi = [db.scalar(select(func.count()).select_from(t)) for t in (Voce, Concessione, Modificatore, PgAbilita)]
    # chi aveva la fonte ha ricevuto la passiva: i numeri sono quelli che il programma di prima avrebbe dato
    # (per una classe anche chi ha una sua specializzazione, che ne ereditava i modificatori)
    attesi = {x["did"]: 5 + 7, x["kid"]: 10 + 2, x["eid"]: 2 + 3}
    for pid, piu in attesi.items():
        assert scheda(client, master, pid)["totals"]["STR"] == x["prima"][pid] + piu, pid
    riga = next(s for s in scheda(client, master, x["did"])["stats"] if s["code"] == "STR")
    assert riga["titoli"] >= 12  # i bonus dei due titoli stanno nella colonna «Titoli», calcolata dalle passive
    assert {(v["nome"], v["concessa_da"]) for v in riga["modificatori"]["applicati"] if v.get("concessa_da") in ("Guardiano", "Re dei Giochi")} == \
        {("Guardiano", "Guardiano"), ("Re dei Giochi (bonus)", "Re dei Giochi")}
    # rieseguita, la trasformazione non fa nulla
    engine.dispose()
    with engine.begin() as conn:
        assert revisione().passive_dai_modificatori(conn) == [] and revisione().rarita_minima(conn) == 0
    engine.dispose()
    with SessionLocal() as db:
        assert [db.scalar(select(func.count()).select_from(t)) for t in (Voce, Concessione, Modificatore, PgAbilita)] == conteggi
    # il programma funziona: una concessione vincolata si scrive, e il titolo si toglie
    r = client.patch(f"{TIT}/{x['guardiano']}", json={"concessioni": [{"oggetto_id": x["lancia"], "vincolata": True}]}, headers=master)
    assert r.status_code == 200, r.text
    assert client.delete(f"{TIT}/pg/{x['did']}/{x['guardiano']}", headers=master).status_code == 200


def test_revision_0021_back_and_forth_keeps_what_it_can(client, master):
    x = _a_0020(client, master)
    prepara(config.DATABASE_URL, copia=False)
    dopo = {p: scheda(client, master, p)["totals"]["STR"] for p in (x["did"], x["kid"], x["eid"])}
    with SessionLocal() as db:
        # le voci degli oggetti (categorie e monete) se ne vanno scendendo sotto la 0049
        # e quelle dei regni (D289) scendendo sotto la 0067
        n_voci = db.scalar(select(func.count()).select_from(Voce).where(Voce.tipo.not_in((
            "categoria_oggetto", "oggetto", "regno", "forma_governo", "tipo_possedimento", "tipo_relazione",
            "legge_successione", "misura", "piano", "tipo_organizzazione", "scala_reputazione"))))
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0020")
    engine.dispose()
    with engine.begin() as conn:
        co, mo, v = (Table(n, MetaData(), autoload_with=conn) for n in ("concessione", "modificatore", "voce"))
        assert "vincolata" not in co.c and conn.scalar(select(func.count()).select_from(co).where(co.c.modo.is_(None))) == 0
        # si perde quale concessione era `tratto`: tornano `tratto` solo le vincolate (quelle di «Re dei Giochi»)
        tratti = {n for n, in conn.execute(select(v.c.nome).join(co, co.c.fonte_id == v.c.id).where(co.c.modo == "tratto"))}
        assert tratti == {"Re dei Giochi"}
        # i modificatori non tornano sulle fonti: restano sulle passive nate, che restano nel catalogo
        fonti = select(v.c.id).where(v.c.tipo.in_(("titolo", "talento", "classe", "razza")))
        assert conn.scalar(select(func.count()).select_from(mo).where(mo.c.voce_id.in_(fonti))) == 0
        # D113: scendendo, la 0036 rifà le 30 passive della 0033 (che la 0033 non cancella); risalendo la 0036 le toglie
        # (e la 0039, scendendo, cancella la «Sfortuna», che risalendo rinasce). D340–D343: scendendo sotto la 0073 il
        # Maleficium, «Maledizione» e «Braccio degli antichi» (tornato scritto sulla scheda) se ne vanno; D344: sotto la
        # 0074 anche «Legame permanente»
        assert conn.scalar(select(func.count()).select_from(v)) == n_voci + 30 - 1 - 3 - 1
    engine.dispose()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == ("0020", ultima_revisione()) and verifica(engine) == []
    # i numeri sono rimasti quelli di prima del giro, e nulla è nato una seconda volta
    assert {p: scheda(client, master, p)["totals"]["STR"] for p in dopo} == dopo
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Voce).where(Voce.tipo.not_in((
            "categoria_oggetto", "oggetto", "regno", "forma_governo", "tipo_possedimento", "tipo_relazione",
            "legge_successione", "misura", "piano", "tipo_organizzazione", "scala_reputazione")))) == n_voci


def test_one_module_writes_the_grants_and_no_source_carries_modifiers():
    """Entità, non stringhe: `concessione` la scrive solo app/concessioni.py; nessun modulo delle fonti scrive più
    `modificatore`."""
    app = Path(__file__).resolve().parent.parent / "app"
    for f in app.rglob("*.py"):
        testo = f.read_text(encoding="utf-8")
        if f.name not in ("concessioni.py", "models.py"):
            assert "Concessione(" not in testo and "select(Concessione" not in testo, f.name
        if f.name in ("titoli.py", "talenti.py", "classi.py", "razze.py") and f.parent.name == "app":
            assert "registra_tratti" not in testo and "MOD.di_voci" not in testo, f.name
    assert not hasattr(MOD, "registra_tratti")
