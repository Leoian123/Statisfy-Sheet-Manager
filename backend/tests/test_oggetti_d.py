"""Oggetti, le risposte alle domande sugli oggetti (D171–D180, docs/migrazione/REGOLE/oggetti.md).

- la difesa dell'armatura è un parametro delle formule di Difesa, Difesa magica e Blocco (D171);
- per un oggetto le concessioni di abilità e status nascono vincolate, se non dicono altro (D172);
- una concessione non vincolata di un oggetto si consegna una volta sola per definizione (D173);
- l'uso di un oggetto può essere un incantesimo, al grado scritto sull'oggetto (D174);
- due oggetti con lo stesso uso condividono la ricarica (D176);
- i requisiti si confrontano senza ciò che l'oggetto stesso dà (D177);
- si impilano solo copie con la stessa durabilità (D179);
- il giocatore passa ad altri PG e butta gli oggetti del suo personaggio (D180);
- la revisione 0051 avanti e indietro."""
import logging

import pytest
from alembic import command
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, select

from app import config
from app import consegne as CG
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Character, Concessione, Oggetto, OggettoIstanza
from app.routers.scontri import pg_combatant
from migrations.runner import _config, prepara, verifica
from test_oggetti_a import CAT, O, dai, istanze, nuovo, sezione, sposta
from test_oggetti_b import PG, comportamenti, copia, indossa, passiva, possiede, togli, una
from test_passo7a import cat as cat_abilita, crea, dio, sfera
from test_passo7b import nuova, scheda
from test_passo7d import CURA, fede
from test_passo8 import derivata, pg_id, stat_id
from test_passo9 import def_titolo, titolo

BERE = {"v": 1, "tipo": "skill", "tiro_colpire": False, "cooldown": {"valore": 3, "unita": "turni"},
        "effetti": [{"bersaglio": {"lato": "se"}, "azione": {"op": "cura"}, "formula": {"base": "fissa", "min": 5}}]}


def armatura(derivata_: str, parametro: str, valore: float) -> dict:
    return {"bersaglio_tipo": "derivata", "derivata": derivata_, "parametro": parametro, "tipo": "somma",
            "valore": valore}


def definizione(client, h, oid: int) -> dict:
    return next(o for o in sezione(client, h)["oggetti"] if o["id"] == oid)


# ---------------------------------------------------------------- D171

def test_armour_defence_is_a_formula_parameter_that_scales_with_the_stat(client, master):
    """D171: Difesa = VIT/10 + difesa dell'armatura × (1 + VIT/100), Difesa magica lo stesso con INT, Blocco = blocco
    dello scudo + STR/40 solo se il blocco dello scudo è più di 0; il parametro vale 0 se nessuna fonte lo dà, e
    l'armatura fa `somma` sul parametro, non sul valore finale."""
    voc = client.get("/api/catalogo/modificatori", headers=master).json()
    param = {d["chiave"]: {p["nome"]: p["predefinito"] for p in d["parametri"]} for d in voc["derivate"]}
    assert param["difesa"] == {"armatura": 0} and param["difesaMag"] == {"armatura": 0}
    assert param["blocco"] == {"scudo": 0, "tetto": 75}
    pid = pg_id(client, master, "Kelvin")
    c = scheda(client, master, pid)
    vit, int_, str_ = (c["totals"][k] for k in ("VIT", "INT", "STR"))
    assert derivata(c, "difesa")["value"] == pytest.approx(vit / 10, abs=0.06)
    assert derivata(c, "blocco")["value"] == 0  # senza scudo nemmeno STR/40
    corazza = passiva(client, master, "Corazza di prova D171", armatura("difesa", "armatura", 5),
                      armatura("difesaMag", "armatura", 3))
    scudo = passiva(client, master, "Scudo di prova D171", armatura("blocco", "scudo", 4))
    oid, iid = una(client, master, "Corazza D171", pid, slot=[["torso"]])
    sid, sc = una(client, master, "Scudo D171", pid, slot=[["manoSecondaria"]])
    comportamenti(client, master, oid, concessioni=[{"oggetto_id": corazza, "vincolata": True}])
    comportamenti(client, master, sid, concessioni=[{"oggetto_id": scudo, "vincolata": True}])
    indossa(client, master, pid, iid)
    indossa(client, master, pid, sc)
    c = scheda(client, master, pid)
    assert derivata(c, "difesa")["value"] == pytest.approx(vit / 10 + 5 * (1 + vit / 100), abs=0.06)
    assert derivata(c, "difesaMag")["value"] == pytest.approx(int_ / 10 + 3 * (1 + int_ / 100), abs=0.06)
    assert derivata(c, "blocco")["value"] == pytest.approx(min(75, 4 + str_ / 40), abs=0.06)  # il tetto resta
    togli(client, master, pid, iid)
    assert derivata(scheda(client, master, pid), "difesa")["value"] == pytest.approx(vit / 10, abs=0.06)


