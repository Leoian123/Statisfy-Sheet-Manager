"""Le prove al tavolo del 5 dicembre (reports/Prove al tavolo: «Regole 5 dicembre», «Serata 5 dicembre"; revisione
0102): un test per ogni correzione e per ogni risoluzione TRIZ applicata.

- D416: l'incantesimo improvvisato ha tempo di lancio e ricarica delle regole del suo livello (la ricarica dell'idea).
- D417: il livello di lancio non ha tetto nel database: vale la regola `magia_livello_massimo`.
- D418: costo e ricarica di un incantesimo seguono le regole finché il Master non scrive un valore suo; la scheda
  mostra ciò che si paga.
- D419: ogni cambio di regola lascia la sua traccia; `PUT /api/regole/{chiave}` ritorna solo la regola.
- D420: una rarità aggiunta al catalogo ha la sua regola di crescita.
- D421: la correzione del backlash allinea anche la vita di chi ha lanciato.
- D422: la stima non rifiuta un'abilità che oggi non si può pagare, e dice il backlash.
- D424: il giocatore sale di livello solo con l'EXP; il Master sempre.
- D425: il Master che porta la vita a 0 fa cadere il combattente come il motore.
- Le correzioni (scelte tecniche 5360–5369): il PG tornato in vita, le creature dalla scala, gli MP a chi non ne ha,
  la bozza senza sfere riconosciute, l'attacco base nel registro, i messaggi 422 leggibili.
"""
import logging

from alembic import command
import pytest
from sqlalchemy import inspect, select

from app import abilita as AB
from app import config, rarita, regole, rules, serialize, tempo
from app import portatore_motore as PM
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Abilita, Character, RegolaCambio, UsoAbilita
from migrations.runner import _config, prepara, verifica
from test_backlash import _dardo, _seme
from test_backlash_fasce import _lancia
from test_d401_d405 import VIS_DANNO, _def, _gesto, _rivela
from test_passo7a import cat, crea, sfera
from test_passo7b import dai, npc_id
from test_passo7c import API, start

ANNOTAZIONE = "L'autore (05/12) — da prova al tavolo"
S = "/api/scontri"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _regola(client, master, chiave, valore):
    return _ok(client.put(f"/api/regole/{chiave}", json={"valore": valore}, headers=master))


def _hp(client, master, pid=1) -> float:
    return _ok(client.get(f"/api/characters/{pid}", headers=master))["resources"]["hp"]


# ================================================================ le correzioni

def test_b1_un_pg_tornato_in_vita_non_e_morto(client):
    """Regole B1: «morto» è avere l'esito della morte **e** 0 HP; chi è stato riportato in vita (HP sopra 0) combatte."""
    with SessionLocal() as db:
        c = db.get(Character, 1)
        c.death = {"esito": "morto"}
        db.flush()
        ri = serialize.bearer_input(c)
        assert rules.resource_values(ri).get("hp", 0) > 0 and not PM.morto(c, ri)
        cb, _ = PM.carica(db, c, cid="p1")
        assert cb["vivo"] is True
        db.rollback()


def test_b2_d417_il_livello_massimo_e_la_regola(client, master):
    c = cat(client, master)
    corpo = dict(tipo="incantesimo", sfere=[sfera(c, "Vis")], mech=VIS_DANNO)
    assert client.post("/api/abilita", json={**corpo, "nome": "Cometa", "livello_lancio": 12},
                       headers=master).status_code == 422
    _regola(client, master, "magia_livello_massimo", 12)
    aid = crea(client, master, nome="Cometa", livello_lancio=12, **corpo)["id"]
    with SessionLocal() as db:
        assert db.get(Abilita, aid).livello_lancio == 12
    r = client.post("/api/abilita", json={**corpo, "nome": "Cometa II", "livello_lancio": 13}, headers=master)
    assert r.status_code == 422 and "12" in r.json()["detail"]


def test_b3_le_creature_a_voce_hanno_i_numeri_della_scala(client):
    [cb] = PM.creature_da_righe([{"name": "Lupo", "count": 1, "level": 30, "rarity": "Comune"}])
    dmg = rules.creature(30, "Comune", None)["dmg"]
    assert cb["arma"] == rules.arma_della_scala(dmg)
    assert {k: cb["stat"][k] for k in rules.scala_del_livello(30)["stat_vals"]} == rules.scala_del_livello(30)["stat_vals"]


