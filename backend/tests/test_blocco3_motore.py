"""Le risposte dell'autore del 5 dicembre dopo il blocco 1, il motore (reports/Risposte del 5 dicembre.md, «Dopo il
blocco 1»; D451–D453). Un test per ogni punto.

- D433 confermata: un lancio canalizzato interrotto perde il Mana speso, senza status; le reazioni restano istantanee;
- D451: la correzione del livello di un improvvisato ricalcola il Mana (restituito o tolto);
- D442 confermata: la ricarica dell'idea conta il più lungo fra orologio e tempo vissuto, non la somma;
- D452: i famigli salendo di livello tengono l'avanzo e hanno le risorse piene;
- D453: l'intensità di partenza vale per ogni passiva concessa senza un valore, anche per i comportamenti.
"""
import random

from sqlalchemy import select

from app import regole, rules
from app import engine as E
from app import uso as USO
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import Character, CreaturaIstanza, UsoAbilita
from test_backlash import _seme
from test_d344_d350 import ERIC, FAM, lega, specie
from test_d401_d405 import _def, _gesto
from test_engine import ab as eab, base_state
from test_passo7a import cat
from test_passo7b import dai, nuova
from test_passo7c import API, conoscenza


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _mp(client, h, pg=1) -> float:
    return _ok(client.get(f"/api/characters/{pg}", headers=h))["resources"]["mp"]


# ================================================================ D433: il lancio interrotto

def test_d433_il_lancio_interrotto_perde_il_mana_speso_senza_status():
    s = base_state([eab("Saetta", M(EFF("danno", F("fissa", tipo="Vis", min=10)), tiro_colpire=False, mp=40))])
    p1 = s["combattenti"]["p1"]
    mp, status_prima = p1["mp"], list(p1.get("status") or [])
    E.act(s, {"attore": "p1", "abilita": "Saetta", "bersagli": ["n1"], "uso": {"grado": 5, "tempo_lancio": 3}},
          random.Random(1))
    assert p1["mp"] == mp - 40                                   # il Mana si paga quando il lancio comincia
    assert E.interrompi_lancio(s, "p1") == ["Saetta"]
    for _ in range(8):
        E.next_turn(s, random.Random(1))
    assert p1["mp"] < mp                                         # interrotto: non torna (al più rigenera)
    assert p1["mp"] <= mp - 40 + 8 * max(0.0, rules.num((p1.get("regen") or {}).get("mp")))
    assert list(p1.get("status") or []) == status_prima          # nessuno status


def test_d433_le_reazioni_non_canalizzano():
    reazione = eab("Contro-saetta", M(EFF("danno", F("fissa", tipo="Vis", min=10)), tiro_colpire=False,
                                     azione="reazione"))
    s = base_state([reazione])
    attesa = len(s.get("in_attesa") or [])
    ctx = E.Ctx(s, None, random.Random(1))
    ab = {**reazione, "_uso": {"tempo_lancio": 3}}
    E._cast(ctx, s["combattenti"]["p1"], ab, E.mech_of(ab), ["n1"], True, True)
    assert len(s.get("in_attesa") or []) == attesa              # istantanea: nessuna canalizzazione
    E._cast(ctx, s["combattenti"]["p1"], ab, E.mech_of(ab), ["n1"], False, True)
    assert len(s.get("in_attesa") or []) == attesa + 1          # la stessa come azione canalizza


# ================================================================ D451: il Mana dell'improvvisato corretto

def _ultimo_improvvisato(pg=1) -> UsoAbilita:
    with SessionLocal() as db:
        return db.scalar(select(UsoAbilita).where(UsoAbilita.istanza_id.is_(None), UsoAbilita.pg_id == pg)
                         .order_by(UsoAbilita.id.desc()))


def test_d451_correggere_il_livello_di_un_improvvisato_ricalcola_il_mana(client, master):
    _seme()
    c = cat(client, master)
    dai(client, master, conoscenza(client, master, "Vis"), grado=5)
    mp0 = _mp(client, master)
    _gesto(client, master, _def(c, livello=2), modo="applica")
    mp1 = _mp(client, master)
    assert mp0 - mp1 == rules.spell_cost(2)                     # pagato al lancio (livello 2, grado 5)
    uid = _ultimo_improvvisato().id
    # più alto: si paga la differenza, sul grado (D395: il livello del costo si ferma al grado 5)
    u = _ok(client.patch(f"{API}/usi/{uid}", json={"livello_lancio": 4}, headers=master))["uso"]
    [riga] = u["definizione"]["mana_corretto"]
    assert (riga["pagato_prima"], riga["pagato_ora"]) == (rules.spell_cost(2), rules.spell_cost(4))
    assert _mp(client, master) == mp1 - (rules.spell_cost(4) - rules.spell_cost(2))
    assert u["definizione"]["mech"]["costi"][0]["valore"] == rules.spell_cost(4)  # il costo della regola segue
    # oltre il grado: il costo si paga come al grado (5), non al livello 9
    u = _ok(client.patch(f"{API}/usi/{uid}", json={"livello_lancio": 9}, headers=master))["uso"]
    assert u["definizione"]["mana_corretto"][0]["pagato_ora"] == rules.spell_cost(5)
    assert _mp(client, master) == mp0 - rules.spell_cost(5)
    # più basso: si restituisce
    _ok(client.patch(f"{API}/usi/{uid}", json={"livello_lancio": 1}, headers=master))
    assert _mp(client, master) == mp0 - rules.spell_cost(1)