# ---------------------------------------------------------------- D172

def test_an_item_proposes_bound_grants_of_abilities_and_status_but_never_of_items(client, master):
    """D172: per un oggetto una concessione di abilità o di status che non dice se è vincolata nasce vincolata; il
    Master può scegliere «non vincolata». Un oggetto concesso resta mai vincolato (D170); le altre fonti come prima
    (D80)."""
    assert sezione(client, master)["vincolata_proposta"] is True
    vista = passiva(client, master, "Vista D172", {"bersaglio_tipo": "derivata", "derivata": "critico",
                                                   "tipo": "somma", "valore": 1})
    freccia = nuovo(client, master, nome="Freccia D172", impilabile=True)["id"]
    oid = nuovo(client, master, nome="Faretra D172", slot=[["mantello"]])["id"]
    r = comportamenti(client, master, oid, concessioni=[{"oggetto_id": vista}, {"oggetto_id": freccia}],
                      bonus=[{"modificatori": [{"bersaglio_tipo": "derivata", "derivata": "critico", "tipo": "somma",
                                                "valore": 1}]}])
    righe = {x["oggetto_id"]: x["vincolata"] for x in definizione(client, master, oid)["concessioni"]}
    assert righe[vista] is True and righe[freccia] is False
    assert len(righe) == 3 and list(righe.values()).count(True) == 2  # anche il bonus: una passiva vincolata
    assert r["note"] == []
    comportamenti(client, master, oid, concessioni=[{"oggetto_id": vista, "vincolata": False}])
    assert [x["vincolata"] for x in definizione(client, master, oid)["concessioni"]] == [False]
    t = titolo(client, master, "Osservatore D172", concessioni=[{"oggetto_id": vista}])
    assert [x["vincolata"] for x in def_titolo(t)["concessioni"]] == [False]  # le altre fonti restano come sono


# ---------------------------------------------------------------- D173

