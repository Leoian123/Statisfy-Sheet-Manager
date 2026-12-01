"""D127 (nessun danno senza tipo), D128 (il danno riflesso ha un tipo), D129 (la quota del legame conserva il tipo del
colpo), D130 (l'esecuzione non è un danno). docs/migrazione/archivio/D127_D130.md."""
import random

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import select

from app import engine as E
from app import mech as MECH
from app import config, status, tipi_danno as TD
from app import dati_comportamento as DC
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M, TEMPLATES
from app.models import Status
from conftest import status_seed
from migrations.runner import _config, prepara, verifica

PASSIVA_VUOTA = {"v": 1, "tipo": "passiva"}


def revisione(quale: str):
    return ScriptDirectory.from_config(_config()).get_revision(quale).module


def _passiva(flags, valore, dati=None, nome="P"):
    return {"nome": nome, "mech": PASSIVA_VUOTA, "comportamenti": {"flags": flags, "valore": valore, "dati": dati or {}}}


def _stato(*combattenti):
    return E.new_state(list(combattenti), status=status_seed())


def _ctx(s):
    return E.Ctx(s, None, random.Random(0))


def _ignis(s) -> str:
    return TD.risolvi(E.tipi_danno(s), "Ignis")


def crea_abilita(client, master, atteso=201, **corpo) -> dict:
    r = client.post("/api/abilita", json=corpo, headers=master)
    assert r.status_code == atteso, r.text
    return r.json()


def crea_status(client, master, atteso=201, **corpo) -> dict:
    r = client.post("/api/status", json={"polarita": "cattivo", **corpo}, headers=master)
    assert r.status_code == atteso, r.text
    return r.json()


def _sid(nome):
    with SessionLocal() as db:
        return status.id_di(db, nome)


# ================================================================ D127 — nessun danno senza tipo

def _aura(tipo) -> float:
    """«Aura bruciante»: 10 danni a turno di tipo `tipo` a chi la porta, che resiste al fuoco al 50%. Quanto perde."""
    s = _stato(E.combatant("a", "A", "alleati", 1000))
    s["combattenti"]["a"]["resistenze"] = {"Ignis": 50}
    tipo = _ignis(s) if tipo == "Ignis" else tipo
    s["combattenti"]["a"]["abilita"].append(_passiva(["tick_danno"], 10, {"tick_danno": [tipo]}, "Aura bruciante"))
    E.start_turn(_ctx(s), s["combattenti"]["a"])
    return 1000 - s["combattenti"]["a"]["hp"]


def test_a_burning_aura_is_reduced_by_fire_resistance_and_a_pure_one_is_not():
    """Il test di D127: 10 danni da fuoco a turno su chi resiste al fuoco → ridotti; stessa aura «puro» → pieni."""
    assert _aura("Ignis") == 5
    assert _aura(TD.PURO) == 10


def test_a_tick_without_type_does_not_act_and_the_master_reads_why():
    """Niente più «puro» quando il tipo manca: una passiva senza il suo dato non scatta (come D121)."""
    s = _stato(E.combatant("a", "A", "alleati", 1000))
    s["combattenti"]["a"]["abilita"].append(_passiva(["tick_danno"], 10, {}))
    E.start_turn(_ctx(s), s["combattenti"]["a"])
    assert s["combattenti"]["a"]["hp"] == 1000
    assert any("non ha un tipo di danno" in r["t"] and r.get("per") == "master" for r in s["registro"])


def test_a_status_instance_without_its_own_type_takes_the_one_of_its_definition():
    """Un'istanza che non scrive un tipo (un tratto, uno status dato a mano) ha quello che la definizione dichiara:
    Veleno fa danno da Veleno, non più danno puro. Uno status che non ne dichiara uno non scatta."""
    s = _stato(E.combatant("a", "A", "alleati", 1000))
    a = s["combattenti"]["a"]
    veleno = E.add_status(_ctx(s), a, a, "Veleno", valore=10, turni=3)
    veleno["stat"] = ""  # come un'istanza salvata senza tipo
    a["abilita"].append(_passiva(["resistenza"], 50, {"resistenza": [TD.rif_voce(veleno["status_id"])]}))
    E.start_turn(_ctx(s), a)
    assert a["hp"] == 995  # la resistenza al Veleno vale: il danno è da Veleno
    a["status"] = [{**veleno, "status_id": None, "stat": "", "nome": "Senza tipo"}]
    E.start_turn(_ctx(s), a)
    assert a["hp"] == 995
    assert any("non ha un tipo di danno" in r["t"] and r.get("per") == "master" for r in s["registro"])


