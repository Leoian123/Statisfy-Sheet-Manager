"""D395 (revisione 0097): il Mana si paga sul grado; la fascia decide che cosa fa l'incantesimo (va, ridotto, fallisce)
e porta i suoi effetti minimi (malus, danno a chi lancia, a terra) come dati dello status; il tipo di modificatore
`tetto`, per ultimo; la protezione toglie l'intensità con cui è concessa; la correzione del Master sistema lo status
della fascia; le reazioni tirano il backlash."""
import logging
import random

from alembic import command
import pytest
from sqlalchemy import inspect, select

from app import backlash as BL
from app import calcolo, config, regole, rules, status_istanze as SI
from app import engine as E
from app.db import SessionLocal, engine
from app.mech_templates import TEMPLATES
from app.models import Character, Modificatore, StatusIstanza, VoceFlag
from migrations.runner import _config, prepara, verifica
from test_backlash import _dardo, _regola, _seme
from test_engine import ab, base_state
from test_forge import kelvin_id
from test_passo7a import cat, crea, sfera
from test_passo7b import dai
from test_passo7c import API, DARDO, conoscenza
from test_passo9 import dai as dai_titolo
from test_passo9 import titolo
from test_sfere_dei import preview, sfere_di

TPL = {t["cat"]: t["mech"] for t in TEMPLATES}


