"""Pacchetto D: fuori dagli scontri agiscono tutte le passive del portatore (D202); diventare immuni toglie lo status
che si ha già (D203); le cariche si contano copia per copia (D204); la statistica moltiplica anche le basi «arma» e
«incantesimo» (D208); la revisione 0055."""
import pytest
import logging

from alembic import command
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, select

from app import config, status
from app import engine as E
from app import mech as MECH
from app import tipi_danno as TD
from app import uso as USO
from app.db import SessionLocal, engine
from app.models import Character, Oggetto, OggettoIstanza, Ricarica
from conftest import dai_abilita
from migrations.runner import _config, prepara, verifica
from test_d112_e import nuovo_status, vincolata
from test_d113_d import passiva_con
from test_d4_d41_d131 import ST_PG, addosso, immune_kelvin, immunita, veleno_forte
from test_oggetti_a import dai as dai_oggetto, istanze, nuovo, sposta
from test_oggetti_b import BERE, PG, comportamenti, indossa
from test_pacchetto_c import _hp, _imposta_hp, _passa
from test_passo7b import nuova
from test_passo7d import fede
from test_passo9 import dai as dai_titolo
from test_passo9 import titolo
from test_status import sid

A = "/api/abilita"


# D341: la maledizione di esempio di Kelvin (uno status addosso) non è ciò che questi test contano
pytestmark = pytest.mark.usefixtures("senza_maledizioni")


def _a_kelvin(client, master, nome, *concessioni) -> None:
    dai_titolo(client, master, 1, titolo(client, master, nome, concessioni=list(concessioni))["id"])


def _applica(client, master, status_id, pid=1, **campi) -> dict:
    r = client.post(f"{ST_PG}/{pid}", json={"status": status_id, **campi}, headers=master)
    assert r.status_code == 201, r.text
    return r.json()


# ================================================================ D202 — fuori dagli scontri agiscono tutte le passive

def test_out_of_fights_a_passive_resistance_reduces_the_poison_tick(client, master):
    """D202: il danno a turno che il tempo fa scattare fuori da uno scontro passa dalle passive del portatore come in
    scontro: una resistenza al Veleno del 50% dimezza ogni scatto (3 turni × 10 × 50%)."""
    veleno = sid("Veleno")
    pelle = nuova(client, master, "passiva", "Pelle coriacea", flags=["resistenza"],
                  dati={"resistenza": [{"tipo_danno": TD.rif_voce(veleno)}]})
    _a_kelvin(client, master, "Coriaceo", vincolata(pelle, 50))
    _imposta_hp(client, master, 100)
    _applica(client, master, veleno, durata_s=18, valore=10)
    _passa(client, master, 18)
    assert abs(_hp(client, master) - (100 - 3 * 10 * (1 - 0.5))) < 1e-6


def test_out_of_fights_an_invulnerable_passive_stops_the_tick(client, master):
    veleno = sid("Veleno")
    _a_kelvin(client, master, "Intoccabile", vincolata(nuova(client, master, "passiva", "Pelle d'adamante",
                                                             flags=["invulnerabile"])))
    _imposta_hp(client, master, 100)
    _applica(client, master, veleno, durata_s=12, valore=10)
    _passa(client, master, 12)
    assert _hp(client, master) == 100


def test_a_status_given_by_a_grant_takes_the_same_path_as_a_fight(client, master):
    """D202: lo status che una concessione consegna passa dalle stesse regole del Master e dello scontro: si somma a
    quello che il portatore ha già (stack, la durata più lunga), e le passive del portatore agiscono («rivelato» non
    lascia arrivare l'invisibilità, né a mano né da una concessione)."""
    veleno, invisibile = sid("Veleno"), sid("Invisibile")
    _applica(client, master, veleno, durata_s=60)
    morso = nuovo_status(client, master, "Morso del serpente", {"oggetto_id": veleno, "parametri": {"durata_s": 600}})
    _applica(client, master, morso, perenne=True)
    [v] = addosso(client, master, veleno)
    assert (v["stack"], v["durata_s"], v["origine_voce_id"]) == (2, 600, None)  # l'istanza di prima, sommata
    _a_kelvin(client, master, "Occhio aperto", vincolata(nuova(client, master, "passiva", "Svelato", flags=["rivelato"])))
    ombra = nuovo_status(client, master, "Manto d'ombra", {"oggetto_id": invisibile})
    _applica(client, master, ombra, perenne=True)
    assert addosso(client, master, invisibile) == []
    assert any("rivelato" in t for t in _applica(client, master, invisibile, durata_s=60)["registro"])
    assert addosso(client, master, invisibile) == []