def test_a_damage_effect_needs_its_type_and_magic_is_no_longer_the_default():
    m, errs = MECH.parse({"v": 1, "tipo": "incantesimo", "effetti": [{"azione": {"op": "danno"},
                                                                     "formula": {"base": "fissa", "min": 10}}]})
    assert m is None and any("(D127)" in e for e in errs)
    assert MECH.Formula().tipo == ""
    for tipo in ("magico", TD.PURO, "fisico", "Ignis"):
        assert MECH.parse(M(EFF("danno", F("fissa", min=10, tipo=tipo))))[1] == []
    # una cura non infligge danno: il tipo non serve
    assert MECH.parse(M(EFF("cura", {"base": "fissa", "min": 10}, lato="alleato")))[1] == []
    # anche un danno dentro un'interazione o un rider
    _, errs = MECH.parse(M(tipo="passiva", rider=[{"etichetta": "Vis", "effetto": {"azione": {"op": "danno"},
                                                                                 "formula": {"base": "fissa"}}}]))
    assert MECH.ERRORE_SENZA_TIPO in errs
    # i modelli della Forgia dichiarano tutti il tipo dei loro danni
    assert all(not MECH.senza_tipo(MECH.parse(t["mech"])[0]) for t in TEMPLATES)


def test_a_damage_without_type_saved_before_does_not_act():
    """Una meccanica salvata prima, con il danno senza tipo: non infligge nulla e il Master legge perché."""
    s = _stato(E.combatant("a", "A", "alleati", 1000), E.combatant("b", "B", "nemici", 1000))
    m = MECH.Mech.model_validate({"v": 1, "tipo": "skill", "effetti": [{"azione": {"op": "danno"},
                                                                       "formula": {"base": "fissa", "min": 50}}]})
    eff = m.effetti[0]
    E.apply_op(_ctx(s), s["combattenti"]["a"], s["combattenti"]["b"], eff, {"nome": "Vecchio colpo"}, "k")
    assert s["combattenti"]["b"]["hp"] == 1000
    assert any("Vecchio colpo" in r["t"] and r.get("per") == "master" for r in s["registro"])


def test_a_passive_tick_or_reflection_is_saved_only_with_one_damage_type(client, master):
    ignis = next(t["rif"] for t in client.get("/api/abilita", headers=master).json()["tipi_danno"] if t["nome"] == "Ignis")
    for f in ("tick_danno", "riflesso"):
        r = client.post("/api/abilita", headers=master, json={"tipo": "passiva", "nome": f"Senza {f}", "flags": [f]})
        assert r.status_code == 422 and "tipo del danno" in r.text
        crea_abilita(client, master, 422, tipo="passiva", nome=f"Due {f}", flags=[f],
                     dati={f: [{"tipo_danno": ignis}, {"tipo_danno": "fisico"}]})
        crea_abilita(client, master, 422, tipo="passiva", nome=f"Ogni {f}", flags=[f], dati={f: [{"tipo_danno": TD.OGNI}]})
        crea_abilita(client, master, tipo="passiva", nome=f"Puro {f}", flags=[f], dati={f: [{"tipo_danno": TD.PURO}]})
        crea_abilita(client, master, tipo="passiva", nome=f"Fuoco {f}", flags=[f], dati={f: [{"tipo_danno": ignis}]})
    cat = client.get("/api/abilita", headers=master).json()
    assert cat["un_solo"] == ["tick_danno", "riflesso"]
    assert cat["dati_richiesti"]["tick_danno"] == cat["dati_richiesti"]["riflesso"] == "tipo_danno"
    fuoco = next(a for a in cat["abilita"] if a["nome"] == "Fuoco tick_danno")
    assert [e["tipo_danno"] for e in fuoco["dati"]["tick_danno"]] == [ignis]


