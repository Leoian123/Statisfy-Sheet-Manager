"""Le ricette, i pezzi già pronti e ciò che si impara lavorando (D644, D666, D668, D670, D688)."""
import pytest

from app import conti_lavoro as C, lavoro as LV
from app.db import SessionLocal
from app.models import Conoscenza, Lavoro, LavoroPezzo, Opera, Passaggio
from test_lavoro import CAT, LAV, PASSO, banco, caso, fa, finito, rarita, regge  # noqa: F401
from test_oggetti_a import dai as dai_oggetto, istanze, nuovo
from test_opere import opera
from test_passo7b import conosciute, dai, imposta, nuova

SA = f"{LAV}/conoscenza"


def chi(b, pid=None):
    return {"tipo": "pg", "id": pid or b.pid}


def insegna(client, h, b, atteso=201, pid=None, **che):
    return fa(client, h, "post", SA, atteso, portatore=chi(b, pid), **che)


def sa(client, h, b, pid=None):
    return fa(client, h, "get", f"{SA}?tipo=pg&id={pid or b.pid}")


def forgia(client, h, b) -> dict | None:
    return next((r for r in conosciute(client, h, pid=b.pid) if r["abilita_id"] == b.abilita), None)


def grado(client, h, b, g):
    imposta(client, h, forgia(client, h, b)["id"], grado=g)


def suo(client, p1, p2, b):
    return next(h for h in (p1, p2) if client.get(f"{SA}?tipo=pg&id={b.pid}", headers=h).status_code == 200)


# ---------------------------------------------------------------- i conti

def test_the_suggested_grade_and_the_usual_time_match_the_document():
    assert [C.grado_suggerito(g, 3, -2) for g in range(1, 6)] == [2, 3, 5, 7, 9]  # A16
    for g, m, quanti in ((1, 2, 2.5), (2, 3, 3.5), (3, 5, 3.6), (4, 7, 4.2), (6, 13.5, 3.5), (7, 20, 2.5), (8, 30, 1.9)):
        assert C.a_mano(m, m, C.difficolta(g, g), 3, -2)[1] == pytest.approx(quanti, abs=0.2)  # A26
    assert C.a_mano(1, 1, 500, 3, -2) == (0, 20)  # non ci arriva mai: il tetto dei passaggi
    assert C.a_mano(50, 50, 0, 3, -2) == (1, 1)
    assert C.durata(4, 8) == C.secondi(4, 8) and C.durata(20, 8) == 2 * C.GIORNO + C.secondi(4, 8)
    assert C.durata(16, 8) == C.GIORNO + C.secondi(8, 8)


# ---------------------------------------------------------------- il bottone

def test_the_button_always_works_and_every_copy_is_the_same_object(client, master, p1, p2, banco, caso):
    caso(0)  # a mano sarebbe un disastro
    p = banco.pezzo()
    g = banco.progetto(p, quanti=2, materiali=[{"oggetto_id": banco.ferro, "quantita": 3}])
    mio = suo(client, p1, p2, banco)
    banco.apri(g, 404, h=mio, bottone=True)
    s = insegna(client, master, banco, progetto_id=g, come="ricetta")["progetti"][0]
    assert s["manca"] is None and s["senza_bottone"] is None and s["materiali"][0]["quantita"] == 5
    a = banco.apri(g, h=mio, bottone=True)
    assert (a["stato"], a["bottone"], a["opera_nome"], banco.ha(banco.ferro)) == ("concluso", True, "Spada buona", 35)
    m = C.a_mano(6, 6, C.difficolta(3, 1), 3, -2)[1] * C.fatica(3)
    assert a["fine_ora"] - a["inizio_ora"] == pytest.approx(C.durata(m, regge(client, master, banco), PASSO), abs=5)
    assert s["secondi"] == pytest.approx(a["fine_ora"] - a["inizio_ora"], abs=5)
    b = banco.apri(g, h=mio, bottone=True)
    assert b["opera_id"] == a["opera_id"] and banco.ha(a["opera_id"]) == 4
    o = next(o for o in fa(client, master, "get", f"{CAT}/opere")["opere"] if o["id"] == a["opera_id"])
    assert o["danno_base"] == round(C.danno(C.potenza(6, 100, 1))) and o["opera"]["qualita"]["nome"] == "Base"
    assert o["opera"]["fatta_da"] is None
    with SessionLocal() as db:
        assert db.query(Passaggio).count() == 0 and db.query(LavoroPezzo).count() == 0
        assert db.query(Opera).filter_by(progetto_id=g).count() == 1
        from app import guadagno
        assert guadagno.costi_di(db, db.get(Lavoro, a["id"]).portatore_id)[a["opera_id"]].medio == 25