def test_an_unbound_item_grant_is_delivered_once_per_definition(client, master):
    """D173: una concessione non vincolata di un oggetto si consegna la prima volta che il personaggio entra nello
    stato dichiarato con un oggetto di quella definizione. Togliere e rimettere l'oggetto, o indossarne un'altra
    copia, non consegna di nuovo; lo stesso per una riga di statistica non vincolata."""
    pid = pg_id(client, master, "Kelvin")
    scherma = nuova(client, master, "skill", "Scherma D173")
    vit = stat_id(client, master, "VIT")
    oid, iid = una(client, master, "Anello D173", pid, slot=[["anello1"], ["anello2"]])
    comportamenti(client, master, oid, concessioni=[{"oggetto_id": scherma, "vincolata": False}],
                  statistiche=[{"statistica_id": vit, "valore": 2, "vincolata": False}])
    v0 = scheda(client, master, pid)["totals"]["VIT"]
    r = indossa(client, master, pid, iid)
    assert any("Scherma D173" in n for n in r["note"])
    assert len(possiede(pid, scherma)) == 1 and scheda(client, master, pid)["totals"]["VIT"] == v0 + 2
    togli(client, master, pid, iid)
    r = indossa(client, master, pid, iid)  # rimesso: nulla di nuovo, nemmeno un insight
    assert r["note"] == []
    seconda = dai(client, master, oid, "pg", pid)["ids"][0]
    togli(client, master, pid, iid)
    assert indossa(client, master, pid, seconda)["note"] == []  # un'altra copia della stessa definizione
    assert len(possiede(pid, scherma)) == 1 and scheda(client, master, pid)["totals"]["VIT"] == v0 + 2
    with SessionLocal() as db:
        c = db.scalar(select(Concessione).where(Concessione.fonte_id == oid))
        assert CG.quante(db, db.get(Character, pid), c.id) == 1


def test_a_delivery_limit_written_on_an_item_grant_wins_over_once(client, master):
    """D184: una sola consegna (D173) è il predefinito; un limite scritto dal Master sulla concessione lo sostituisce."""
    pid = pg_id(client, master, "Kelvin")
    oid, iid = una(client, master, "Anello D184", pid, slot=[["anello1"], ["anello2"]])
    passiva_ = passiva(client, master, "Dono D184", {"bersaglio_tipo": "derivata", "derivata": "critico",
                                                     "tipo": "somma", "valore": 1})
    comportamenti(client, master, oid, concessioni=[{"oggetto_id": passiva_, "vincolata": False, "limite_consegne": 3}])
    for _ in range(4):
        indossa(client, master, pid, iid)
        togli(client, master, pid, iid)
    with SessionLocal() as db:
        c = db.scalar(select(Concessione).where(Concessione.fonte_id == oid))
        assert CG.quante(db, db.get(Character, pid), c.id) == 3


# ---------------------------------------------------------------- D174

def test_an_item_use_can_be_a_spell_at_the_grade_written_on_the_item(client, master, p1):
    """D174: l'uso di un oggetto può essere un incantesimo del catalogo; la definizione dice a che grado lo lancia,
    e il grado di chi la usa non conta: anche chi non ha la sfera la usa. Una passiva non si usa."""
    cat = cat_abilita(client, master)
    vis = sfera(cat, "Vis")
    mech = M(EFF("danno", F("fissa", tipo="Vis", min=10, molt="grado_sfera")), mp=0, tiro_colpire=False)
    fiamma = nuova(client, master, "incantesimo", "Fiamma D174", sfere=[vis], mech=mech, livello_lancio=3)
    oid = nuovo(client, master, nome="Pergamena D174", impilabile=True)["id"]
    r = comportamenti(client, master, oid, uso={"abilita_id": fiamma, "grado": 4, "consuma": True})
    assert next(o for o in r["oggetti"] if o["id"] == oid)["uso"]["grado"] == 4
    assert fiamma in [u["id"] for u in r["usi"]]  # l'editor offre anche gli incantesimi
    pid = pg_id(client, master, "Kelvin")
    iid = dai(client, master, oid, "pg", pid, 2)["ids"][0]
    with SessionLocal() as db:
        uso = next(x for x in pg_combatant(db.get(Character, pid))["abilita"] if x.get("oggetto_istanza_id") == iid)
    assert (uso["grado"], uso["gradi_sfere"], uso["livello_lancio"]) == (4, {str(vis): 4}, 3)
    corpo = {"bersaglio": {"tipo": "voce", "nome": "Fantoccio"}}
    stima = client.post(f"{PG}/{pid}/oggetti/{iid}/usa/anteprima", json=corpo, headers=p1)
    assert stima.status_code == 200, stima.text
    assert stima.json()["stima"]["Fantoccio"]["danno"] == [40, 40]  # 10 × il grado 4 della pergamena
    r = client.post(f"{PG}/{pid}/oggetti/{iid}/usa", json=corpo, headers=p1)
    assert r.status_code == 200, r.text
    assert r.json()["consumata"]
    assert copia(client, master, pid, iid)["quantita"] == 1
    cura = passiva(client, master, "Non si legge D174", {"bersaglio_tipo": "derivata", "derivata": "critico",
                                                         "tipo": "somma", "valore": 1})
    assert "non si usa" in comportamenti(client, master, oid, atteso=422, uso={"abilita_id": cura})["detail"]
    assert comportamenti(client, master, oid, atteso=422, uso={"abilita_id": fiamma, "grado": 0})


