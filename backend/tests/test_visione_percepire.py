"""Percepire, celare, Analisi (D354 passo 3, D372; app/visione.py, revisione 0082): lettura e furtività come derivate,
i due comportamenti passivi della visione con il loro dato, lo status «rivelato» che fa vedere intero a chi l'ha
applicato. Gli status nascosti restano del Master (D53)."""
import pytest
from sqlalchemy import select

from app import rules, serialize
from app import status as ST
from app import status_istanze as SI
from app import visione as V
from app.db import SessionLocal
from app.mech_templates import E as EFF, M
from app.models import Character, Npc
from conftest import dai_abilita, login

KELVIN, ERIC = 1, 2
A = "/api/abilita"

pytestmark = pytest.mark.usefixtures("client")  # il database dei test, con il seme


def _npc(db) -> Npc:
    return db.scalars(select(Npc).order_by(Npc.id)).first()


def _passiva(client, master, nome, flag, dati, portatore="pg", pid=KELVIN):
    r = client.post(A, json={"tipo": "passiva", "nome": nome, "flags": [flag], "dati": {flag: dati}}, headers=master)
    assert r.status_code == 201, r.text
    aid = next(x for x in r.json()["abilita"] if x["nome"] == nome)["id"]
    r = client.post(f"{A}/portatori/{portatore}/{pid}", json={"abilita_id": aid, "grado": 1}, headers=master)
    assert r.status_code == 201, r.text
    return aid


@pytest.fixture
def valori(monkeypatch):
    """Lettura e furtività decise dal test: {(tipo, id, chiave): valore}; le altre come le calcola la scheda."""
    v: dict = {}
    vera = V.derivata
    monkeypatch.setattr(V, "derivata", lambda db, p, k: v.get((type(p).__name__, p.id, k), vera(db, p, k)))
    return v


def test_lettura_e_furtivita_sono_derivate():
    per = {d.get("key"): d for d in rules.derived_defs()}
    assert [rules.formula_text(per[k], {"stats": []}) for k in ("lettura", "furtivita")] == ["10 + INT/10", "10 + DEX/10"]  # D412
    assert rules.derivate_vocabolario()["lettura"]["parametri"] == {"base": 10, "divisore": 10}  # il Master li cambia
    with SessionLocal() as db:
        k = db.get(Character, KELVIN)
        ri = serialize.bearer_input(k)
        for chiave in ("lettura", "furtivita"):
            d = next(d for d in rules.derived_for(ri) if d["key"] == chiave)
            assert V.derivata(db, k, chiave) == rules.derivata_esito(d, ri)["valore"] >= 10


def test_il_dato_di_percepire_e_celare(client, master):
    corpo = {"tipo": "passiva", "nome": "Occhio fino", "flags": ["percepire"]}
    assert client.post(A, json=corpo, headers=master).status_code == 422  # il dato è obbligatorio
    for male in ([{"campo": "vita", "grado": 7}], [{"campo": "aura", "grado": 1}], [{"campo": "vita"}],
                 [{"campo": "vita", "grado": 1}, {"campo": "vita", "grado": 2}]):
        r = client.post(A, json={**corpo, "dati": {"percepire": male}}, headers=master)
        assert r.status_code == 422, (male, r.text)
    r = client.post(A, json={**corpo, "dati": {"percepire": [{"campo": "vita", "grado": 3}, {"campo": "", "grado": 1}]}},
                    headers=master)
    assert r.status_code == 201, r.text
    d = next(x for x in r.json()["abilita"] if x["nome"] == "Occhio fino")
    assert d["dati"]["percepire"] == [{"campo": "vita", "grado": 3, "nome": "vita · esatto"},
                                      {"campo": "", "grado": 1, "nome": "tutto · esiste"}]
    meta = client.get(A, headers=master).json()
    assert meta["dati_richiesti"]["percepire"] == meta["dati_richiesti"]["celare"] == "visione"
    assert {"v": "", "nome": "tutto"} in meta["campi_visione"] and meta["gradi_visione"][4]["nome"] == "intero"


def test_percepire_con_lettura_e_furtivita(client, master, valori):
    _passiva(client, master, "Occhio d'esperto", "percepire", [{"campo": "statistiche", "grado": V.ESATTO}])
    with SessionLocal() as db:
        k, e, n = db.get(Character, KELVIN), db.get(Character, ERIC), _npc(db)
        valori[("Character", KELVIN, "lettura")] = 20
        valori[("Npc", n.id, "furtivita")] = 15
        assert V.grado(db, k, n, "statistiche") == V.ESATTO
        f = V.spiega(db, k, n, "statistiche")["fonti"][0]
        assert f["fonte"] == "percepire" and "lettura 20 ≥ furtività 15" in f["perche"]
        valori[("Npc", n.id, "furtivita")] = 25  # lettura sotto la furtività: un grado in meno
        assert V.grado(db, k, n, "statistiche") == V.MINIMO
        assert V.grado(db, k, n, "difese") == V.NULLA  # un altro campo: la partenza
        assert V.grado(db, e, n, "statistiche") == V.NULLA  # chi non percepisce: la partenza


