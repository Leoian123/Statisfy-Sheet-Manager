"""Le risposte dell'autore del 5 dicembre, blocco 1: le regole (reports/Risposte del 5 dicembre.md; D428–D445,
revisione 0103). Un test per ogni punto.

- D428: l'ereditarietà dei gradi in ogni albero; D429: il nodo della specializzazione va via con lei;
- D430: i nemici fuggiti danno una parte dell'EXP; D431: il level up tiene l'avanzo e riempie le risorse;
- D432: una regola cambiata a metà scontro vale subito; D433: il tempo di lancio è una canalizzazione;
- D434: chi combatte prende il bottino; D435: il Mana di PNG ed esemplari dal livello;
- D436: il tetto dello scarto sul danno fisso; D437: il frazionamento del grado;
- D438: il Master corregge il livello di un improvvisato; D439: la reazione improvvisata con una concessione;
- D440: il visto nasconde le sfere ignote, chi è a terra non ne riceve; D441: il pet a 0 HP è a terra;
- D442: la correzione del backlash rifà gli effetti sui bersagli, la ricarica dell'idea scorre con il tempo vissuto;
- D443: l'intensità di partenza; D444: la presenza.
"""
import json
import logging
import random

import pytest
from alembic import command
from sqlalchemy import inspect, select

from app import calcolo, config, improvvisati, regole, risorse, rules, sessioni, tempo
from app import engine as E
from app import portatore_motore as PM
from app import tipi_danno as TD
from app import uso as USO
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Character, CreaturaIstanza, Npc, PgAbilita, UsoAbilita
from conftest import con_bonus_exp, login
from migrations.runner import _config, prepara, verifica
from test_backlash import _dardo, _seme
from test_d344_d350 import lega, specie
from test_d401_d405 import _def, _gesto
from test_d406_d409 import _abbatti, _aria, _chiudi, _scontro, _specie
from test_engine import ab as eab, base_state
from test_missioni import KELVIN
from test_passo7a import cat, crea, sfera
from test_passo7b import conosciute, dai, imposta, nuova
from test_passo7c import API, DARDO, conoscenza, start

ANNOTAZIONE = "L'autore (05/12)"
S = "/api/scontri"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _regola(client, master, chiave, valore):
    return _ok(client.put(f"/api/regole/{chiave}", json={"valore": valore}, headers=master))


def _passiva_con_flag(client, master, nome, flag, pid=1) -> int:
    aid = nuova(client, master, "passiva", nome, flags=[flag])
    dai(client, master, aid, pid=pid)
    return aid


# ================================================================ D428: l'ereditarietà dei gradi

def test_d428_un_nodo_prende_in_prestito_il_grado_degli_antenati_padroneggiati(client, master):
    spada = nuova(client, master, "skill", "Spada")
    iaido = nuova(client, master, "skill", "Spada: Iaido", deriva_da_id=spada)
    scherma = nuova(client, master, "skill", "Spada: Scherma", deriva_da_id=spada)
    s = dai(client, master, spada, grado=10)["id"]
    i = dai(client, master, iaido, grado=1)["id"]
    c = dai(client, master, scherma, grado=10)["id"]
    with SessionLocal() as db:
        pg, r = db.get(Character, 1), db.get(PgAbilita, s)
        assert USO.paradigma(db, pg, r, [i])["grado"] == 10   # Spada X + Iaido I → X (il prestito)
        assert USO.paradigma(db, pg, r, [c])["grado"] == 20   # Spada X + Scherma X → XX
    imposta(client, master, i, grado=10)
    with SessionLocal() as db:
        pg, r = db.get(Character, 1), db.get(PgAbilita, s)
        # due rami fratelli a X non si sommano fra loro: ognuno somma la madre (XX)
        assert USO.paradigma(db, pg, r, [i, c])["grado"] == 20


# ================================================================ D429: il nodo della specializzazione

