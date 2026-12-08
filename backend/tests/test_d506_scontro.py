"""D506, lo scontro dopo il tavolo simulato del 7 dicembre (risposte dell'8 dicembre):
- ogni attacco si dichiara «per stordire»: chi arriverebbe a 0 resta vivo a 0 con lo status «Privo di sensi»;
- alla chiusura chi è privo di sensi parte «catturato» e dà EXP come abbattuto; chi fugge non ne dà;
- le fasce della vita sono dati del Master, senza sovrapporsi; il giocatore vede barra e parola, non le cifre;
- l'anteprima dice sempre la probabilità di colpire;
- l'uso di un oggetto costa l'azione e la copia, non Mana; l'effetto può essere un numero fisso;
- l'esponente della rarità è una regola (3: i numeri di oggi), nella scheda «Bilanciamento»."""
import pytest
from sqlalchemy import select

from app import engine as E
from app import fasce_vita as FV
from app import quadro, rarita, regole, rules
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import Rarita
from conftest import dai_abilita, login
from test_oggetti_a import dai, istanze, nuovo
from test_oggetti_b import comportamenti
from test_passo7b import nuova

S = "/api/scontri"
COLPO = M(EFF("danno", F("fissa", tipo="fisico", min=5000)), tipo="skill", mp=0, tiro_colpire=False)
CURA_MANA = {"v": 1, "tipo": "skill", "tiro_colpire": False,
             "costi": [{"risorsa": "MP", "valore": 25}],
             "effetti": [{"bersaglio": {"lato": "alleato"}, "azione": {"op": "cura"},
                          "formula": {"base": "fissa", "min": 5}}]}


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _scontro(client, master, livello=1):
    body = {"pg_ids": [1], "creature": [{"name": "Lupo", "count": 1, "level": livello}], "tiri": {"ini:p1": 20}}
    return _ok(client.post(S, json=body, headers=master))


def _attivo(client, h):
    return _ok(client.get(f"{S}/attivo", headers=h))["scontro"]


def _colpisci(client, master, sc, chiave, stordire):
    return _ok(client.post(f"{S}/{sc['id']}/azione", headers=master, json={
        "version": sc["version"], "attore": "p1", "abilita": chiave, "bersagli": ["n1"], "forza": True,
        "stordire": stordire, "tiri": {"crit:a.0:n1": 100, "blocco:a.0:n1": 100}}))


def _chiudi(client, master, sid):
    v = _attivo(client, master)["version"]
    _ok(client.post(f"{S}/{sid}/chiudi", json={"version": v}, headers=master))


# ---------------------------------------------------------------- per stordire

def test_per_stordire_lascia_privo_di_sensi_e_non_uccide(client, master):
    chiave = dai_abilita(client, master, 1, "Colpo sordo", COLPO)["chiave"]
    sc = _scontro(client, master)
    sc = _colpisci(client, master, sc, chiave, True)
    lupo = sc["state"]["combattenti"]["n1"]
    assert lupo["vivo"] and lupo["hp"] == 0
    assert any(s["nome"] == "Privo di sensi" for s in lupo["status"])
    assert any("privo di sensi" in r["t"] for r in sc["state"]["registro"])


def test_senza_stordire_il_colpo_abbatte(client, master):
    chiave = dai_abilita(client, master, 1, "Colpo sordo", COLPO)["chiave"]
    sc = _scontro(client, master)
    lupo = _colpisci(client, master, sc, chiave, False)["state"]["combattenti"]["n1"]
    assert not lupo["vivo"] and not any(s["nome"] == "Privo di sensi" for s in lupo["status"])


def test_chiusura_catturato_da_exp_come_abbattuto_e_chi_fugge_no(client, master):
    chiave = dai_abilita(client, master, 1, "Colpo sordo", COLPO)["chiave"]
    sc = _scontro(client, master, livello=200)  # più forte del PG (livello 77): dà EXP
    _colpisci(client, master, sc, chiave, True)
    _chiudi(client, master, sc["id"])
    pv = _ok(client.get(f"{S}/{sc['id']}/ricompense", headers=master))
    lupo = pv["nemici"][0]
    assert lupo["esito"] == "catturato" and lupo["contato"] and not lupo["sconfitto"]
    exp_catturato = pv["exp"][0]["pct"]
    assert exp_catturato > 0
    # «Privo di sensi» finisce con lo scontro (termina_con_scontro)
    with SessionLocal() as db:
        from app.models import StatusIstanza, Voce
        nomi = [db.get(Voce, r.status_id).nome for r in db.scalars(select(StatusIstanza))]
    assert "Privo di sensi" not in nomi
    # il Master lo cambia: fuggito = 0 EXP
    out = _ok(client.post(f"{S}/{sc['id']}/ricompense", headers=master,
                          json={"nemici": [{"cid": "n1", "esito": "fuggito"}]}))
    assert out["exp"][0]["pct"] == 0


