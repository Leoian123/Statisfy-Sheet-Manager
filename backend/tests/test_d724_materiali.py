"""D724, D724-T (revisione 0183): un materiale può reagire, passare un effetto a chi usa l'oggetto e nascere in un luogo solo; ciò che
se ne sa si vende."""
import pytest
from sqlalchemy import select

from app import prezzi
from app.db import SessionLocal
from app.models import Character, ConoscenzaRiga, MaterialeRiga, Oggetto, OperaPassa, Possedimento, RegnoMercato, StatusIstanza, Voce
from conftest import login
from test_bottega_e_materiali import definizione, fatta, porta, richiesti, sa
from test_d224_d228 import agisci, avvia, nemico
from test_d506_scontro import CURA_MANA
from test_d716_raccolta import miniera  # noqa: F401 (fixture)
from test_gesto import gesto
from test_lavoro import CAT, LAV, banco, caso, fa, finito  # noqa: F401 (fixture)
from app.mech_templates import E as EFF, F, M
from test_oggetti_a import dai as dai_oggetto, istanze, nuovo
from test_oggetti_b import BERE, FENDENTE, comportamenti, indossa
from test_passo7b import nuova
from test_passo8 import pg_id

pytestmark = pytest.mark.usefixtures("senza_maledizioni")
O = "/api/offerte"
TOSSINA = M(EFF("status_applica", status="Veleno", valore=5, turni=3), tipo="skill", mp=0, tiro_colpire=False)


@pytest.fixture
def carbone(client, master, banco):  # noqa: F811
    oid = nuovo(client, master, nome="Carbone da bottega", impilabile=True, valore=1)["id"]
    dai_oggetto(client, master, oid, "pg", banco.pid, 40)
    return oid


def scrivi(client, h, oid, *righe, atteso=200):
    return fa(client, h, "put", f"{CAT}/oggetti/{oid}/materiale", atteso, righe=list(righe))


def con(m, *mm) -> list[dict]:
    return [{"oggetto_id": i, "quantita": q} for i, q in (m, *mm)]


def righe_lette(client, h, b, oid) -> list[str]:
    return next((m["righe"] for m in sa(client, h, b)["materiali"] if m["id"] == oid), [])


# ---------------------------------------------------------------- 1. un materiale può reagire

def test_con_un_altro_materiale_conta_una_volta_per_pezzo(client, master, banco, caso, carbone):  # noqa: F811
    r = scrivi(client, master, banco.ferro, {"cosa": "durabilita", "valore": 2}, {"cosa": "durabilita", "valore": 20, "con_materiale_id": carbone})
    assert [x["testo"] for x in r["righe"]] == ["Durabilità +2", "Con «Carbone da bottega»: Durabilità +20, una volta"]
    solo = banco.pezzo("Solo ferro")
    insieme = banco.pezzo("Ferro e carbone", materiali=con((banco.ferro, 2), (carbone, 3)))
    a_parte = banco.pezzo("Carbone in un altro pezzo", materiali=con((carbone, 1)))
    assert fatta(client, master, banco, caso, banco.progetto(solo, nome="A"), solo)["durabilita_max"] == 30 + 4
    assert fatta(client, master, banco, caso, banco.progetto(insieme, nome="B"), insieme)["durabilita_max"] == 30 + 4 + 20
    assert fatta(client, master, banco, caso, banco.progetto(solo, a_parte, nome="C"), solo, a_parte)["durabilita_max"] == 30 + 4
    assert fatta(client, master, banco, caso, banco.progetto(insieme, nome="D", quanti=2), insieme)["durabilita_max"] == 30 + 2 + 10