def _lancia(client, h, iid, tiro=None, danno=None) -> dict:
    tiri = {**({f"backlash:ist:{iid}": tiro} if tiro is not None else {}),
            **({"danno:a.0:bersaglio": danno, "crit:a.0:bersaglio": 100} if danno is not None else {})}
    r = client.post("/api/characters/1/abilita", json={"istanza_id": iid, "bersaglio": {"tipo": "voce", "nome": "Golem"},
                                                       **({"tiri": tiri} if tiri else {})}, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def _hp(r: dict) -> float:
    return r["character"]["resources"]["hp"]


def _fasce_addosso(ids) -> list[int]:
    with SessionLocal() as db:
        return list(db.scalars(select(StatusIstanza.status_id).where(
            StatusIstanza.pg_id == 1, StatusIstanza.status_id.in_(ids["fasce"].values())).order_by(StatusIstanza.id)))


# ---------------------------------------------------------------- il tetto (D17, D395)

def test_il_tetto_vale_per_ultimo_e_vince_il_piu_basso():
    mods = [{"tipo": "tetto", "valore": 40, "origine": {"nome": "Largo"}},
            {"tipo": "imposta", "valore": 20, "origine": {"nome": "Base"}},
            {"tipo": "somma", "valore": 5, "origine": {"nome": "Più"}},
            {"tipo": "aumenta", "valore": 100, "origine": {"nome": "Doppio"}},
            {"tipo": "tetto", "valore": 30, "origine": {"nome": "Stretto"}}]
    es = calcolo.calcola(10, mods)
    # (20 + 5) × 2 = 50, poi il tetto più basso
    assert (es["prima_del_tetto"], es["valore"], calcolo.nome_di(es["tetto"])) == (50, 30, "Stretto")
    assert [m["motivo"] for m in es["scartati"]] == ["vale il tetto più basso: Stretto"]
    # sotto il tetto il valore non cambia; il testo lo dice
    assert calcolo.calcola(10, mods[2:3] + mods[4:])["valore"] == 15
    assert calcolo.testo_effetto({"tipo": "tetto", "valore": 0}) == "≤ 0"
    # uno status con più stack non moltiplica un tetto
    assert calcolo.da_status([{"tipo": "tetto", "valore": 3}], nome="x", status_id=1, stack=4)[0]["valore"] == 3


def test_apoteosi_con_il_tetto_rende_il_backlash_impossibile(client, master):
    ids = _seme()
    R = regole.backlash_di({})
    pezzi = rules.backlash_fattori([{"s": "Vis"}], 3, {"Vis": 1}, None, R)  # scarto 2
    mods = [{"tipo": "tetto", "valore": 0, "origine": {"nome": "Apoteosi"}},
            {"tipo": "somma", "valore": 3, "origine": {"nome": "Concentrazione spezzata"}}]
    b = rules.backlash_esito(pezzi, R, mods, rischio=30)
    # D394 lasciava 3 punti con «imposta 0»: con il tetto, qualunque fattore ci sia, 0
    assert (b["punti"], b["probabilita"]) == (0, 0)
    assert b["fattori"][-1] == {"tipo": "modificatore", "label": "Apoteosi (tetto 0)", "v": -8}
    # al lancio, con lo status addosso e «Concentrazione spezzata»
    iid = _dardo(client, master)
    with SessionLocal() as db:
        for s in (ids["apoteosi"], ids["situazionali"]["Concentrazione spezzata"]):
            SI.applica_con_regole(db, db.get(Character, 1), s)
        db.commit()
    b = _lancia(client, master, iid, tiro=1)["uso"]["backlash"]
    assert (b["punti"], b["probabilita"], b["avvenuto"]) == (0, 0, False)


def test_il_tetto_si_scrive_da_un_editor_su_ogni_bersaglio(client, master):
    st = client.post("/api/status", json={"nome": "Mano ferma", "polarita": "buono", "modificatori": [
        {"bersaglio_tipo": "derivata", "derivata": "critico", "tipo": "tetto", "valore": 10}]}, headers=master)
    assert st.status_code == 201, st.text
    [r] = next(s for s in client.get("/api/status", headers=master).json()["status"] if s["nome"] == "Mano ferma")["modificatori"]
    assert (r["tipo"], r["valore"], r["testo"]) == ("tetto", 10, "Prob. critico ≤ 10")


# ---------------------------------------------------------------- la protezione per l'intensità (D395)

def test_una_riga_senza_valore_prende_l_intensita_per_il_suo_fattore():
    righe = [{"tipo": "somma", "valore": None, "fattore_intensita": -1}, {"tipo": "somma", "valore": None}]
    assert [m["valore"] for m in calcolo.da_status(righe, nome="x", status_id=1, valore=3)] == [-3, 3]


def test_la_protezione_toglie_l_intensita_con_cui_e_concessa(client, master):
    ids = _seme()
    with SessionLocal() as db:
        [m] = db.scalars(select(Modificatore).where(Modificatore.voce_id == ids["protezione"])).all()
        assert (m.tipo, m.valore, m.fattore_intensita) == ("somma", None, -1)
    iid = _dardo(client, master)  # scarto 3
    t = titolo(client, master, "Sigillo", concessioni=[{"oggetto_id": ids["protezione"], "vincolata": True,
                                                        "parametri": {"valore": 2}}])
    dai_titolo(client, master, kelvin_id(client, master), t["id"])
    b = _lancia(client, master, iid, tiro=100)["uso"]["backlash"]
    assert (b["punti"], b["probabilita"]) == (1, 10)  # concessa con intensità 2: −2
    assert {"tipo": "modificatore", "label": "Protezione dal backlash", "v": -2} in b["fattori"]
    with SessionLocal() as db:
        testo = BL.fonti(db)
    assert next(f for f in testo if f["id"] == ids["protezione"])["testo"] == "Rischio di backlash −valore"
    # un fattore si scrive solo su una riga senza valore
    r = client.patch(f"/api/abilita/{ids['protezione']}", json={"modificatori": [
        {"bersaglio_tipo": "rischio_backlash", "tipo": "somma", "valore": -1, "fattore_intensita": -2}]}, headers=master)
    assert r.status_code == 422


# ---------------------------------------------------------------- il Mana sul grado (D395)

def _bomba(client, master) -> int:
    """La bomba termobarica: Vis + Spatium + Ignis, livello richiesto 7, combinazione (840 MP); Kelvin al Grado I in
    ogni sfera."""
    c = cat(client, master)
    did = crea(client, master, tipo="incantesimo", nome="Bomba termobarica",
               mech={**DARDO, "costi": [{"risorsa": "MP", "valore": rules.spell_cost(7, True), "per": "lancio"}]},
               sfere=[sfera(c, k) for k in ("Vis", "Spatium", "Ignis")], livello_lancio=7)["id"]
    iid = dai(client, master, did, grado=1)["id"]
    for k in ("Vis", "Spatium", "Ignis"):
        dai(client, master, conoscenza(client, master, k), grado=1)
    return iid


def test_la_bomba_termobarica_di_un_grado_i_costa_sul_grado(client, master):
    assert rules.livello_del_costo(7, [1, 1, 1]) == 1
    assert rules.costo_sul_grado(840, rules.fattore_del_costo(7, 1)) == rules.spell_cost(1, True) == 30
    assert rules.fattore_del_costo(7, 7) == 1 and rules.livello_del_costo(None, [1]) is None
    iid = _bomba(client, master)
    body = {"istanza_id": iid, "bersaglio": {"tipo": "voce", "nome": "Golem"}}
    pv = client.post("/api/characters/1/abilita/anteprima", json=body, headers=master).json()
    assert (pv["costo_valore"], pv["paradigma"]["livello_costo"], pv["paradigma"]["livello_lancio"]) == (30, 1, 7)
    prima = client.get("/api/characters/1", headers=master).json()["resources"]["mp"]
    r = _lancia(client, master, iid, tiro=100)
    assert r["character"]["resources"]["mp"] == prima - 30
    assert any(e.startswith("Mana sul grado: si paga come al livello 1, non al 7 richiesto") for e in r["eventi"])
    # il backlash resta sul livello richiesto: scarto 6
    assert r["uso"]["backlash"]["scarto"] == 6 and r["uso"]["livello_lancio"] == 7


def test_la_forgia_mostra_il_mana_che_il_pg_pagherebbe(client, master):
    kid = kelvin_id(client, master)
    d = sfere_di("Vis", "Spatium", "Ignis", charId=kid, combo=True, level=7)
    c = preview(client, master, "spells", d)["computed"]
    assert c["cost"] == 840
    assert c["costo_grado"] == {"livello": 1, "valore": 30}  # Kelvin non ha studiato le sfere: grado 0, minimo 1
    assert preview(client, master, "spells", sfere_di("Vis", combo=True, level=7))["computed"]["costo_grado"] is None


# ---------------------------------------------------------------- la fascia decide l'incantesimo (D395)

def test_ogni_fascia_ha_i_suoi_effetti_come_dati(client, master):
    ids = _seme()
    with SessionLocal() as db:
        R = BL.regole_di(db)
        effetti = {f["chiave"]: f["effetto"] for f in R["fasce"]}
        malus = {k: [(m.bersaglio_tipo, m.derivata, m.tipo, m.valore) for m in db.scalars(
            select(Modificatore).where(Modificatore.voce_id == sid))] for k, sid in ids["fasce"].items()}
    assert effetti == {"minore": {"lancio": 1, "danno": 0, "a_terra": False},
                       "moderato": {"lancio": 0.5, "danno": 1, "a_terra": False},
                       "maggiore": {"lancio": 0, "danno": 2, "a_terra": False},
                       "grave": {"lancio": 0, "danno": 3, "a_terra": False},
                       "catastrofico": {"lancio": 0, "danno": 0, "a_terra": True}}
    assert malus == {"minore": [("derivata", "precisione", "aumenta", -5)],
                     "moderato": [("derivata", "precisione", "aumenta", -10)],
                     "maggiore": [("derivata", "precisione", "aumenta", -15)],
                     "grave": [("derivata", "precisione", "aumenta", -20)], "catastrofico": []}
    # il Master cambia il dato: il moderato non riduce più e fa il triplo del danno
    with SessionLocal() as db:
        db.get(VoceFlag, (ids["fasce"]["moderato"], "backlash_moderato")).valore = {"lancio": 1, "danno": 3}
        db.commit()
        assert next(f for f in BL.regole_di(db)["fasce"] if f["chiave"] == "moderato")["effetto"] == \
            {"lancio": 1, "danno": 3, "a_terra": False}
    # i valori fuori dall'intervallo si fermano ai bordi; un flag senza valore è lo status e basta
    assert rules.effetto_fascia({"lancio": 7, "danno": -2}) == {"lancio": 1, "danno": 0, "a_terra": False}
    assert rules.effetto_fascia(None) == rules.FASCIA_SENZA_EFFETTO


def test_moderato_va_ridotto_e_ferisce_chi_lancia(client, master):
    ids = _seme()
    iid = _dardo(client, master)  # gravità 13: moderato
    prima = client.get("/api/characters/1", headers=master).json()["resources"]["hp"]
    r = _lancia(client, master, iid, tiro=1, danno=10)
    assert "Golem subisce 5 danni Vis." in r["eventi"]
    assert _hp(r) == prima - 13
    assert r["uso"]["backlash"]["effetto"] == {"lancio": 0.5, "danno": 1, "a_terra": False, "danno_valore": 13}
    assert r["uso"]["backlash"]["fascia_applicata"] == ids["fasce"]["moderato"]
    prec = next(d for d in r["character"]["derived"] if d["key"] == "precisione")
    assert {"nome": "Backlash moderato", "effetto": "−10%"}.items() <= prec["modificatori"]["applicati"][0].items()


def test_minore_va_a_segno_maggiore_fallisce_catastrofico_va_a_terra(client, master):
    ids = _seme()
    iid = _dardo(client, master)  # gravità 13
    _regola("backlash_fascia_minore_max", 13)
    prima = client.get("/api/characters/1", headers=master).json()["resources"]["hp"]
    r = _lancia(client, master, iid, tiro=1, danno=10)
    assert "Golem subisce 10 danni Vis." in r["eventi"] and _hp(r) == prima
    _regola("backlash_fascia_minore_max", 5)
    _regola("backlash_fascia_moderato_max", 10)  # 13: maggiore
    r = _lancia(client, master, iid, tiro=1, danno=10)
    assert "Saetta Arcana fallisce: nessun effetto." in r["eventi"]
    assert not any(e.startswith("Golem subisce") for e in r["eventi"]) and _hp(r) == prima - 26
    for k in ("maggiore", "grave"):
        _regola(f"backlash_fascia_{k}_max", 11)  # 13: catastrofico
    r = _lancia(client, master, iid, tiro=1, danno=10)
    assert r["uso"]["backlash"]["fascia"] == ids["fasce"]["catastrofico"] and _hp(r) == 0
    assert any("Il backlash travolge Kelvin" in e for e in r["eventi"])


def test_la_forgia_stima_anche_che_cosa_fa_la_fascia(client, master):
    _seme()
    kid = kelvin_id(client, master)
    b = preview(client, master, "spells", sfere_di("Tempus", "Ignis", charId=kid))["computed"]["backlash"]
    assert b["effetto"]["lancio"] in (0, 0.5, 1) and b["effetto"]["danno_valore"] == b["gravita"] * b["effetto"]["danno"]


# ---------------------------------------------------------------- la correzione del Master (D395, supera la 5115)

def test_la_correzione_del_master_mette_e_toglie_lo_status_della_fascia(client, master):
    ids = _seme()
    iid = _dardo(client, master)
    u = _lancia(client, master, iid, tiro=100)["uso"]  # 30%: non avviene
    assert _fasce_addosso(ids) == []
    patch = lambda body: client.patch(f"{API}/usi/{u['id']}", json=body, headers=master).json()["uso"]["backlash"]
    b = patch({"backlash_avvenuto": True})
    assert _fasce_addosso(ids) == [ids["fasce"]["moderato"]] and b["fascia_applicata"] == ids["fasce"]["moderato"]
    with SessionLocal() as db:
        st = db.scalars(select(StatusIstanza).where(StatusIstanza.status_id == ids["fasce"]["moderato"])).one()
        assert (st.veicolo, st.origine_pg_abilita_id, st.durata_s) == ("abilita", iid, 86400)
    assert patch({"backlash_avvenuto": True})["fascia_applicata"] == ids["fasce"]["moderato"]  # nessun doppione
    assert len(_fasce_addosso(ids)) == 1
    b = patch({"backlash_avvenuto": False})
    assert _fasce_addosso(ids) == [] and b["fascia_applicata"] is None
    patch({"backlash_avvenuto": None})
    assert _fasce_addosso(ids) == []


def test_togliere_l_overcast_cambia_la_fascia_addosso(client, master):
    ids = _seme()
    iid = _dardo(client, master)
    with SessionLocal() as db:  # 2 punti che non sono lo scarto
        for _ in range(2):
            SI.applica_con_regole(db, db.get(Character, 1), ids["situazionali"]["Fatica magica"])
        db.commit()
    _regola("backlash_fascia_minore_max", 12)
    u = _lancia(client, master, iid, tiro=10)["uso"]  # 50%, gravità 15: moderato
    assert _fasce_addosso(ids) == [ids["fasce"]["moderato"]]
    b = client.patch(f"{API}/usi/{u['id']}", json={"overcast": False}, headers=master).json()["uso"]["backlash"]
    # senza lo scarto: 20%, lo stesso tiro (10) dice ancora sì, gravità 12: minore al posto del moderato
    assert (b["probabilita"], b["avvenuto"], b["gravita"]) == (20, True, 12)
    assert _fasce_addosso(ids) == [ids["fasce"]["minore"]]
    # rimesso l'overcast, torna il moderato; tolto il backlash, nessuna fascia
    client.patch(f"{API}/usi/{u['id']}", json={"overcast": True}, headers=master)
    assert _fasce_addosso(ids) == [ids["fasce"]["moderato"]]
    client.patch(f"{API}/usi/{u['id']}", json={"overcast": False, "backlash_avvenuto": False}, headers=master)
    assert _fasce_addosso(ids) == []


# ---------------------------------------------------------------- le reazioni (D395)

def test_una_reazione_tira_il_backlash_e_la_fascia_la_fa_fallire():
    R = regole.backlash_di({})
    R["fasce"] = [{**f, "status_id": None, "effetto": {"lancio": 0, "danno": 1}} for f in R["fasce"]]
    uso = {"grado": 1, "efficacia": 1, "backlash": {
        "pezzi": {"fattori": [{"tipo": "scarto", "label": "Scarto 5", "v": 5}], "richiesto": 5, "grado": 0, "scarto": 5},
        "regole": R, "rischio": 0}}
    s = base_state([ab("Dardo", TPL[1], 1)], enemy_abilities=[ab("Deflettore", TPL[11])])
    s["combattenti"]["n1"]["mp"] = s["combattenti"]["n1"]["mp_max"] = 500
    out = E.act(s, {"attore": "p1", "abilita": "Dardo", "bersagli": ["n2"]}, random.Random(3))
    res = E.react(s, out["finestra"]["id"], {"attore": "n1", "abilita": "Deflettore", "uso": uso}, random.Random(1),
                  tiri={"danno:a.0:n2": 20, "backlash:Deflettore": 1})
    b = E.backlash_di(res, "n1")
    assert (b["probabilita"], b["avvenuto"], b["gravita"]) == (50, True, 15)
    # il deflettore fallisce: il dardo arriva su Lupo B; chi ha reagito subisce la gravità
    assert any(e["t"] == "Deflettore fallisce: nessun effetto." for e in res["eventi"])
    assert s["combattenti"]["n2"]["hp"] < 1000 and s["combattenti"]["n1"]["hp"] == 1000 - 15


# ---------------------------------------------------------------- la revisione

@pytest.mark.revisione
def test_revisione_0097_avanti_e_indietro(client, master, caplog):
    ids = _seme()
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0096")
    assert "«tetto» tornano «imposta»" in caplog.text and "fattore dell'intensità" in caplog.text
    with engine.begin() as conn:
        assert "fattore_intensita" not in {c["name"] for c in inspect(conn).get_columns("modificatore")}
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0096"
    assert verifica(engine) == []
    with SessionLocal() as db:
        [a] = db.scalars(select(Modificatore).where(Modificatore.voce_id == ids["apoteosi"])).all()
        [p] = db.scalars(select(Modificatore).where(Modificatore.voce_id == ids["protezione"])).all()
        assert (a.tipo, a.valore) == ("tetto", 0) and (p.valore, p.fattore_intensita) == (None, -1)
    assert _seme() == ids  # idempotente