@pytest.mark.usefixtures("senza_esempi")
def test_an_item_use_can_be_a_miracle_with_the_faith_of_who_uses_it(client, master):
    """D182: l'uso di un oggetto può essere un miracolo; la sua potenza viene dalla Fede di chi usa l'oggetto, anche se
    non conosce il miracolo, al grado scritto sull'oggetto (D174)."""
    aid = crea(client, master, tipo="miracolo", nome="Cura D182", dio_id=dio(cat_abilita(client, master), "Solaria"),
               mech=CURA, potenza_a=50, potenza_b=0.1)["id"]
    oid = nuovo(client, master, nome="Reliquia D182", impilabile=True)["id"]
    comportamenti(client, master, oid, uso={"abilita_id": aid, "grado": 2, "consuma": True})
    pid = pg_id(client, master, "Kelvin")
    iid = dai(client, master, oid, "pg", pid)["ids"][0]

    def uso():
        with SessionLocal() as db:
            return next(x for x in pg_combatant(db.get(Character, pid))["abilita"] if x.get("oggetto_istanza_id") == iid)
    fede(client, master, pid, 120)
    u = uso()
    assert (u["tipo_abilita"], u["grado"]) == ("miracolo", 2)
    assert (u["potenza"]["a"], u["potenza"]["b"], u["potenza"]["fede"]) == (50, 0.1, 120)
    stats = [{**x, "iniziale": 200} if x["code"] == "FED" else x for x in scheda(client, master, pid)["stats"]]
    assert client.patch(f"/api/characters/{pid}", headers=master, json={"stats": stats}).status_code == 200
    assert uso()["potenza"]["fede"] == 200  # è la Fede di chi la usa


# ---------------------------------------------------------------- D176

def test_two_items_with_the_same_use_share_the_cooldown(client, master, p1):
    """D176, D86: la ricarica è dell'abilità; due oggetti diversi con la stessa abilità come uso vanno in ricarica
    insieme."""
    pid = pg_id(client, master, "Kelvin")
    sorso = nuova(client, master, "attiva", "Sorso D176", mech=BERE)
    a = nuovo(client, master, nome="Pozione rossa D176")["id"]
    b = nuovo(client, master, nome="Pozione blu D176")["id"]
    for oid in (a, b):
        comportamenti(client, master, oid, uso={"abilita_id": sorso})
    ia, ib = dai(client, master, a, "pg", pid)["ids"][0], dai(client, master, b, "pg", pid)["ids"][0]
    assert client.post(f"{PG}/{pid}/oggetti/{ia}/usa", json={}, headers=p1).status_code == 200
    r = client.post(f"{PG}/{pid}/oggetti/{ib}/usa", json={}, headers=p1)
    assert r.status_code == 422 and "ricarica" in r.json()["detail"]


# ---------------------------------------------------------------- D177