def test_serial_goods_are_the_catalog_object(client, master, banco):
    chiodi = nuovo(client, master, nome="Chiodi", impilabile=True)["id"]
    p = banco.pezzo("Chiodi dritti", effetti=[])
    g = banco.progetto(p, oggetto_id=chiodi, quanti=10, nome="Chiodi in serie")
    insegna(client, master, banco, progetto_id=g, come="ricetta")
    r = banco.apri(g, bottone=True)
    assert r["opera_id"] == chiodi and banco.ha(chiodi) == 10


def test_who_is_not_of_the_trade_works_by_hand(client, master, p1, p2, banco):
    p = banco.pezzo()
    g = banco.progetto(p)
    mio = suo(client, p1, p2, banco)
    insegna(client, master, banco, progetto_id=g, come="ricetta")
    grado(client, master, banco, 3)
    s = sa(client, mio, banco)["progetti"][0]
    assert s["manca"] is None and "Forgiare lame" in s["senza_bottone"]
    prima = banco.ha(banco.ferro)
    banco.apri(g, 422, h=mio, bottone=True)
    assert banco.ha(banco.ferro) == prima
    lav = banco.apri(g, h=mio)  # a mano sì, e tira
    assert not lav["pezzi"][0]["pronto"]
    banco.comincia(lav["id"], p, 422, senza_tirare=True)
    grado(client, master, banco, 4)
    assert sa(client, mio, banco)["progetti"][0]["senza_bottone"] is None
    client.put("/api/regole/lavoro_grado_mestiere", json={"valore": 5}, headers=master)
    try:
        assert sa(client, mio, banco)["progetti"][0]["senza_bottone"]
    finally:
        client.put("/api/regole/lavoro_grado_mestiere", json={"valore": 4}, headers=master)


def test_grade_and_class_can_be_asked_and_a_preset_has_no_button(client, master, p1, p2, banco):
    p = banco.pezzo()
    g = banco.progetto(p, grado_richiesto=7)
    mio = suo(client, p1, p2, banco)
    s = insegna(client, master, banco, progetto_id=g, come="preset")["progetti"][0]
    assert "grado 7" in s["manca"] and s["secondi"] is None
    banco.apri(g, 422, h=mio)
    fa(client, master, "patch", f"{CAT}/progetti/{g}", grado_richiesto=6)
    banco.apri(g, h=mio)
    assert "ricetta" in banco.apri(g, 422, h=mio, bottone=True)["detail"]
    classi = fa(client, master, "get", f"{CAT}/pezzi")["scelte"]["classi"]
    sue = {c["classe_id"] for c in client.get(f"/api/characters/{banco.pid}", headers=master).json().get("classi", [])}
    altra = next(c for c in classi if c["id"] not in sue)
    # il progetto ha già un lavoro: ciò che riguarda la ricetta si cambia, il resto no
    fa(client, master, "patch", f"{CAT}/progetti/{g}", classe_id=altra["id"])
    fa(client, master, "patch", f"{CAT}/progetti/{g}", 422, quanti=3)
    assert altra["nome"] in sa(client, mio, banco)["progetti"][0]["manca"]
    banco.apri(g, 422, h=mio)
    banco.apri(g)  # il Master può fare un'eccezione


def test_the_button_gives_every_promise_its_whole_strength(client, master, banco):
    a, b = banco.pezzo(), banco.pezzo("Tiene il filo", effetti=[{"cosa": "durabilita"}])
    g = banco.progetto(a, b)
    insegna(client, master, banco, progetto_id=g, come="ricetta")
    oid = banco.apri(g, bottone=True)["opera_id"]
    o = next(o for o in fa(client, master, "get", f"{CAT}/opere")["opere"] if o["id"] == oid)
    assert [x["potenza"] for x in o["opera"]["promesse"]] == [C.potenza(6, 100, 1)] * 2  # nessun tetto (D708)