def test_d429_togliendo_la_specializzazione_il_nodo_va_via(client, master):
    vis = conoscenza(client, master, "Vis")
    v = dai(client, master, vis, grado=10)["id"]
    r = _ok(client.post(f"{API}/istanze/{v}/specializzazioni", json={"nuova": {"nome": "Vis: Flusso", "tipo": "skill"}},
                        headers=master), 201)
    assert any(a["nome"] == "Vis: Flusso" for a in conosciute(client, master))
    _ok(client.delete(f"{API}/particolarita/{r['id']}", headers=master))
    assert not any(a["nome"] == "Vis: Flusso" for a in conosciute(client, master))
    assert any(a["id"] == v for a in conosciute(client, master))  # la sfera resta, con il suo grado


# ================================================================ D430: i fuggiti

def test_d430_un_nemico_fuggito_da_una_parte_dell_exp(client, master, p2):
    reg = {k.removeprefix("exp_"): float(x) for k, x in regole.EXP.items()}
    assert rules.exp_gain(1, 1, reg, fuggito=True)["pct"] == 0                       # D506: chi fugge non dà EXP
    assert rules.exp_gain(1, 1, {**reg, "fuggiti_fattore": 0.5}, fuggito=True)["pct"] == 1  # D430: metà di 2%
    assert rules.exp_gain(1, 1, {**reg, "fuggiti_fattore": 0.25}, fuggito=True)["pct"] == 0.5
    aria = _aria(client, p2)
    sc = _scontro(client, master, [aria], {"creatura_id": _specie(client, master, "Topo gigante")},
                  {"creatura_id": _specie(client, master, "Lupo di prateria")})
    nem = {c["nome"]: c["id"] for c in sc["state"]["combattenti"].values() if c["lato"] == "nemici"}
    _abbatti(client, master, sc["id"], nem["Topo gigante"])
    v = _ok(client.get(f"{S}/attivo", headers=master))["scontro"]["version"]
    _ok(client.post(f"{S}/{sc['id']}/combattenti/{nem['Lupo di prateria']}/esce", json={"version": v}, headers=master))
    _chiudi(client, master, sc["id"])
    pv = _ok(client.get(f"{S}/{sc['id']}/ricompense", headers=master))
    assert {n["nome"]: (n["contato"], n["fuggito"]) for n in pv["nemici"]} == {
        "Topo gigante": (True, False), "Lupo di prateria": (True, True)}
    lv = {n["nome"]: n["livello"] for n in pv["nemici"]}
    atteso = rules.exp_gain(1, lv["Topo gigante"])["pct"] + rules.exp_gain(1, lv["Lupo di prateria"])["pct"] * reg["fuggiti_fattore"]
    assert [r["pct"] for r in pv["exp"]] == [con_bonus_exp(aria, atteso)] and any("(fuggito)" in x for x in pv["exp"][0]["parti"])
    # il Master dice a mano chi è fuggito: il lupo conta intero
    r = _ok(client.post(f"{S}/{sc['id']}/ricompense", headers=master, json={"nemici": [
        {"cid": nem["Topo gigante"]}, {"cid": nem["Lupo di prateria"], "fuggito": False}]}))
    pieno = rules.exp_gain(1, lv["Topo gigante"])["pct"] + rules.exp_gain(1, lv["Lupo di prateria"])["pct"]
    assert [x["pct"] for x in r["exp"]] == [con_bonus_exp(aria, pieno)]


# ================================================================ D431: il level up