def test_requirements_are_checked_without_what_the_item_itself_gives(client, master):
    """D177: il confronto con i requisiti usa i valori del personaggio senza i contributi dell'oggetto di cui si
    guardano i requisiti (un guanto +5 STR che chiede STR 30 non è raggiunto con STR 25); quelli degli altri oggetti
    contano. I requisiti restano mostrati e non vietano nulla."""
    pid = pg_id(client, master, "Kelvin")
    str_id = stat_id(client, master, "STR")
    s0 = scheda(client, master, pid)["totals"]["STR"]
    oid, iid = una(client, master, "Guanto D177", pid, slot=[["mani"]],
                   requisiti=[{"statistica_id": str_id, "valore": s0 + 3}])
    comportamenti(client, master, oid, statistiche=[{"statistica_id": str_id, "valore": 5, "vincolata": True}])
    indossa(client, master, pid, iid)  # non vieta nulla
    assert scheda(client, master, pid)["totals"]["STR"] == s0 + 5
    assert copia(client, master, pid, iid)["requisiti_mancanti"] == [
        {"statistica_id": str_id, "codice": "STR", "richiesto": s0 + 3, "attuale": s0}]
    bid, bi = una(client, master, "Bracciale D177", pid, slot=[["polsi"]])
    comportamenti(client, master, bid, statistiche=[{"statistica_id": str_id, "valore": 5, "vincolata": True}])
    indossa(client, master, pid, bi)  # un altro oggetto: il suo bonus conta
    assert copia(client, master, pid, iid)["requisiti_mancanti"] == []


def test_what_an_item_already_delivered_for_good_counts_for_its_requirements(client, master):
    """D186: per i requisiti (D177) si toglie solo ciò che vale finché si ha l'oggetto; ciò che l'oggetto ha già
    consegnato per sempre (non vincolato) è del personaggio e conta."""
    pid = pg_id(client, master, "Kelvin")
    str_id = stat_id(client, master, "STR")
    s0 = scheda(client, master, pid)["totals"]["STR"]
    oid, iid = una(client, master, "Guanto D186", pid, slot=[["mani"]],
                   requisiti=[{"statistica_id": str_id, "valore": s0 + 3}])
    comportamenti(client, master, oid, statistiche=[{"statistica_id": str_id, "valore": 5, "vincolata": False}])
    indossa(client, master, pid, iid)
    assert scheda(client, master, pid)["totals"]["STR"] == s0 + 5
    assert copia(client, master, pid, iid)["requisiti_mancanti"] == []


# ---------------------------------------------------------------- D179

def test_copies_with_different_durability_stay_in_separate_stacks(client, master):
    """D179 (scelta 3022): copie di un oggetto impilabile con durabilità attuale diversa non si uniscono, né quando
    se ne danno altre né quando passano a chi ha già una pila."""
    kel, cor = pg_id(client, master, "Kelvin"), pg_id(client, master, "Corax")
    oid = nuovo(client, master, nome="Torcia D179", impilabile=True, durabilita_max=10)["id"]
    usurata = dai(client, master, oid, "pg", kel, 2)["ids"][0]
    with SessionLocal() as db:
        db.get(OggettoIstanza, usurata).durabilita = 4
        db.commit()
    nuova_ = dai(client, master, oid, "pg", kel, 3)["ids"][0]
    assert nuova_ != usurata
    assert sorted((x["quantita"], x["durabilita"]) for x in istanze(client, master, "pg", kel)
                  if x["oggetto_id"] == oid) == [(2, 4), (3, 10)]
    dai(client, master, oid, "pg", cor, 1)
    r = sposta(client, master, usurata, "pg", cor)
    assert sorted((x["quantita"], x["durabilita"]) for x in r["a"]["istanze"] if x["oggetto_id"] == oid) == \
        [(1, 10), (2, 4)]


# ---------------------------------------------------------------- D180

