"""La visione (D354, D371; app/visione.py, revisione 0081): chi vede che cosa, con che grado, perché.
Passo 1: il pezzo (la tabella, il lettore, le rotte del Master). Le uscite dello scontro e del gesto lo usano dal
passo 2."""
import pytest
from sqlalchemy import select

from app import famigli, gruppi, regole
from app import organizzazioni as OR
from app import status as ST
from app import status_istanze as SI
from app import visione as V
from app.db import SessionLocal
from app.models import Character, Npc, Visione
from conftest import login

KELVIN, ERIC = 1, 2

pytestmark = pytest.mark.usefixtures("client")  # il database dei test, con il seme


def _npc(db) -> Npc:
    return db.scalars(select(Npc).order_by(Npc.id)).first()


def _g(db, oss, dat, campo=""):
    return V.grado(db, oss, dat, campo)


def _put(client, master, oss, dat, campo, grado, **extra):
    return client.put("/api/visione", headers=master, json={"osservatore": oss, "dato": dat, "campo": campo,
                                                            "grado": grado, **extra})


def test_partenza_se_stesso_e_compagni():
    with SessionLocal() as db:
        k, e, n = db.get(Character, KELVIN), db.get(Character, ERIC), _npc(db)
        assert gruppi.stesso_gruppo(db, k, e)  # il seme: un solo gruppo con tutti i PG
        # sé stesso, per intero (D377: tranne i campi che solo percepire e il Master mostrano)
        assert all(_g(db, k, k, c) == V.INTERO for c in V.CAMPI if c not in V.CAMPI_SOLO_PERCEPITI)
        assert _g(db, k, k, "legame") == V.NULLA
        # un compagno: vita e risorse esatte (D371), il resto dalla partenza
        assert _g(db, k, e, "vita") == V.ESATTO and _g(db, k, e, "risorse") == V.ESATTO
        assert _g(db, k, e, "statistiche") == V.NULLA and _g(db, k, e, "livello") == V.MINIMO
        assert _g(db, k, e) == V.MINIMO
        # un PNG fuori dal gruppo: il minimo (nome, fascia, stato a parole)
        assert _g(db, k, n) == V.MINIMO and _g(db, k, n, "vita") == V.MINIMO and _g(db, k, n, "risorse") == V.NULLA
        # il Master vede tutto
        assert V.grado(db, None, n, "statistiche", master=True) == V.INTERO


def test_fuori_dal_gruppo_un_pg_e_come_chiunque():
    with SessionLocal() as db:
        e = db.get(Character, ERIC)
        gruppi.togli(db, e)
        db.flush()
        assert _g(db, db.get(Character, KELVIN), e, "vita") == V.MINIMO
        db.rollback()


def test_il_proprio_famiglio_per_intero(client, master):
    sp = client.post("/api/catalogo/creature", json={"nome": "Volpe d'argento"}, headers=master).json()["id"]
    with SessionLocal() as db:
        k = db.get(Character, KELVIN)
        f = famigli.lega(db, k, sp, oltre_il_limite=True)
        db.flush()
        assert _g(db, k, f, "statistiche") == V.INTERO
        assert _g(db, db.get(Character, ERIC), f, "statistiche") == V.NULLA  # di un altro: la partenza
        db.rollback()


def test_il_master_rivela_e_vince_su_tutto(client, master):
    with SessionLocal() as db:
        nid = _npc(db).id
    k = {"tipo": "pg", "id": KELVIN}
    r = _put(client, master, k, {"tipo": "npc", "id": nid}, "vita", V.ESATTO, nota="L'ha visto ferirsi")
    assert r.status_code == 200, r.text
    assert r.json()["nome_grado"] == "esatto" and r.json()["fonte"] == "master"
    # anche abbassando: della vita di un compagno nulla
    assert _put(client, master, k, {"tipo": "pg", "id": ERIC}, "vita", V.NULLA).status_code == 200
    # sul portatore in sé: vale per ogni campo senza riga sua
    assert _put(client, master, k, {"tipo": "npc", "id": nid}, "", V.INTERO).status_code == 200
    with SessionLocal() as db:
        kk, n = db.get(Character, KELVIN), db.get(Npc, nid)
        assert _g(db, kk, n, "vita") == V.ESATTO  # la riga sul campo vince su quella sul portatore
        assert _g(db, kk, n, "statistiche") == V.INTERO
        assert _g(db, kk, db.get(Character, ERIC), "vita") == V.NULLA
    sp = client.post("/api/visione/spiega", headers=master,
                     json={"osservatore": k, "dato": {"tipo": "pg", "id": ERIC}, "campo": "vita"}).json()
    assert sp["grado"] == V.NULLA and sp["fonti"][0]["fonte"] == "master" and len(sp["fonti"]) == 1
    # stessa terna e fonte: si cambia la riga, non se ne aggiunge una
    assert _put(client, master, k, {"tipo": "npc", "id": nid}, "vita", V.MINIMO).status_code == 200
    righe = client.get("/api/visione?tipo=pg&id=1", headers=master).json()["visioni"]
    assert len(righe) == 3 and {r["campo"] for r in righe} == {"vita", ""}
    # tolta, torna ciò che dicono le altre fonti
    vid = next(r["id"] for r in righe if r["dato"]["tipo"] == "pg")
    assert client.delete(f"/api/visione/{vid}", headers=master).status_code == 204
    assert client.delete(f"/api/visione/{vid}", headers=master).status_code == 404
    with SessionLocal() as db:
        assert _g(db, db.get(Character, KELVIN), db.get(Character, ERIC), "vita") == V.ESATTO