def test_out_of_fights_a_passive_lifesaver_is_a_use_that_starts_its_recharge(client, master):
    """D202, §13.1: il salvavita di una passiva salva anche fuori da uno scontro, ed è un uso: parte la ricarica di un
    giorno scritta nella meccanica, e il turno dopo non salva più."""
    veleno = sid("Veleno")
    chance = passiva_con(client, master, "Ultima occasione", "salvavita", {"valore": 1, "unita": "giorni"})
    _a_kelvin(client, master, "Fortunato", vincolata(chance))
    _imposta_hp(client, master, 5)
    _applica(client, master, veleno, durata_s=600, valore=50)
    _passa(client, master, 6)
    assert _hp(client, master) == 1
    with SessionLocal() as db:
        [r] = db.scalars(select(Ricarica).where(Ricarica.pg_id == 1, Ricarica.abilita_id == chance)).all()
        assert r.lunga and r.secondi > 86400 - 60
    _passa(client, master, 6)
    assert _hp(client, master) == 0


# ================================================================ D203 — diventare immuni toglie lo status

def test_becoming_immune_through_a_title_removes_the_status_and_its_derivatives(client, master):
    """D203 con D4: chi diventa immune al Veleno se lo vede togliere, con i suoi derivati, appena l'immunità vale. Gli
    altri status restano."""
    veleno, forte, bagnato = sid("Veleno"), veleno_forte(), sid("Bagnato")
    for s in (veleno, forte, bagnato):
        _applica(client, master, s, durata_s=600)
    immune_kelvin(client, master, veleno)
    assert addosso(client, master, veleno) == [] and addosso(client, master, forte) == []
    assert len(addosso(client, master, bagnato)) == 1


def test_a_status_that_grants_immunity_removes_what_is_already_on(client, master):
    veleno = sid("Veleno")
    _applica(client, master, veleno, durata_s=600)
    antidoto = nuovo_status(client, master, "Antidoto", vincolata(immunita(client, master, "Sangue puro", veleno)["id"]))
    r = _applica(client, master, antidoto, perenne=True)
    assert [x["status_id"] for x in r["status"]] == [antidoto]  # già nella risposta
    assert addosso(client, master, veleno) == []


def test_a_worn_item_that_grants_immunity_removes_the_status(client, master):
    veleno = sid("Veleno")
    aid = immunita(client, master, "Sangue puro", veleno)["id"]
    oid = nuovo(client, master, nome="Amuleto antiveleno", slot=[["collo"]])["id"]
    comportamenti(client, master, oid, concessioni=[{**vincolata(aid), "vale_se": "indossato"}])
    iid = dai_oggetto(client, master, oid, "pg", 1)["ids"][0]
    _applica(client, master, veleno, durata_s=600)
    assert len(addosso(client, master, veleno)) == 1  # nella borsa non vale
    indossa(client, master, 1, iid)
    assert addosso(client, master, veleno) == []


def test_a_passive_that_gains_the_immunity_in_the_catalog_removes_the_status(client, master):
    """D203: vale qualunque sia la via per cui l'immunità comincia a valere, anche il Master che aggiunge l'immunità a
    una passiva che il personaggio ha già."""
    veleno = sid("Veleno")
    aid = nuova(client, master, "passiva", "Sangue strano")
    _a_kelvin(client, master, "Strano", vincolata(aid))
    _applica(client, master, veleno, durata_s=600)
    r = client.patch(f"{A}/{aid}", json={"flags": ["immunita"], "dati": {"immunita": [{"status_id": veleno}]}},
                     headers=master)
    assert r.status_code == 200, r.text
    assert addosso(client, master, veleno) == []


def test_an_immunity_with_a_usage_condition_does_not_remove_the_status(client, master):
    """D112, D213: una passiva con una condizione d'uso vale solo usando; fuori da un'azione l'immunità non vale e lo
    status resta."""
    veleno = sid("Veleno")
    spada = nuova(client, master, "skill", "Spada")
    aid = nuova(client, master, "passiva", "Furia pura", flags=["immunita"], vale_usando_id=spada,
                dati={"immunita": [{"status_id": veleno}]})
    _applica(client, master, veleno, durata_s=600)
    _a_kelvin(client, master, "Furioso", vincolata(aid))
    assert len(addosso(client, master, veleno)) == 1