def test_d451_un_costo_scritto_dal_master_resta_suo(client, master):
    _seme()
    c = cat(client, master)
    dai(client, master, conoscenza(client, master, "Vis"), grado=5)
    mech = {**_def(c)["mech"], "costi": [{"risorsa": "MP", "valore": 7, "per": "lancio"}]}
    mp0 = _mp(client, master)
    _gesto(client, master, _def(c, livello=2, mech=mech), modo="applica")
    assert mp0 - _mp(client, master) == 7
    u = _ok(client.patch(f"{API}/usi/{_ultimo_improvvisato().id}", json={"livello_lancio": 4}, headers=master))["uso"]
    assert u["definizione"]["mech"]["costi"][0]["valore"] == 7 and u["definizione"]["mana_corretto"][0]["cambio"] == 0
    assert mp0 - _mp(client, master) == 7


# ================================================================ D442: orologio e vissuto, il più lungo

def test_d442_la_ricarica_dell_idea_conta_il_piu_lungo_fra_orologio_e_vissuto():
    u = UsoAbilita(ora_gioco=1000, definizione={USO.VISSUTO: 300})
    assert USO._passato(u, 1200) == 300      # vissuto più lungo dell'orologio (200)
    assert USO._passato(u, 1500) == 500      # orologio più lungo: non la somma (800)
    assert USO._passato(UsoAbilita(ora_gioco=1000, definizione={}), 900) == 0


# ================================================================ D452: il famiglio sale come un PG

def test_d452_il_famiglio_sale_con_l_avanzo_e_le_risorse_piene(client, master):
    sid = specie(client, master)
    eid = lega(client, master, specie_id=sid, livello=2)["id"]
    with SessionLocal() as db:
        from app import risorse
        e = db.get(CreaturaIstanza, eid)
        assert risorse.scrivi_esemplare(db, e, {r: 1.0 for r in risorse.codici(db).values()}) is not None
        db.commit()
    r =_ok(client.post(f"{FAM}/{ERIC}/{eid}/exp", json={"pct": 130}, headers=master))
    assert r["esito"] == {"livello": 3, "exp_pct": rules.gain_exp(2, 0, 130)["exp_pct"], "saliti": 1}
    assert r["esito"]["exp_pct"] == 30                           # l'avanzo resta (stesso scalino)
    with SessionLocal() as db:
        from app.models import PgRisorsa
        assert all(x.attuale is None for x in db.scalars(select(PgRisorsa).where(PgRisorsa.creatura_id == eid)))
    # senza salire di livello le risorse restano come sono
    with SessionLocal() as db:
        from app.models import PgRisorsa
        for x in db.scalars(select(PgRisorsa).where(PgRisorsa.creatura_id == eid)):
            x.attuale = 1.0
        db.commit()
    _ok(client.post(f"{FAM}/{ERIC}/{eid}/exp", json={"pct": 10}, headers=master))
    with SessionLocal() as db:
        from app.models import PgRisorsa
        assert all(x.attuale == 1.0 for x in db.scalars(select(PgRisorsa).where(PgRisorsa.creatura_id == eid)))


# ================================================================ D453: l'intensità 1 di ogni passiva

def test_d453_un_comportamento_concesso_senza_intensita_vale_la_regola(client, master):
    aid = nuova(client, master, "passiva", "Pelle di corteccia", flags=["scudo"])
    dai(client, master, aid)
    with SessionLocal() as db:
        assert regole.valore(db, regole.INTENSITA_PARTENZA) == 1
        [a] = [x for x in USO.per_motore(db, db.get(Character, 1)) if x["abilita_id"] == aid]
    assert a["comportamenti"]["flags"] == ["scudo"] and a["comportamenti"]["valore"] == 1
    _ok(client.put(f"/api/regole/{regole.INTENSITA_PARTENZA}", json={"valore": 3}, headers=master))
    with SessionLocal() as db:
        [a] = [x for x in USO.per_motore(db, db.get(Character, 1)) if x["abilita_id"] == aid]
    assert a["comportamenti"]["valore"] == 3
