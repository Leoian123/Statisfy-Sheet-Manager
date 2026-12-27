"""D716, D716-T (revisione 0178): raccogliere è un lavoro in cui non entra niente; quanto si trova lo dicono i punti, dove lo dice
il luogo, e nei tempi morti lo fa una routine."""
import pytest
from sqlalchemy import select

from app import catalogo, lavoro as LV, pezzi as PZ, prezzi, rules
from app.db import SessionLocal
from app.models import Character, Oggetto, Possedimento, RegnoMercato
from conftest import login
from test_d541_recupero import _presente
from test_lavoro import LAV, banco, caso, fa  # noqa: F401 (fixture)
from test_oggetti_a import nuovo
from test_prezzi import luogo
from test_routine_modello import R, _contesto

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
ORA, GIORNO = 3600, 86400


@pytest.fixture
def miniera(client, master, banco):  # noqa: F811
    """«Cavare», due pezzi di minerale ogni tre punti; una galleria dove si trova (nel regno che lo produce) e una dove no."""
    minerale = nuovo(client, master, nome="Minerale di prova", impilabile=True, valore=1)["id"]
    p = banco.pezzo("Vena trovata", effetti=[], materiali=[])
    g = banco.progetto(p, nome="Cavare il minerale", oggetto_id=minerale, quanti=2)
    with SessionLocal() as db:
        regno = next(x.regno_id for x in db.scalars(select(RegnoMercato)))
        db.add(RegnoMercato(regno_id=regno, verso="produce", oggetto_id=minerale))
        citta = luogo(db, "Città mineraria", regno_id=regno)
        si, no = luogo(db, "Galleria", dentro=citta.id).id, luogo(db, "Campo aperto").id
        db.commit()
    fa(client, master, "post", f"{LAV}/conoscenza", 201, portatore={"tipo": "pg", "id": banco.pid}, progetto_id=g, come="ricetta")
    return p, g, minerale, si, no


def test_a_mano_quanto_si_trova_lo_dicono_i_punti(client, master, banco, caso, miniera):  # noqa: F811
    p, g, minerale, si, no = miniera
    lav = banco.apri(g, possedimento_id=si)
    assert lav["raccoglie"] and not lav["ripara"]
    caso(1)
    banco.comincia(lav["id"], p)
    while (x := banco.passa(lav["id"], p)["lavoro"])["pezzi"][0]["punti"] < 7:
        pass
    punti = x["pezzi"][0]["punti"]
    r = banco.azione(lav["id"], "finisci")["lavoro"]
    attesi = int(punti // rules.regola("lavoro_raccolta_punti")) * 2
    assert r["proposta"]["trovati"] == attesi >= 4 and banco.ha(minerale) == 0  # lo conferma il Master
    r = banco.azione(lav["id"], "concludi")["lavoro"]
    assert banco.ha(minerale) == attesi == r["quanti"] and r["stato"] == "concluso"


def test_si_raccoglie_solo_dove_c_e(client, master, banco, miniera):  # noqa: F811
    p, g, minerale, si, no = miniera
    corpo = {"portatore": {"tipo": "pg", "id": banco.pid}, "progetto_id": g}
    with SessionLocal() as db:
        chi = db.get(Character, banco.pid)
        dove = {x["id"]: x["produce"] for x in LV.luoghi(db, chi, master=True)}
        assert dove[si] == [minerale] and dove[no] == []
        for luogo_id, detto in ((None, "scegli dove"), (no, "Lì non si trova")):
            for bottone in (False, True):
                with pytest.raises(LV.LavoroNonValido, match=detto):
                    LV._apre(db, chi, g, None, None, False, bottone=bottone, luogo_id=luogo_id)
    prima = _presente(banco.pid)
    r = fa(client, master, "post", LAV, 201, **corpo, bottone=True, possedimento_id=si)["lavoro"]
    assert r["stato"] == "concluso" and banco.ha(minerale) == 2 and _presente(banco.pid) >= prima


def test_la_routine_raccoglie_finche_regge(client, master, banco, miniera):  # noqa: F811
    p, g, minerale, si, no = miniera
    passo = {"progetto_id": g, "possedimento_id": si, "durata_s": 10 * ORA}
    corpo = {"pg_id": banco.pid, "nome": "In galleria", "contesto_id": _contesto()}
    fa(client, master, "post", R, 422, **corpo, passi=[{"progetto_id": g, "durata_s": ORA}])
    fa(client, master, "post", R, 422, **corpo, passi=[{**passo, "oggetto_id": minerale}])
    (rac,) = fa(client, master, "get", f"{R}/raccolte?pg_id={banco.pid}")
    assert rac["id"] == g and si in (dove := [x["id"] for x in rac["luoghi"]]) and no not in dove
    r = fa(client, master, "post", R, 201, **corpo, passi=[passo])
    assert r["passi"][0]["luogo"] == "Galleria" and "Cavare il minerale (Galleria)" in r["passi"][0]["testo"]
    fa(client, master, "put", f"{R}/{r['id']}/quando", tra_s=ORA, durata_s=10 * ORA)
    with SessionLocal() as db:
        una = LV.raccolta(db, db.get(Character, banco.pid), g, si, 10 * ORA)
    assert una["volte"] >= 1 and una["perche"] is None
    out = fa(client, master, "post", f"/api/presenti/{banco.pid}/recupero", fino_a=_presente(banco.pid) + GIORNO)["esito"]
    (b,) = out["routine"]
    assert b["vissuto"] == 10 * ORA and banco.ha(minerale) == 2 * una["volte"]
    # il regno non lo produce più: la routine si ferma e lo dice
    with SessionLocal() as db:
        db.delete(db.scalar(select(RegnoMercato).where(RegnoMercato.oggetto_id == minerale)))
        db.commit()
    fa(client, master, "put", f"{R}/{r['id']}/quando", prossima_ora=_presente(banco.pid) + ORA, durata_s=10 * ORA)
    out = fa(client, master, "post", f"/api/presenti/{banco.pid}/recupero", fino_a=_presente(banco.pid) + GIORNO)["esito"]
    assert "non si trova" in out["routine"][0]["fermata"] and banco.ha(minerale) == 2 * una["volte"]


def test_chi_gioca_mette_solo_cio_che_sa_e_conosce(client, p2, master, banco, miniera):  # noqa: F811
    _, g, _, si, _ = miniera
    r = client.post(R, json={"pg_id": banco.pid, "nome": "In galleria", "contesto_id": _contesto(),
                             "passi": [{"progetto_id": g, "possedimento_id": si, "durata_s": ORA}]}, headers=login(client, "giocatore1"))
    assert r.status_code == 422 and "luogo non trovato" in r.json()["detail"]


def test_l_esempio_si_cava_e_diventa_una_barra(client):
    with SessionLocal() as db:
        pr = {p["nome"]: p for p in PZ.progetti(db)}
        assert not pr["Cavare ferro"]["materiali"] and pr["Barra di ferro"]["materiali"][0]["nome"] == "Ferro grezzo"
        ferro = db.get(Oggetto, pr["Cavare ferro"]["oggetto_id"])
        valeria = catalogo.trova(db, "regno", "Valeria")
        qui = db.scalar(select(Possedimento).where(Possedimento.regno_id == valeria.id))
        assert prezzi.produce(db, qui, ferro)