def test_d431_il_level_up_tiene_l_avanzo_ricontestualizzato_e_riempie_le_risorse(client, master):
    assert rules.gain_exp(3, 90, 30) == {"level": 4, "exp_pct": 20, "ups": 1}
    assert rules.gain_exp(9, 90, 30) == {"level": 10, "exp_pct": 10, "ups": 1}   # dal 10 ogni guadagno vale metà
    assert rules.gain_exp(3, 50, 260) == {"level": 6, "exp_pct": 10, "ups": 3}
    _ok(client.patch("/api/characters/1", json={"resources": {"hp": 1, "mp": 0}}, headers=master))
    with SessionLocal() as db:
        c = db.get(Character, 1)
        livello = c.level
        c.exp_pct = 130.0
        db.commit()
    out = _ok(client.post("/api/characters/1/level-up", headers=master))
    assert out["level"] == livello + 1 and out["exp_pct"] == 30
    with SessionLocal() as db:
        from app import serialize
        mx = rules.resource_maxes(serialize.rules_input(db.get(Character, 1)))
    assert out["resources"]["hp"] == mx["hp"] and out["resources"]["mp"] == mx["mp"]


# ================================================================ D432: la regola cambiata a metà scontro

def test_d432_una_regola_cambiata_vale_subito_per_chi_e_gia_in_campo(client, master):
    sc = _ok(client.post(S, json={"pg_ids": [1], "creature": [{"name": "Ratto", "count": 1, "level": 5}],
                                  "tiri": {"ini:p1": 20}}, headers=master))
    prima = sc["state"]["combattenti"]["n1"]["arma"]
    _regola(client, master, "creatura_danno_base", 500)
    _ok(client.post(f"{S}/{sc['id']}/fine-turno", json={"version": sc["version"]}, headers=master))
    with SessionLocal() as db:
        from app.models import Scontro
        n1 = db.get(Scontro, sc["id"]).state["combattenti"]["n1"]
    assert n1["arma"] != prima and n1["arma"][0] > prima[0]
    attacco = next(a for a in n1["abilita"] if a.get("nome") == "Attacco")
    assert attacco["mech"]["effetti"][0]["formula"]["min"] == n1["arma"][0]


# ================================================================ D433: il tempo di lancio

def _attesa_lancio(s):
    return [w for w in s["in_attesa"] if w.get("lancio")]


def _turno_di(s, cid):
    while E.current(s)["id"] != cid:
        E.next_turn(s, random.Random(1))


def test_d433_un_tempo_di_lancio_sopra_un_turno_e_una_canalizzazione():
    s = base_state([eab("Saetta", M(EFF("danno", F("fissa", tipo="Vis", min=10)), tiro_colpire=False))])
    hp = s["combattenti"]["n1"]["hp"]
    out = E.act(s, {"attore": "p1", "abilita": "Saetta", "bersagli": ["n1"],
                    "uso": {"grado": 5, "efficacia": 5, "tempo_lancio": 3}}, random.Random(1))
    assert out["esito"] == "ok" and s["combattenti"]["n1"]["hp"] == hp
    [w] = _attesa_lancio(s)
    assert (w["turni"], w["tempo_lancio"], w["interrompibile"]) == (2, 3, True)
    E.next_turn(s, random.Random(1))
    _turno_di(s, "p1")                                      # secondo turno: impegnato
    assert s["combattenti"]["p1"]["azioni"]["principale"] == 0 and s["combattenti"]["n1"]["hp"] == hp
    E.next_turn(s, random.Random(1))
    _turno_di(s, "p1")                                      # terzo turno: l'effetto arriva alla sua fine
    assert s["combattenti"]["n1"]["hp"] == hp
    E.next_turn(s, random.Random(1))
    assert s["combattenti"]["n1"]["hp"] < hp and not _attesa_lancio(s)
    assert any("completa Saetta" in r["t"] for r in s["registro"])