def test_b6_d425_gli_mp_a_chi_non_ne_ha_e_la_vita_a_zero(client, master):
    sc = start(client, master)
    n1 = sc["state"]["combattenti"]["n1"]
    assert n1["mp_max"] == 0
    r = client.post(f"{S}/{sc['id']}/combattenti/n1", json={"version": sc["version"], "mp": 50}, headers=master)
    assert r.status_code == 422 and "non ha MP" in r.json()["detail"]
    # D425: la vita a 0 senza dire «vivo»: cade come nel motore
    r = _ok(client.post(f"{S}/{sc['id']}/combattenti/n1", json={"version": sc["version"], "hp": 0}, headers=master))
    assert r["state"]["combattenti"]["n1"]["vivo"] is False


def test_b7_imitare_senza_sfere_riconosciute_lo_dice(client, master, p1):
    c = cat(client, master)
    nid = npc_id()
    lancia = crea(client, master, tipo="incantesimo", nome="Ombra lesta", sfere=[sfera(c, "Vis")], mech=VIS_DANNO,
                  livello_lancio=1)["id"]
    iid = dai(client, master, lancia, tipo="npc", pid=nid)["id"]
    from app import visione
    _rivela(1, nid, visione.ESATTO)
    _ok(client.post("/api/gesto", json={"chi": {"tipo": "npc", "id": nid}, "abilita": f"ist:{iid}",
                                        "bersagli": [{"tipo": "pg", "id": 1}], "modo": "applica"}, headers=master))
    [v] = _ok(client.get("/api/improvvisati/visti?pg_id=1", headers=p1))["visti"]
    d = _ok(client.post("/api/improvvisati/bozza", json={"pg_id": 1, "visti": [v["id"]]}, headers=p1))
    assert d["sfere"] == [] and "sfera" in d["avviso"]


def test_serata_b2_l_attacco_base_entra_nel_registro(client, master):
    abs_ = _ok(client.get("/api/gesto/abilita?tipo=pg&id=1", headers=master))["abilita"]
    base = next(a for a in abs_ if not str(a["id"]).startswith("ist:"))
    _ok(client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": 1}, "abilita": base["id"],
                                        "bersagli": [{"tipo": "voce", "nome": "Fantoccio", "hp": 1000}],
                                        "modo": "applica"}, headers=master))
    with SessionLocal() as db:
        u = db.scalars(select(UsoAbilita).order_by(UsoAbilita.id.desc())).first()
        assert u.istanza_id is None and u.pg_id == 1 and u.definizione["gesto"] in ("attacco", "oggetto")
        assert u.sessione is not None
    m = _ok(client.get("/api/calendario/sessioni/15/racconto", headers=master))
    assert any(g["chi"] == "Kelvin" and g["bersagli"] == ["Fantoccio"] for g in m["gesti"])


def test_serata_i_messaggi_422_sono_in_italiano(client, master):
    r = client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": 1}, "abilita": "x", "bersagli": [],
                                        "modo": "boh"}, headers=master)
    assert r.status_code == 422 and "ammessi" in r.text and "Input should be" not in r.text


def test_serata_b1_d424_il_giocatore_sale_solo_con_l_exp(client, master, p1):
    r = client.post("/api/characters/1/level-up", headers=p1)
    assert r.status_code == 403 and "EXP" in r.json()["detail"]
    assert _ok(client.post("/api/characters/1/level-up", headers=master))["level"] >= 2
    assert _ok(client.get("/api/rules"))["level"]["exp_per_level"] == rules.EXP_PER_LIVELLO


# ================================================================ D416: la ricarica dell'idea

def test_d416_l_improvvisato_ha_la_ricarica_del_suo_livello(client, master):
    c = cat(client, master)
    _gesto(client, master, _def(c, nome="Lampo"), modo="applica")
    r = _gesto(client, master, _def(c, nome="Lampo bis"), modo="applica", atteso=422)  # la stessa idea
    assert "ricarica" in r["detail"]
    _gesto(client, master, _def(c, nome="Altro", mech=M(EFF("danno", F("fissa", tipo="Vis", min=11)),
                                                          tiro_colpire=False, mp=0)), modo="applica")  # altra idea
    with SessionLocal() as db:
        tempo.avanza_orologio(db, 6 * rules.spell_cd(3))
        db.commit()
    _gesto(client, master, _def(c, nome="Lampo ter"), modo="applica")


