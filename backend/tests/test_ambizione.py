"""L'ambizione è una stima (D708): dove arriverebbero le promesse, quante volte ci si riesce, e quanta forza darle."""
import pytest

from app import conti_lavoro as C
from test_lavoro import CAT, FORZA, LAV, banco, caso, fa, gradino  # noqa: F401 (le fixture)
from test_oggetti_a import nuovo
from test_passo8 import imposta_stat
from test_ricette import insegna, sa, suo
from test_richieste_lavoro import RL, mio, proposta  # noqa: F401

NOMI = ["Comune", "Non comune", "Raro", "Epico", "Unico", "Leggendario", "Mitico", "Divino"]


def nome_di(forza: float) -> str:
    return NOMI[int(gradino(forza)) - 1]


def frena(client, h, lav, pezzo, forza, atteso=200):
    return fa(client, h, "put", f"{LAV}/{lav}/pezzi/{pezzo}/forza", atteso, forza=forza)


# ---------------------------------------------------------------- la stima

def test_every_promise_added_raises_the_estimate_and_the_risk(client, master, banco):
    a, b, c = (banco.pezzo(n) for n in ("Una", "Due", "Tre"))
    prima = 0.0
    for i, pezzi in enumerate(([a], [a, b], [a, b, c]), 1):
        x = banco.apri(banco.progetto(*pezzi, nome=f"Con {i}", livello_richiesto=500))
        s = x["stima"]
        assert s["forza"] == i * FORZA and s["rarita"] == nome_di(i * FORZA)
        d = C.difficolta(gradino(i * FORZA), 8)
        assert [p["difficolta"] for p in s["promesse"]] == [pytest.approx(d, abs=0.1)] * i and d > prima
        assert x["pezzi"][0]["prova"]["difficolta"] == s["promesse"][0]["difficolta"]
        prima = d


def test_whoever_works_changes_the_estimate_of_the_same_project(client, master, banco, mio):
    g = banco.progetto(banco.pezzo())
    insegna(client, master, banco, progetto_id=g, come="preset")
    s = sa(client, mio, banco)["progetti"][0]["stima"]
    assert (s["rarita"], s["forza"], s["si_cambia"]) == (nome_di(FORZA), FORZA, False)
    imposta_stat(client, master, banco.pid, "STR", 10)
    s = sa(client, mio, banco)["progetti"][0]["stima"]
    assert (s["rarita"], s["forza"]) == (nome_di(60), 60) and s["riesce"] == 100


# ---------------------------------------------------------------- quanta forza dare

def test_holding_back_makes_it_easier_and_weaker(client, master, banco, mio, caso):
    p = banco.pezzo()
    g = banco.progetto(p, livello_richiesto=500)
    insegna(client, master, banco, progetto_id=g, come="preset")
    x = banco.apri(g, h=mio)
    piena = x["stima"]["promesse"][0]
    assert x["stima"]["si_cambia"] and piena["si_abbassa"] and piena["massima"] == piena["forza"] == FORZA
    x = frena(client, mio, x["id"], p, 60)["lavoro"]
    meno = x["stima"]["promesse"][0]
    assert (meno["forza"], meno["massima"], meno["tetto"]) == (60, FORZA, 60) and x["stima"]["rarita"] == nome_di(60)
    assert meno["difficolta"] == pytest.approx(C.difficolta(gradino(60), 8), abs=0.1) and meno["riesce"] >= piena["riesce"]
    assert x["pezzi"][0]["prova"]["fatica"] == C.fatica(int(gradino(60)))  # e ci si stanca meno (D697)
    # si toglie, e si rimette
    assert frena(client, mio, x["id"], p, None)["lavoro"]["stima"]["forza"] == FORZA
    frena(client, mio, x["id"], p, 60)
    # dal primo pezzo in poi resta com'è: la difficoltà di ciò che è già fatto non si cambia
    banco.comincia(x["id"], p, h=mio)
    assert "prima del primo pezzo" in frena(client, mio, x["id"], p, 500, 422)["detail"]
    caso(1)
    banco.passa(x["id"], p, stop=3, modo="riposa", h=mio)
    lav = banco.azione(x["id"], "finisci")["lavoro"]
    m = next(q for q in fa(client, master, "get", f"{CAT}/opere")["qualita"] if q["id"] == lav["proposta"]["pezzi"][0]["qualita_id"])["moltiplicatore"]
    assert lav["proposta"]["pezzi"][0]["potenza"] == pytest.approx(60 * m, abs=0.1)  # la qualità conta sopra il freno
    assert lav["stima"] is None


def test_what_cannot_be_held_back(client, master, p1, p2, banco, mio):
    p = banco.pezzo("Tempra di casa", effetti=[{"cosa": "danno", "valore": 40}])
    lav = banco.apri(banco.progetto(p))["id"]
    assert "già scritti" in frena(client, master, lav, p, 10, 422)["detail"]
    altra = banco.pezzo("Altra")
    frena(client, master, lav, altra, 10, 404)
    for v in (0, -5):
        frena(client, master, lav, p, v, 422)
    frena(client, p2 if mio is p1 else p1, lav, p, 10, 404)


def test_an_easy_piece_does_not_hide_a_strong_one(client, master, banco):
    """Il freno è di una promessa: le altre pesano ancora per intero, e la difficoltà è una per tutta l'opera."""
    a, b = banco.pezzo("Una"), banco.pezzo("Due")
    x = banco.apri(banco.progetto(a, b, livello_richiesto=500))
    x = frena(client, master, x["id"], a, 60)["lavoro"]
    d = C.difficolta(gradino(FORZA + 60), 8)
    assert [p["difficolta"] for p in x["stima"]["promesse"]] == [pytest.approx(d, abs=0.1)] * 2