def test_d433_si_interrompe_fuori_dagli_scontri_e_informazione_e_i_modificatori_lo_cambiano():
    s = base_state([eab("Saetta", M(EFF("danno", F("fissa", tipo="Vis", min=10)), tiro_colpire=False))])
    hp = s["combattenti"]["n1"]["hp"]
    E.act(s, {"attore": "p1", "abilita": "Saetta", "bersagli": ["n1"], "uso": {"grado": 5, "tempo_lancio": 2}},
          random.Random(1))
    assert E.interrompi_lancio(s, "p1") == ["Saetta"]
    for _ in range(8):
        E.next_turn(s, random.Random(1))
    assert s["combattenti"]["n1"]["hp"] == hp and not _attesa_lancio(s)
    assert any("interrotto" in r["t"] for r in s["registro"])
    # fuori da uno scontro strutturato il tempo di lancio è un'informazione: l'effetto arriva subito
    s = base_state([eab("Saetta", M(EFF("danno", F("fissa", tipo="Vis", min=10)), tiro_colpire=False))])
    s.pop("strutturato")
    E.act(s, {"attore": "p1", "abilita": "Saetta", "bersagli": ["n1"], "uso": {"grado": 5, "tempo_lancio": 3}},
          random.Random(1))
    assert s["combattenti"]["n1"]["hp"] < hp and not _attesa_lancio(s)
    # un modificatore del tempo di lancio (una passiva «lancio istantaneo»: imposta 1)
    mods = [{"bersaglio_tipo": calcolo.TEMPO_LANCIO, "tipo": "imposta", "valore": 1, "effetto": calcolo.PERMANENTE,
             "ordine": ["", 1], "origine": {"nome": "Lancio istantaneo"}}]
    assert calcolo.tempo_di_lancio(3, mods)["turni"] == 1


def test_d433_il_paradigma_dice_il_tempo_di_lancio_e_il_master_interrompe(client, master):
    did = crea(client, master, tipo="incantesimo", nome="Saetta lenta", mech=DARDO, sfere=[sfera(cat(client, master), "Vis")],
               livello_lancio=7)["id"]
    iid = dai(client, master, did)["id"]
    with SessionLocal() as db:
        par = USO.paradigma(db, db.get(Character, 1), db.get(PgAbilita, iid))
    assert par["tempo_lancio"] == rules.cast_turns(7, False) == 3 and USO.per_azione(par)["tempo_lancio"] == 3
    sc = start(client, master)
    r = _ok(client.post(f"{S}/{sc['id']}/azione", json={"version": sc["version"], "attore": "p1", "abilita": f"ist:{iid}",
                                                         "bersagli": ["n1"], "forza": True,
                                                         "tiri": {f"backlash:ist:{iid}": 100}}, headers=master))
    [w] = [w for w in r["state"]["in_attesa"] if w.get("lancio")]
    assert w["turni"] == 2
    r = _ok(client.post(f"{S}/{sc['id']}/combattenti/p1", json={"version": r["version"], "interrompi": True},
                        headers=master))
    assert any("interrotto" in x["t"] for x in r["state"]["registro"])
    _ok(client.post(f"{S}/{sc['id']}/combattenti/p1", json={"version": r["version"], "interrompi": True},
                    headers=master), 409)


# ================================================================ D435: il Mana di PNG ed esemplari

def test_d435_il_mana_di_png_ed_esemplari_viene_dal_livello(client, master):
    sid = specie(client, master)
    with SessionLocal() as db:
        mp = risorse.per_codice(db, "MP")
        stat = rules.regola("creazione_valore_base") + 4 * rules.regola("livello_aumento_automatico")
        atteso = (50 + stat * 10) * rules.rarity_info(rules.rarity_for_level(5))["creature_mult"]
        assert risorse.massimo_della_scala(db, mp, 5) == atteso
        npc = Npc(name="Strega", level=5)
        db.add(npc)
        db.flush()
        from app import serialize
        assert rules.resource_maxes(serialize.bearer_input(npc))["mp"] == atteso
        # un esemplare: dal livello con la rarità della specie, salvo un massimo scritto sulla sua riga
        e = CreaturaIstanza(creatura_id=sid, livello=5)
        db.add(e)
        db.flush()
        mana = next(r for r in risorse.dell_esemplare(db, e) if r["codice"] == "MP")
        assert mana["max"]["base"] == risorse.massimo_della_scala(db, mp, 5, e.creatura.rarita)
        risorse.scrivi_esemplare(db, e, {mp["id"]: 10}, {mp["id"]: 40})
        assert next(r for r in risorse.dell_esemplare(db, e) if r["codice"] == "MP")["max"]["base"] == 40
        db.rollback()