def test_the_player_passes_and_throws_away_the_items_of_their_own_pg(client, master, p1, p2):
    """D180: il giocatore passa un oggetto del suo PG (o una parte della pila) a un altro PG, e lo butta. Non tocca
    gli oggetti di altri portatori; dare dal catalogo resta del Master."""
    kel, eric = pg_id(client, master, "Kelvin"), pg_id(client, master, "Eric")  # di giocatore1, di giocatore2
    oid = nuovo(client, master, nome="Gemma D180", impilabile=True)["id"]
    iid = dai(client, master, oid, "pg", kel, 10)["ids"][0]
    dest = client.get(f"{PG}/{kel}/oggetti/destinatari", headers=p1)
    assert dest.status_code == 200 and eric in [x["id"] for x in dest.json()["pg"]]
    assert kel not in [x["id"] for x in dest.json()["pg"]]
    r = client.post(f"{PG}/{kel}/oggetti/{iid}/passa", json={"pg_id": eric, "quantita": 3}, headers=p1)
    assert r.status_code == 200, r.text
    assert [x["quantita"] for x in r.json()["character"]["oggetti"] if x["oggetto_id"] == oid] == [7]
    assert [x["quantita"] for x in istanze(client, master, "pg", eric) if x["oggetto_id"] == oid] == [3]
    r = client.post(f"{PG}/{kel}/oggetti/{iid}/butta", json={"quantita": 2}, headers=p1)
    assert r.status_code == 200, r.text
    assert [x["quantita"] for x in r.json()["character"]["oggetti"] if x["oggetto_id"] == oid] == [5]
    # gli oggetti di un altro PG: né passarli né buttarli
    sua = next(x["id"] for x in istanze(client, master, "pg", eric) if x["oggetto_id"] == oid)
    assert client.post(f"{PG}/{kel}/oggetti/{sua}/butta", json={}, headers=p1).status_code == 404
    assert client.post(f"{PG}/{eric}/oggetti/{sua}/passa", json={"pg_id": kel}, headers=p1).status_code == 404
    assert client.post(f"{PG}/{kel}/oggetti/{iid}/passa", json={"pg_id": kel}, headers=p1).status_code == 422
    assert client.post(f"{PG}/{kel}/oggetti/{iid}/passa", json={"pg_id": 10 ** 6}, headers=p1).status_code == 404
    assert client.post(f"{O}/dai", json={"oggetto_id": oid, "portatore": {"tipo": "pg", "id": kel}},
                       headers=p1).status_code == 403
    r = client.post(f"{PG}/{kel}/oggetti/{iid}/butta", headers=p1)  # tutta la pila
    assert r.status_code == 200 and not [x for x in r.json()["character"]["oggetti"] if x["oggetto_id"] == oid]


# ---------------------------------------------------------------- revisione 0051

def test_revision_0051_goes_back_and_forth(client, master, caplog):
    rev = ScriptDirectory.from_config(_config()).get_revision("0051").module
    assert (rev.revision, rev.down_revision) == ("0051", "0050")
    testo = open(rev.__file__, encoding="utf-8").read()
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo
    fiamma = nuova(client, master, "incantesimo", "Fiamma 0051", sfere=[sfera(cat_abilita(client, master), "Vis")],
                   mech=M(EFF("danno", F("fissa", tipo="Vis", min=10)), mp=0, tiro_colpire=False))
    oid = nuovo(client, master, nome="Pergamena 0051")["id"]
    comportamenti(client, master, oid, uso={"abilita_id": fiamma, "grado": 3})
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0050")
    assert "tornano al grado 1" in caplog.text and "non è un'attiva" in caplog.text
    with engine.connect() as conn:
        assert "uso_grado" not in {c["name"] for c in inspect(conn).get_columns("oggetto")}
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0050"
    assert verifica(engine) == []
    with SessionLocal() as db:
        o = db.get(Oggetto, oid)
        assert (o.uso_id, o.uso_grado) == (fiamma, None)  # l'uso resta, al grado 1
    with engine.connect() as conn:  # rieseguita: la colonna c'è già, nulla da fare
        with Operations.context(MigrationContext.configure(conn)):
            rev.upgrade()
    engine.dispose()
    assert verifica(engine) == []