# ================================================================ D204 — le cariche si contano copia per copia

def _bacchetta(client, master, nome, **campi) -> int:
    return nuovo(client, master, nome=nome, **campi)["id"]


def test_an_item_with_charges_does_not_stack_and_each_copy_has_its_own(client, master):
    bere = nuova(client, master, "attiva", "Scintilla 204", mech=BERE)
    oid = _bacchetta(client, master, "Bacchetta 204")
    comportamenti(client, master, oid, uso={"abilita_id": bere, "cariche": 2})
    ids = dai_oggetto(client, master, oid, "pg", 1, 3)["ids"]
    assert len(ids) == 3
    r = client.post(f"{PG}/1/oggetti/{ids[0]}/usa", json={}, headers=master)
    assert r.status_code == 200, r.text
    mie = {x["id"]: x for x in istanze(client, master, "pg", 1) if x["oggetto_id"] == oid}
    assert [mie[i]["uso"]["cariche_istanza"]["disponibili"] for i in ids] == [1, 2, 2]
    # passarle non le unisce: ognuna arriva con le sue
    for i in ids:
        sposta(client, master, i, "pg", 2)
    sue = [x for x in istanze(client, master, "pg", 2) if x["oggetto_id"] == oid]
    assert sorted(x["uso"]["cariche_istanza"]["disponibili"] for x in sue) == [1, 2, 2]
    assert all(x["quantita"] == 1 for x in sue)
    # e non si può renderlo impilabile
    r = client.patch(f"/api/catalogo/oggetti/{oid}", json={"impilabile": True}, headers=master)
    assert r.status_code == 422 and "D204" in r.json()["detail"]


def test_giving_charges_to_a_stackable_item_splits_its_stacks(client, master):
    """D204: dare le cariche a un oggetto che si impilava lo rende non impilabile e divide le sue pile in copie da 1,
    ognuna con le sue cariche; chi lo possedeva lo possiede ancora."""
    bere = nuova(client, master, "attiva", "Sorso 204", mech=BERE)
    oid = _bacchetta(client, master, "Fiala 204", impilabile=True)
    [pila] = dai_oggetto(client, master, oid, "pg", 1, 3)["ids"]
    r = comportamenti(client, master, oid, uso={"abilita_id": bere, "cariche": 2})
    assert any("D204" in n for n in r.get("note") or [])
    mie = [x for x in istanze(client, master, "pg", 1) if x["oggetto_id"] == oid]
    assert [x["quantita"] for x in mie] == [1, 1, 1] and mie[0]["id"] == pila
    with SessionLocal() as db:
        assert not db.get(Oggetto, oid).impilabile


# ================================================================ D208 — la statistica sopra «arma» e «incantesimo»

def test_the_stat_multiplies_the_weapon_base_on_top_of_the_physical_multiplier(client, master):
    """D208 con D193, D207: «arma × Fede»: base dell'arma × molt. fisico × coefficiente × statistica."""
    fede(client, master, 1, 40)
    mech = {"v": 1, "tipo": "skill", "tiro_colpire": False, "effetti": [
        {"azione": {"op": "danno"}, "formula": {"base": "arma", "molt": "statistica", "stat": "FED", "coeff": 0.5,
                                                "tipo": "fisico"}}]}
    a = dai_abilita(client, master, 1, "Smite d'arma", mech, tipo="attiva")
    with SessionLocal() as db:
        [ab] = [x for x in USO.per_motore(db, db.get(Character, 1)) if x["nome"] == "Smite d'arma"]
    s = E.new_state([E.combatant("a", "Paladino", "alleati", 100, abilita=[ab], arma=[10, 10],
                                 stat_vals={"moltFis": 2}),
                     E.combatant("b", "Bersaglio", "nemici", 10000)])
    E.start(s, tiri={"ini:a": 20, "ini:b": 1})
    E.act(s, {"attore": "a", "abilita": ab["id"], "bersagli": ["b"], "forza": True}, tiri={"crit:a.0:b": 100})
    assert abs(s["combattenti"]["b"]["hp"] - (10000 - 10 * 2 * 0.5 * 40)) < 1e-6
    assert a["abilita_id"] is not None