def test_a_status_that_inflicts_damage_is_saved_only_with_a_type(client, master):
    """Un danno a turno o un danno riflesso su uno status senza tipo non si salva; il tipo può essere ereditato, e
    togliere il tipo al genitore non lascia senza un derivato che lo eredita."""
    crea_status(client, master, 422, nome="Fiamma", flags=["tick_danno"])
    crea_status(client, master, 422, nome="Rovi", flags=["riflesso"])
    ignis = next(t["rif"] for t in client.get("/api/status", headers=master).json()["tipi_danno"] if t["nome"] == "Ignis")
    fiamma = crea_status(client, master, nome="Fiamma", flags=["tick_danno"], tipo_danno=ignis)["id"]
    crea_status(client, master, nome="Fiamma pura", flags=["tick_danno"], tipo_danno=TD.PURO)  # «puro», scelto apposta
    figlio = crea_status(client, master, nome="Fiamma viva", parent_id=fiamma)["id"]  # eredita flag e tipo
    r = client.patch(f"/api/status/{fiamma}", json={"tipo_danno": None}, headers=master)
    assert r.status_code == 422 and "Fiamma" in r.text
    r = client.patch(f"/api/status/{figlio}", json={"flags": ["riflesso"]}, headers=master)
    assert r.status_code == 200, r.text
    sano = crea_status(client, master, nome="Calma")["id"]
    r = client.patch(f"/api/status/{sano}", json={"flags": ["tick_danno"]}, headers=master)
    assert r.status_code == 422 and "tipo di danno" in r.text


# ================================================================ D128 — il danno riflesso ha un tipo

def _scontro_spine(tipo_spine="fisico", **attaccante):
    s = _stato(E.combatant("a", "A", "nemici", 1000, **attaccante), E.combatant("b", "B", "alleati", 1000))
    a, b = s["combattenti"]["a"], s["combattenti"]["b"]
    st = E.add_status(_ctx(s), b, b, "Spine", valore=30, turni=3)
    st["stat"] = tipo_spine
    return s, a, b


def test_reflected_damage_has_its_type_and_the_attackers_resistances_apply():
    s, a, b = _scontro_spine(resistenze={"fisico": 50})
    ctx = _ctx(s)
    E.deal(ctx, a, b, 100, TD.PURO, can_crit=False)
    assert b["hp"] == 900
    assert a["hp"] == 985  # 30% di 100 = 30 fisici, metà resistiti
    # nessun «quando colpito» per chi riceve il danno riflesso: il danno riflesso non è un colpo
    assert [e[:3] for e in ctx.queue if e[0] == "quando_colpito"] == [("quando_colpito", "b", "a")]


def test_the_seed_spine_is_physical_and_shields_absorb_reflected_damage():
    s, a, b = _scontro_spine()
    tab = E.catalogo(s)
    assert E.ST.definizione(tab, E.ST.risolvi(tab, "Spine"))["tipo"] == "fisico"
    assert [x["stat"] for x in b["status"]] == ["fisico"]  # l'istanza nasce con il tipo della definizione
    E.add_status(_ctx(s), a, a, "Scudo", valore=20, turni=3)
    E.deal(_ctx(s), a, b, 100, TD.PURO, can_crit=False)
    assert a["hp"] == 990  # 30 riflessi, 20 nello scudo


def test_reflected_damage_is_not_reflected_again():
    """A e B portano entrambi Spine: il colpo di A torna ad A una volta, e da A non torna più a B."""
    s, a, b = _scontro_spine(tipo_spine=TD.PURO)
    E.add_status(_ctx(s), a, a, "Spine", valore=50, turni=3)["stat"] = TD.PURO
    E.deal(_ctx(s), a, b, 100, TD.PURO, can_crit=False)
    assert (a["hp"], b["hp"]) == (970, 900)


