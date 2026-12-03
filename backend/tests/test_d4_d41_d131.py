"""Pacchetto A (motore): l'immunità a uno status (D4, D41) e una sola forma di applicazione (D4, D131).

- D4, D41: «immunità» è un comportamento di un'abilità passiva, con il suo dato (D121): uno o più status per id. Chi
  la possiede non riceve quegli status né i loro derivati, e non subisce il loro danno (il danno di «Veleno forte» è
  anche danno da Veleno). Vale in scontro e fuori, chiunque applichi lo status; uno status la dà concedendo la passiva;
- D4, D131: l'effetto «applica status» di una meccanica ha l'applicazione nella forma comune (status, durata, stack,
  intensità, probabilità); la forma di prima si legge ancora e diventa quella comune; la revisione 0052 converte le
  meccaniche salvate e aggiunge il dato «status» di un comportamento."""
import logging
import random

import pytest
from alembic import command
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, select

from app import config
from app import engine as E
from app import mech as MECH
from app import status
from app import status_istanze as SI
from app import tipi_danno as TD
from app.db import SessionLocal, engine
from app.models import Abilita, AbilitaDato, Character
from conftest import status_seed
from migrations.runner import _config, prepara, verifica
from test_d112_b import c, scontro
from test_d112_e import nuovo_status, vincolata
from test_passo7a import crea
from test_passo7b import nuova
from test_passo9 import dai as dai_titolo
from test_passo9 import titolo
from test_status import sid

pytestmark = pytest.mark.usefixtures("senza_esempi")

A = "/api/abilita"
ST_PG = "/api/status/portatori/pg"


def immunita(client, master, nome, *status_ids, atteso=201):
    r = client.post(A, json={"tipo": "passiva", "nome": nome, "flags": ["immunita"],
                             "dati": {"immunita": [{"status_id": i} for i in status_ids]}}, headers=master)
    assert r.status_code == atteso, r.text
    return r.json()


def veleno_forte() -> int:
    with SessionLocal() as db:
        forte = status.crea(db, "Veleno forte", parent_id=sid("Veleno"), danno_proprio=True).voce_id
        db.commit()
    return forte


def immune_kelvin(client, master, *status_ids) -> int:
    """Kelvin (PG 1) riceve dal titolo «Antidoto vivente» una passiva di immunità agli status indicati."""
    aid = immunita(client, master, "Sangue puro", *status_ids)["id"]
    dai_titolo(client, master, 1, titolo(client, master, "Antidoto vivente", concessioni=[vincolata(aid)])["id"])
    return aid


def addosso(client, master, status_id) -> list[dict]:
    return [x for x in client.get(f"{ST_PG}/1", headers=master).json()["status"] if x["status_id"] == status_id]


# ================================================================ D4, D41: l'immunità

def test_immunity_is_a_passive_behaviour_with_a_list_of_statuses_as_its_datum(client, master):
    """D121: il dato dell'immunità è una lista di status del catalogo, per id, obbligatoria."""
    veleno = sid("Veleno")
    r = immunita(client, master, "Sangue puro", veleno)
    d = next(a for a in r["abilita"] if a["id"] == r["id"])
    assert d["flags"] == ["immunita"] and d["dati"] == {"immunita": [{"status_id": veleno, "nome": "Veleno"}]}
    assert "status" in immunita(client, master, "Senza dato", atteso=422)["detail"]
    assert "status del catalogo" in immunita(client, master, "Fantasma", 10 ** 6, atteso=422)["detail"]
    with SessionLocal() as db:
        [riga] = db.scalars(select(AbilitaDato).where(AbilitaDato.abilita_id == r["id"])).all()
        assert (riga.comportamento, riga.status_id, riga.tipo_danno_voce_id) == ("immunita", veleno, None)
    # su un'abilità attiva no: i comportamenti sono delle passive (D83)
    assert client.post(A, json={"tipo": "attiva", "nome": "Colpo", "flags": ["immunita"]}, headers=master).status_code == 422


def test_whoever_is_immune_to_poison_does_not_receive_it_nor_its_derivatives_in_a_fight(client, master):
    """D4: l'immunità segue la derivazione: immune al Veleno è immune al «Veleno forte», non il contrario."""
    veleno, forte = sid("Veleno"), veleno_forte()
    immune_kelvin(client, master, veleno)
    s = scontro()
    with SessionLocal() as db:
        s["catalogo_status"] = status.per_scontro(db)
    ctx = E.Ctx(s, None, random.Random(0))
    assert E.add_status(ctx, c(s, "n1"), c(s), veleno, durata_s=60) is None
    assert E.add_status(ctx, c(s, "n1"), c(s), forte, durata_s=60) is None
    assert not c(s)["status"] and "Kelvin è immune a Veleno." in [r["t"] for r in s["registro"]]
    # al lupo, che non è immune, arriva
    assert E.add_status(ctx, c(s), c(s, "n1"), veleno, durata_s=60) is not None


