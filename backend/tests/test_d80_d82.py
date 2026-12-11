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

from alembic.script import ScriptDirectory
import pytest
from sqlalchemy import MetaData, Table, inspect, select

from app import concessioni, rules
from app import engine as E
from app import modificatori as MOD
from app.db import SessionLocal, engine
from app.models import Character, Concessione
from app.routers import scontri
from migrations.runner import _config, prepara, verifica
from migrations.runner import testa as ultima_revisione
from test_passo7b import scheda
from test_passo8 import applica, derivata, imposta_stat, pg_id
from test_passo9 import nuovo_status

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


@pytest.mark.revisione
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
                         ("Vesti di Stoffa", True), ("Mazza Benedetta", True),  # … e dalla 0109 (D476, D477)
                         ("Simbolo Sacro", True)]  # … e dalla 0130 (D521): «Focus divino»
    assert verifica(eng) == []
    eng.dispose()


def test_one_module_writes_the_grants_and_no_source_carries_modifiers():
    """Entità, non stringhe: `concessione` la scrive solo app/concessioni.py; nessun modulo delle fonti scrive più
    `modificatore`."""
    app = Path(__file__).resolve().parent.parent / "app"
    for f in app.rglob("*.py"):
        if f.parent.name == "risposte":  # i modelli delle risposte (D530): nessuna riga del DB
            continue
        testo = f.read_text(encoding="utf-8")
        if f.name not in ("concessioni.py", "models.py"):
            assert "Concessione(" not in testo and "select(Concessione" not in testo, f.name
        if f.name in ("titoli.py", "talenti.py", "classi.py", "razze.py") and f.parent.name == "app":
            assert "registra_tratti" not in testo and "MOD.di_voci" not in testo, f.name
    assert not hasattr(MOD, "registra_tratti")