def test_dal_grado_di_chi_fa_il_pezzo(client, master, banco, caso):  # noqa: F811
    p = banco.pezzo(effetti=[{"cosa": "danno", "valore": 50}])
    base = nuovo(client, master, nome="Spada pesante", slot=[["manoPrincipale"]], danno_base=10, durabilita_max=30,
                 requisiti=[{"statistica_id": banco.forza, "valore": 20}])["id"]
    for minimo, attesa in ((7, 20), (6, 16)):  # Kelvin è al VI
        scrivi(client, master, banco.ferro, {"cosa": "requisito", "statistica_id": banco.forza, "valore": -4, "abilita_minimo": minimo})
        assert richiesti(fatta(client, master, banco, caso, banco.progetto(p, nome=f"Dal {minimo}", oggetto_id=base), p)) == {banco.forza: attesa}


def test_dalla_ricetta_conta_il_grado_che_la_ricetta_chiede(client, master, banco):  # noqa: F811
    scrivi(client, master, banco.ferro, {"cosa": "durabilita", "valore": 9, "abilita_minimo": 5})
    p = banco.pezzo(effetti=[{"cosa": "danno", "valore": 50}])
    for chiesto, attesa in ((None, 30), (4, 30), (5, 39)):
        g = banco.progetto(p, nome=f"Ricetta {chiesto}")
        if chiesto:
            fa(client, master, "patch", f"{CAT}/progetti/{g}", grado_richiesto=chiesto)
        fa(client, master, "post", f"{LAV}/conoscenza", 201, portatore={"tipo": "pg", "id": banco.pid}, progetto_id=g, come="ricetta")
        assert definizione(client, master, banco.apri(g, bottone=True)["opera_id"])["durabilita_max"] == attesa
        assert righe_lette(client, master, banco, banco.ferro) == (["Dal grado V: Durabilità +9, una volta"] if attesa == 39 else [])


def test_si_legge_solo_cio_che_e_scattato_e_nessuno_dice_che_c_era_altro(client, master, p1, banco, caso, carbone):  # noqa: F811
    scrivi(client, master, banco.ferro, {"cosa": "danno", "valore": 5}, {"cosa": "durabilita", "valore": 20, "con_materiale_id": carbone},
           {"cosa": "durabilita", "valore": 7, "abilita_minimo": 9})
    solo, insieme = banco.pezzo("Solo ferro"), banco.pezzo("Ferro e carbone", materiali=con((banco.ferro, 2), (carbone, 1)))
    lav = finito(banco, caso, banco.progetto(solo, nome="A"), solo)["id"]
    r = banco.azione(lav, "concludi")
    assert [n for n in r["note"] if "che cosa porta" in n] == ["Kelvin ora sa che cosa porta «Ferro da bottega»: Danno +5."]
    assert righe_lette(client, p1, banco, banco.ferro) == ["Danno +5"]
    g = banco.progetto(insieme, nome="B")
    fa(client, master, "post", f"{LAV}/conoscenza", 201, portatore={"tipo": "pg", "id": banco.pid}, progetto_id=g, come="preset")
    assert "Durabilità" not in client.get(f"{LAV}/conoscenza?tipo=pg&id={banco.pid}", headers=p1).text  # nemmeno nella prova sulla carta
    r = banco.azione(finito(banco, caso, g, insieme)["id"], "concludi")
    letta = "Con «Carbone da bottega»: Durabilità +20, una volta"
    assert [n for n in r["note"] if "che cosa porta" in n] == [f"Kelvin ora sa che cosa porta «Ferro da bottega»: {letta}."]
    s = sa(client, p1, banco)
    assert righe_lette(client, p1, banco, banco.ferro) == ["Danno +5", letta]
    assert letta in next(x for x in s["progetti"] if x["id"] == g)["stima"]["materiali"][0]["righe"]
    # il Master corregge un numero: chi l'aveva scoperta la sa ancora
    scrivi(client, master, banco.ferro, {"cosa": "danno", "valore": 5}, {"cosa": "durabilita", "valore": 25, "con_materiale_id": carbone})
    assert righe_lette(client, p1, banco, banco.ferro)[1] == "Con «Carbone da bottega»: Durabilità +25, una volta"
    scrivi(client, master, banco.ferro)
    with SessionLocal() as db:
        assert db.scalars(select(ConoscenzaRiga)).all() == [] == db.scalars(select(MaterialeRiga).where(MaterialeRiga.oggetto_id == banco.ferro)).all()