def test_the_spell_base_accepts_the_stat_and_the_text_says_it(client, master):
    """D208: «incantesimo × Fede»: 15–30 × efficacia × molt. magico × coefficiente × statistica, e il testo lo dice."""
    fede(client, master, 1, 40)  # la Fede nel catalogo
    f = {"base": "incantesimo", "molt": "statistica", "stat": "FED", "coeff": 0.5, "tipo": "magico"}
    mech = {"v": 1, "tipo": "skill", "tiro_colpire": False, "effetti": [{"azione": {"op": "danno"}, "formula": f}]}
    dai_abilita(client, master, 1, "Lampo devoto", mech, tipo="attiva")
    with SessionLocal() as db:
        [ab] = [x for x in USO.per_motore(db, db.get(Character, 1)) if x["nome"] == "Lampo devoto"]
    s = E.new_state([E.combatant("a", "Chierico", "alleati", 100, abilita=[ab], stat_vals={"moltMag": 2}),
                     E.combatant("b", "Bersaglio", "nemici", 10000)])
    E.start(s, tiri={"ini:a": 20, "ini:b": 1})
    E.act(s, {"attore": "a", "abilita": ab["id"], "bersagli": ["b"], "forza": True},
          tiri={"crit:a.0:b": 100, "danno:a.0:b": 20})
    assert abs(s["combattenti"]["b"]["hp"] - (10000 - 20 * 2 * 0.5 * 40)) < 1e-6
    assert MECH.describe_formula(MECH.Formula(**f)) == "15–30 × efficacia × molt. magico × 0,5 × FED"
    assert MECH.describe_formula(MECH.Formula(base="arma", molt="statistica", stat="FED", coeff=2, tipo="fisico")) \
        == "base arma × molt. fisico × 2 × FED"
    assert MECH.describe_formula(MECH.Formula(base="incantesimo", tipo="magico")) == "15–30 × efficacia × molt. magico"


# ================================================================ le conferme: D210, D211, D212, D213

def test_a_trigger_of_a_passive_has_no_miracle_power(client, master):
    """D210: la potenza del miracolo va solo agli effetti che una passiva aggiunge alla sua azione. Un innesco («a
    inizio turno») non è un'aggiunta: lì l'effetto con base potenza vale 0, e il registro lo dice."""
    passiva = {"nome": "Luce che sorge", "mech": {"v": 1, "tipo": "passiva", "effetti": [
        {"trigger": {"evento": "inizio_turno"}, "bersaglio": {"lato": "se"}, "azione": {"op": "cura"},
         "formula": {"base": "potenza"}}]}}
    s = E.new_state([E.combatant("a", "Chierico", "alleati", 1000, hp_cur=10, abilita=[passiva]),
                     E.combatant("b", "Lupo", "nemici", 100)])
    E.start(s, tiri={"ini:a": 20, "ini:b": 1})
    assert s["combattenti"]["a"]["hp"] == 10
    assert any("nessun miracolo in uso" in r["t"] for r in s["registro"])


def test_a_variant_granting_a_catalog_ability_is_not_checked_against_the_god(client, master):
    """D211: il controllo dei tipi di danno del dio vale per ciò che la variante scrive; un'abilità già nel catalogo
    concessa dalla variante (qui con danno d'Ombra a un miracolo di Luxor) è una scelta del Master."""
    from test_pacchetto_c import _raggio
    from test_passo7b import dai as dai_istanza
    from test_passo7b import particolare
    mid = _raggio(client, master, "Raggio 211")["id"]
    iid = dai_istanza(client, master, mid)["id"]
    ombra = nuova(client, master, "passiva", "Tocco d'ombra", vale_usando_id=mid, mech={"v": 1, "tipo": "passiva",
                  "effetti": [{"azione": {"op": "danno"}, "formula": {"base": "fissa", "min": 5, "tipo": "Ombra"}}]})
    r = client.post(f"/api/abilita/istanze/{iid}/varianti", json={"abilita_id": ombra}, headers=master)
    assert r.status_code == 201, r.text
    scritta = particolare(client, master, iid, "varianti", atteso=422, mech={"effetti": [
        {"azione": {"op": "danno"}, "formula": {"base": "fissa", "min": 5, "tipo": "Ombra"}}]})
    assert "D200" in scritta["detail"]