# ================================================================ D418: costo e ricarica dalla regola

def test_d418_costo_e_ricarica_seguono_la_regola_finche_il_master_non_ne_scrive_uno(client, master):
    c = cat(client, master)
    sf = [sfera(c, "Vis")]
    dalla_regola = crea(client, master, tipo="incantesimo", nome="Lampo di regola", sfere=sf, livello_lancio=2,
                        mech=M(EFF("danno", F("fissa", tipo="Vis", min=5)), tiro_colpire=False,
                               mp=rules.spell_cost(2), cooldown={"valore": rules.spell_cd(2), "unita": "turni"}))["id"]
    suo = crea(client, master, tipo="incantesimo", nome="Lampo del Master", sfere=sf, livello_lancio=2,
               mech=M(EFF("danno", F("fissa", tipo="Vis", min=5)), tiro_colpire=False, mp=33, cooldown={"valore": 4, "unita": "turni"}))["id"]
    with SessionLocal() as db:
        a, b = db.get(Abilita, dalla_regola), db.get(Abilita, suo)
        assert (a.costo_dalla_regola, a.ricarica_dalla_regola) == (True, True)
        assert (b.costo_dalla_regola, b.ricarica_dalla_regola) == (False, False)
    _regola(client, master, "magia_costo_coefficiente", 20)
    _regola(client, master, "magia_ricarica_divisore", 1)
    cat_ = {a["id"]: a["mech"] for a in _ok(client.get("/api/abilita", headers=master))["abilita"]}
    da, db_ = cat_[dalla_regola], cat_[suo]  # le regole del DB valgono nella richiesta (il quadro, D410)
    assert da["costi"][0]["valore"] == 20 * 2 * 3 and da["cooldown"]["valore"] == 2
    assert db_["costi"][0]["valore"] == 33 and db_["cooldown"]["valore"] == 4
    # la scheda dice ciò che si paga: Kelvin conosce Vis al grado I, il livello 2 si paga come il livello 1
    dai(client, master, dalla_regola)
    voce = next(x for x in _ok(client.get("/api/characters/1", headers=master))["abilita"]
                if x["abilita_id"] == dalla_regola)
    assert voce["mech"]["costi"][0]["valore"] == 120 and voce["livello_costo"] in (1, 2)
    assert voce["costo_pagato"] == rules.costo_sul_grado(120, rules.fattore_del_costo(2, voce["livello_costo"]))


# ================================================================ D419: la traccia dei cambi

def test_d419_ogni_cambio_di_regola_lascia_la_traccia(client, master, p1):
    out = _regola(client, master, "rapporto_gradi", 2)
    assert set(out) == {"regola"} and out["regola"]["chiave"] == "rapporto_gradi" and out["regola"]["valore"] == 2
    _regola(client, master, "rapporto_gradi", 2)  # lo stesso valore: nessuna traccia nuova
    assert client.get("/api/regole/storia", headers=p1).status_code == 403
    [x] = _ok(client.get("/api/regole/storia", headers=master))["cambi"]
    assert (x["chiave"], x["prima"], x["dopo"], x["sessione"]) == ("rapporto_gradi", 1.6, 2.0, 15)
    assert x["utente_id"] is not None and x["utente"]
    assert _ok(client.get("/api/regole/storia?sessione=14", headers=master))["cambi"] == []
    m = _ok(client.get("/api/calendario/sessioni/15/racconto", headers=master))
    assert [r["chiave"] for r in m["regole"]] == ["rapporto_gradi"]
    assert "regole" not in _ok(client.get("/api/calendario/sessioni/15/racconto", headers=p1))


# ================================================================ D420: la crescita di una rarità nuova