def test_immunity_to_the_derivative_does_not_cover_the_parent():
    tab = status_seed()
    veleno = tab["nomi"]["veleno"]
    forte = 9201
    tab["def"][str(forte)] = {**tab["def"][str(veleno)], "id": forte, "nome": "Veleno forte",
                              "catena": [forte, *tab["def"][str(veleno)]["catena"]]}
    assert status.immune(tab, forte, [veleno]) and status.immune(tab, veleno, [veleno])
    assert not status.immune(tab, veleno, [forte])


def _danno(s, tipo) -> float:
    return E.deal(E.Ctx(s, None, random.Random(0)), c(s, "n1"), c(s), 100, tipo, can_crit=False, dot=True)


def test_whoever_is_immune_to_poison_takes_no_poison_damage_and_follows_derivation(client, master):
    """D41: chi è immune allo status Veleno è immune al suo danno; il danno di «Veleno forte» è anche danno da Veleno.
    Decide l'unica funzione della copertura (D121): gli altri danni arrivano, e il danno puro pure."""
    veleno, forte = sid("Veleno"), veleno_forte()
    immune_kelvin(client, master, veleno)
    s = scontro()
    with SessionLocal() as db:
        s["catalogo_status"] = status.per_scontro(db)
    assert _danno(s, TD.rif_voce(veleno)) == 0 and _danno(s, TD.rif_voce(forte)) == 0
    assert _danno(s, "fisico") == 100 and _danno(s, TD.PURO) == 100
    assert any("immune a Veleno" in r["t"] for r in s["registro"])


def test_a_poison_already_on_does_not_hurt_an_immune_bearer_at_the_start_of_the_turn(client, master):
    """D41: il danno a turno di uno status è il suo danno: chi è immune non lo subisce."""
    veleno = sid("Veleno")
    immune_kelvin(client, master, veleno)
    s = scontro()
    with SessionLocal() as db:
        s["catalogo_status"] = status.per_scontro(db)
    c(s)["status"].append({"nome": "Veleno", "status_id": veleno, "stack": 1, "turni": 3, "durata_s": 18, "valore": 50,
                           "stat": TD.rif_voce(veleno), "mod": {"tick_danno": True}, "polarita": "cattivo"})
    E.scatto_status(E.Ctx(s, None, random.Random(0)), c(s), c(s)["status"][0])
    assert c(s)["hp"] == 2000


def test_a_status_gives_immunity_by_granting_the_passive(client, master):
    """D113: uno status che rende immuni lo fa concedendo la passiva di immunità, come ogni status che concede."""
    veleno = sid("Veleno")
    aid = immunita(client, master, "Sangue puro", veleno)["id"]
    antidoto = nuovo_status(client, master, "Antidoto", vincolata(aid))
    r = client.post(f"{ST_PG}/1", json={"status": antidoto, "perenne": True}, headers=master)
    assert r.status_code == 201, r.text
    r = client.post(f"{ST_PG}/1", json={"status": veleno, "durata_s": 60}, headers=master)
    assert r.status_code == 201 and addosso(client, master, veleno) == []


def test_out_of_a_fight_the_master_and_the_grants_respect_immunity(client, master):
    """D4, D52: fuori da uno scontro valgono le stesse regole: il Master che applica a mano, una concessione che
    consegna lo status non lo mettono addosso a chi è immune."""
    veleno, forte = sid("Veleno"), veleno_forte()
    immune_kelvin(client, master, veleno)
    r = client.post(f"{ST_PG}/1", json={"status": forte, "durata_s": 60}, headers=master)
    assert r.status_code == 201, r.text
    assert addosso(client, master, forte) == [] and any("immune" in t for t in r.json()["registro"])
    morso = nuovo_status(client, master, "Morso del serpente", {"oggetto_id": veleno, "parametri": {"durata_s": 600}})
    client.post(f"{ST_PG}/1", json={"status": morso, "perenne": True}, headers=master)
    assert addosso(client, master, veleno) == []
    with SessionLocal() as db:
        assert SI.immune(db, db.get(Character, 1), forte) and not SI.immune(db, db.get(Character, 1), sid("Bagnato"))