def test_arreso_vale_come_abbattuto(client, master):
    sc = _scontro(client, master, livello=200)
    _chiudi(client, master, sc["id"])
    pv = _ok(client.get(f"{S}/{sc['id']}/ricompense", headers=master))
    assert pv["nemici"][0]["esito"] is None and not pv["nemici"][0]["contato"]  # ancora in piedi
    out = _ok(client.post(f"{S}/{sc['id']}/ricompense", headers=master,
                          json={"nemici": [{"cid": "n1", "esito": "arreso"}]}))
    assert out["exp"][0]["pct"] > 0
    _ok(client.post(f"{S}/{sc['id']}/ricompense", headers=master, json={"nemici": [{"cid": "n1", "esito": "x"}]}),
        422)


# ---------------------------------------------------------------- le fasce della vita

def test_le_fasce_sono_dati_e_non_si_sovrappongono(client, master, p1):
    f = _ok(client.get("/api/fasce-vita", headers=master))["fasce"]
    assert [(x["nome"], x["soglia"]) for x in f] == [("Illeso", 100), ("Ferito", 50), ("Gravemente ferito", 0)]
    _ok(client.get("/api/fasce-vita", headers=p1), 403)
    for male in ([{"nome": "A", "soglia": 100}, {"nome": "B", "soglia": 100}, {"nome": "C", "soglia": 0}],
                 [{"nome": "A", "soglia": 100}, {"nome": "B", "soglia": 40}],
                 [{"nome": "A", "soglia": 90}, {"nome": "B", "soglia": 0}],
                 [{"nome": "A", "soglia": 100}, {"nome": "B", "soglia": 120}, {"nome": "C", "soglia": 0}]):
        _ok(client.put("/api/fasce-vita", json={"fasce": male}, headers=master), 422)
    nuove = [{"nome": "Illeso", "soglia": 100}, {"nome": "Graffiato", "soglia": 75}, {"nome": "Ferito", "soglia": 40},
             {"nome": "Grave", "soglia": 0}]
    f = _ok(client.put("/api/fasce-vita", json={"fasce": list(reversed(nuove))}, headers=master))["fasce"]
    assert [(x["nome"], x["soglia"]) for x in f] == [(x["nome"], x["soglia"]) for x in nuove]
    with SessionLocal() as db:
        fasce = FV.per_motore(db)
    assert [E.stato_vita(h, 100, fasce) for h in (100, 80, 75, 50, 40, 1, 0)] == [
        "Illeso", "Graffiato", "Ferito", "Ferito", "Grave", "Grave", "A terra"]
    assert [E.vita_a_occhio(h, 100, fasce) for h in (100, 80, 50, 10, 0)] == [100, 88, 58, 20, 0]


def test_il_giocatore_vede_barra_e_parola_non_le_cifre(client, master):
    _scontro(client, master)
    p1 = login(client, "giocatore1")
    lupo = _attivo(client, p1)["state"]["combattenti"]["n1"]
    assert lupo["hp"] is None and lupo["stato_vita"] == "Illeso" and lupo["vita_pct"] == 100


def test_le_parole_di_partenza_sono_quelle_di_d371():
    assert [E.stato_vita(h, 100) for h in (100, 80, 51, 50, 1, 0)] == [
        "Illeso", "Ferito", "Ferito", "Gravemente ferito", "Gravemente ferito", "A terra"]


# ---------------------------------------------------------------- la probabilità di colpire

def test_l_anteprima_dice_sempre_la_probabilita(client, master):
    sc = _scontro(client, master)
    p1 = login(client, "giocatore1")
    pv = _ok(client.post(f"{S}/{sc['id']}/anteprima", headers=p1,
                         json={"attore": "p1", "abilita": "Attacco", "bersagli": ["n1"]}))
    assert "n1" in pv["colpire"]
    st = sc["state"]["combattenti"]
    atteso = rules.soglia_colpire(st["p1"]["stat"]["precisione"], st["n1"]["stat"]["evasione"])
    assert pv["colpire"]["n1"] == pytest.approx(atteso, abs=1)
    assert rules.regola("colpire_minimo") <= pv["colpire"]["n1"] <= rules.regola("colpire_massimo")


# ---------------------------------------------------------------- gli oggetti

def _pozione(client, master, **uso):
    cura = nuova(client, master, "attiva", "Cura della pozione", mech=CURA_MANA)
    oid = nuovo(client, master, nome="Pozione rossa", impilabile=True)["id"]
    r = comportamenti(client, master, oid, uso={"abilita_id": cura, "consuma": True, **uso})
    return oid, next(o for o in r["oggetti"] if o["id"] == oid)["uso"]