# ================================================================ D436: lo scarto sul danno fisso

def test_d436_lo_scarto_ferma_anche_il_danno_fisso():
    s = base_state([eab("Saetta", M(EFF("danno", F("fissa", tipo="Vis", min=10)), tiro_colpire=False))])
    pieno = E.preview(s, {"attore": "p1", "abilita": "Saetta", "bersagli": ["n1"], "uso": {"grado": 5}})
    ridotto = E.preview(s, {"attore": "p1", "abilita": "Saetta", "bersagli": ["n1"],
                            "uso": {"grado": 5, "scarto_fattore": 0.4}})
    assert ridotto["stima"]["n1"]["danno"][0] == pytest.approx(pieno["stima"]["n1"]["danno"][0] * 0.4)
    minimo = E.preview(s, {"attore": "p1", "abilita": "Saetta", "bersagli": ["n1"],
                           "uso": {"grado": 5, "scarto_fattore": 0.01}})
    assert minimo["stima"]["n1"]["danno"][0] == pytest.approx(pieno["stima"]["n1"]["danno"][0] / 10)  # 10 → 1


# ================================================================ D437: il frazionamento

def test_d437_il_frazionamento_e_una_capacita_concessa(client, master):
    vis = conoscenza(client, master, "Vis")
    dai(client, master, vis, grado=8)
    did = crea(client, master, tipo="incantesimo", nome="Saetta fine", mech=DARDO, sfere=[sfera(cat(client, master), "Vis")],
               livello_lancio=3)["id"]
    iid = dai(client, master, did)["id"]
    with SessionLocal() as db:
        pg, r = db.get(Character, 1), db.get(PgAbilita, iid)
        with pytest.raises(USO.UsoNonValido, match="frazionarlo"):
            USO.paradigma(db, pg, r, grado_lancio=3)
    _passiva_con_flag(client, master, "Mano leggera", "frazionamento")
    with SessionLocal() as db:
        pg, r = db.get(Character, 1), db.get(PgAbilita, iid)
        par = USO.paradigma(db, pg, r, grado_lancio=3)
        assert list(par["sfere"].values()) == [3] and any("Frazionamento" in n for n in par["note"])
        assert list(USO.paradigma(db, pg, r)["sfere"].values()) == [8]
        cb, _ = PM.carica(db, pg, cid="p1")
        assert cb.get("frazionamento") is True


# ================================================================ D438: il livello dell'improvvisato corretto

def test_d438_il_master_corregge_il_livello_di_un_improvvisato(client, master):
    _seme()
    c = cat(client, master)
    vis = dai(client, master, conoscenza(client, master, "Vis"), grado=3)["id"]
    out = _gesto(client, master, _def(c, livello=3), modo="applica")
    with SessionLocal() as db:
        u = db.scalar(select(UsoAbilita).where(UsoAbilita.istanza_id.is_(None), UsoAbilita.pg_id == 1)
                      .order_by(UsoAbilita.id.desc()))
        uid, prima = u.id, dict(u.backlash or {})
    assert out and not prima.get("ingressi", {}).get("pezzi", {}).get("scarto")
    u = _ok(client.patch(f"{API}/usi/{uid}", json={"livello_lancio": 7}, headers=master))["uso"]
    assert u["livello_lancio"] == 7 and u["overcast"] is True and u["definizione"]["livello_lancio"] == 7
    with SessionLocal() as db:
        b = db.get(UsoAbilita, uid).backlash
        assert b["ingressi"]["pezzi"]["scarto"] == 4 and b["ingressi"]["pezzi"]["richiesto"] == 7
        assert b["tiro"] == prima.get("tiro")  # lo stesso tiro
    # solo per un improvvisato
    did = crea(client, master, tipo="incantesimo", nome="Saetta corta", mech=DARDO, sfere=[sfera(c, "Vis")],
               livello_lancio=2)["id"]
    iid = dai(client, master, did)["id"]
    assert vis
    r = client.post("/api/characters/1/abilita", json={"istanza_id": iid, "bersaglio": {"tipo": "voce", "nome": "G"}},
                    headers=master)
    _ok(client.patch(f"{API}/usi/{r.json()['uso']['id']}", json={"livello_lancio": 2}, headers=master), 422)