# ---------------------------------------------------------------- i materiali che non si conoscono

def test_an_unknown_material_is_only_a_question_mark(client, master, banco, mio):
    """Chi lavora non deve capire dalla stima se un materiale porta qualcosa."""
    fa(client, master, "put", f"{CAT}/oggetti/{banco.ferro}/materiale", righe=[{"cosa": "danno", "valore": 5}])
    liscio = nuovo(client, master, nome="Cuoio qualunque", impilabile=True, valore=1)["id"]
    p = banco.pezzo(materiali=[{"oggetto_id": banco.ferro, "quantita": 2}, {"oggetto_id": liscio, "quantita": 1}])
    g = banco.progetto(p)
    insegna(client, master, banco, progetto_id=g, come="preset")
    s = sa(client, mio, banco)["progetti"][0]["stima"]
    assert s["incognite"] == ["Ferro da bottega", "Cuoio qualunque"] and s["materiali"] == []
    fa(client, master, "post", f"{LAV}/conoscenza", 201, portatore={"tipo": "pg", "id": banco.pid}, materiale_id=banco.ferro)
    dopo = sa(client, mio, banco)["progetti"][0]["stima"]
    assert dopo["incognite"] == ["Cuoio qualunque"]
    assert [(m["nome"], m["quantita"], m["righe"]) for m in dopo["materiali"]] == [("Ferro da bottega", 2, ["Danno +5"])]
    assert dopo["promesse"] == s["promesse"] and dopo["rarita"] == s["rarita"]  # la difficoltà non tradisce i materiali


# ---------------------------------------------------------------- mentre si compone una proposta

def test_a_draft_can_be_estimated_before_sending_it(client, master, p1, p2, banco, mio):
    g = banco.progetto(banco.pezzo("Lama e manico", effetti=[]), nome="Spada comune")
    insegna(client, master, banco, progetto_id=g, come="preset")
    corpo = proposta(client, master, banco)
    s = fa(client, mio, "post", f"{RL}/stima", **corpo)
    assert (s["rarita"], s["forza"], s["incognite"]) == (nome_di(FORZA), FORZA, ["Ferro da bottega"])
    # ciò che non si sa ancora non si conta, e lo si dice
    corpo["pezzi"].append({"nome": "Più bella", "effetti": []})
    s = fa(client, mio, "post", f"{RL}/stima", **corpo)
    assert s["riesce"] is None and s["promesse"][1]["manca"] and s["forza"] == FORZA
    # nessuna richiesta è nata, e le regole sono quelle di una proposta
    assert "Spada da duello" not in client.get("/api/tickets", headers=master).text
    ignoto = nuovo(client, master, nome="Mithril del re", impilabile=True)["id"]
    corpo["materiali"] = [{"oggetto_id": ignoto, "quantita": 1}]
    fa(client, mio, "post", f"{RL}/stima", 422, **corpo)
    assert "Mithril del re" in fa(client, master, "post", f"{RL}/stima", **corpo)["incognite"]
    fa(client, p2 if mio is p1 else p1, "post", f"{RL}/stima", 404, **proposta(client, master, banco))


def test_an_ability_counts_for_what_it_is_worth_already_in_the_draft(client, master, banco):
    from test_maestria import vale
    from test_oggetti_b import passiva
    dono = passiva(client, master, "Taglio netto")
    vale(client, master, dono, "Epico")
    corpo = proposta(client, master, banco)
    corpo["pezzi"][0]["effetti"] = [{"cosa": "abilita", "abilita_id": dono}]
    s = fa(client, master, "post", f"{RL}/stima", **corpo)
    assert (s["rarita"], s["forza"]) == ("Epico", C.soglia(4)) and not s["promesse"][0]["si_abbassa"]


def test_an_old_proposal_with_an_ambition_can_still_be_read(client, master, banco, mio):
    from app import richieste_lavoro as R
    c = R.ContenutoLavoro.model_validate({**proposta(client, master, banco), "rarita_id": 4})
    assert "rarita_id" not in c.model_dump()


# ---------------------------------------------------------------- il DB

def test_revision_0173_forward_and_back(tmp_path):
    from alembic import command
    from sqlalchemy import create_engine, inspect, text
    from migrations import runner
    url = f"sqlite:///{(tmp_path / 'r.db').as_posix()}"
    runner.prepara(url)
    eng = create_engine(url)

    def sposta(verso, rev):
        with eng.connect() as c:
            getattr(command, verso)(runner._config(c), rev)
            c.commit()
        i = inspect(eng)
        return "rarita_id" in {x["name"] for x in i.get_columns("progetto")}, i.has_table("lavoro_forza")
    with eng.begin() as c:
        c.execute(text("INSERT INTO voce (id, tipo, nome, nome_norm) VALUES (9001, 'progetto', 'Spada', 'spada')"))
        c.execute(text("INSERT INTO progetto (voce_id, quanti) VALUES (9001, 3)"))
        if not c.scalar(text("SELECT count(*) FROM rarita")):
            c.execute(text("INSERT INTO voce (id, tipo, nome, nome_norm) VALUES (9000, 'rarita', 'Comune', 'comune')"))
            c.execute(text("INSERT INTO rarita (voce_id, chiave, ordine, arma_base_min, molt_creatura) VALUES (9000, 'comune', 1, 1, 1)"))
    for _ in range(2):
        assert sposta("downgrade", "0171") == (True, False)
        with eng.connect() as c:
            assert c.scalar(text("SELECT r.ordine FROM progetto p JOIN rarita r ON r.voce_id = p.rarita_id")) == 1
        assert sposta("upgrade", "0173") == (False, True)
        with eng.connect() as c:
            assert c.scalar(text("SELECT quanti FROM progetto WHERE voce_id = 9001")) == 3
    eng.dispose()
