"""D329–D332: regni, associazioni, casati e party sono una sola entità (revisione 0070, docs/migrazione/REGOLE/
associazioni.md)."""
import logging

import pytest
from alembic import command
from sqlalchemy import insert, select
from sqlalchemy.exc import IntegrityError

from app import config, gruppi
from app import organizzazioni as OR
from app.db import SessionLocal, engine
from app.models import Appartenenza, Character, Npc, Rango, Regno, SeggioElettore, Voce
from conftest import id_gruppo, id_regno, login
from migrations.runner import _config, prepara, verifica

O, R, M = "/api/organizzazioni", "/api/regni", "/api/missioni"
KELVIN, ERIC = 1, 2


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json() if r.content else None


def tipo(client, master, nome: str) -> dict:
    return next(t for t in _ok(client.get(f"{O}/tipi", headers=master)) if t["nome"] == nome)


def org(client, master, nome: str, tipo_nome: str = "Associazione", **kw) -> dict:
    return _ok(client.post(O, json={"nome": nome, "tipo_id": tipo(client, master, tipo_nome)["id"], **kw},
                           headers=master), 201)


def entra(client, master, oid, chi, pid, atteso=200, **kw):
    return _ok(client.post(f"{O}/{oid}/membri", json={"tipo": chi, "id": pid, **kw}, headers=master), atteso)


def npc() -> int:
    with SessionLocal() as db:
        return db.scalar(select(Npc.id).order_by(Npc.id))


def test_d329_un_tipo_e_un_pezzo_e_i_pezzi_del_regno_valgono_per_tutti(client, master, p1):
    tipi = {t["nome"]: set(t["flag"]) for t in _ok(client.get(f"{O}/tipi", headers=master))}
    assert tipi["Regno"] == {"cittadinanza", "incassa_chi_chiude"} and tipi["Party"] == {"esclusiva",
                                                                                        "viaggiano_insieme"}
    assert tipi["Associazione"] == set() and tipi["Gilda di giocatori"] == {"esclusiva"}
    torre = org(client, master, "Torre degli Alchimisti")
    assert torre["tipo"]["nome"] == "Associazione" and torre["membri"] == [] and torre["ranghi"] == []
    # i regni restano i regni: l'associazione non è fra loro, né fra le cittadinanze
    assert torre["id"] not in {r["id"] for r in _ok(client.get(R, headers=master))}
    assert id_gruppo() not in {r["id"] for r in _ok(client.get(R, headers=master))}
    _ok(client.patch("/api/characters/1", json={"cittadinanza_id": torre["id"]}, headers=master), 422)
    # i pezzi del regno valgono per ogni organizzazione: un seggio della torre, letto con le rotte dei regni
    s = _ok(client.post(f"{R}/{torre['id']}/seggi", json={"nome": "Arcialchimista"}, headers=master), 201)
    assert "Arcialchimista" in {x["nome"] for x in _ok(client.get(f"{R}/{torre['id']}", headers=master))["seggi"]}
    assert s
    # un tipo nuovo, i suoi flag; il giocatore non compone
    t = _ok(client.post(f"{O}/tipi", json={"nome": "Ordine", "flag": ["esclusiva"]}, headers=master), 201)
    assert t["flag"] == ["esclusiva"]
    _ok(client.post(f"{O}/tipi", json={"nome": "Ordine"}, headers=master), 422)  # il nome è unico
    _ok(client.post(O, json={"nome": "X", "tipo_id": t["id"]}, headers=p1), 403)