# ================================================================ D439: la reazione improvvisata

def test_d439_improvvisare_una_reazione_chiede_una_concessione(client, master):
    s = base_state()
    n1 = s["combattenti"]["n1"]
    assert not any(x.get("improvvisata") for x in E.reaction_candidates(s, n1, ["p1"]))
    s["combattenti"]["p1"]["reazione_improvvisata"] = True
    assert any(x.get("improvvisata") and x["id"] == "p1" for x in E.reaction_candidates(s, n1, ["p1"]))
    with SessionLocal() as db:
        cb, _ = PM.carica(db, db.get(Character, 1), cid="p1")
        assert "reazione_improvvisata" not in cb
    _passiva_con_flag(client, master, "Riflessi arcani", "reazione_improvvisata")
    with SessionLocal() as db:
        cb, _ = PM.carica(db, db.get(Character, 1), cid="p1")
        assert cb["reazione_improvvisata"] is True


# ================================================================ D440: il visto

def test_d440_le_sfere_ignote_restano_nascoste_e_chi_e_a_terra_non_vede(client, master):
    c = cat(client, master)
    vis, ignis = sfera(c, "Vis"), sfera(c, "Ignis")
    m = {"tipo": "incantesimo", "etichette": [TD.rif_voce(vis)],
         "effetti": [{"azione": {"op": "danno"}, "formula": {"base": "fissa", "min": 5, "tipo": TD.rif_voce(vis)}},
                     {"azione": {"op": "danno"}, "formula": {"base": "fissa", "min": 5, "tipo": TD.rif_voce(ignis)}}]}
    vista = improvvisati._mech_vista(m, [vis, ignis], [ignis])
    assert TD.rif_voce(vis) not in json.dumps(vista) and TD.rif_voce(ignis) in json.dumps(vista)
    ab = {"nome": "Doppio lampo", "mech": m, "sfere_ids": [vis, ignis]}
    with SessionLocal() as db:
        cb1, _ = PM.carica(db, db.get(Character, 1), cid="p1")
        cb2, _ = PM.carica(db, db.get(Character, 2), cid="p2")
        cb1["vivo"], cb1["hp"] = False, 0
        stato = {"combattenti": {"p1": cb1, "p2": cb2}}
        assert improvvisati.registra_lancio(db, stato, "p2", ab, ["p1", "p2"]) == []
        cb1["vivo"], cb1["hp"] = True, 10
        assert len(improvvisati.registra_lancio(db, stato, "p2", ab, ["p1", "p2"])) == 1
        db.rollback()


# ================================================================ D441: il pet a 0 HP