def test_il_solo_se_si_controlla(client, master, banco, carbone):  # noqa: F811
    for extra in ({"con_materiale_id": banco.ferro}, {"con_materiale_id": 999999}, {"abilita_minimo": 0}):
        scrivi(client, master, banco.ferro, {"cosa": "danno", "valore": 5, **extra}, atteso=422)
    tutti = [{"cosa": "danno", "valore": 5, **x} for x in ({}, {"con_materiale_id": carbone}, {"abilita_minimo": 4},
                                                            {"con_materiale_id": carbone, "abilita_minimo": 4})]
    r = scrivi(client, master, banco.ferro, *tutti)
    assert r["righe"][3]["testo"] == "Con «Carbone da bottega», dal grado IV: Danno +5, una volta"
    scrivi(client, master, banco.ferro, tutti[1], tutti[1], atteso=422)


# ---------------------------------------------------------------- 2. un effetto a chi usa l'oggetto

@pytest.fixture
def zuppa(client, master, banco, caso):  # noqa: F811
    """Una zuppa cotta con un fungo che avvelena: (la zuppa, il fungo, l'abilità, il lavoro da confermare)."""
    fungo = nuovo(client, master, nome="Fungo grigio", impilabile=True, valore=1)["id"]
    dai_oggetto(client, master, fungo, "pg", banco.pid, 10)
    tossina = nuova(client, master, "skill", "Tossina", mech=TOSSINA)
    scrivi(client, master, fungo, {"cosa": "effetto", "abilita_id": tossina, "valore": 6})
    base = nuovo(client, master, nome="Zuppa di prova", impilabile=True)["id"]
    comportamenti(client, master, base, uso={"abilita_id": nuova(client, master, "attiva", "Mangiare la zuppa di prova", mech=BERE), "consuma": True, "valore": 5})
    p = banco.pezzo("Cotta piano", effetti=[{"cosa": "uso"}], materiali=con((fungo, 3)))
    lav = finito(banco, caso, banco.progetto(p, nome="Zuppa di funghi", oggetto_id=base), p)
    return fungo, tossina, lav


def avvelenato(pid) -> bool:
    with SessionLocal() as db:
        chi = db.get(Character, pid).portatore_id
        return "Veleno" in {db.get(Voce, r.status_id).nome for r in db.scalars(select(StatusIstanza).where(StatusIstanza.portatore_id == chi))}


def test_chi_mangia_la_zuppa_si_avvelena_e_prima_nessuno_glielo_dice(client, master, p1, banco, zuppa):  # noqa: F811
    fungo, tossina, lav = zuppa
    assert lav["proposta"]["materiali"][0]["righe"] == ["«Tossina» VI a chi lo usa"]  # il Master lo vede
    r = banco.azione(lav["id"], "concludi")
    assert not any("Tossina" in n or "che cosa porta" in n for n in r["note"])
    oid = r["lavoro"]["opera_id"]
    assert sa(client, p1, banco)["materiali"] == []
    for url in (f"{LAV}/{lav['id']}", f"{LAV}/conoscenza?tipo=pg&id={banco.pid}", f"/api/characters/{banco.pid}", f"/api/oggetti/portatori/pg/{banco.pid}"):
        assert "Tossina" not in client.get(url, headers=p1).text, url
    assert fa(client, master, "get", f"{CAT}/oggetti/{oid}/materiale")["passa"] == [{"abilita_id": tossina, "nome": "Tossina", "grado": 6}]
    ist = next(i["id"] for i in istanze(client, master, "pg", banco.pid) if i["oggetto_id"] == oid)
    corpo = {"chi": {"tipo": "pg", "id": banco.pid}, "abilita": f"ogg:{ist}", "bersagli": []}
    vista = gesto(client, p1, **corpo, modo="stima")
    assert "Tossina" not in str(vista) and "Veleno" not in str(vista)
    fatto = gesto(client, p1, **corpo, modo="applica")
    assert avvelenato(banco.pid) and "Tossina" not in str(fatto) and "dai suoi materiali" not in str(fatto), [str(fatto)[max(0, i - 150):i + 60] for i in [str(fatto).find("Tossina")]]
    assert banco.ha(oid) == 0