def test_d330_membri_ranghi_e_seggi(client, master, p1, p2):
    torre = org(client, master, "Torre di Valheim")
    gilda = org(client, master, "Lanterne", "Gilda di giocatori")
    # un PG sta in più organizzazioni; un PNG e un esemplare possono essere membri
    entra(client, master, torre["id"], "pg", KELVIN)
    entra(client, master, gilda["id"], "pg", KELVIN)
    entra(client, master, torre["id"], "npc", npc())
    # i ranghi: il capo è uno solo; un rango può essere un seggio, e darlo insedia
    seggio = _ok(client.post(f"{R}/{torre['id']}/seggi", json={"nome": "Arcialchimista"}, headers=master), 201)
    sid = next(x["id"] for x in _ok(client.get(f"{R}/{torre['id']}", headers=master))["seggi"]
               if x["nome"] == "Arcialchimista")
    assert seggio
    x = _ok(client.post(f"{O}/{torre['id']}/ranghi", json={"nome": "Arcialchimista", "ordine": 100, "capo": True,
                                                          "seggio_id": sid}, headers=master), 201)
    capo = next(r for r in x["ranghi"] if r["capo"])
    assert capo["max_membri"] == 1
    _ok(client.post(f"{O}/{torre['id']}/ranghi", json={"nome": "Altro capo", "capo": True}, headers=master), 409)
    x = _ok(client.patch(f"{O}/{torre['id']}/membri", json={"tipo": "pg", "id": KELVIN, "rango_id": capo["id"]},
                         headers=master))
    assert x["capo"]["id"] == KELVIN
    assert next(s for s in _ok(client.get(f"{R}/{torre['id']}", headers=master))["seggi"]
                if s["id"] == sid)["occupante"]["id"] == KELVIN
    _ok(client.patch(f"{O}/{torre['id']}/membri", json={"tipo": "npc", "id": npc(), "rango_id": capo["id"]},
                     headers=master), 409)  # il capo è già Kelvin
    # il giocatore legge le organizzazioni del suo PG, con il rango; non quelle degli altri
    mie = {o["nome"]: o for o in _ok(client.get(f"{O}/pg/{KELVIN}", headers=p1))}
    assert set(mie) == {"Torre di Valheim", "Lanterne", "Gruppo di Alba Chiara"}
    assert mie["Torre di Valheim"]["rango"]["nome"] == "Arcialchimista"
    _ok(client.get(f"{O}/pg/{KELVIN}", headers=p2), 404)
    _ok(client.get(f"{O}/{torre['id']}", headers=p1), 403)
    # chi esce perde il rango; le rotte dei gruppi vedono il capogruppo come rango di capo
    _ok(client.post(f"{O}/{torre['id']}/membri/esce", json={"tipo": "pg", "id": KELVIN}, headers=master))
    assert _ok(client.get(f"{O}/{torre['id']}", headers=master))["capo"] is None
    g = _ok(client.patch(f"/api/gruppi/{id_gruppo()}", json={"capogruppo": {"tipo": "pg", "id": ERIC}},
                         headers=master))
    assert next(x for x in g["gruppi"] if x["id"] == id_gruppo())["capogruppo"]["nome"] == "Eric"
    assert next(r for r in _ok(client.get(f"{O}/{id_gruppo()}", headers=master))["ranghi"])["nome"] == "Capogruppo"


def test_d330_il_giocatore_vede_descrizione_capo_e_membri(client, master, p1, p2):
    """Scelta 4280: delle organizzazioni del suo PG il giocatore vede la descrizione, il capo con il rango e gli altri
    membri con il rango (dal più alto); per i tipi con la cittadinanza niente elenco dei membri."""
    torre = org(client, master, "Torre", descrizione="Alchimisti del nord")
    capo = _ok(client.post(f"{O}/{torre['id']}/ranghi", json={"nome": "Arcialchimista", "ordine": 100, "capo": True},
                           headers=master), 201)["ranghi"][0]["id"]
    x = _ok(client.post(f"{O}/{torre['id']}/ranghi", json={"nome": "Apprendista", "ordine": 1}, headers=master), 201)
    appr = next(r["id"] for r in x["ranghi"] if r["nome"] == "Apprendista")
    entra(client, master, torre["id"], "pg", KELVIN, rango_id=appr)
    entra(client, master, torre["id"], "pg", ERIC)
    entra(client, master, torre["id"], "npc", npc(), rango_id=capo)
    mie = {o["nome"]: o for o in _ok(client.get(f"{O}/pg/{KELVIN}", headers=p1))}
    t = mie["Torre"]
    assert t["descrizione"] == "Alchimisti del nord" and t["rango"]["nome"] == "Apprendista"
    assert t["capo"]["tipo"] == "npc" and t["capo"]["rango"]["nome"] == "Arcialchimista"
    # gli altri membri, senza il PG stesso: il capo prima, i senza rango in fondo
    assert [(m["tipo"], m["id"], m["rango"]["nome"] if m["rango"] else None) for m in t["membri"]] == [
        ("npc", npc(), "Arcialchimista"), ("pg", ERIC, None)]
    # un regno: descrizione e capo, non i membri (possono essere tanti, il regno ha la sua pagina)
    entra(client, master, id_regno("valeria"), "pg", KELVIN, forza=True)
    regno = next(o for o in _ok(client.get(f"{O}/pg/{KELVIN}", headers=p1)) if o["id"] == id_regno("valeria"))
    assert regno["membri"] is None and "capo" in regno and "descrizione" in regno
    _ok(client.get(f"{O}/pg/{KELVIN}", headers=p2), 404)
    # scelta 4282: «1 membro», al singolare
    d = _ok(client.post(f"{O}/{torre['id']}/ranghi", json={"nome": "Custode", "max_membri": 1}, headers=master), 201)
    cust = next(r["id"] for r in d["ranghi"] if r["nome"] == "Custode")
    _ok(client.patch(f"{O}/{torre['id']}/membri", json={"tipo": "pg", "id": ERIC, "rango_id": cust}, headers=master))
    r = _ok(client.patch(f"{O}/{torre['id']}/membri", json={"tipo": "pg", "id": KELVIN, "rango_id": cust},
                         headers=master), 409)
    assert "ha già 1 membro: il massimo" in r["detail"]
    pochi = org(client, master, "Pochi", max_membri=1)
    entra(client, master, pochi["id"], "pg", KELVIN)
    assert "ha già 1 membro: il massimo" in entra(client, master, pochi["id"], "pg", ERIC, 409)["detail"]


