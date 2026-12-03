"""Pacchetto A (motore): D69 e D86 per ogni combattente e per ogni fonte (docs/migrazione/REGOLE/modificatori.md,
REGOLE/oggetti.md).

- D69: il tetto del 75% su critico e blocco vale anche per chi non arriva da una scheda di PG (PNG, creature), per la
  stessa via (`rules.tetti`, `rules.tetto_esito`), e una riga sul parametro `tetto` lo cambia anche a lui;
- D86: gli usi per ricarica che uno status addosso aggiunge valgono anche per scudo e salvavita di una passiva in
  scontro (al posto del limite della scelta 2564);
- D86: le righe delle passive che cambiano gli usi di un'abilità arrivano al motore anche quando l'abilità è l'uso di
  un oggetto."""
import random

import pytest

from app import engine as E
from app import status as ST
from app.db import SessionLocal
from app.models import Character
from app.routers import scontri
from conftest import status_seed
from test_d113_d import passiva_con
from test_d112_b import c, morde, scontro
from test_d112_e import vincolata
from test_d84_d86 import usi_mod
from test_oggetti_a import dai as dai_oggetto, nuovo as nuovo_oggetto
from test_oggetti_b import comportamenti
from test_oggetti_d import BERE
from test_passo7b import nuova
from test_passo8 import nuovo_status, pg_id
from test_passo9 import dai as dai_titolo
from test_passo9 import titolo

pytestmark = pytest.mark.usefixtures("senza_esempi")


# ================================================================ D69: il tetto di chi non ha una scheda

def test_d69_a_creature_gets_the_cap_by_the_same_path_as_a_character():
    """D69: un combattente senza scheda (una creatura, un PNG) ha il tetto del 75% su critico e blocco, calcolato
    dalla stessa funzione della scheda; le altre derivate restano senza tetto."""
    [lupo] = scontri.creature_combatants([{"name": "Lupo", "level": 5, "rarity": "comune", "count": 1}])
    assert "tetti" not in lupo
    lupo["stat"].update(critico=90, blocco=80, precisione=150)
    assert E.stat(lupo, "critico") == 75 and E.stat(lupo, "blocco") == 75
    assert E.stat(lupo, "precisione") == 150  # nessun tetto dove la regola non lo scrive
    assert E.tetti_vivi(None, lupo) == {"critico": 75, "blocco": 75}


def test_d69_a_cap_row_of_a_status_on_a_creature_lifts_its_cap():
    """D69, D116: la riga sul parametro `tetto` di uno status addosso a una creatura alza il suo tetto, come per un
    PG; il tetto resta l'ultimo passo, dopo ciò che gli status aggiungono."""
    tab = status_seed()
    furia = 9101
    tab["def"][str(furia)] = {"id": furia, "nome": "Furia cieca", "polarita": "buono", "stack_max": 1, "soglia": None,
                              "diventa_id": None, "dispellabile": True, "durata_suggerita_s": None, "tipo": "",
                              "flags": [], "catena": [furia], "modificatori": [
                                  {"bersaglio_tipo": "derivata", "derivata": "critico", "parametro": "tetto",
                                   "tipo": "imposta", "valore": 95}]}
    lupo = E.combatant("n1", "Lupo", "nemici", 100, stat_vals={"critico": 90})
    s = E.new_state([lupo, E.combatant("p1", "Dante", "alleati", 100)], status=tab)
    cb = s["combattenti"]["n1"]
    assert E.stat(cb, "critico", s) == 75
    cb["status"].append({"nome": "Furia cieca", "status_id": furia, "stack": 1, "valore": 0, "mod": {}})
    assert E.stat(cb, "critico", s) == 90


def test_d69_a_character_keeps_the_cap_of_the_sheet(client, master):
    """D69: per un PG il tetto è quello della scheda (`tetti`), che il motore non ricalcola."""
    did = pg_id(client, master, "Dante")
    with SessionLocal() as db:
        cb = scontri.pg_combatant(db.get(Character, did))
    cb["tetti"] = {"critico": 100}
    cb["stat"]["critico"] = 90
    cb["status"] = [{"nome": "Modifica", "stack": 1, "turni": 3, "valore": 100, "stat": "critico", "mod": {"stat_mod": True}}]
    assert E.stat(cb, "critico") == 100


# ================================================================ D86: usi di una passiva dati da uno status