def test_il_master_lo_toglie_dall_opera(client, master, p1, banco, zuppa):  # noqa: F811
    fungo, tossina, lav = zuppa
    oid = banco.azione(lav["id"], "concludi")["lavoro"]["opera_id"]
    assert client.delete(f"{CAT}/oggetti/{oid}/passa/{tossina}", headers=p1).status_code == 403
    assert client.delete(f"{CAT}/oggetti/{oid}/passa/{tossina}", headers=master).json()["passa"] == []
    assert client.delete(f"{CAT}/oggetti/{oid}/passa/{tossina}", headers=master).status_code in (404, 422)
    ist = next(i["id"] for i in istanze(client, master, "pg", banco.pid) if i["oggetto_id"] == oid)
    gesto(client, master, chi={"tipo": "pg", "id": banco.pid}, abilita=f"ogg:{ist}", bersagli=[], modo="applica")
    assert not avvelenato(banco.pid)


def test_su_un_arma_agisce_su_chi_viene_colpito_e_non_su_chi_la_impugna(client, master, banco, caso):  # noqa: F811
    tossina = nuova(client, master, "skill", "Tossina", mech=TOSSINA)
    scrivi(client, master, banco.ferro, {"cosa": "effetto", "abilita_id": tossina, "valore": 2})
    comportamenti(client, master, banco.base, uso={"abilita_id": nuova(client, master, "skill", "Fendente", mech={**FENDENTE, "tiro_colpire": False})})
    p = banco.pezzo()
    oid = fatta(client, master, banco, caso, banco.progetto(p), p)["id"]
    ist = next(i["id"] for i in istanze(client, master, "pg", banco.pid) if i["oggetto_id"] == oid)
    indossa(client, master, banco.pid, ist)
    sc = avvia(client, master)
    e = nemico(sc)
    sc = agisci(client, master, sc, f"ogg:{ist}", [e])
    cc = sc["state"]["combattenti"]
    assert [s["nome"] for s in cc[e]["status"]] == ["Veleno"] and "Veleno" not in str(cc["p1"]["status"])
    assert any("viene dai suoi materiali" in r["t"] and r.get("per") == "master" for r in sc["state"]["registro"])
    assert not any("passa" in a for c in cc.values() for a in c["abilita"])
    chi = login(client, "giocatore1")
    assert "dai suoi materiali" not in client.get(f"/api/scontri/{sc['id']}", headers=chi).text


def test_lo_stesso_effetto_due_volte_resta_al_grado_piu_alto_e_si_porta_dietro(client, master, banco, caso, carbone):  # noqa: F811
    tossina = nuova(client, master, "skill", "Tossina", mech=TOSSINA)
    scrivi(client, master, banco.ferro, {"cosa": "effetto", "abilita_id": tossina, "valore": 2})
    scrivi(client, master, carbone, {"cosa": "effetto", "abilita_id": tossina, "valore": 5})
    a, b = banco.pezzo("A"), banco.pezzo("B", materiali=con((carbone, 1)))
    oid = fatta(client, master, banco, caso, banco.progetto(a, b), a, b)["id"]
    with SessionLocal() as db:
        assert [(r.oggetto_id, r.grado) for r in db.scalars(select(OperaPassa))] == [(oid, 5)]


