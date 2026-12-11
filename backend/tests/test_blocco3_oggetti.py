"""Le risposte dell'autore del 5 dicembre, blocco 3 — gli oggetti (D455–D460; revisione 0105). Un test per ogni punto.

- D456: il sospetto della prova al tavolo verificato (l'arma di partenza non aveva un uso: con lei in mano il PG
  attaccava con l'attacco base della rarità del suo livello, e il suo «Base 20» non contava); ora l'arma indossata
  colpisce con il suo danno base, e l'attacco base lascia il posto al suo (D175).
- D456, D457: danno base e valore di un oggetto dalla sua rarità, salvo un valore scritto (D427).
- D455: la dotazione delle classi dà ciò che promette mentre è indossata.
- D458: monete a caso e drop rari come concessioni del catalogo.
- D459: il kit comune alla creazione.
- La revisione 0105 avanti e indietro.
"""
import logging
import random

from alembic import command
import pytest
from sqlalchemy import inspect, select

from app import concessioni, config
from app import engine as E
from app import mech as MECH
from app.db import SessionLocal, engine
from app.models import Character, Concessione, Oggetto, Voce
from app.routers.scontri import pg_combatant
from migrations.runner import _config, prepara, verifica
from test_d410_d415 import _file, _importa
from test_engine import base_state
from test_oggetti_a import CAT, istanze, nuovo
from test_oggetti_b import comportamenti, indossa, togli
from test_passo8 import derivata
from test_passo9 import dai as dai_titolo
from test_passo9 import titolo

PG = "/api/characters"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _nuovo_pg(client, h, nome, classe) -> dict:
    from conftest import id_classe, id_regno
    body = {"name": nome, "classe_id": id_classe(classe), "stats": {"STR": 15, "DEX": 15, "VIT": 15, "INT": 15},
            "regno_id": id_regno("valeria")}
    return _ok(client.post(PG, json=body, headers=h), 201)


def _copia(client, h, pid, nome) -> dict:
    return next(x for x in istanze(client, h, "pg", pid) if x["nome"] == nome)


def _cb(pid) -> dict:
    with SessionLocal() as db:
        return pg_combatant(db.get(Character, pid))


def _scheda(client, h, pid) -> dict:
    return _ok(client.get(f"{PG}/{pid}", headers=h))


def _voce(tipo, nome) -> int:
    with SessionLocal() as db:
        return db.scalar(select(Voce.id).where(Voce.tipo == tipo, Voce.nome == nome))


# ================================================================ D456: l'arma di partenza colpisce

def test_d456_l_arma_di_partenza_colpisce_con_il_suo_danno_base(client, master, p2):
    pid = _nuovo_pg(client, p2, "Gerda", "Guerriero")["id"]
    spada = _copia(client, master, pid, "Spada di Ferro")
    # D485 (rivede la risposta aperta di D9): la dotazione nasce indossata; qui la si toglie per vedere la borsa
    assert spada["indossata"] == ["manoPrincipale"]
    togli(client, p2, pid, spada["id"])
    cb = _cb(pid)
    # il sospetto verificato: nella borsa (come prima anche in mano) l'attacco è quello base, con l'arma della rarità
    # del livello (Comune: la media 22,5), non il «Base 20» della spada
    from app import rules
    stima = rules.weapon_base_mid(rules.rarity_for_level(1))
    assert [a["nome"] for a in cb["abilita"] if a.get("base")] == ["Attacco"] and cb["arma"] == [stima, stima] != [20, 20]
    indossa(client, p2, pid, spada["id"])
    cb = _cb(pid)
    attacchi = [a for a in cb["abilita"] if (a.get("mech") or {}).get("tipo") == "attacco"]
    assert [a["nome"] for a in attacchi] == ["Spada di Ferro: Colpo d'arma"]
    assert attacchi[0]["arma"] == [20, 20] and cb["arma"] == [20, 20]  # anche Attacco Possente colpisce con lei
    assert not [a for a in cb["abilita"] if a.get("base")]  # D175: l'attacco base lascia il posto all'arma
    o = next(x for x in _ok(client.get(CAT, headers=master))["oggetti"] if x["nome"] == "Spada di Ferro")
    assert o["danno_base"] == 20 and o["effettivi"]["arma"] == [20, 20] and o["dalla_regola"] == []