def test_celare_abbassa_la_partenza(client, master, valori):
    with SessionLocal() as db:
        nid = _npc(db).id
    _passiva(client, master, "Ombra addosso", "celare", [{"campo": "", "grado": V.ESISTE}], portatore="npc", pid=nid)
    _passiva(client, master, "Riservato", "celare", [{"campo": "vita", "grado": V.NULLA}], pid=ERIC)
    with SessionLocal() as db:
        k, e, n = db.get(Character, KELVIN), db.get(Character, ERIC), db.get(Npc, nid)
        assert V.grado(db, k, n) == V.ESISTE and V.grado(db, k, n, "vita") == V.ESISTE  # dal minimo all'esistenza
        assert V.spiega(db, k, n, "vita")["fonti"][0]["fonte"] == "partenza"
        # le altre fonti non le tocca: il compagno di gruppo vede la vita esatta, Eric sé stesso intero
        assert V.grado(db, k, e, "vita") == V.ESATTO and V.grado(db, e, e, "vita") == V.INTERO
    with SessionLocal() as db:
        k, n = db.get(Character, KELVIN), db.get(Npc, nid)
        valori[("Character", KELVIN, "lettura")] = 30
        valori[("Npc", nid, "furtivita")] = 20
    _passiva(client, master, "Sguardo che scava", "percepire", [{"campo": "vita", "grado": V.ESISTE}])
    with SessionLocal() as db:
        k, n = db.get(Character, KELVIN), db.get(Npc, nid)
        # chi lo percepisce con lettura pari o superiore alla furtività lo vede lo stesso: la partenza intera
        assert V.grado(db, k, n, "vita") == V.MINIMO
        assert V.grado(db, k, n, "difese") == V.NULLA and V.grado(db, k, n) == V.ESISTE  # dove non percepisce, celato
        valori[("Npc", nid, "furtivita")] = 40
        assert V.grado(db, k, n, "vita") == V.ESISTE  # lettura sotto: la cela, e percepisce un grado in meno
    with SessionLocal() as db:  # il Master rivela: vince su tutto
        k, n = db.get(Character, KELVIN), db.get(Npc, nid)
        V.rivela(db, k, n, "vita", V.ESATTO)
        assert V.grado(db, k, n, "vita") == V.ESATTO
        db.rollback()


def test_analisi_rivela_solo_a_chi_la_usa():
    with SessionLocal() as db:
        k, e, n = db.get(Character, KELVIN), db.get(Character, ERIC), _npc(db)
        sid = ST.id_di(db, "Rivelato")
        assert sid is not None
        SI.applica(db, n, sid, durata_s=60, usata_da_pg_id=KELVIN)
        db.flush()
        assert all(V.grado(db, k, n, c) == V.INTERO for c in V.CAMPI if c not in V.CAMPI_SOLO_PERCEPITI)
        assert V.grado(db, k, n, "legame") == V.NULLA  # D377: Analisi non mostra il legame
        f = V.spiega(db, k, n, "statistiche")["fonti"][0]
        assert f["fonte"] == "rivelato" and "Rivelato" in f["perche"]
        assert V.grado(db, e, n, "statistiche") == V.NULLA  # nessun altro
        db.rollback()


def test_gli_status_nascosti_restano_del_master(client, master):
    _passiva(client, master, "Tutto vede", "percepire", [{"campo": "", "grado": V.INTERO}])
    with SessionLocal() as db:
        k, n = db.get(Character, KELVIN), _npc(db)
        sid = ST.id_di(db, "Rivelato")
        ist = SI.applica(db, n, sid, durata_s=60, visibile=False)
        db.flush()
        assert V.grado(db, k, n, "status") == V.INTERO  # percepisce il campo…
        assert V.grado(db, k, ist) == V.NULLA  # …ma uno status nascosto lo mostra solo il Master (D53)
        db.rollback()


def test_analisi_nello_scontro(client, master):
    svela = dai_abilita(client, master, KELVIN, "Svela", M(EFF("rivela", turni=2), mp=0, tiro_colpire=False))
    body = {"pg_ids": [KELVIN, ERIC], "creature": [{"name": "Lupo", "count": 1, "level": 30}], "tiri": {"ini:p1": 20}}
    sc = client.post("/api/scontri", json=body, headers=master)
    assert sc.status_code == 200, sc.text
    sc = sc.json()
    p1 = login(client, "giocatore1")
    r = client.post(f"/api/scontri/{sc['id']}/azione", headers=p1, json={
        "version": sc["version"], "attore": "p1", "abilita": svela["chiave"], "bersagli": ["n1"]})
    assert r.status_code == 200, r.text
    assert any(x["t"].startswith("Lupo: HP ") for x in r.json()["result"]["eventi"])  # chi analizza legge tutto
    lupo = client.get("/api/scontri/attivo", headers=p1).json()["scontro"]["state"]["combattenti"]["n1"]
    assert lupo["hp"] > 0 and lupo["stat"]
    p2 = login(client, "giocatore2")  # Eric: non l'ha analizzato
    s2 = client.get("/api/scontri/attivo", headers=p2).json()["scontro"]["state"]
    assert s2["combattenti"]["n1"]["hp"] is None and s2["combattenti"]["n1"]["stat"] == {}
    assert any(x["t"] == "Kelvin analizza Lupo." for x in s2["registro"])
    assert not any(x["t"].startswith("Lupo: HP ") for x in s2["registro"])