def test_un_effetto_deve_poter_fare_qualcosa(client, master, banco):  # noqa: F811
    passiva = nuova(client, master, "passiva", "Pelle dura")
    vuota = nuova(client, master, "skill", "Senza meccanica")
    tossina = nuova(client, master, "skill", "Tossina", mech=TOSSINA)
    for riga in ({"valore": 1}, {"abilita_id": passiva, "valore": 1}, {"abilita_id": vuota, "valore": 1},
                 {"abilita_id": tossina, "valore": 0.5}, {"abilita_id": tossina, "valore": 100}):
        scrivi(client, master, banco.ferro, {"cosa": "effetto", **riga}, atteso=422)
    assert scrivi(client, master, banco.ferro, {"cosa": "effetto", "abilita_id": tossina, "valore": 3, "abilita_minimo": 2})["righe"][0][
        "testo"] == "Dal grado II: «Tossina» III a chi lo usa"


def test_il_master_puo_dire_anche_cio_che_non_si_scopre(client, master, p1, banco, zuppa):  # noqa: F811
    fungo, tossina, lav = zuppa
    banco.azione(lav["id"], "concludi")
    fa(client, master, "post", f"{LAV}/conoscenza", 201, portatore={"tipo": "pg", "id": banco.pid}, materiale_id=fungo)
    assert righe_lette(client, p1, banco, fungo) == ["«Tossina» VI a chi lo usa"]


# ---------------------------------------------------------------- 3. un luogo può produrre

def test_le_righe_di_un_luogo_valgono_al_posto_di_quelle_del_regno(client, master, p1, banco, miniera):  # noqa: F811
    p, g, minerale, si, no = miniera
    altro = nuovo(client, master, nome="Sale di prova", impilabile=True, valore=10)["id"]

    def dove():
        with SessionLocal() as db:
            citta = db.get(Possedimento, si).contenitore_id
            return {i: [prezzi.produce(db, db.get(Possedimento, i), db.get(Oggetto, x)) for x in (minerale, altro)] for i in (si, citta, no)}, citta
    prima, citta = dove()
    assert prima == {si: [True, False], citta: [True, False], no: [False, False]}

    def mercato(pid, *voci, atteso=200, h=None):
        return fa(client, h or master, "put", f"/api/regni/possedimenti/{pid}/mercato", atteso, voci=list(voci))
    r = mercato(si, {"verso": "produce", "oggetto_id": altro})
    assert [(x["verso"], x["nome"]) for x in r["mercato"]] == [("produce", "Sale di prova")]
    assert dove()[0] == {si: [False, True], citta: [True, False], no: [False, False]}
    mercato(si)
    mercato(citta, {"verso": "produce", "oggetto_id": altro})  # vale anche per ciò che contiene
    assert dove()[0] == {si: [False, True], citta: [False, True], no: [False, False]}
    mercato(no, {"verso": "produce", "oggetto_id": minerale})  # senza regno
    assert dove()[0][no] == [True, False]
    with SessionLocal() as db:
        from app import lavoro as LV
        assert {x["id"]: x["produce"] for x in LV.luoghi(db, db.get(Character, banco.pid), master=True)}[no] == [minerale]
        # un verso non tocca l'altro: ciò che il regno cerca resta
        regno = prezzi.regno_del_luogo(db, db.get(Possedimento, si))
        db.add(RegnoMercato(regno_id=regno, verso="cerca", oggetto_id=minerale))
        db.commit()
        s, q = prezzi.valore_di_mercato(db, db.get(Oggetto, altro), db.get(Possedimento, si)), prezzi.valore_di_mercato(db, db.get(Oggetto, minerale), db.get(Possedimento, si))
        assert any("Città mineraria produce «Sale di prova»" in x.nome for x in s.righe) and s.valore < 10
        assert any("cerca «Minerale di prova»" in x.nome for x in q.righe) and q.valore > 1
    mercato(si, {"verso": "produce"}, atteso=422)
    mercato(si, {"verso": "produce", "oggetto_id": altro}, {"verso": "produce", "oggetto_id": altro}, atteso=422)
    mercato(si, h=p1, atteso=403)