def test_together_does_not_limit_the_targets(client, master):
    """D212: «insieme» decide solo se ciò che un'abilità mantiene resta; non limita i bersagli. Fuori dagli scontri un
    PG usa un'abilità su un PG di un altro gruppo."""
    from app.mech_templates import E as EFF, M
    from test_d124_d126 import gruppo
    from test_passo6c2 import usa
    from test_scontri import give
    give(client, master, 1, "Gela", M(EFF("status_applica", lato="alleato", status="Gelo", turni=3), mp=0))
    gruppo(client, master, "Est", [1])
    gruppo(client, master, "Ovest", [2])
    usa(client, master, 1, "Gela", {"tipo": "pg", "id": 2})
    assert [x["nome"] for x in client.get(f"{ST_PG}/2", headers=master).json()["status"]] == ["Gelo"]


def test_a_reach_with_a_usage_condition_gives_no_reach(client, master):
    """D213 con D112: una passiva con una condizione d'uso vale solo usando: non dà portata."""
    from app import status_istanze as SI
    invoca = nuova(client, master, "attiva", "Invoca 213")
    spada = nuova(client, master, "skill", "Spada 213")
    con = nuova(client, master, "passiva", "Convocabile in battaglia", flags=["portata"], vale_usando_id=spada,
                dati={"portata": [{"abilita_id": invoca}]})
    senza = nuova(client, master, "passiva", "Convocabile", flags=["portata"], dati={"portata": [{"abilita_id": invoca}]})
    dai_titolo(client, master, 2, titolo(client, master, "Scudiero", concessioni=[vincolata(con)])["id"])
    dai_titolo(client, master, 3, titolo(client, master, "Cavaliere", concessioni=[vincolata(senza)])["id"])
    with SessionLocal() as db:
        assert not SI.raggiunto_da(db, db.get(Character, 2), invoca)
        assert SI.raggiunto_da(db, db.get(Character, 3), invoca)


# ================================================================ la revisione 0055

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0055").module


def test_revision_0055_goes_back_and_forth(client, master, caplog):
    """La 0055 divide le pile di un oggetto impilabile con cariche in copie da 1, ognuna con le cariche della pila, lo
    rende non impilabile e aggiunge il vincolo; tornando indietro il vincolo si toglie e le copie restano."""
    rev = revisione()
    assert (rev.revision, rev.down_revision) == ("0055", "0054")
    testo = open(rev.__file__, encoding="utf-8").read()
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo
    bere = nuova(client, master, "attiva", "Sorso 0055", mech=BERE)
    oid = _bacchetta(client, master, "Fiala 0055")
    comportamenti(client, master, oid, uso={"abilita_id": bere, "cariche": 3})
    [iid] = dai_oggetto(client, master, oid, "pg", 1)["ids"]
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0054")
    assert "restano non impilabili" in caplog.text
    with engine.connect() as conn:
        assert "ck_oggetto_impilabile_cariche" not in {c["name"] for c in inspect(conn).get_check_constraints("oggetto")}
    engine.dispose()
    with SessionLocal() as db:  # i dati di prima: una pila con cariche, come la permetteva la 0054
        db.get(Oggetto, oid).impilabile = True
        ist = db.get(OggettoIstanza, iid)
        ist.quantita, ist.cariche_spese, ist.ricarica_s = 3, 1, 30.0
        db.commit()
    caplog.clear()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        assert prepara(config.DATABASE_URL, copia=False)["da"] == "0054"
    assert "1 definizioni non si impilano più" in caplog.text and "2 copie in più" in caplog.text
    assert verifica(engine) == []
    with SessionLocal() as db:
        assert not db.get(Oggetto, oid).impilabile
        copie = db.scalars(select(OggettoIstanza).where(OggettoIstanza.oggetto_id == oid)).all()
        assert [(c.quantita, c.cariche_spese, c.ricarica_s, c.pg_id) for c in copie] == [(1, 1, 30.0, 1)] * 3
    with engine.connect() as conn:
        assert "ck_oggetto_impilabile_cariche" in {c["name"] for c in inspect(conn).get_check_constraints("oggetto")}
        with Operations.context(MigrationContext.configure(conn)):  # rieseguita: tutto c'è già, nulla da fare
            rev.upgrade()
    engine.dispose()
    assert verifica(engine) == []