# ================================================================ D4, D131: una sola forma di applicazione

def test_the_old_form_of_an_ability_application_becomes_the_common_one():
    """D131: status, stack, turni e intensità sull'azione e la probabilità sull'effetto diventano l'applicazione
    comune; turni 0 (finché non viene rimosso) diventa «perenne», «finché lo mantiene» resta tale."""
    vecchia = {"azione": {"op": "status_applica", "status": "Veleno", "stack": 2, "turni": 3, "valore": 5},
               "probabilita": 40}
    nuova_ = MECH.applicazione_comune(vecchia)
    assert nuova_["azione"] == {"op": "status_applica", "applicazione": {
        "status_id": "Veleno", "stack": 2, "valore": 5, "durata_s": 18, "probabilita": 40}}
    assert nuova_["probabilita"] == 100 and vecchia["azione"]["status"] == "Veleno"  # l'originale non cambia
    assert MECH.applicazione_comune({"azione": {"op": "status_applica", "status": "X"}})["azione"]["applicazione"]["perenne"]
    assert MECH.applicazione_comune({"azione": {"op": "status_applica", "status": "X", "finche_origine": True}})[
        "azione"]["applicazione"]["finche_origine"]
    altro = {"azione": {"op": "danno"}, "probabilita": 40}
    assert MECH.applicazione_comune(altro) is altro


def test_the_application_of_an_ability_is_the_shape_of_every_application(client, master):
    """D4, D131: la meccanica salvata indica lo status per id dentro l'applicazione; i campi sono quelli di
    `applicazione.Applicazione`, la forma del Master e di «alla scadenza applica»."""
    from app.applicazione import Applicazione
    r = crea(client, master, tipo="attiva", nome="Tossina", mech={
        "v": 1, "tipo": "skill", "tiro_colpire": False,
        "effetti": [{"azione": {"op": "status_applica", "applicazione": {"status_id": "Veleno", "durata_s": 30,
                                                                         "stack": 2, "valore": 4, "probabilita": 50}}}]})
    [e] = next(a for a in r["abilita"] if a["id"] == r["id"])["mech"]["effetti"]
    ap = e["azione"]["applicazione"]
    assert set(ap) == set(Applicazione.model_fields) and ap["status_id"] == sid("Veleno")
    assert (ap["durata_s"], ap["stack"], ap["valore"], ap["probabilita"], e["probabilita"]) == (30, 2, 4, 50, 100)
    # una probabilità sull'effetto insieme all'applicazione, o i campi di prima, non si salvano
    for corpo in ({"applicazione": {"status_id": "Veleno"}, "status": "Veleno"},):
        bad = client.post(A, json={"tipo": "attiva", "nome": "Doppia", "mech": {
            "v": 1, "tipo": "skill", "effetti": [{"azione": {"op": "status_applica", **corpo}}]}}, headers=master)
        assert bad.status_code == 422 and "applicazione" in bad.json()["detail"]
    bad = client.post(A, json={"tipo": "attiva", "nome": "Doppia", "mech": {
        "v": 1, "tipo": "skill", "effetti": [{"azione": {"op": "status_applica", "applicazione": {"status_id": "Veleno"}},
                                              "probabilita": 30}]}}, headers=master)
    assert bad.status_code == 422 and "applicazione" in bad.json()["detail"]


def test_an_empty_duration_is_the_suggested_one_and_the_probability_is_rolled_like_the_effects():
    """D131: la durata vuota è quella suggerita dallo status (poi perenne), come per il Master; la probabilità
    dell'applicazione si tira dove si tirava quella dell'effetto."""
    tab = status_seed()
    veleno = tab["nomi"]["veleno"]
    tab["def"][str(veleno)]["durata_suggerita_s"] = 30
    m = {"v": 1, "tipo": "skill", "tiro_colpire": False,
         "effetti": [{"azione": {"op": "status_applica", "applicazione": {"status_id": veleno, "probabilita": 40}}}]}
    io = E.combatant("p1", "Dante", "alleati", 100, stat_vals={"iniziativa": 50},
                     abilita=[{"nome": "Tossina", "grado": 1, "efficacia": 1, "mech": m}])
    lupo = E.combatant("n1", "Lupo", "nemici", 100, stat_vals={"iniziativa": 1})
    s = E.new_state([io, lupo], status=tab)
    E.start(s, random.Random(1), tiri={"ini:p1": 20, "ini:n1": 1})
    r = E.act(s, {"attore": "p1", "abilita": "Tossina", "bersagli": ["n1"], "forza": True}, random.Random(1),
              tiri={"proc:a.0:n1": 41}, reactions=False)
    assert [q["soglia"] for q in r["richieste"] if q["key"].startswith("proc:")] == [40]
    assert not s["combattenti"]["n1"]["status"]
    E.act(s, {"attore": "p1", "abilita": "Tossina", "bersagli": ["n1"], "forza": True}, random.Random(1),
          tiri={"proc:a.0:n1": 40}, reactions=False)
    [st] = s["combattenti"]["n1"]["status"]
    assert st["durata_s"] == 30


