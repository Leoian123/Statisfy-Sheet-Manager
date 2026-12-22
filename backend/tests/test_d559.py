"""D559: «A terra» è uno status del catalogo, con la sua durata e ciò che lo toglie: non tocca la vita. Chi arriva a
0 HP cade come prima; il Master non fa più cadere qualcuno lasciandogli la vita che aveva."""
from test_d502_status_scontro import metti, nomi
from test_scontri import start


def _correggi(client, master, sc, cid, **corpo):
    return client.post(f"/api/scontri/{sc['id']}/combattenti/{cid}", json={"version": sc["version"], **corpo},
                       headers=master)


def test_d559_lo_status_a_terra_non_tocca_la_vita_e_finisce_quando_agisce(client, master):
    sc = start(client, master)
    prima = sc["state"]["combattenti"]["p1"]
    r = metti(client, master, sc, "p1", status="A terra")
    assert r.status_code == 200, r.text
    sc = r.json()
    giu = sc["state"]["combattenti"]["p1"]
    st = next(x for x in giu["status"] if x["nome"] == "A terra")
    assert giu["vivo"] and giu["hp"] == prima["hp"] and st["durata_s"] == 6
    # si rialza da sé: appena agisce lo status finisce
    r = client.post(f"/api/scontri/{sc['id']}/azione", json={
        "version": sc["version"], "attore": "p1", "abilita": "Attacco", "bersagli": ["n1"], "forza": True},
        headers=master)
    assert r.status_code == 200, r.text
    assert "A terra" not in nomi(r.json(), "p1")


def test_d559_il_master_toglie_lo_status(client, master):
    sc = metti(client, master, start(client, master), "n1", status="A terra").json()
    st = next(x for x in sc["state"]["combattenti"]["n1"]["status"] if x["nome"] == "A terra")
    r = _correggi(client, master, sc, "n1", rimuovi_istanza=st["istanza"])
    assert r.status_code == 200 and "A terra" not in nomi(r.json(), "n1")


def test_d559_si_cade_solo_con_la_vita_a_zero(client, master):
    sc = start(client, master)
    r = _correggi(client, master, sc, "n1", vivo=False)  # la correzione di prima: a terra con la vita intera
    assert r.status_code == 422 and "vita a 0" in r.json()["detail"]
    sc = _correggi(client, master, sc, "n1", hp=0).json()
    lupo = sc["state"]["combattenti"]["n1"]
    assert not lupo["vivo"] and lupo["hp"] == 0 and "A terra" not in nomi(sc, "n1")
    sc = _correggi(client, master, sc, "n1", vivo=True).json()  # «Rialza»
    assert sc["state"]["combattenti"]["n1"]["vivo"] and sc["state"]["combattenti"]["n1"]["hp"] == 1