@pytest.mark.usefixtures("senza_maledizioni")
def test_d441_un_pet_a_zero_hp_e_a_terra_e_una_cura_lo_rialza(client, master):
    zanna = lega(client, master, pg=KELVIN, specie_id=specie(client, master), nome="Zanna")["id"]
    tiri = {"ini:p1": 20, "ini:p2": 1, "ini:n1": 1}
    sc = _ok(client.post(S, json={"pg_ids": [KELVIN], "creature": [{"name": "Lupo", "count": 1, "level": 30}],
                                  "tiri": tiri}, headers=master))
    sc = _ok(client.post(f"{S}/{sc['id']}/pet/chiama", json={"version": sc["version"], "padrone": "p1",
                                                              "esemplare_id": zanna}, headers=master))
    cid = f"f{zanna}"
    sc = _ok(client.post(f"{S}/{sc['id']}/combattenti/{cid}", json={"version": sc["version"], "hp": 0},
                         headers=master))
    assert sc["state"]["combattenti"][cid]["vivo"] is False
    with SessionLocal() as db:
        assert db.get(CreaturaIstanza, zanna).viva is True and not PM.morto(db.get(CreaturaIstanza, zanna))
    sc = _ok(client.post(f"{S}/{sc['id']}/combattenti/{cid}", json={"version": sc["version"], "hp": 10},
                         headers=master))
    sc = _ok(client.post(f"{S}/{sc['id']}/fine-turno", json={"version": sc["version"]}, headers=master))
    assert sc["state"]["combattenti"][cid]["vivo"] is True


# ================================================================ D442: la correzione e la ricarica dell'idea

def test_d442_la_correzione_del_backlash_rifa_gli_effetti_sui_bersagli(client, master):
    _seme()
    iid = _dardo(client, master)  # gravità 13: moderato, va a segno a metà
    _regola(client, master, "magia_lancio_divisore", 10)  # un turno: l'effetto arriva subito
    sc = start(client, master)
    hp0 = sc["state"]["combattenti"]["n1"]["hp"]
    r = _ok(client.post(f"{S}/{sc['id']}/azione", json={
        "version": sc["version"], "attore": "p1", "abilita": f"ist:{iid}", "bersagli": ["n1"], "forza": True,
        "tiri": {f"backlash:ist:{iid}": 100, "danno:a.0:n1": 10, "crit:a.0:n1": 100}}, headers=master))
    danno = hp0 - r["state"]["combattenti"]["n1"]["hp"]
    assert danno > 0
    with SessionLocal() as db:
        u = db.scalar(select(UsoAbilita).where(UsoAbilita.istanza_id == iid).order_by(UsoAbilita.id.desc()))
        assert [x["vita"] for x in u.backlash["bersagli_vita"]] == [-danno]
        uid, eid = u.id, r["state"]["combattenti"]["n1"]["creatura_id"]
    b = _ok(client.patch(f"{API}/usi/{uid}", json={"backlash_avvenuto": True}, headers=master))["uso"]["backlash"]
    assert b["correzione"]["lancio"] == 0.5 and b["correzione"]["bersagli"][0]["vita"] == pytest.approx(danno / 2)
    assert "bersagli_vita" not in b
    b = _ok(client.patch(f"{API}/usi/{uid}", json={"backlash_avvenuto": False}, headers=master))["uso"]["backlash"]
    assert b["correzione"]["bersagli"][0]["vita"] == pytest.approx(-danno / 2)
    with SessionLocal() as db:
        cb, _ = PM.carica(db, db.get(CreaturaIstanza, eid), cid="x", pezzi=PM.FUORI)
        assert cb["hp"] == pytest.approx(hp0 - danno)


def test_d442_la_ricarica_dell_idea_scorre_con_ogni_tempo_vissuto(client, master):
    c = cat(client, master)
    _gesto(client, master, _def(c, livello=3), modo="applica")
    with SessionLocal() as db:
        pg = db.get(Character, 1)
        u = db.scalar(select(UsoAbilita).where(UsoAbilita.istanza_id.is_(None), UsoAbilita.pg_id == 1)
                      .order_by(UsoAbilita.id.desc()))
        d = dict(u.definizione)
        _, resto, _ = USO.ricarica_improvvisata(db, pg, d)
        assert resto > 0
        turno = risorse.contesto_turno(db)
        tempo.avanza_tempo(db, [pg], resto * rules.turno_secondi(), turno)  # l'orologio non si muove
        assert USO.ricarica_improvvisata(db, pg, d)[1] == 0
        db.rollback()


# ================================================================ D443: l'intensità di partenza