def test_a_passive_reflection_uses_its_datum_and_without_it_does_nothing():
    s = _stato(E.combatant("a", "A", "nemici", 1000, resistenze={"Ignis": 50}), E.combatant("b", "B", "alleati", 1000))
    a, b = s["combattenti"]["a"], s["combattenti"]["b"]
    b["abilita"].append(_passiva(["riflesso"], 40, {"riflesso": [_ignis(s)]}))
    E.deal(_ctx(s), a, b, 100, TD.PURO, can_crit=False)
    assert a["hp"] == 980  # 40 di fuoco, metà resistiti
    b["abilita"][-1] = _passiva(["riflesso"], 40, {})
    E.deal(_ctx(s), a, b, 100, TD.PURO, can_crit=False)
    assert a["hp"] == 980
    assert any("danno riflesso non ha un tipo" in r["t"] for r in s["registro"])


def test_revision_0044_gives_the_base_reflection_status_its_seed_type_and_lists_the_rest(client):
    rev = revisione("0044")
    assert rev.FLAG_DANNO == TD.FLAG_DANNO == DC.UN_SOLO
    assert status.SEED_AGGIUNTE["Spine"] == {"tipo": rev.TIPO_DI_PARTENZA}
    spine = _sid("Spine")
    with SessionLocal() as db:
        assert db.get(Status, spine).tipo_danno_sistema == "fisico"  # il DB dei test nasce dalle revisioni
    with engine.connect() as conn:
        assert rev.di_base(conn) == spine and rev.elenca(conn) == []
    with SessionLocal() as db:  # uno status senza tipo e una passiva senza il dato: si elencano, non si completano
        from app.models import Voce, VoceFlag
        s = status.crea(db, "Pungiglione", polarita="cattivo")
        db.add(VoceFlag(voce_id=s.voce_id, flag="tick_danno", valore=None))
        db.commit()
        sid_ = s.voce_id
    with engine.connect() as conn:
        assert rev.elenca(conn) == [("status", sid_, "Pungiglione", "tick_danno")]
    engine.dispose()  # andata e ritorno
    with engine.connect() as conn:
        command.downgrade(_config(conn), rev.down_revision)
    with SessionLocal() as db:
        assert db.get(Status, spine).tipo_danno_sistema is None
    engine.dispose()
    prepara(config.DATABASE_URL, copia=False)
    assert verifica(engine) == []
    with SessionLocal() as db:
        assert db.get(Status, spine).tipo_danno_sistema == "fisico"


# ================================================================ D129 — la quota del legame conserva il tipo

def _legame(res_bersaglio=50, res_legato=50, reciproco=False):
    s = _stato(E.combatant("x", "X", "nemici", 1000), E.combatant("t", "T", "alleati", 1000),
               E.combatant("l", "L", "alleati", 1000))
    x, t, l = (s["combattenti"][k] for k in "xtl")
    t["resistenze"], l["resistenze"] = {"Ignis": res_bersaglio}, {"Ignis": res_legato}
    E.add_status(_ctx(s), l, t, "Legame", valore=30, turni=3)  # il legame di T porta a L, chi l'ha creato
    if reciproco:
        E.add_status(_ctx(s), t, l, "Legame", valore=30, turni=3)
    ctx = _ctx(s)
    E.deal(ctx, x, t, 100, _ignis(s), can_crit=False)
    return 1000 - t["hp"], 1000 - l["hp"], ctx


def test_the_bond_share_keeps_the_fire_type_and_the_linked_resistance_applies():
    """I numeri di D129: colpo da 100 di fuoco, legame 30%, resistenza al fuoco 50% a tutti e due → 35 e 7,5."""
    t, l, ctx = _legame()
    assert (t, l) == (35, 7.5)
    # la quota è danno subìto, non un colpo: nessun «quando colpito» per il legato
    assert [e[:3] for e in ctx.queue if e[0] == "quando_colpito"] == [("quando_colpito", "t", "x")]