def test_d331_esclusiva_requisiti_e_numeri(client, master):
    a = org(client, master, "Pugno di Ferro", "Gilda di giocatori")
    b = org(client, master, "Torre d'Avorio", "Gilda di giocatori")
    entra(client, master, a["id"], "pg", KELVIN)
    assert "Pugno di Ferro" in entra(client, master, b["id"], "pg", KELVIN, 409)["detail"]  # una gilda sola
    with SessionLocal() as db:  # lo tiene anche il database
        with pytest.raises(IntegrityError):
            db.execute(insert(Appartenenza).values(regno_id=b["id"], portatore_id=db.get(Character, KELVIN).portatore_id,
                                                   esclusiva_tipo_id=a["tipo"]["id"], entrato_at=""))
        db.rollback()
    # il party è esclusivo: comporre un gruppo sposta chi era in un altro party (come prima)
    out = _ok(client.post("/api/gruppi", json={"nome": "Scorta", "membri": [{"tipo": "pg", "id": KELVIN}]},
                          headers=master), 201)
    assert out["spostati"] == [{"nome": "Kelvin", "da": "Gruppo di Alba Chiara"}]
    # i requisiti: il programma li controlla, il Master può forzare
    c = org(client, master, "Accademia")
    _ok(client.put(f"{O}/{c['id']}/requisiti", json=[{"genere": "livello", "livello": 999},
                                                     {"genere": "cittadinanza", "voce_id": id_regno("valeria")}],
                   headers=master))
    assert "livello" in entra(client, master, c["id"], "pg", ERIC, 409)["detail"]
    entra(client, master, c["id"], "pg", ERIC, forza=True)
    _ok(client.put(f"{O}/{c['id']}/requisiti", json=[{"genere": "cittadinanza", "voce_id": c["id"]}],
                   headers=master), 422)  # un'associazione non dà la cittadinanza
    # i requisiti del tipo valgono per tutte le sue organizzazioni
    t = tipo(client, master, "Casato")
    _ok(client.put(f"{O}/tipi/{t['id']}/requisiti", json=[{"genere": "livello", "livello": 999}], headers=master))
    casato = org(client, master, "Casa Dorata", "Casato")
    entra(client, master, casato["id"], "pg", ERIC, 409)
    # i numeri: dell'organizzazione e del rango
    d = org(client, master, "Pochi", max_membri=1)
    entra(client, master, d["id"], "pg", KELVIN)
    assert "massimo" in entra(client, master, d["id"], "pg", ERIC, 409)["detail"]
    x = _ok(client.post(f"{O}/{c['id']}/ranghi", json={"nome": "Maestro", "max_membri": 1}, headers=master), 201)
    rid = x["ranghi"][0]["id"]
    _ok(client.patch(f"{O}/{c['id']}/membri", json={"tipo": "pg", "id": ERIC, "rango_id": rid}, headers=master))
    entra(client, master, c["id"], "pg", KELVIN, 409, rango_id=rid, forza=True)  # forzare non salta i numeri
    # un tipo non diventa esclusivo finché qualcuno sta in due sue organizzazioni
    entra(client, master, org(client, master, "Seconda")["id"], "pg", ERIC)
    _ok(client.patch(f"{O}/tipi/{tipo(client, master, 'Associazione')['id']}", json={"flag": ["esclusiva"]},
                     headers=master), 409)