def test_d443_una_protezione_senza_intensita_vale_uno(client, master):
    with SessionLocal() as db:
        assert regole.valore(db, regole.INTENSITA_PARTENZA) == 1
    rows = [{"bersaglio_tipo": "rischio_backlash", "tipo": "somma", "valore": None, "fattore_intensita": -1}]
    aid = nuova(client, master, "passiva", "Guardia arcana", modificatori=rows)
    dai(client, master, aid)
    with SessionLocal() as db:
        from app import modificatori as MOD
        mods = [m for m in calcolo.per_rischio_backlash(MOD.del_portatore(db, db.get(Character, 1)))
                if (m.get("origine") or {}).get("nome") == "Guardia arcana"]
        assert [m["valore"] for m in mods] == [-1] and not mods[0].get("tace")


# ================================================================ D444: la presenza

def test_d444_nessuno_al_tavolo_e_il_pg_nuovo_entra_fra_i_presenti(client, master, p2):
    C = "/api/calendario"
    n = _ok(client.get("/api/campaign", headers=master))["session"]
    _ok(client.put(f"{C}/sessioni/{n}/presenti", json={"pg_ids": [1]}, headers=master))
    aria = _aria(client, p2)
    with SessionLocal() as db:
        assert sessioni.presenza(db) == [1, aria]
    _ok(client.put(f"{C}/sessioni/{n}/presenti", json={"pg_ids": []}, headers=master))
    with SessionLocal() as db:
        assert sessioni.presenza(db) == [] and sessioni.presenti(db) == [] and not sessioni.e_presente(db, 1)
    # «tutti» in uno scontro: nessuno al tavolo, nessun PG
    r = client.post(S, json={"tutti": True, "creature": [{"name": "Bandito", "level": 1}]}, headers=master)
    assert r.status_code == 422 and "almeno un personaggio" in r.json()["detail"]
    # la sessione dopo eredita «nessuno»; null toglie la dichiarazione
    _ok(client.post("/api/campaign/session", headers=master))
    with SessionLocal() as db:
        assert sessioni.presenza(db) == []
    _ok(client.put(f"{C}/sessioni/{n + 1}/presenti", json={"pg_ids": None}, headers=master))
    with SessionLocal() as db:
        assert sessioni.presenza(db) is None and sessioni.e_presente(db, 1)


# ================================================================ la revisione e le decisioni

@pytest.mark.revisione
def test_revisione_0103_avanti_e_indietro(client, master, caplog):
    with SessionLocal() as db:
        from app.models import SessioneTavolo
        r = db.scalar(select(SessioneTavolo).order_by(SessioneTavolo.numero.desc()))
        db.add(__import__("app.models", fromlist=["SessionePresenza"]).SessionePresenza(sessione_id=r.id, pg_id=1))
        r.presenza_dichiarata = True
        db.commit()
    engine.dispose()
    with caplog.at_level(logging.INFO, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0102")
    with engine.begin() as conn:
        assert "presenza_dichiarata" not in {c["name"] for c in inspect(conn).get_columns("sessione_tavolo")}
        assert not any("tempo_lancio" in str(c.get("sqltext")) for c in inspect(conn).get_check_constraints("modificatore"))
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0102"
    assert verifica(engine) == []
    with SessionLocal() as db:
        assert sessioni.presenza(db) == [1]  # la presenza scritta prima resta dichiarata
        # D506 (revisione 0121, rieseguita da `prepara`): chi fugge non dà EXP
        assert regole.valore(db, "exp_fuggiti_fattore") == 0.0


def test_le_decisioni_sono_scritte(client):
    testo = "".join((config.BACKEND_DIR.parent / "docs" / "migrazione" / f).read_text(encoding="utf-8") for f in ("DECISIONI_GAME_DESIGN.md", "DECISIONI_TECNICHE.md"))
    for n in range(428, 446):
        i = testo.index(f"## D{n} ")
        assert ANNOTAZIONE in testo[i:i + 4000], n