def test_a_linked_creature_immune_to_fire_takes_nothing():
    assert _legame(res_legato=100)[:2] == (35, 0)


def test_mutual_bonds_pass_the_damage_once_and_terminate():
    """T legato a L e L legato a T: la quota passa una volta sola (nessun ciclo)."""
    assert _legame(res_bersaglio=0, res_legato=0, reciproco=True)[:2] == (70, 30)


def test_a_pure_hit_gives_a_pure_share():
    s = _stato(E.combatant("x", "X", "nemici", 1000), E.combatant("t", "T", "alleati", 1000),
               E.combatant("l", "L", "alleati", 1000, resistenze={"fisico": 50}))
    x, t, l = (s["combattenti"][k] for k in "xtl")
    E.add_status(_ctx(s), l, t, "Legame", valore=30, turni=3)
    E.deal(_ctx(s), x, t, 100, TD.PURO, can_crit=False)
    assert (t["hp"], l["hp"]) == (930, 970)


# ================================================================ D130 — l'esecuzione non è un danno

ESECUZIONE = M(EFF("esegui_sotto", pct=15), mp=0, tiro_colpire=False)


def _esecuzione(**preparazione):
    from test_engine import ab, base_state, use
    s = base_state([ab("Esecuzione", ESECUZIONE)])
    lupo = s["combattenti"]["n1"]
    lupo["hp"] = 100  # 10%: sotto la soglia
    for k, v in preparazione.items():
        if k == "status":
            for nome in v:
                E.add_status(_ctx(s), lupo, lupo, nome, valore=100, turni=3)
        elif k == "passive":
            lupo["abilita"] += v
    out = use(s, "Esecuzione")
    assert out["esito"] == "ok", out
    return s, lupo


def test_an_execution_kills_a_target_resistant_to_every_damage_type():
    """Il test di D130: sotto la soglia, con resistenza totale a ogni tipo di danno, l'esecuzione porta a zero."""
    s, lupo = _esecuzione(passive=[_passiva(["resistenza"], 100, {"resistenza": [TD.OGNI]})])
    assert lupo["hp"] == 0 and lupo["vivo"] is False
    assert any(r["t"] == "Lupo A è a terra." for r in s["registro"])


def test_an_execution_is_not_damage_invulnerable_and_bond_do_not_matter_but_the_lifesaver_does():
    s, lupo = _esecuzione(status=["Invulnerabile"])
    assert lupo["vivo"] is False  # D130: «Invulnerabile» non la ferma più (da rivedere, accettato)
    assert not any("subisce" in r["t"] and "Lupo A" in r["t"] for r in s["registro"])  # nessun danno
    s, lupo = _esecuzione(status=["Salvavita"])
    assert (lupo["hp"], lupo["vivo"]) == (1, True)  # il salvavita salva, come prima
    from test_engine import ab, base_state, use
    s = base_state([ab("Esecuzione", ESECUZIONE)])
    lupo, altro = s["combattenti"]["n1"], s["combattenti"]["n2"]
    lupo["hp"] = 100
    E.add_status(_ctx(s), altro, lupo, "Legame", valore=50, turni=3)
    use(s, "Esecuzione")
    assert lupo["vivo"] is False and altro["hp"] == altro["hp_max"]  # nessuna quota passa


def test_an_execution_fires_the_death_triggers():
    morte = M(EFF("cura", F("fissa", min=50), lato="se", evento="morte_alleato"), tipo="passiva")
    from test_engine import ab, base_state, use
    s = base_state([ab("Esecuzione", ESECUZIONE)], enemy_abilities=[])
    s["combattenti"]["n2"]["abilita"].append(ab("Lutto", morte))
    s["combattenti"]["n2"]["hp"] = 500
    s["combattenti"]["n1"]["hp"] = 100
    use(s, "Esecuzione")
    assert s["combattenti"]["n1"]["vivo"] is False
    assert s["combattenti"]["n2"]["hp"] == 550  # «quando muore un alleato» è scattato
