"""Ciò che `docs/migrazione/DA_RIVEDERE.md` lasciava da provare e che nessun altro test guardava (giro dell'11/12; gli
esiti, una riga per voce, in `docs/migrazione/archivio/DA_RIVEDERE_2026-12-11_esiti.md`)."""
import pytest

from app import catalogo_json
from app import engine as E
from app import tipi_danno as TD
from app.db import SessionLocal
from conftest import login
from test_d127_d130 import _ctx, _scontro_spine
from test_d234_d237 import _incontro, _live
from test_risposte_05_12 import _passiva_con_flag
from test_scontri import start
from test_status_istanze import addosso, chiudi, dai, fine_turno, scheda

pytestmark = pytest.mark.usefixtures("senza_maledizioni")


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _contesto(client, h, flag) -> dict:
    return next(x for x in _ok(client.get("/api/tempo/contesti", headers=h))["contesti"] if x[flag])


def _risorsa(client, h, codice, pid=1) -> dict:
    return next(r for r in scheda(client, h, pid)["risorse"] if r["codice"] == codice)


def _rettifica(client, h, rid, valore):
    return _ok(client.post("/api/rettifiche", json={"portatore": {"tipo": "pg", "id": 1}, "risorsa_id": rid,
                                                    "valore": valore}, headers=h))


# ---------------------------------------------------------------- lo scontro e la scheda

def test_lo_scontro_vede_la_rettifica_fatta_a_scontro_aperto(client, master):
    sc = start(client, master, (1,))
    sp = _risorsa(client, master, "SP")
    _rettifica(client, master, sp["id"], 3)
    sc = fine_turno(client, master, sc)
    # la rigenerazione del turno parte dal valore rettificato: lontano da quello di prima
    assert sc["state"]["combattenti"]["p1"]["sp"] == _risorsa(client, master, "SP")["value"] < sp["value"] / 2


def test_l_incontro_chiuso_a_scontro_aperto_non_da_l_exp_due_volte(client, master):
    eid = _incontro(client, master)
    _live(client, master, eid, "start")
    sc = _ok(client.post("/api/scontri", json={"encounter_id": eid, "pg_ids": [1]}, headers=master))
    _ok(client.post(f"/api/forge/encounters/{eid}/close", json={"mode": "intera"}, headers=master))
    livello = scheda(client, master)["level"]
    sc = chiudi(client, master, sc)
    r = _ok(client.post(f"/api/scontri/{sc['id']}/ricompense", json={}, headers=master))
    assert r["exp"] == [] and scheda(client, master)["level"] == livello


def test_il_danno_riflesso_conta_nei_totali(client):
    s, a, b = _scontro_spine()
    ctx = _ctx(s)
    E.deal(ctx, a, b, 100, TD.PURO, can_crit=False)
    assert ctx.totals["a"]["danno"] == 30 and ctx.totals["b"]["danno"] == 100


# ---------------------------------------------------------------- il tempo e i contesti

def test_senza_il_contesto_del_riposo_il_riposo_si_ferma_e_lo_dice(client, master):
    _ok(client.post(f"/api/catalogo/contesti/{_contesto(client, master, 'riposo')['id']}/archivia", headers=master))
    r = client.post("/api/forge/party/rest", json={"char_ids": [1]}, headers=master)
    assert r.status_code == 409 and "contesto per il riposo" in r.json()["detail"]


def test_senza_il_contesto_del_turno_la_fine_turno_non_tocca_gli_status(client, master):
    _ok(client.post(f"/api/catalogo/contesti/{_contesto(client, master, 'turno_scontro')['id']}/archivia", headers=master))
    dai(client, master, "Veleno", durata_s=60, valore=1)
    _ok(client.post("/api/characters/1/combat/end-turn", headers=master))
    assert addosso(client, master)[0][2] == 60


def test_una_risorsa_nuova_si_rigenera_nel_riposo_solo_con_una_sua_regola(client, master):
    r = _ok(client.post("/api/catalogo/risorse", json={"codice": "FUR", "nome": "Furia", "max": {"base": 100}},
                        headers=master), 201)
    fid = r["id"]
    _ok(client.put(f"/api/catalogo/risorse/{fid}/personaggi/1", json={}, headers=master))
    _rettifica(client, master, fid, 5)

    def riposa():
        _ok(client.post("/api/forge/party/rest", json={"char_ids": [1], "secondi": 3600}, headers=master))
        return _risorsa(client, master, "FUR")["value"]
    assert riposa() == 5
    ctx = _contesto(client, master, "riposo")["id"]
    _ok(client.put(f"/api/catalogo/risorse/{fid}/rigenerazioni/{ctx}", json={"base": 7, "ogni_secondi": 3600}, headers=master))
    assert riposa() == 12


# ---------------------------------------------------------------- le risposte dell'11/12 (D531) e i problemi trovati

def test_nello_scontro_il_turno_lo_passa_lo_scontro_e_la_morte_la_segna_il_master(client, master):
    p1 = login(client, "giocatore1")
    assert client.post("/api/characters/1/death", json={}, headers=p1).status_code == 403
    _ok(client.post("/api/characters/1/combat/end-turn", headers=p1))
    start(client, master, (1,))
    assert client.post("/api/characters/1/combat/end-turn", headers=p1).status_code == 409
    assert client.post("/api/characters/1/combat/reset", headers=p1).status_code == 409  # D532
    _ok(client.post("/api/characters/1/combat/reset", headers=master))
    _ok(client.post("/api/characters/1/combat/end-turn", headers=master))
    # D532: una capacità concessa (l'ubiquità) toglie il limite
    _passiva_con_flag(client, master, "Ubiquità", "ubiquita")
    assert scheda(client, p1)["ubiquita"] is True
    _ok(client.post("/api/characters/1/combat/end-turn", headers=p1))
    _ok(client.post("/api/characters/1/combat/reset", headers=p1))
    # chi nello scontro non c'è fa passare il suo turno come sempre
    _ok(client.post("/api/characters/2/combat/end-turn", headers=login(client, "giocatore2")))


def test_l_import_rifiuta_due_voci_madri_l_una_dell_altra(client, master):
    def voce(nome, madre):
        return {"tipo": "status", "nome": nome, "dati": {"polarita": "neutro", "parent_id": {"tipo": "status", "nome": madre}}}
    with SessionLocal() as db:
        r = catalogo_json.importa(db, {"formato": catalogo_json.FORMATO, "versione": catalogo_json.VERSIONE,
                                       "voci": [voce("Giro A", "Giro B"), voce("Giro B", "Giro A")]}, applica=True)
        assert not r["applicato"] and any("derivare da se stessa" in e for e in r["errori"]), r["errori"]
        r = catalogo_json.importa(db, {"formato": catalogo_json.FORMATO, "versione": catalogo_json.VERSIONE,
                                       "voci": [{**voce("Giro A", "x"), "dati": {"polarita": "neutro"}}, voce("Giro B", "Giro A")]})
        assert r["errori"] == []