def test_changing_the_quality_of_the_recipe_makes_another_object(client, master, banco):
    g = banco.progetto(banco.pezzo())
    insegna(client, master, banco, progetto_id=g, come="ricetta")
    a = banco.apri(g, bottone=True)["opera_id"]
    buono = next(q["id"] for q in fa(client, master, "get", f"{CAT}/pezzi")["scelte"]["qualita"] if q["nome"] == "Buono")
    fa(client, master, "patch", f"{CAT}/progetti/{g}", qualita_id=buono)
    b = banco.apri(g, bottone=True)["opera_id"]
    assert a != b and banco.ha(a) == banco.ha(b) == 1
    fa(client, master, "patch", f"{CAT}/progetti/{g}", opera_id=a)
    assert banco.apri(g, bottone=True)["opera_id"] == a
    altro = banco.progetto(banco.pezzo("Altra"), nome="Altro")
    fa(client, master, "patch", f"{CAT}/progetti/{altro}", 422, opera_id=a)


def test_the_button_reworks_one_copy(client, master, banco):
    p = banco.pezzo()
    g = banco.progetto(p, oggetto_id=None, nome="Affilatura")
    insegna(client, master, banco, progetto_id=g, come="ricetta")
    dai_oggetto(client, master, banco.base, "pg", banco.pid, 1)
    iid = next(i["id"] for i in istanze(client, master, "pg", banco.pid) if i["oggetto_id"] == banco.base)
    r = banco.apri(g, bottone=True, istanza_id=iid)
    assert r["stato"] == "concluso" and banco.ha(banco.base) == 0 and banco.ha(r["opera_id"]) == 1


def test_without_materials_the_button_takes_nothing(client, master, banco):
    g = banco.progetto(banco.pezzo(materiali=[{"oggetto_id": banco.ferro, "quantita": 30}]),
                       materiali=[{"oggetto_id": banco.ferro, "quantita": 30}])
    insegna(client, master, banco, progetto_id=g, come="ricetta")
    assert "40 su 60" in banco.apri(g, 422, bottone=True)["detail"]
    assert banco.ha(banco.ferro) == 40


# ---------------------------------------------------------------- i pezzi già pronti e ciò che si impara

def test_a_solved_piece_goes_anywhere_without_rolling(client, master, p1, p2, banco, caso):
    p = banco.pezzo()
    lav = finito(banco, caso, banco.progetto(p), p)
    banco.azione(lav["id"], "concludi")
    mio = suo(client, p1, p2, banco)
    s = sa(client, mio, banco)
    assert [(x["id"], x["risolto"], x["pronto"]) for x in s["pezzi"]] == [(p, "Raro", True)]  # la rarità a cui puntava
    assert [x["come"] for x in s["progetti"]] == ["preset"]
    grado(client, master, banco, 2)  # l'ha risolto lui: lo sa fare comunque
    bozza = {"pg_id": banco.pid, "nome": "Bozza", "quanti": 1, "pezzi": [{"pezzo_id": p}]}
    r = client.post("/api/richieste-lavoro/stima", headers=mio, json=bozza)  # D708: anche la stima di una bozza lo sa
    assert r.status_code == 200 and r.json()["riesce"] == 100
    nuovo_ = banco.pezzo("Bilanciata")
    epica = banco.apri(banco.progetto(p, nuovo_, nome="Spada epica"))
    assert [x["pronto"] for x in epica["pezzi"]] == [True, False]
    caso(0)
    r = banco.comincia(epica["id"], p, senza_tirare=True)["lavoro"]
    x = r["pezzi"][0]
    assert x["pronto"] and x["qualita"] == "Base" and x["passaggi"] == [] and x["prova"] is None
    banco.passa(epica["id"], p, 422)
    banco.azione(epica["id"], "annulla", 422)
    assert banco.azione(epica["id"], "finisci")["lavoro"]["proposta"]["pezzi"][0]["riuscito"]


def test_a_taught_piece_is_ready_only_for_who_is_of_the_trade(client, master, banco):
    p = banco.pezzo()
    assert insegna(client, master, banco, pezzo_id=p)["pezzi"][0]["pronto"]
    grado(client, master, banco, 3)
    s = sa(client, master, banco)["pezzi"][0]
    assert not s["pronto"] and s["risolto"] is None