def test_d332_un_associazione_titolare_che_conosce_elegge_e_non_viaggia_insieme(client, master, p1, p2):
    torre = org(client, master, "Torre")
    entra(client, master, torre["id"], "pg", KELVIN)
    entra(client, master, torre["id"], "npc", npc())
    # titolare di una missione: con la parola «gruppo» delle rotte di sempre
    m = _ok(client.post(M, json={"titolo": "Pietra filosofale", "rarita": "comune"}, headers=master), 201)
    d = _ok(client.post(f"{M}/{m['id']}/partecipazioni", json={"titolare": {"tipo": "gruppo", "id": torre["id"]}},
                        headers=master), 201)
    p = next(x for x in _ok(client.get(f"{M}/{m['id']}", headers=master))["partecipazioni"]
             if x["id"] == d["partecipazione_id"])
    assert p["titolare"]["nome"] == "Torre"
    _ok(client.get(f"{M}/{m['id']}", headers=p1))  # il membro la vede
    _ok(client.get(f"{M}/{m['id']}", headers=p2), 404)  # Eric non è nella torre
    # conoscenza per l'organizzazione
    m2 = _ok(client.post(M, json={"titolo": "Voci", "rarita": "comune"}, headers=master), 201)
    _ok(client.put(f"{M}/conoscenza", json={"gruppo_id": torre["id"], "missione_id": m2["id"], "conosce": True},
                   headers=master))
    _ok(client.get(f"{M}/{m2['id']}", headers=p1))
    _ok(client.get(f"{M}/{m2['id']}", headers=p2), 404)
    # i destinatari «gruppi» sono le organizzazioni che non sono regni
    nomi = {g["nome"] for g in _ok(client.get(f"{M}/destinatari", headers=p1))["gruppi"]}
    assert {"Torre", "Gruppo di Alba Chiara"} <= nomi and "Valeria" not in nomi
    # elettori: i membri di un'organizzazione qualunque
    re = next(s for s in _ok(client.get(f"{R}/{id_regno('valeria')}", headers=master))["seggi"])
    _ok(client.put(f"{R}/seggi/{re['id']}/elettori", json=[{"tipo": "gruppo", "id": torre["id"]}], headers=master))
    with SessionLocal() as db:
        assert db.scalar(select(SeggioElettore.elettore_regno_id).where(SeggioElettore.seggio_id == re["id"])) == \
            torre["id"]
    # «insieme» fuori dagli scontri (D126) è un pezzo del tipo: la torre non fa viaggiare insieme
    with SessionLocal() as db:
        k, n = db.get(Character, KELVIN), db.get(Npc, npc())
        assert not gruppi.insieme(db, k, n, None)
        OR.entra(db, gruppi.gruppo(db, id_gruppo()), n, forza=True)
        db.flush()
        assert gruppi.insieme(db, k, n, None)
        db.rollback()


@pytest.mark.revisione
def test_revisione_0070_il_gruppo_diventa_un_party_e_torna_indietro(client, master, caplog):
    _ok(client.patch(f"/api/gruppi/{id_gruppo()}", json={"capogruppo": {"tipo": "pg", "id": ERIC}}, headers=master))
    torre = org(client, master, "Torre persa")
    entra(client, master, torre["id"], "pg", KELVIN)
    with SessionLocal() as db:
        membri = sorted(a.pg_id for a in db.scalars(select(Appartenenza).where(Appartenenza.regno_id == id_gruppo())))
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0069")
    assert "organizzazioni che non sono né regni né party tolte" in caplog.text
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0069"
    assert verifica(engine) == []
    with SessionLocal() as db:
        [g] = gruppi.tutti(db)
        assert g.voce.nome == "Gruppo di Alba Chiara"
        assert sorted(a.pg_id for a in OR.righe(db, g)) == membri
        assert OR.capo(db, g).id == ERIC and db.scalar(select(Rango.nome).where(Rango.regno_id == g.voce_id)) == \
            "Capogruppo"
        assert db.scalar(select(Voce.id).where(Voce.nome == "Torre persa")) is None
        assert all(OR.ha(db, r, OR.CITTADINANZA) for r in db.scalars(select(Regno)) if r.voce_id != g.voce_id)