# ---------------------------------------------------------------- 4. ciò che si sa si vende

def test_chi_compra_legge_cio_che_legge_chi_vende(client, master, p1, p2, banco, carbone):  # noqa: F811
    eric = pg_id(client, master, "Eric")
    suo = p1 if client.get(f"/api/characters/{banco.pid}", headers=p1).status_code == 200 else p2
    altro = p2 if suo is p1 else p1
    tossina = nuova(client, master, "skill", "Tossina", mech=TOSSINA)
    scrivi(client, master, banco.ferro, {"cosa": "danno", "valore": 5}, {"cosa": "danno", "valore": 9, "con_materiale_id": carbone})

    def offri(h, atteso=201, dono=None, da=banco.pid, a=eric, **campi):
        return fa(client, h, "post", O, atteso, da={"tipo": "pg", "id": da}, a={"tipo": "pg", "id": a},
                  doni=[dono or {"voce_id": banco.ferro, "sapere": True}], **campi)
    assert "non sa che cosa porta" in offri(suo, 422)["detail"]
    fa(client, master, "post", f"{LAV}/conoscenza", 201, portatore={"tipo": "pg", "id": banco.pid}, materiale_id=banco.ferro)
    offri(suo, 422, {"voce_id": carbone, "sapere": True})  # non dice se porta qualcosa
    # una riga nata dopo: chi vende non la legge ancora, e non la vende
    scrivi(client, master, banco.ferro, {"cosa": "danno", "valore": 5}, {"cosa": "danno", "valore": 9, "con_materiale_id": carbone},
           {"cosa": "effetto", "abilita_id": tossina, "valore": 2})
    o, doppia = offri(suo), offri(suo)
    assert (o["doni"][0]["nome"], o["doni"][0]["tipo_nome"], o["doni"][0]["sapere"]) == ("Ferro da bottega", "Che cosa porta", True)
    vista = client.get(f"{O}?pg_id={eric}", headers=altro).text
    assert "Danno +5" not in vista
    r = fa(client, altro, "post", f"{O}/{o['id']}", esito="accetta")
    lette = ["Danno +5", "Con «Carbone da bottega»: Danno +9, una volta"]
    assert f"Eric ora sa che cosa porta «Ferro da bottega»: {', '.join(lette)}." in r["note"]
    m = fa(client, altro, "get", f"{LAV}/conoscenza?tipo=pg&id={eric}")["materiali"][0]
    assert m["righe"] == lette == righe_lette(client, suo, banco, banco.ferro) and m["da"] == "Kelvin"
    assert "sa già" in fa(client, altro, "post", f"{O}/{doppia['id']}", 422, esito="accetta")["detail"]
    offri(suo, 422, {"voce_id": banco.ferro, "sapere": True, "durata_s": 5})


# ---------------------------------------------------------------- la revisione

def test_revisione_0183_avanti_e_indietro(tmp_path):
    from alembic import command
    from sqlalchemy import create_engine, inspect, text
    from migrations import runner
    url = f"sqlite:///{(tmp_path / 'r.db').as_posix()}"
    runner.prepara(url)
    eng = create_engine(url)
    for verso, rev, c_e in (("downgrade", "0182", False), ("upgrade", "0183", True), ("downgrade", "0182", False)):
        with eng.connect() as c:
            getattr(command, verso)(runner._config(c), rev)
            c.commit()
            assert ("effetto" in c.scalar(text("SELECT sql FROM sqlite_master WHERE name = 'materiale_riga'"))) is c_e
        i = inspect(eng)
        assert ({"conoscenza_riga", "opera_passa", "possedimento_mercato"} <= set(i.get_table_names())) is c_e
        assert ("con_materiale_id" in {x["name"] for x in i.get_columns("materiale_riga")}) is c_e
        assert ("sapere" in {x["name"] for x in i.get_columns("offerta_dono")}) is c_e
    eng.dispose()