def test_an_ability_is_learned_only_by_succeeding(client, master, banco, caso):
    intaglio = nuova(client, master, "skill", "Intagliare")
    p = banco.pezzo("Manico robusto", abilita_id=intaglio, difficolta=30)
    g = banco.progetto(p)

    def la_sa():
        return next((r["grado"] for r in conosciute(client, master, pid=banco.pid) if r["abilita_id"] == intaglio), 0)
    lav = finito(banco, caso, g, p)
    banco.azione(lav["id"], "concludi", pezzi=[{"pezzo_id": p, "riuscito": False}])
    assert la_sa() == 0 and sa(client, master, banco)["pezzi"] == []
    lav = finito(banco, caso, g, p)
    r = banco.azione(lav["id"], "concludi", pezzi=[{"pezzo_id": p, "potenza": 20}])
    assert la_sa() == 1 and any("Intagliare" in n for n in r["note"])


def test_knowledge_is_one_row_and_only_the_master_gives_it(client, master, p1, p2, banco):
    p = banco.pezzo()
    g = banco.progetto(p)
    mio = suo(client, p1, p2, banco)
    altrui = p2 if mio is p1 else p1
    insegna(client, mio, banco, 403, progetto_id=g, come="ricetta")
    assert client.get(f"{SA}?tipo=pg&id={banco.pid}", headers=altrui).status_code == 404
    insegna(client, master, banco, 422, progetto_id=g, pezzo_id=p)
    insegna(client, master, banco, 422, progetto_id=g)
    insegna(client, master, banco, 404, pezzo_id=999999)
    insegna(client, master, banco, progetto_id=g, come="preset")
    insegna(client, master, banco, progetto_id=g, come="ricetta")
    s = insegna(client, master, banco, progetto_id=g, come="preset")["progetti"]
    assert [x["come"] for x in s] == ["ricetta"]
    with SessionLocal() as db:
        assert db.query(Conoscenza).count() == 1
    url = f"{SA}/{s[0]['conoscenza_id']}"
    assert client.delete(url, headers=mio).status_code == 403
    assert client.delete(url, headers=master).status_code == 204 and sa(client, master, banco)["progetti"] == []


# ---------------------------------------------------------------- un'opera come materiale (D683)

def test_a_work_is_a_material_only_when_chosen(client, master, banco):
    """Un progetto che chiede due spade: senza una scelta un'opera non parte; scelta, esce con il costo suo, e annullare la ridà."""
    spada = nuovo(client, master, nome="Spada da fondere", valore=10)["id"]
    fatta = opera(client, master, base_id=spada, nome="Spada di Rurik", valore=90)
    dai_oggetto(client, master, spada, "pg", banco.pid)
    dai_oggetto(client, master, fatta["id"], "pg", banco.pid)
    copia = next(i["id"] for i in istanze(client, master, "pg", banco.pid) if i["oggetto_id"] == fatta["id"])
    ferro = next(i["id"] for i in istanze(client, master, "pg", banco.pid) if i["oggetto_id"] == banco.ferro)
    p = banco.pezzo(materiali=[])
    g = banco.progetto(p, materiali=[{"oggetto_id": spada, "quantita": 2}])
    insegna(client, master, banco, progetto_id=g, come="ricetta")
    m = sa(client, master, banco)["progetti"][0]["materiali"][0]
    assert m["ha"] == 1 and [o["istanza_id"] for o in m["opere"]] == [copia]
    assert "1 su 2" in banco.apri(g, 422)["detail"]
    assert "non serve" in banco.apri(g, 422, copie=[{"istanza_id": ferro}])["detail"]
    scelta = [{"istanza_id": copia}]
    lav = banco.apri(g, copie=scelta)
    assert banco.ha(spada) == banco.ha(fatta["id"]) == 0
    with SessionLocal() as db:
        usciti = {m.oggetto_id: m.costo for m in LV._usciti(db, db.get(Lavoro, lav["id"]))}
    assert set(usciti) == {spada, fatta["id"]} and usciti[spada] != usciti[fatta["id"]]
    fa(client, master, "post", f"{LAV}/{lav['id']}/annulla")
    assert banco.ha(spada) == banco.ha(fatta["id"]) == 1
    copia = next(i["id"] for i in istanze(client, master, "pg", banco.pid) if i["oggetto_id"] == fatta["id"])
    assert banco.apri(g, bottone=True, copie=[{"istanza_id": copia}])["stato"] == "concluso"
    assert banco.ha(spada) == banco.ha(fatta["id"]) == 0