def test_l_oggetto_costa_l_azione_e_la_copia_non_mana(client, master):
    oid, uso = _pozione(client, master)
    assert uso["costo"] is False and uso["valore"] is None
    iid = dai(client, master, oid, "pg", 1, 2)["ids"][0]
    sc = _scontro(client, master)
    p1 = sc["state"]["combattenti"]["p1"]
    ab = next(a for a in p1["abilita"] if a["id"] == f"ogg:{iid}")
    assert ab["oggetto"] and ab["costi"] == []
    mp_prima = p1["mp"]
    sc = _ok(client.post(f"{S}/{sc['id']}/azione", headers=master, json={
        "version": sc["version"], "attore": "p1", "abilita": f"ogg:{iid}", "bersagli": ["p1"]}))
    p1 = sc["state"]["combattenti"]["p1"]
    assert p1["mp"] == mp_prima and p1["azioni"]["principale"] == 0
    assert next(x for x in istanze(client, master, "pg", 1) if x["id"] == iid)["quantita"] == 1


def test_l_uso_che_dice_il_costo_lo_paga(client, master):
    oid, uso = _pozione(client, master, costo=True)
    assert uso["costo"] is True
    iid = dai(client, master, oid, "pg", 1)["ids"][0]
    sc = _scontro(client, master)
    ab = next(a for a in sc["state"]["combattenti"]["p1"]["abilita"] if a["id"] == f"ogg:{iid}")
    assert ab["costi"] and ab["costi"][0]["valore"] == 25


def test_l_effetto_fisso_dell_oggetto(client, master):
    oid, uso = _pozione(client, master, valore=80)
    assert uso["valore"] == 80
    iid = dai(client, master, oid, "pg", 1)["ids"][0]
    sc = _scontro(client, master)
    pv = _ok(client.post(f"{S}/{sc['id']}/anteprima", headers=master,
                         json={"attore": "p1", "abilita": f"ogg:{iid}", "bersagli": ["p1"]}))
    assert any("80" in p for p in pv["passi"]), pv["passi"]
    comportamenti(client, master, oid, atteso=422, uso={"abilita_id": uso["abilita_id"], "valore": -1})


def test_effetti_fissi_anche_nei_figli():
    from app.oggetti import effetti_fissi
    effs = [{"azione": {"op": "danno"}, "formula": {"base": "dadi", "dadi": "2d6", "tipo": "fisico"},
             "scaling": [{"x": 1}], "figli": [{"azione": {"op": "cura"}}]},
            {"azione": {"op": "sposta"}}]
    out = effetti_fissi(effs, 80)
    assert out[0]["formula"] == {"tipo": "fisico", "base": "fissa", "min": 80, "max": 80} and out[0]["scaling"] == []
    assert out[0]["figli"][0]["formula"]["min"] == 80
    assert "formula" not in out[1]


# ---------------------------------------------------------------- l'esponente della rarità

def test_l_esponente_della_rarita(client, master):
    with SessionLocal() as db:
        oggi = [r.molt_creatura for r in db.scalars(select(Rarita).order_by(Rarita.ordine, Rarita.id))]
        assert oggi == [float(i ** 3) for i in range(1, len(oggi) + 1)]  # 3: i numeri di oggi
        assert regole.valore(db, regole.ESPONENTE_RARITA) == 3
    r = _ok(client.get("/api/regole", headers=master))["regole"]
    bil = {x["chiave"] for x in r if x["gruppo"] == "bilanciamento"}
    assert {"esponente_rarita", "colpire_minimo", "colpire_massimo", "exp_fuggiti_fattore"} <= bil
    assert "stato_grave_sotto" not in {x["chiave"] for x in r}
    with SessionLocal() as db, quadro.con(db):
        prima = rules.creature(5, "raro")
    _ok(client.put("/api/regole/esponente_rarita", json={"valore": 2}, headers=master))
    with SessionLocal() as db:
        assert [r.molt_creatura for r in db.scalars(select(Rarita).order_by(Rarita.ordine, Rarita.id))][:3] == [1, 4, 9]
        with quadro.con(db):
            dopo = rules.creature(5, "raro")
    assert dopo != prima
    _ok(client.put("/api/regole/esponente_rarita", json={"valore": 3}, headers=master))
    with SessionLocal() as db:
        assert rarita.applica_esponente(db, 3) == 0  # già i numeri di oggi
        with quadro.con(db):
            assert rules.creature(5, "raro") == prima


def test_chi_fugge_non_da_exp_di_partenza():
    assert regole.EXP["exp_fuggiti_fattore"] == 0