# ================================================================ la revisione 0052

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0052").module


def test_revision_0052_converts_there_and_back_and_keeps_the_behaviour():
    rev = revisione()
    vecchia = {"effetti": [{"azione": {"op": "status_applica", "status": "voce:7", "stack": 2, "turni": 3, "stat": "",
                                       "valore": 5.0}, "probabilita": 40.0,
                            "figli": [{"azione": {"op": "status_applica", "status": "voce:8", "stack": 1, "turni": 0,
                                                  "valore": 0.0}, "probabilita": 100.0}]},
                           {"azione": {"op": "danno"}, "probabilita": 30.0}],
               "interazioni": [{"effetto": {"azione": {"op": "status_applica", "status": "voce:9",
                                                       "finche_origine": True}}}]}
    nuova_, n = rev.avanti(vecchia)
    assert n == 3
    e = nuova_["effetti"][0]
    assert e["azione"]["applicazione"] == {"durata_s": 18, "perenne": False, "stack": 2, "valore": 5.0, "status_id": 7,
                                           "finche_origine": False, "probabilita": 40.0} and e["probabilita"] == 100.0
    assert e["figli"][0]["azione"]["applicazione"]["perenne"] and nuova_["effetti"][1]["probabilita"] == 30.0
    assert nuova_["interazioni"][0]["effetto"]["azione"]["applicazione"]["finche_origine"]
    assert rev.avanti(nuova_) == (nuova_, 0)  # idempotente
    # la meccanica convertita è quella che il programma salva: si rilegge senza errori, uguale
    m, errori = MECH.parse({"v": 1, "tipo": "skill", "effetti": nuova_["effetti"][:1]})
    assert not errori
    indietro, n, vuote = rev.indietro(nuova_)
    assert (n, vuote) == (3, 0) and indietro["effetti"][0]["azione"]["status"] == "voce:7"
    assert (indietro["effetti"][0]["azione"]["turni"], indietro["effetti"][0]["probabilita"]) == (3, 40.0)
    assert rev.avanti(indietro)[0]["effetti"] == nuova_["effetti"]  # andata e ritorno: la stessa meccanica


def test_revision_0052_goes_back_and_forth(client, master, caplog):
    rev = revisione()
    assert (rev.revision, rev.down_revision) == ("0052", "0051")
    testo = open(rev.__file__, encoding="utf-8").read()
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo
    veleno = sid("Veleno")
    imm = immunita(client, master, "Sangue puro", veleno)["id"]
    tossina = crea(client, master, tipo="attiva", nome="Tossina 0052", mech={
        "v": 1, "tipo": "skill", "tiro_colpire": False,
        "effetti": [{"azione": {"op": "status_applica", "status": "Veleno", "turni": 3}}]})["id"]
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0051")
    assert "immunità" in caplog.text
    with engine.connect() as conn:
        assert "status_id" not in {c["name"] for c in inspect(conn).get_columns("abilita_dato")}
    engine.dispose()
    with SessionLocal() as db:
        az = db.get(Abilita, tossina).mech["effetti"][0]["azione"]
        assert (az["status"], az["turni"], "applicazione" in az) == (TD.rif_voce(veleno), 3, False)
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0051"
    assert verifica(engine) == []
    with SessionLocal() as db:
        ap = db.get(Abilita, tossina).mech["effetti"][0]["azione"]["applicazione"]
        assert (ap["status_id"], ap["durata_s"]) == (veleno, 18)
        assert db.get(Abilita, imm) is not None
    with engine.connect() as conn:  # rieseguita: nulla da fare
        with Operations.context(MigrationContext.configure(conn)):
            rev.upgrade()
    engine.dispose()
    assert verifica(engine) == []