def test_d86_a_status_that_adds_a_use_to_a_passive_life_saver_saves_twice_in_a_fight(client, master):
    """D86 (al posto della scelta 2564): uno status addosso che dà un uso in più per ricarica alla passiva
    «salvavita» vale anche in scontro; tolto lo status, resta un uso solo."""
    chance = passiva_con(client, master, "Ultima occasione", "salvavita", {"valore": 1, "unita": "giorni"})
    dai_titolo(client, master, 1, titolo(client, master, "Fortunato", concessioni=[vincolata(chance)])["id"])
    tenacia = nuovo_status(client, master, "Tenacia", [usi_mod(chance)])["id"]
    s = scontro()
    with SessionLocal() as db:
        s["catalogo_status"] = ST.per_scontro(db)
    ctx = E.Ctx(s, None, random.Random(0))
    E.add_status(ctx, c(s), c(s), tenacia, durata_s=600)
    assert E.usi_per_ricarica(s, c(s), next(a for a in c(s)["abilita"] if a.get("abilita_id") == chance)) == 2
    for _ in range(2):
        c(s)["hp"] = 60
        morde(s)
        assert c(s)["hp"] == 1 and c(s)["vivo"]
    c(s)["hp"] = 60
    morde(s)
    assert c(s)["hp"] == 0 and not c(s)["vivo"]


def test_d86_without_the_status_the_passive_life_saver_saves_once(client, master):
    chance = passiva_con(client, master, "Ultima occasione", "salvavita", {"valore": 1, "unita": "giorni"})
    dai_titolo(client, master, 1, titolo(client, master, "Fortunato", concessioni=[vincolata(chance)])["id"])
    s = scontro()
    c(s)["hp"] = 60
    morde(s)
    assert c(s)["hp"] == 1
    c(s)["hp"] = 60
    morde(s)
    assert not c(s)["vivo"]


def test_d86_a_status_that_adds_a_use_to_a_passive_shield_gives_it_back_whole_once_more(client, master):
    """D86: lo scudo di una passiva con una ricarica di 3 turni e uno status che le dà un uso in più: esaurito una
    volta torna intero (resta un uso); esaurito di nuovo, resta fuori per la ricarica."""
    barriera = passiva_con(client, master, "Barriera innata", "scudo", {"valore": 3, "unita": "turni"})
    dai_titolo(client, master, 1, titolo(client, master, "Protetto", concessioni=[vincolata(barriera, 100)])["id"])
    rinforzo = nuovo_status(client, master, "Rinforzo", [usi_mod(barriera)])["id"]
    s = scontro()
    E.add_status(E.Ctx(s, None, random.Random(0)), c(s), c(s), rinforzo, durata_s=600)

    def scudi():
        return [x["valore"] for x in E.statuses(c(s), "scudo", s)]
    assert scudi() == [100]
    morde(s)                                                     # il morso fa 100: esaurito, primo uso
    assert c(s)["hp"] == 2000 and scudi() == [100]               # resta un uso: di nuovo intero
    morde(s)                                                     # esaurito di nuovo: secondo uso, la ricarica parte
    assert c(s)["hp"] == 2000 and scudi() == []
    morde(s)
    assert c(s)["hp"] == 1900


# ================================================================ D86: l'uso di un oggetto

def test_d86_a_passive_that_adds_uses_reaches_the_engine_when_the_ability_is_an_items_use(client, master):
    """D86: la riga di una passiva sugli usi per ricarica di un'abilità arriva al motore per la stessa via anche
    quando l'abilità è l'uso di un oggetto (`uso.usi_ricarica_per_motore`)."""
    pid = pg_id(client, master, "Kelvin")
    sorso = nuova(client, master, "attiva", "Sorso D86", mech=BERE)
    oid = nuovo_oggetto(client, master, nome="Fiaschetta D86")["id"]
    comportamenti(client, master, oid, uso={"abilita_id": sorso})
    dai_oggetto(client, master, oid, "pg", pid)
    lesta = nuova(client, master, "passiva", "Mano lesta D86", modificatori=[usi_mod(sorso)])
    dai_titolo(client, master, pid, titolo(client, master, "Sorsatore", concessioni=[vincolata(lesta)])["id"])
    with SessionLocal() as db:
        cb = scontri.pg_combatant(db.get(Character, pid))
    [uso] = [a for a in cb["abilita"] if a.get("oggetto_istanza_id") is not None]
    assert [m["valore"] for m in uso["usi_ricarica"]["mods"]] == [1]
    assert E.usi_per_ricarica(None, cb, uso) == 2