def test_saperlo_da_un_altro_alza_ma_non_abbassa(client, master):
    with SessionLocal() as db:
        nid = _npc(db).id
    k = {"tipo": "pg", "id": KELVIN}
    n = {"tipo": "npc", "id": nid}
    r = _put(client, master, k, n, "statistiche", V.ESATTO, fonte="altri", da={"tipo": "pg", "id": ERIC})
    assert r.status_code == 200, r.text
    assert r.json()["da"]["id"] == ERIC
    assert _put(client, master, k, n, "vita", V.ESISTE, fonte="altri").status_code == 200
    with SessionLocal() as db:
        kk, nn = db.get(Character, KELVIN), db.get(Npc, nid)
        assert _g(db, kk, nn, "statistiche") == V.ESATTO
        assert _g(db, kk, nn, "vita") == V.MINIMO  # la partenza è più alta: vale lei
        fonti = V.spiega(db, kk, nn, "statistiche")["fonti"]
        assert fonti[0]["fonte"] == "altri" and fonti[0]["perche"].startswith("Gliel")
    # chi l'ha detto vale solo per «altri»
    assert _put(client, master, k, n, "vita", 3, da={"tipo": "pg", "id": ERIC}).status_code == 422


def test_le_organizzazioni_guardano_e_i_membri_ereditano(client, master):
    with SessionLocal() as db:
        nid = _npc(db).id
        party = gruppi.gruppo_di(db, db.get(Character, KELVIN))
        pid = party.voce_id
    r = _put(client, master, {"tipo": "organizzazione", "id": pid}, {"tipo": "npc", "id": nid}, "abilita", V.ESATTO)
    assert r.status_code == 200, r.text
    with SessionLocal() as db:
        k, n = db.get(Character, KELVIN), db.get(Npc, nid)
        assert _g(db, k, n, "abilita") == V.ESATTO
        assert "organizzazione" in V.spiega(db, k, n, "abilita")["fonti"][0]["perche"]
        # la riga del PG vince su quella dell'organizzazione
        V.rivela(db, k, n, "abilita", V.ESISTE)
        assert _g(db, k, n, "abilita") == V.ESISTE
        db.rollback()
        # chi esce la perde
        gruppi.togli(db, db.get(Character, KELVIN))
        db.flush()
        assert _g(db, db.get(Character, KELVIN), db.get(Npc, nid), "abilita") == V.NULLA
        db.rollback()


def test_uno_status_nascosto_e_il_master_che_lo_mostra(client, master):
    with SessionLocal() as db:
        e = db.get(Character, ERIC)
        ist = SI.applica(db, e, ST.id_di(db, "Veleno"), visibile=False)
        visibile = SI.applica(db, e, ST.id_di(db, "Veleno"), visibile=True)
        db.commit()
        iid, vid = ist.id, visibile.id
    with SessionLocal() as db:
        k = db.get(Character, KELVIN)
        assert _g(db, k, db.get(SI.StatusIstanza, iid)) == V.NULLA
        assert _g(db, k, db.get(SI.StatusIstanza, vid)) == V.ESATTO
    r = _put(client, master, {"tipo": "pg", "id": KELVIN}, {"tipo": "status", "id": iid}, "", V.ESATTO)
    assert r.status_code == 200, r.text
    assert _put(client, master, {"tipo": "pg", "id": KELVIN}, {"tipo": "status", "id": iid}, "vita", 3).status_code == 422
    with SessionLocal() as db:
        assert _g(db, db.get(Character, KELVIN), db.get(SI.StatusIstanza, iid)) == V.ESATTO
        assert _g(db, db.get(Character, 3), db.get(SI.StatusIstanza, iid)) == V.NULLA  # solo a Kelvin
    # tolto lo status, la sua visione se ne va con lui (CASCADE)
    with SessionLocal() as db:
        db.delete(db.get(SI.StatusIstanza, iid))
        db.commit()
        assert db.scalars(select(Visione).where(Visione.di_status_id == iid)).first() is None


def test_la_partenza_e_una_regola_del_master(client, master):
    voce = next(r for r in client.get("/api/regole", headers=master).json()["regole"]
                if r["chiave"] == regole.PREFISSO_VISIONE + "statistiche")
    assert voce["scala"] == list(regole.GRADI_VISIONE) and voce["valore"] == 0
    assert client.put(f"/api/regole/{voce['chiave']}", json={"valore": 2.5}, headers=master).status_code == 422
    assert client.put(f"/api/regole/{voce['chiave']}", json={"valore": 5}, headers=master).status_code == 422
    assert client.put(f"/api/regole/{voce['chiave']}", json={"valore": 3}, headers=master).status_code == 200
    with SessionLocal() as db:
        assert _g(db, db.get(Character, KELVIN), _npc(db), "statistiche") == V.ESATTO


def test_solo_il_master_e_dati_non_validi(client, master):
    p1 = login(client, "giocatore1")
    assert client.get("/api/visione", headers=p1).status_code == 403
    k, n = {"tipo": "pg", "id": KELVIN}, {"tipo": "pg", "id": ERIC}
    assert _put(client, p1, k, n, "vita", 3).status_code == 403
    assert _put(client, master, k, n, "forza", 3).status_code == 422
    assert _put(client, master, k, n, "vita", 5).status_code == 422
    assert _put(client, master, {"tipo": "pg", "id": 999}, n, "vita", 3).status_code == 404
    assert _put(client, master, k, {"tipo": "npc", "id": 999}, "vita", 3).status_code == 404
    assert client.get("/api/visione?tipo=organizzazione&id=999", headers=master).status_code == 404