def test_d456_il_motore_colpisce_con_l_arma_dell_uso():
    m, errori = MECH.parse(E.basic_attack([0, 0])["mech"] | {"effetti": [
        {"azione": {"op": "danno"}, "formula": {"base": "arma", "molt": "moltFis", "tipo": "fisico"}}]})
    assert not errori
    colpo = {"nome": "Colpo", "grado": 1, "efficacia": 1, "mech": MECH.dump(m)}
    s = base_state([colpo, {**colpo, "nome": "Colpo d'arma", "arma": [20, 20]}])  # Eric ha l'arma [50, 50]
    stima = lambda nome: E.preview(s, {"attore": "p1", "abilita": nome, "bersagli": ["n1"]})["stima"]["n1"]["danno"]
    assert stima("Colpo") == [50, 50] and stima("Colpo d'arma") == [20, 20]
    # D354: la stima è il danno del colpo, anche oltre la vita che resta: altrimenti la direbbe a chi non la vede
    s["combattenti"]["n1"]["hp"] = 7
    assert stima("Colpo") == [50, 50]


# ================================================================ D456, D457: dalla rarità, salvo scritto

def test_d456_d457_danno_e_valore_dalla_rarita_salvo_scritti(client, master):
    colpo = _voce("abilita", "Colpo d'arma")
    oid = nuovo(client, master, nome="Lama rara", rarita="raro", slot=[["manoPrincipale"]])["id"]
    comportamenti(client, master, oid, uso={"abilita_id": colpo})

    def leggi():
        return next(x for x in _ok(client.get(CAT, headers=master))["oggetti"] if x["id"] == oid)
    o = leggi()
    from app import rules
    assert o["danno_base"] is None and o["effettivi"]["arma"] == rules.arma_della_rarita("raro")
    # D521: il seme dà un valore provvisorio alle rarità (revisione 0130)
    with SessionLocal() as db:
        from app.models import Rarita
        seme = db.scalar(select(Rarita.valore_oggetto).where(Rarita.chiave == "raro"))
    assert sorted(o["dalla_regola"]) == ["arma", "valore"] and o["effettivi"]["valore"] == seme
    _importa(client, master, _file(rarita=[{"chiave": "raro", "valore_oggetto": 50}]))
    o = leggi()
    assert o["effettivi"]["valore"] == 50 and sorted(o["dalla_regola"]) == ["arma", "valore"]
    _ok(client.patch(f"{CAT}/{oid}", json={"valore": 0, "danno_base": 33}, headers=master))  # scritti: del Master
    o = leggi()
    assert o["valore"] == 0 and o["effettivi"] == {"valore": 0, "arma": [33, 33]} and o["dalla_regola"] == []
    _ok(client.patch(f"{CAT}/{oid}", json={"danno_base": None, "rarita": None}, headers=master))
    o = leggi()
    assert o["effettivi"]["arma"] is None and o["dalla_regola"] == []  # nessuna rarità: nulla dalla regola
    assert "Danno base" in _ok(client.patch(f"{CAT}/{oid}", json={"danno_base": -1}, headers=master), 422)["detail"].replace("danno_base", "Danno base")


# ================================================================ D455: ciò che la dotazione promette

def test_d455_la_dotazione_da_cio_che_promette_mentre_e_indossata(client, master, p2):
    casi = {"Guerriero": [("Armatura di Cuoio Rinforzato", "difesa"), ("Scudo di Legno", "blocco")],
            "Ladro": [("Armatura di Cuoio Morbido", "evasione"), ("Daga Affilata", "critico")],
            "Chierico": [("Vesti Sacre", "difesaMag")]}
    for classe, oggetti in casi.items():
        pid = _nuovo_pg(client, p2, f"Prova{classe}", classe)["id"]
        for nome, chiave in oggetti:
            # D485: la dotazione nasce indossata; il suo contributo è la differenza da quando la si toglie
            copia_ = _copia(client, master, pid, nome)
            assert copia_["indossata"], nome
            c = _scheda(client, p2, pid)
            tot = {r["code"]: r["total"] for r in c["stats"]}
            dopo = derivata(c, chiave)["value"]
            togli(client, p2, pid, copia_["id"])
            prima = derivata(_scheda(client, p2, pid), chiave)["value"]
            indossa(client, p2, pid, copia_["id"])
            atteso = {"difesa": 5 * (1 + tot["VIT"] / 100), "difesaMag": 5 * (1 + tot["INT"] / 100),
                      "blocco": 20 + tot["STR"] / 40, "evasione": 10, "critico": 5}[chiave]
            assert abs((dopo - prima) - atteso) < 0.11, (nome, prima, dopo)
    pid = _nuovo_pg(client, p2, "ProvaMago", "Mago")["id"]
    mp = lambda: next(r["max"] for r in _scheda(client, p2, pid)["risorse"] if r["code"] == "mp")
    bastone = _copia(client, master, pid, "Bastone di Frassino")
    assert bastone["indossata"]  # D485
    con = mp()
    togli(client, p2, pid, bastone["id"])
    assert abs(con - mp() * 1.1) < 0.01
    with SessionLocal() as db:  # la passiva con il nome dell'oggetto, concessa mentre è indossato (D82, D164)
        bastone = db.scalar(select(Voce.id).where(Voce.tipo == "oggetto", Voce.nome == "Bastone di Frassino"))
        c = db.scalar(select(Concessione).where(Concessione.fonte_id == bastone))
        assert c.vincolata and c.vale_se == "indossato" and db.get(Voce, c.oggetto_id).nome == "Bastone di Frassino"