def test_d420_una_rarita_nuova_ha_la_sua_crescita(client, master):
    assert client.put("/api/catalogo/creature/crescita/arcano", json={"valore": 3}, headers=master).status_code == 404
    with SessionLocal() as db:
        rarita.imposta(db, "arcano", {"nome": "Arcano", "ordine": 9, "arma_base_min": 1, "arma_base_max": 2,
                                      "molt_creatura": 1})
        db.commit()
    voce = next(r for r in _ok(client.get("/api/regole", headers=master))["regole"] if r["chiave"] == "crescita_arcano")
    assert voce["valore"] == regole.CRESCITA_NUOVA and voce["nome"].endswith("Arcano")
    _ok(client.put("/api/catalogo/creature/crescita/arcano", json={"valore": 3}, headers=master))
    with SessionLocal() as db:
        assert regole.crescita(db, "arcano") == 3 and regole.tutte_crescite(db)["arcano"] == 3
        assert db.scalar(select(RegolaCambio.chiave).order_by(RegolaCambio.id.desc())) == "crescita_arcano"
    assert _regola(client, master, "crescita_arcano", 4)["regola"]["valore"] == 4


# ================================================================ D421: la correzione allinea la vita

def test_d421_la_correzione_del_backlash_restituisce_o_toglie_la_vita(client, master):
    _seme()
    iid = _dardo(client, master)
    prima = _hp(client, master)
    u = _lancia(client, master, iid, tiro=100)["uso"]  # non avviene
    assert _hp(client, master) == prima
    patch = lambda v: _ok(client.patch(f"{API}/usi/{u['id']}", json={"backlash_avvenuto": v},  # noqa: E731
                                       headers=master))["uso"]["backlash"]
    b = patch(True)
    tolta = prima - _hp(client, master)
    # D442: gli effetti sui bersagli si rifanno da soli; resta da fare solo ciò che il programma non sa rifare
    assert tolta == b["danno_applicato"] and b["correzione"]["vita"] == -tolta
    b = patch(False)
    assert _hp(client, master) == prima and b["correzione"]["vita"] == tolta and b["danno_applicato"] == 0


# ================================================================ D422: la stima non rifiuta

def test_d422_la_stima_vale_anche_senza_mana_e_dice_il_backlash(client, master):
    _seme()
    iid = _dardo(client, master)
    client.patch("/api/characters/1", json={"resources": {"mp": 0}}, headers=master)
    r = _ok(client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": 1}, "abilita": f"ist:{iid}",
                                            "bersagli": [{"tipo": "voce", "nome": "Golem", "hp": 1000}],
                                            "modo": "stima"}, headers=master))
    assert "insufficienti" in r["avviso"] and r["bersagli"]
    assert r["backlash"]["probabilita"] > 0 and r["backlash"]["testo_effetto"]
    # applicarla resta impossibile
    assert client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": 1}, "abilita": f"ist:{iid}",
                                           "bersagli": [{"tipo": "voce", "nome": "Golem", "hp": 1000}],
                                           "modo": "applica"}, headers=master).status_code == 422


# ================================================================ la revisione 0102

@pytest.mark.revisione
def test_revisione_0102_avanti_e_indietro(client, master, caplog):
    _regola(client, master, "rapporto_gradi", 2)
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0101")
    assert "cambi di regola" in caplog.text
    with engine.begin() as conn:
        assert "regola_cambio" not in set(inspect(conn).get_table_names())
        assert "costo_dalla_regola" not in {c["name"] for c in inspect(conn).get_columns("abilita")}
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0101"
    assert verifica(engine) == []
    with SessionLocal() as db:
        dardo = db.scalar(select(Abilita).join(Abilita.voce).where(AB.Voce.nome == "Dardo arcano"))
        assert dardo.costo_dalla_regola and dardo.ricarica_dalla_regola  # il seme, come in un DB nuovo


def test_le_decisioni_sono_scritte(client):
    testo = "".join((config.BACKEND_DIR.parent / "docs" / "migrazione" / f).read_text(encoding="utf-8") for f in ("DECISIONI_GAME_DESIGN.md", "DECISIONI_TECNICHE.md"))
    for d in ("D416", "D417", "D418", "D419", "D420", "D421", "D422", "D423", "D424", "D425"):
        i = testo.index(f"## {d}")
        assert ANNOTAZIONE in testo[i:i + 3000], d