# ================================================================ D459: il kit comune

def test_d459_il_kit_comune_arriva_alla_creazione(client, master, p2):
    pid = _nuovo_pg(client, p2, "Odo", "Ladro")["id"]
    q = {x["nome"]: x["quantita"] for x in istanze(client, master, "pg", pid)}
    assert {k: q.get(k) for k in ("Corona", "Razione", "Frecce", "Borsa da cintura", "Borraccia",
                                  "Vestiti di Valeria")} == \
        {"Corona": 20, "Razione": 2, "Frecce": 20, "Borsa da cintura": 1, "Borraccia": 1, "Vestiti di Valeria": 1}
    assert {"Daga Affilata", "Armatura di Cuoio Morbido", "Kit da Scasso"} <= set(q)


# ================================================================ D458: monete a caso e drop rari

def test_d458_monete_a_caso_e_drop_raro(client, master, monkeypatch):
    q = concessioni.quantita_della_consegna
    assert q(None) == 1 and q({"quantita": 3}) == 3
    rng = random.Random(7)
    assert {q({"quantita": 2, "quantita_max": 6}, rng) for _ in range(200)} == {2, 3, 4, 5, 6}
    uscite = [q({"probabilita": 10.0}, rng) for _ in range(2000)]
    assert set(uscite) == {0, 1} and 100 < sum(uscite) < 300
    corona = _voce("oggetto", "Corona")
    for par, testo in (({"quantita": 5, "quantita_max": 2}, "massima"), ({"probabilita": 0}, "probabilità"),
                       ({"probabilita": 101}, "probabilità")):
        assert testo in titolo(client, master, "Borsa strana", atteso=422,
                               concessioni=[{"oggetto_id": corona, "parametri": par}])["detail"]
    t = titolo(client, master, "Elemosina", concessioni=[{"oggetto_id": corona,
                                                         "parametri": {"quantita": 2, "quantita_max": 6}}])
    monkeypatch.setattr(concessioni, "CASO", random.Random(1))
    pid = next(c["id"] for c in client.get(PG, headers=master).json() if c["name"] == "Kelvin")
    prima = sum(x["quantita"] for x in istanze(client, master, "pg", pid) if x["nome"] == "Corona")
    dai_titolo(client, master, pid, t["id"])
    dopo = sum(x["quantita"] for x in istanze(client, master, "pg", pid) if x["nome"] == "Corona")
    assert 2 <= dopo - prima <= 6
    with SessionLocal() as db:  # i drop della Valle sono concessioni della specie
        goblin = db.scalar(select(Voce.id).where(Voce.tipo == "creatura", Voce.nome == "Goblin esploratore"))
        par = {db.get(Voce, c.oggetto_id).nome: c.parametri
               for c in db.scalars(select(Concessione).where(Concessione.fonte_id == goblin))}
        assert par["Corona"] == {"quantita": 2, "quantita_max": 6} and par["Frecce"]["quantita_max"] == 5
        topo = db.scalar(select(Voce.id).where(Voce.tipo == "creatura", Voce.nome == "Topo gigante"))
        dente = db.scalar(select(Voce.id).where(Voce.tipo == "oggetto", Voce.nome == "Dente di topo"))
        c = db.scalar(select(Concessione).where(Concessione.fonte_id == topo, Concessione.oggetto_id == dente))
        assert c.parametri["probabilita"] == 10


# ================================================================ la revisione

@pytest.mark.revisione
def test_revisione_0105_avanti_e_indietro(client, master, caplog):
    engine.dispose()
    with caplog.at_level(logging.INFO, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0104")
    with engine.begin() as conn:
        assert "danno_base" not in {c["name"] for c in inspect(conn).get_columns("oggetto")}
        assert "valore_oggetto" not in {c["name"] for c in inspect(conn).get_columns("rarita")}
    assert any("danno base di" in m for m in caplog.messages)
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0104"
    assert verifica(engine) == []
    with SessionLocal() as db:
        spada = db.scalar(select(Voce.id).where(Voce.tipo == "oggetto", Voce.nome == "Spada di Ferro"))
        assert db.get(Oggetto, spada).danno_base == 20  # il seme riscrive ciò che la colonna aveva perso
        n = db.scalar(select(Voce.id).where(Voce.tipo == "abilita", Voce.nome == "Colpo d'arma"))
        assert db.get(Oggetto, spada).uso_id == n
        assert len(list(db.scalars(select(Voce).where(Voce.nome == "Colpo d'arma")))) == 1  # idempotente
