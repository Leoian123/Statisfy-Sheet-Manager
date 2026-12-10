"""Passo 4 della migrazione a entità: risorse, formule come dato, contesti e tempo
(docs/migrazione/SCHEMA.md §3.2, §4.2; D9, D15, D26, D28, D29).

La revisione 0006 su un DB di prima di Alembic e su uno alla 0005, il servizio app/risorse.py (formule, cicli,
possesso), il tempo (app/tempo.py, rotta del Master), la rigenerazione uguale per ogni portatore e nel motore,
e nessun elenco fisso di risorse: una risorsa nuova del catalogo funziona come il KI."""
import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, func, inspect, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.exc import StaleDataError

from app import catalogo, config, engine as E, mech as MECH, risorse, rules, statistiche, tempo
from app.db import SessionLocal, engine
from app.mech_templates import TEMPLATES
from app.models import (Character, Contesto, Formula, FormulaTermine, Npc, PgRisorsa, PgStatistica, Risorsa,
                        RisorsaRigenerazione, VoceFlag)
from app.serialize import npc_input, rules_input
from conftest import CONTESTI_FINTI, con_risorse, definizioni_seed, login, pre_alembic, senza_id_risorse, status_seed, senza_titoli_di_esempio
from migrations.runner import _config, prepara, verifica

TABELLE = ("contesto", "formula", "formula_termine", "risorsa", "risorsa_rigenerazione", "pg_risorsa")


def cid(client, h, name):
    return next(c["id"] for c in client.get("/api/characters", headers=h).json() if c["name"] == name)


def get(client, h, i):
    r = client.get(f"/api/characters/{i}", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def der(c):
    return {d["key"]: d for d in c["derived"]}


def ctx_id(db, nome):
    return catalogo.trova(db, "contesto", nome).id


def tutti(client, master):
    """L'uscita completa di ogni PG (senza gli id delle risorse, che dipendono dall'ordine in cui nasce il catalogo)."""
    return {c["id"]: senza_id_risorse(get(client, master, c["id"])) for c in client.get("/api/characters", headers=master).json()}


def fine_turno(log):
    return next(x.split(" · ", 1)[1] for x in reversed(log) if "Fine turno" in x)


def conta(c, tabelle=TABELLE + ("voce", "voce_alias", "voce_flag")):
    return [c.scalar(select(func.count()).select_from(Table(t, MetaData(), autoload_with=c))) for t in tabelle]


# ---------------------------------------------------------------- revisione 0006

def test_revision_moves_json_resources_of_a_pre_alembic_db(client, master):
    senza_titoli_di_esempio()  # i titoli del catalogo dati dal seed non esistono prima del passo 9 (D59)
    prima = tutti(client, master)
    engine.dispose()
    pre_alembic(config.DATABASE_URL)
    chars = Table("characters", MetaData(), autoload_with=engine)
    with engine.connect() as c:
        vecchie = dict(c.execute(select(chars.c.name, chars.c.resources)).all())
    assert not set(TABELLE) & set(inspect(engine).get_table_names())
    assert vecchie["Corax"] == {"hp": 7675, "mp": 7330, "sp": 6365, "ki": 5932}  # il JSON di prima del passo 4
    assert vecchie["Kelvin"] == {"hp": 2410, "mp": 640, "sp": 2900}
    assert all(vecchie[c["name"]] == c["resources"] for c in prima.values())
    engine.dispose()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert esito["da"] is None and verifica(engine) == []
    with SessionLocal() as db:
        ris = {r.codice: r for r in db.scalars(select(Risorsa))}
        assert list(ris) == ["HP", "MP", "SP", "KI"] and [r.di_sistema for r in ris.values()] == [True, True, True, False]
        assert [r.voce.nome for r in ris.values()] == ["Vita", "Mana", "Stamina", "KI"]
        assert all(r.voce.tipo == "risorsa" and r.voce.stato == "definita" for r in ris.values())
        # contesti: tre voci aperte più quello del riposo (0012); quello del turno e quello del riposo si
        # riconoscono dal flag, mai dal nome
        ctx = risorse.contesti(db)
        assert [(c["nome"], c["turno_scontro"], c["riposo"]) for c in ctx] == [
            ("Combattimento", True, False), ("Fuori combattimento", False, False), ("Meditazione", False, False),
            ("Riposo", False, True)]
        assert catalogo.trova(db, "contesto", "fuori").id == ctx[1]["id"]  # l'alias dello schema
        assert risorse.contesto_turno(db) == ctx[0]["id"]
        assert catalogo.flag_di(db, [ris["KI"].voce_id]) == {ris["KI"].voce_id: ["segue_statistica"]}
        # formule di partenza: i numeri che il programma applicava finora
        d = {x["codice"]: x for x in risorse.definizioni(db)}
        testo = lambda f: rules.formula_text_of(f)
        assert [testo(d[k]["max"]) for k in d] == ["100 + VIT×15", "50 + INT×10", "50 + (STR+DEX)×5", "100 + KI×8"]
        regen = {(k, next(c["nome"] for c in ctx if c["id"] == g["contesto_id"])): (testo(g["formula"]), g["ogni"], g["chiave"])
                 for k in d for g in d[k]["regen"]}
        assert regen == {
            ("HP", "Fuori combattimento"): ("VIT / 10", 60, "regen"),
            ("MP", "Combattimento"): ("MP max×15 / 100", 6, None), ("SP", "Combattimento"): ("SP max×25 / 100", 6, None),
            ("KI", "Combattimento"): ("VIT / 30", 6, "kiCombat"), ("KI", "Fuori combattimento"): ("VIT / 15", 60, "kiFuori"),
            ("KI", "Meditazione"): ("VIT / 5", 60, "kiMeditazione"),
            # passo 6c-3 (D56): nel riposo ogni risorsa recupera un ottavo del massimo ogni ora
            **{(k, "Riposo"): (f"{k} max / 8", 3600, None) for k in ("HP", "MP", "SP", "KI")}}
        # righe: HP, MP, SP per ogni PG; il KI solo a chi ha la statistica KI
        n_pg = db.scalar(select(func.count()).select_from(Character))
        assert db.scalar(select(func.count()).select_from(PgRisorsa)) == 3 * n_pg + 1
        corax = db.scalar(select(Character).where(Character.name == "Corax"))
        assert {r.risorsa_id: r.attuale for r in corax.righe_risorsa} == {
            ris["HP"].voce_id: 7675, ris["MP"].voce_id: 7330, ris["SP"].voce_id: 6365, ris["KI"].voce_id: 5932}
        assert db.scalars(select(PgRisorsa.pg_id).where(PgRisorsa.risorsa_id == ris["KI"].voce_id)).all() == [corax.id]
    # per ogni PG l'uscita delle API è quella di prima. Il JSON vecchio non c'è più: lo toglie la revisione 0031 (D107)
    assert tutti(client, master) == prima
    assert "resources" not in {x["name"] for x in inspect(engine).get_columns("characters")}


def test_revision_on_a_0005_db_missing_values_and_idempotent(client, master):
    senza_titoli_di_esempio()  # i titoli del catalogo dati dal seed non esistono prima del passo 9 (D59)
    kelvin, corax = cid(client, master, "Kelvin"), cid(client, master, "Corax")
    client.patch(f"/api/characters/{kelvin}", json={"resources": {"hp": 7, "mp": 8.5, "sp": 9}}, headers=master)
    engine.dispose()
    with engine.connect() as c:
        command.downgrade(_config(c), "0005")
    assert not set(TABELLE) & set(inspect(engine).get_table_names())
    chars = Table("characters", MetaData(), autoload_with=engine)
    with engine.begin() as c:
        # tornando indietro il JSON è riscritto dalle righe
        assert c.scalar(select(chars.c.resources).where(chars.c.id == kelvin)) == {"hp": 7, "mp": 8.5, "sp": 9}
        # Corax senza il KI salvato e con un numero scritto male; Kelvin con un KI che non possiede
        c.execute(update(chars).where(chars.c.id == corax).values(resources={"hp": 10, "mp": "boh", "sp": 30}))
        c.execute(update(chars).where(chars.c.id == kelvin).values(resources={"hp": 7, "mp": 8.5, "sp": 9, "ki": 5}))
    engine.dispose()
    # la trasformazione si riesegue alla sua revisione, dove il JSON c'è ancora (la 0031 poi lo toglie, D107): non
    # aggiunge e non cambia nulla
    rev = ScriptDirectory.from_config(_config()).get_revision("0006").module
    with engine.connect() as c:
        command.upgrade(_config(c), "0006")
    engine.dispose()
    with engine.begin() as c:
        prima = conta(c)
        assert rev.trasforma(c) == {"contesti": 0, "risorse": 0, "righe": 0}
        assert conta(c) == prima
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0006" and verifica(engine) == []
    # ciò che mancava o non era un numero vale il massimo; il KI di chi non ha la statistica non entra
    assert get(client, master, corax)["resources"] == {"hp": 10, "mp": 7330, "sp": 30, "ki": 5932}
    assert get(client, master, kelvin)["resources"] == {"hp": 7, "mp": 8.5, "sp": 9}


def test_revision_on_an_empty_db_seeds_the_catalog(tmp_path):
    from sqlalchemy import create_engine
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    prepara(url)
    eng = create_engine(url)
    with eng.connect() as c:
        assert conta(c, TABELLE) == [4, 14, 15, 4, 10, 0]  # con il contesto del riposo e le sue quattro regole (0012)
        ris = Table("risorsa", MetaData(), autoload_with=c)
        assert c.execute(select(ris.c.codice, ris.c.di_sistema).order_by(ris.c.voce_id)).all() == [
            ("HP", True), ("MP", True), ("SP", True), ("KI", False)]
    assert verifica(eng) == []
    eng.dispose()


def test_seed_of_dev_db_equals_the_revision(client, master):
    """Il DB dei test è ricreato da `risorse.assicura_seed`: deve dare le stesse definizioni della revisione."""
    senza_titoli_di_esempio()  # i titoli del catalogo dati dal seed non esistono prima del passo 9 (D59)
    with SessionLocal() as db:
        app_defs = risorse.definizioni(db)
    senza_id = lambda defs: [{**{k: v for k, v in d.items() if k not in ("id", "segue", "max", "regen")},
                              "max": rules.formula_text_of(d["max"]), "fonte": d["max"]["fonte"], "segue": bool(d["segue"]),
                              "regen": [(g["ogni"], g["chiave"], g["etichetta"], g["unita"], rules.formula_text_of(g["formula"]))
                                        for g in d["regen"]]} for d in defs]
    prima = tutti(client, master)
    engine.dispose()
    pre_alembic(config.DATABASE_URL)
    prepara(config.DATABASE_URL, copia=False)
    with SessionLocal() as db:
        assert senza_id(risorse.definizioni(db)) == senza_id(app_defs) == senza_id(definizioni_seed())
    assert tutti(client, master) == prima


# ---------------------------------------------------------------- formule

def test_formula_value_is_base_plus_terms():
    # pacchetto B degli oggetti (D164): la colonna «Oggetti» non è un addendo, è la parte dei modificatori che viene
    # dagli oggetti; un valore scritto nella riga non conta
    c = {"stats": [{"code": "VIT", "iniziale": 30, "oggetti": 10, "stat_id": 3}, {"code": "KI", "iniziale": 7, "stat_id": 9}]}
    f = lambda base, *t: {"base": base, "termini": [dict(zip(("stat_id", "risorsa_id", "ref", "molt", "div"), x)) for x in t]}
    assert rules.formula_value(f(100, (3, None, "VIT", 15, 1)), c) == 100 + 30 * 15
    assert rules.formula_value(f(0, (3, None, "VIT", 1, 30)), c) == 1.0
    assert rules.formula_value(f(5, (3, None, "VIT", 2, 4), (9, None, "KI", 8, 1)), c) == 5 + 15 + 56
    assert rules.formula_value(f(5, (77, None, "QQ", 8, 1)), c) == 5  # statistica assente = 0
    assert rules.formula_value(f(0, (None, 4, "MP", 15, 100)), c, lambda rid: {4: 910}.get(rid, 0)) == 136.5
    assert rules.formula_value(f(1, (None, 4, "MP", 15, 100)), c) == 1  # risorsa assente = 0
    assert rules.formula_value(f(3), c) == 3 and rules.formula_value({}, c) == 0
    # il testo: termini vicini con lo stesso moltiplicatore si raggruppano; il massimo di una risorsa si dice «X max»
    assert rules.formula_text_of(f(50, (1, None, "STR", 5, 1), (2, None, "DEX", 5, 1))) == "50 + (STR+DEX)×5"
    assert rules.formula_text_of(f(0, (None, 4, "MP", 15, 100))) == "MP max×15 / 100"
    assert rules.formula_text_of(f(0)) == "0" and rules.formula_text_of(f(2.5, (3, None, "VIT", 1, 1))) == "2.5 + VIT"


def test_seed_formulas_give_todays_numbers():
    righe = lambda **v: [{"code": k, "iniziale": n} for k, n in v.items()]
    c = con_risorse({"stats": righe(STR=170, DEX=492, VIT=186, INT=86)})  # D161: niente bonus scritti degli oggetti
    d = {x["key"]: x for x in rules.derived(c)}
    assert [x["key"] for x in rules.derived(c)][:3] == ["hp", "mp", "sp"]  # l'ordine di sempre sulla scheda
    assert (d["hp"]["base"], d["hp"]["bonus"], d["hp"]["value"]) == (2890, 0, 2890)
    assert (d["mp"]["value"], d["sp"]["value"]) == (910, 3360)
    assert (d["regen"]["value"], d["regen"]["fmt"], d["regen"]["label"]) == (rules.clean(186 / 10), "permin", "Regen HP")
    assert "ki" not in d and "kiCombat" not in d
    assert rules.resource_maxes(c) == {"hp": 2890, "mp": 910, "sp": 3360}
    assert rules.resource_values(c) == {"hp": 2890, "mp": 910, "sp": 3360}  # mai toccate: al massimo
    k = con_risorse({"stats": righe(STR=10, DEX=10, VIT=505, INT=10, KI=729)})
    d = {x["key"]: x for x in rules.derived(k)}
    assert [x["key"] for x in rules.derived(k)][-4:] == ["ki", "kiCombat", "kiFuori", "kiMeditazione"]
    assert (d["ki"]["value"], d["ki"]["label"], d["ki"]["explain"]) == (5932, "KI max", "100 + 729×8")
    assert d["ki"]["note"].startswith("Risorsa come Vita e Mana") and d["hp"]["note"] is None
    assert (d["kiCombat"]["base"], d["kiCombat"]["value"], d["kiCombat"]["fmt"]) == (rules.clean(505 / 30), rules.clean(505 / 30), "dec")
    assert d["sp"]["src"] == "Regole (confermata il 19/11/2026)" and d["hp"]["src"] == "Regole"


def test_resource_max_can_depend_on_another_resource_max(client, master):
    """D28: un termine può essere il massimo di un'altra risorsa. Una risorsa nuova del catalogo, assegnata a un PG."""
    kid = cid(client, master, "Kelvin")
    with SessionLocal() as db:
        hp, strv = risorse.per_codice(db, "hp")["id"], statistiche.per_codice(db, "STR").voce_id
        rab = risorse.crea(db, "rab", "Rabbia", base=10, colore="#aa3322", termini=[
            {"risorsa_max_id": hp, "moltiplicatore": 1, "divisore": 100}, {"statistica_id": strv, "moltiplicatore": 2}])
        assert rab.codice == "RAB" and rab.voce.tipo == "risorsa"
        risorse.assegna(db, db.get(Character, kid), rab.voce_id)
        db.commit()
        rid = rab.voce_id
    c = get(client, master, kid)
    d = der(c)
    assert d["hp"]["value"] == 2890 and c["totals"]["STR"] == 170
    assert d["rab"]["value"] == rules.clean(10 + 2890 / 100 + 170 * 2) and d["rab"]["label"] == "Rabbia (RAB) max"
    assert d["rab"]["formula"] == "10 + HP max / 100 + STR×2" and d["rab"]["explain"] == "10 + 2890 / 100 + 170×2"
    assert c["resources"]["rab"] == d["rab"]["value"] and list(c["resources"]) == ["hp", "mp", "sp", "rab"]
    assert [x["key"] for x in c["derived"]][-1] == "rab"  # le risorse del catalogo in fondo, come il KI
    assert c["risorse"][-1] == {"id": rid, "code": "rab", "codice": "RAB", "name": "Rabbia", "colore": "#aa3322",
                                "di_sistema": False, "value": d["rab"]["value"], "max": d["rab"]["value"],
                                "aspetto": "barra", "turno": None}
    # un massimo degli HP più alto entra anche in ciò che ne dipende (VIT +10: HP max +10 × 15)
    stats = [dict(x, altro=x["altro"] + 10) if x["code"] == "VIT" else x for x in c["stats"]]
    r = client.patch(f"/api/characters/{kid}", json={"stats": stats}, headers=master).json()
    hp = der(r)["hp"]["value"]
    assert hp == 2890 + 10 * 15 and der(r)["rab"]["value"] == rules.clean(10 + hp / 100 + 170 * 2)
    # chi non l'ha ricevuta non la possiede
    altro = get(client, master, cid(client, master, "Eric"))
    assert "rab" not in altro["resources"] and "rab" not in der(altro)
    r = client.patch(f"/api/characters/{altro['id']}", json={"resources": {"rab": 1}}, headers=master)
    assert r.status_code == 422 and "RAB: il personaggio non possiede questa risorsa" in r.json()["detail"]
    # toglierla: non la possiede più; una di sistema non si toglie
    with SessionLocal() as db:
        k = db.get(Character, kid)
        risorse.togli(db, k, rid)
        with pytest.raises(risorse.RisorsaNonValida, match="di sistema"):
            risorse.togli(db, k, risorse.per_codice(db, "HP")["id"])
        db.commit()
    assert "rab" not in get(client, master, kid)["resources"]


def test_self_reference_and_cycles_are_rejected(client):
    with SessionLocal() as db:
        ris = {r.codice: r for r in db.scalars(select(Risorsa))}
        vit = statistiche.per_codice(db, "VIT").voce_id
        t = lambda **kw: [{"moltiplicatore": 1, "divisore": 1, **kw}]
        with pytest.raises(risorse.RisorsaNonValida, match="HP non può dipendere da se stesso"):
            risorse.imposta_formula_max(db, ris["HP"], 100, t(risorsa_max_id=ris["HP"].voce_id))
        # MP dipende da SP: va bene. Poi SP da MP chiuderebbe il giro
        risorse.imposta_formula_max(db, ris["MP"], 50, t(risorsa_max_id=ris["SP"].voce_id))
        with pytest.raises(risorse.RisorsaNonValida, match="circolare.*SP → MP → SP"):
            risorse.imposta_formula_max(db, ris["SP"], 50, t(risorsa_max_id=ris["MP"].voce_id))
        # giro più lungo: KI → MP → SP → KI
        risorse.imposta_formula_max(db, ris["KI"], 1, t(risorsa_max_id=ris["MP"].voce_id))
        with pytest.raises(risorse.RisorsaNonValida, match="circolare"):
            risorse.imposta_formula_max(db, ris["SP"], 50, t(risorsa_max_id=ris["KI"].voce_id))
        # dopo i rifiuti le formule sono quelle di prima
        assert [x.risorsa_max_id for x in ris["SP"].formula_max.termini] == [None, None]
        # termini scritti male
        for brutti, msg in ((t(), "statistica oppure"), (t(statistica_id=vit, risorsa_max_id=ris["HP"].voce_id), "statistica oppure"),
                            (t(statistica_id=vit, divisore=0), "zero"), (t(statistica_id=99999), "Statistica sconosciuta"),
                            (t(risorsa_max_id=99999), "Risorsa sconosciuta")):
            with pytest.raises(risorse.RisorsaNonValida, match=msg):
                risorse.imposta_formula_max(db, ris["HP"], 100, brutti)
        # una rigenerazione può invece riferirsi al massimo della sua stessa risorsa (il 15% degli MP)
        g = risorse.imposta_rigenerazione(db, ris["HP"], ctx_id(db, "Meditazione"), termini=t(risorsa_max_id=ris["HP"].voce_id, divisore=10),
                                          ogni_secondi=60)
        assert g.formula.termini[0].risorsa_max_id == ris["HP"].voce_id
        # codici e chiavi: niente doppioni, niente parole riservate, niente chiavi di altri valori della scheda
        for codice, msg in (("hp", "Esiste già"), ("stack", "codice"), ("troppolungo1", "codice"), ("carico", "già di un altro")):
            with pytest.raises(risorse.RisorsaNonValida, match=msg):
                risorse.crea(db, codice, f"Prova {codice}")
        with pytest.raises(risorse.RisorsaNonValida, match="già di un altro"):
            risorse.imposta_rigenerazione(db, ris["HP"], ctx_id(db, "Combattimento"), chiave="kiCombat")
        db.rollback()
    # a valutare, un giro finito per errore nei dati non blocca nulla: vale zero
    defs = definizioni_seed()
    defs[1]["max"]["termini"] = [{"stat_id": None, "risorsa_id": defs[2]["id"], "ref": "SP", "molt": 1, "div": 1}]
    defs[2]["max"]["termini"] = [{"stat_id": None, "risorsa_id": defs[1]["id"], "ref": "MP", "molt": 1, "div": 1}]
    assert rules.resource_maxes({"stats": [], "risorse": rules.owned_resources(defs, [])}) == {"hp": 100, "mp": 100, "sp": 50}


def test_database_enforces_the_shape(client):
    with SessionLocal() as db:
        f = Formula(base=1)
        db.add(f)
        db.flush()
        hp = risorse.per_codice(db, "HP")["id"]
        vit = statistiche.per_codice(db, "VIT").voce_id
        for riga in (FormulaTermine(formula_id=f.id), FormulaTermine(formula_id=f.id, statistica_id=vit, risorsa_max_id=hp),
                     FormulaTermine(formula_id=f.id, statistica_id=vit, divisore=0),
                     PgRisorsa(risorsa_id=hp), PgRisorsa(risorsa_id=hp, pg_id=1, npc_id=1), PgRisorsa(risorsa_id=hp, pg_id=1),
                     RisorsaRigenerazione(risorsa_id=hp, contesto_id=ctx_id(db, "fuori"), formula_id=f.id, ogni_secondi=60),
                     RisorsaRigenerazione(risorsa_id=hp, contesto_id=ctx_id(db, "Meditazione"), formula_id=f.id, ogni_secondi=0)):
            sp = db.begin_nested()
            db.add(riga)
            with pytest.raises(IntegrityError):
                db.flush()
            sp.rollback()
    # eliminato un personaggio, le sue righe spariscono con lui
    master = login(client, "master")
    kid = cid(client, master, "Kelvin")
    assert client.delete(f"/api/characters/{kid}", headers=master).status_code == 204
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(PgRisorsa).where(PgRisorsa.pg_id == kid)) == 0


# ---------------------------------------------------------------- possesso e scrittura

def test_owned_resources_come_from_the_catalog_not_from_a_list(client, master):
    c = get(client, master, cid(client, master, "Corax"))
    assert [(r["code"], r["codice"], r["name"], r["colore"], r["di_sistema"]) for r in c["risorse"]] == [
        ("hp", "HP", "Vita", "var(--hp)", True), ("mp", "MP", "Mana", "var(--mp)", True),
        ("sp", "SP", "Stamina", "var(--sp)", True), ("ki", "KI", "KI", "var(--ki)", False)]
    assert {r["code"]: r["value"] for r in c["risorse"]} == c["resources"]
    assert {r["code"]: r["max"] for r in c["risorse"]} == {k: der(c)[k]["value"] for k in c["resources"]}
    assert der(c)["mp"]["value"] == 7330 and der(c)["sp"]["value"] == 6365
    # quanto si recupera a fine turno, esatto (D38): si arrotonda solo quando si mostra
    assert [r["turno"] for r in c["risorse"]] == [None, 7330 * 15 / 100, 6365 * 25 / 100, rules.clean(505 / 30)]
    k = get(client, master, cid(client, master, "Kelvin"))
    assert [r["code"] for r in k["risorse"]] == ["hp", "mp", "sp"] and list(k["resources"]) == ["hp", "mp", "sp"]


def test_master_writes_resources_and_stale_write_is_refused(client, master):
    """D225 (prima lo faceva anche il giocatore): le risorse scritte a mano sono del Master."""
    h = login(client, "giocatore3")
    i = cid(client, h, "Corax")
    assert client.patch(f"/api/characters/{i}", json={"resources": {"ki": 12.5}}, headers=h).status_code == 403
    r = client.patch(f"/api/characters/{i}", json={"resources": {"ki": 12.5}}, headers=master)
    assert r.status_code == 200 and r.json()["resources"] == {"hp": 7675, "mp": 7330, "sp": 6365, "ki": 12.5}
    assert client.patch(f"/api/characters/{i}", json={"resources": {"boh": 1}}, headers=master).status_code == 422
    assert client.patch(f"/api/characters/{i}", json={"resources": {"KI": 1}}, headers=master).status_code == 422  # chiave minuscola
    assert client.patch(f"/api/characters/{i}", json={"resources": {"hp": 7676}}, headers=master).status_code == 422
    # due sessioni sulla stessa scheda: la seconda scrittura è rifiutata (la versione del PG è avanzata)
    with SessionLocal() as a, SessionLocal() as b:
        ca, cb = a.get(Character, i), b.get(Character, i)
        risorse.scrivi(ca, {"hp": 1}, rules_input(ca))
        a.commit()
        risorse.scrivi(cb, {"hp": 2}, rules_input(cb))
        with pytest.raises(StaleDataError):
            b.commit()
    assert get(client, h, i)["resources"]["hp"] == 1


def test_generic_correction_of_any_owned_resource(client, master):
    """D225 (prima: «Spendi» e «Recupera» di ogni risorsa posseduta, dalla plancia): la rettifica del Master vale per
    ogni risorsa che il portatore possiede, per id, fra 0 e il massimo, con una riga nel registro."""
    h = login(client, "giocatore3")
    i = cid(client, h, "Corax")
    ris = {r["code"]: r["id"] for r in get(client, h, i)["risorse"]}
    fai = lambda rid, v, chi=i, hh=master: client.post("/api/rettifiche", headers=hh, json={  # noqa: E731
        "portatore": {"tipo": "pg", "id": chi}, "risorsa_id": rid, "valore": v})
    r = fai(ris["ki"], 5000)
    assert r.status_code == 200 and r.json()["character"]["resources"]["ki"] == 5000
    assert "Rettifica del Master: KI 5.932 → 5.000." in r.json()["character"]["combat"]["log"][-1]
    assert fai(ris["mp"], 7300).json()["character"]["resources"]["mp"] == 7300
    assert fai(ris["ki"], 10 ** 6).json()["character"]["resources"]["ki"] == 5932  # mai oltre il massimo
    assert fai(99999, 1).status_code == 422 and fai(ris["ki"], -1).status_code == 422
    assert fai(ris["ki"], 1, hh=h).status_code == 403
    r = fai(ris["ki"], 1, chi=cid(client, master, "Kelvin"))
    assert r.status_code == 422 and "Kelvin non possiede questa risorsa" in r.json()["detail"]


# ---------------------------------------------------------------- tempo e rigenerazione

def test_regen_is_computed_on_elapsed_time_exact_and_capped():
    assert rules.turno_secondi() == rules.TURNO_SECONDI_SEME == 6
    # D38: una regola «tanto ogni N secondi» è un ritmo, applicato al tempo trascorso, con i decimali
    assert [rules.clean(rules.regen_gain(16.83, 6, s)) for s in (5, 6, 11, 12, 60)] == [14.025, 16.83, 30.855, 33.66, 168.3]
    assert rules.clean(rules.regen_gain(18.6, 60, 59)) == 18.29 and rules.clean(rules.regen_gain(18.6, 60, 3600)) == 1116
    assert rules.clean(rules.regen_gain(0.4, 60, 6000)) == 40 and rules.regen_gain(5, 0, 60) == 0
    assert rules.regen_gain(-5, 6, 60) == -50  # una rigenerazione negativa disperde la risorsa (D43)
    # mai oltre il massimo, mai sotto zero; chi è già oltre il massimo non cambia
    assert rules.regen_step(90, 100, 25) == (10, 100) and rules.regen_step(5, 100, -25) == (-5, 0)
    assert rules.regen_step(120, 100, 25) == (0, 120) and rules.regen_step(120, 100, -30) == (-30, 90)
    righe = [{"code": k, "iniziale": n} for k, n in dict(STR=10, DEX=10, VIT=505, INT=10, KI=729).items()]
    c = con_risorse({"stats": righe})
    for r in c["risorse"]:
        r["attuale"] = {"hp": 100, "mp": 0, "sp": 100, "ki": 5925}[r["code"]]
    comb, fuori, med = CONTESTI_FINTI.values()
    turno = rules.regenerate(c, 6, comb)
    # MP +15% e SP +25% del massimo, senza arrotondare; KI VIT/30 = 16,83 ma mai oltre il massimo; gli HP in
    # combattimento non hanno regola
    assert {k: (g["gain"], g["value"]) for k, g in turno.items()} == {"mp": (22.5, 22.5), "sp": (37.5, 137.5), "ki": (7, 5932)}
    assert [g["label"] for g in turno.values()] == ["MP", "SP", "KI"]
    assert {k: g["gain"] for k, g in rules.regenerate(c, 60, fuori).items()} == {"hp": 50.5, "ki": 7}
    assert {k: g["gain"] for k, g in rules.regenerate(c, 125, fuori).items()} == {"hp": rules.clean(50.5 * 125 / 60), "ki": 7}
    assert {k: g["gain"] for k, g in rules.regenerate(c, 59, fuori).items()} == {"hp": rules.clean(50.5 * 59 / 60), "ki": 7}
    assert {k: g["gain"] for k, g in rules.regenerate(c, 60, med, {"ki": 0, "hp": 1}).items()} == {"ki": 101}
    assert rules.regenerate(c, 60, 999) == {} and rules.regenerate(c, 60, None) == {}  # nessuna regola = niente


def test_master_advances_time_out_of_combat(client, master):
    kelvin, corax = cid(client, master, "Kelvin"), cid(client, master, "Corax")
    r = client.get("/api/tempo/contesti", headers=master).json()
    ctx = {c["nome"]: c for c in r["contesti"]}
    assert r["turno_secondi"] == 6 and list(ctx) == ["Combattimento", "Fuori combattimento", "Meditazione", "Riposo", "Veglia", "Viaggio"]  # D510
    assert ctx["Combattimento"]["turno_scontro"] is True and ctx["Meditazione"]["turno_scontro"] is False
    assert ctx["Meditazione"]["rigenerazioni"] == [{"risorsa": "KI", "ogni_secondi": 60, "formula": "VIT / 5"}]
    for i in (kelvin, corax):
        client.patch(f"/api/characters/{i}", json={"resources": {"hp": 100, "mp": 0, "sp": 0}}, headers=master)
    client.patch(f"/api/characters/{corax}", json={"resources": {"ki": 0}}, headers=master)
    go = lambda secondi, nome, ids=(kelvin, corax): client.post("/api/tempo/avanza", headers=master, json={
        "char_ids": list(ids), "secondi": secondi, "contesto_id": ctx[nome]["id"]})
    # un'ora fuori combattimento: HP +VIT/10 al minuto (Kelvin 186 → 18,6; Corax 505 → 50,5), KI +VIT/15 al minuto
    # (33,67). Esatto, sul tempo trascorso (D38): prima ogni minuto era arrotondato (19, 51 e 34)
    r = go(3600, "Fuori combattimento")
    assert r.status_code == 200, r.text
    out = {p["name"]: p for p in r.json()["personaggi"]}
    assert out["Kelvin"]["recuperato"] == {"hp": 1116} and out["Kelvin"]["resources"] == {"hp": 1216, "mp": 0, "sp": 0}
    assert out["Corax"]["recuperato"] == {"hp": 3030, "ki": 2020} and out["Corax"]["resources"]["ki"] == 2020
    assert out["Corax"]["maxes"]["ki"] == 5932 and r.json()["contesto"]["nome"] == "Fuori combattimento"
    # nessuna ricarica (i promemoria scritti a mano sulla plancia non ci sono più: revisione 0058); nessuno status
    assert out["Kelvin"]["pronte"] == [] and out["Kelvin"]["scaduti"] == []
    k = get(client, master, kelvin)
    assert k["resources"]["hp"] == 1216 and k["combat"]["cooldowns"] == [] and k["combat"]["log"][-1].endswith(
        "Passano 1 h (Fuori combattimento): HP +1.116.")
    # meditare: solo il KI ha una regola; chi non ha il KI non recupera nulla e non riceve righe nel registro
    r = go(90, "Meditazione").json()
    out = {p["name"]: p for p in r["personaggi"]}
    assert out["Kelvin"]["recuperato"] == {} and out["Corax"]["recuperato"] == {"ki": 151.5}  # 101 al minuto × 1,5
    assert get(client, master, kelvin)["combat"]["log"] == k["combat"]["log"]
    # mai oltre il massimo: un giorno intero riempie e si ferma
    r = go(86400, "Fuori combattimento", [kelvin]).json()["personaggi"][0]
    assert r["resources"]["hp"] == r["maxes"]["hp"] == 2890 and r["recuperato"] == {"hp": 1674}
    # i secondi di un turno nel contesto del turno: MP +15%, SP +25% (è lo stesso passo della fine turno)
    r = go(6, "Combattimento", [kelvin]).json()["personaggi"][0]
    assert r["recuperato"] == {"mp": 136.5, "sp": 840}


def test_time_endpoint_permissions_and_validation(client, master, p1):
    with SessionLocal() as db:
        fuori = ctx_id(db, "fuori")
    corpo = {"char_ids": [1], "secondi": 60, "contesto_id": fuori}
    assert client.post("/api/tempo/avanza", json=corpo).status_code == 401
    assert client.post("/api/tempo/avanza", json=corpo, headers=p1).status_code == 403  # solo il Master fa passare il tempo
    assert client.get("/api/tempo/contesti", headers=p1).status_code == 403
    assert client.get("/api/tempo/contesti").status_code == 401
    assert client.post("/api/tempo/avanza", json=corpo, headers=master).status_code == 200
    for cambia, stato in (({"secondi": 0}, 422), ({"secondi": -5}, 422), ({"secondi": 1.5}, 422), ({"secondi": 10 ** 10}, 422),
                          ({"char_ids": []}, 422), ({"char_ids": [99999]}, 404), ({"contesto_id": 99999}, 404),
                          ({"contesto_id": None}, 422), ({"extra": 1}, 422)):
        r = client.post("/api/tempo/avanza", json={**corpo, **cambia}, headers=master)
        assert r.status_code == stato, (cambia, r.text)
    # un contesto archiviato non si può più scegliere
    with SessionLocal() as db:
        catalogo.archivia(db, db.get(Contesto, fuori).voce)
        db.commit()
    assert client.post("/api/tempo/avanza", json=corpo, headers=master).status_code == 404
    # l'operazione rifiuta durate e contesti non validi anche chiamata direttamente
    with SessionLocal() as db:
        k = db.get(Character, 1)
        for secondi, contesto in ((0, fuori), (True, fuori), (2.5, fuori), (60, None), (60, 99999)):
            with pytest.raises(tempo.TempoNonValido):
                tempo.avanza_tempo(db, [k], secondi, contesto)


def test_context_is_found_by_flag_never_by_name(client, master, p1):
    kid = cid(client, p1, "Kelvin")
    client.patch(f"/api/characters/{kid}", json={"resources": {"mp": 0, "sp": 0}}, headers=master)
    with SessionLocal() as db:
        comb = db.get(Contesto, risorse.contesto_turno(db))
        catalogo.rinomina(db, comb.voce, "Mischia furiosa")  # il Master lo rinomina: nulla si rompe
        db.commit()
    r = client.post(f"/api/characters/{kid}/combat/end-turn", headers=p1).json()
    assert r["resources"]["mp"] == 136.5 and fine_turno(r["combat"]["log"]) == "Fine turno: MP +137, SP +840."
    # un contesto nuovo che si chiama «Combattimento» non ha nessun trattamento speciale
    with SessionLocal() as db:
        nuovo = risorse.crea_contesto(db, "Combattimento")
        assert risorse.contesto_turno(db) != nuovo.voce_id
        # tolto il flag, a fine turno non passa nessun contesto: niente rigenerazione (D26: assenza di regola)
        db.delete(db.get(VoceFlag, (risorse.contesto_turno(db), "turno_scontro")))
        db.commit()
        assert risorse.contesto_turno(db) is None
    client.patch(f"/api/characters/{kid}", json={"resources": {"mp": 0}}, headers=master)
    r = client.post(f"/api/characters/{kid}/combat/end-turn", headers=p1).json()
    assert r["resources"]["mp"] == 0 and fine_turno(r["combat"]["log"]) == "Fine turno."
    # il flag su un altro contesto: ora il turno è quello
    with SessionLocal() as db:
        mp = db.get(Risorsa, risorse.per_codice(db, "MP")["id"])
        riposo = risorse.crea_contesto(db, "Scontro al rallentatore", turno_scontro=True)
        risorse.imposta_rigenerazione(db, mp, riposo.voce_id, base=7, ogni_secondi=3)
        db.commit()
    r = client.post(f"/api/characters/{kid}/combat/end-turn", headers=p1).json()
    assert r["resources"]["mp"] == 14 and fine_turno(r["combat"]["log"]) == "Fine turno: MP +14."  # 7 ogni 3 s, in 6 s


def test_rule_removed_means_no_regen_and_rule_changed_applies_at_once(client, master, p1):
    kid = cid(client, p1, "Kelvin")
    client.patch(f"/api/characters/{kid}", json={"resources": {"mp": 0, "sp": 0}}, headers=master)
    with SessionLocal() as db:
        turno = risorse.contesto_turno(db)
        ris = {r.codice: r for r in db.scalars(select(Risorsa))}
        risorse.togli_rigenerazione(db, ris["SP"], turno)
        risorse.imposta_rigenerazione(db, ris["MP"], turno, base=1, ogni_secondi=6, termini=[
            {"risorsa_max_id": ris["MP"].voce_id, "moltiplicatore": 10, "divisore": 100}])
        db.commit()
    r = client.post(f"/api/characters/{kid}/combat/end-turn", headers=p1).json()
    assert r["resources"]["mp"] == 92 and r["resources"]["sp"] == 0  # 1 + 10% di 910
    assert fine_turno(r["combat"]["log"]) == "Fine turno: MP +92."


def test_every_bearer_with_the_resource_regenerates(client, master):
    """D29: un PNG che possiede la risorsa si rigenera come un PG. Senza righe ha solo la vita, che senza statistiche
    è quella della scala del suo livello (D233), ed è piena: non si rigenera nulla."""
    with SessionLocal() as db:
        png = db.scalar(select(Npc).order_by(Npc.id))
        turno = risorse.contesto_turno(db)
        assert [r["code"] for r in npc_input(png)["risorse"]] == ["hp", "mp"]  # D435: il Mana dal livello
        # pieno (D435: anche il Mana dal livello): non si rigenera nulla
        assert all(g["gain"] == 0 for g in tempo.avanza_tempo(db, [png], 6, turno)[0]["rigenerazione"].values())
        mp = risorse.per_codice(db, "MP")["id"]
        risorse.assegna(db, png, mp, attuale=0)
        assert [r["code"] for r in npc_input(png)["risorse"]] == ["hp", "mp"]  # ciò che ha, più la vita (D233); niente SP
        # D435: senza statistiche il massimo di MP viene dal livello con le derivate (260): 15% → 39 (D38)
        mx = risorse.massimo_della_scala(db, risorse.per_codice(db, "MP"), png.level)
        esito = tempo.avanza_tempo(db, [png], 6, turno)[0]
        assert mx == 260 and esito["portatore"] is png
        assert esito["rigenerazione"] == {"mp": {"gain": 39, "value": 39, "label": "MP"}}
        # con una riga di statistica (INT 100) il massimo sale a 1050 e il 15% a 157,5
        db.add(PgStatistica(npc_id=png.id, statistica_id=statistiche.per_codice(db, "INT").voce_id, iniziale=100))
        db.flush()
        # la vita della scala, passata nel tempo, ora ha la sua riga: con le statistiche vale la formula (D29, D233)
        assert rules.resource_maxes(npc_input(png)) == {"hp": 100, "mp": 1050}
        assert tempo.avanza_tempo(db, [png], 12, turno)[0]["rigenerazione"]["mp"] == {"gain": 315, "value": 354, "label": "MP"}  # 39 + 315
        db.commit()
        assert db.scalar(select(PgRisorsa.attuale).where(PgRisorsa.npc_id == png.id)) == 354
        # PG e PNG insieme, nello stesso tempo
        k = db.get(Character, cid(client, master, "Kelvin"))
        risorse.scrivi(k, {"mp": 0}, rules_input(k))
        esiti = tempo.avanza_tempo(db, [k, png], 6, turno)
        assert [e["rigenerazione"]["mp"]["gain"] for e in esiti] == [136.5, 157.5]


def test_reaction_registry_accepts_new_reactions(client, master):
    visti = []
    tempo.registra("prova", lambda p, ri, secondi, contesto_id: visti.append((p.name, secondi, contesto_id)) or "ok")
    try:
        with pytest.raises(ValueError):
            tempo.registra("rigenerazione", lambda *a: None)
        with SessionLocal() as db:
            fuori = ctx_id(db, "fuori")
            esito = tempo.avanza_tempo(db, [db.get(Character, 1)], 120, fuori)[0]
        assert list(esito) == ["portatore", "rigenerazione", "durata_status", "ricariche", "prova"] and esito["prova"] == "ok"
        assert visti == [("Kelvin", 120, fuori)]
    finally:
        tempo.REAZIONI[:] = [r for r in tempo.REAZIONI if r[0] != "prova"]
    assert [n for n, _ in tempo.REAZIONI] == ["rigenerazione", "durata_status", "ricariche"]  # 6b la seconda, D39 la terza


# ---------------------------------------------------------------- motore degli scontri

def _stato(*combattenti, codici=None):
    s = E.new_state(list(combattenti), codici, status_seed())
    s["ordine"] = [c["id"] for c in combattenti]
    return s


def test_engine_regenerates_every_combatant_that_owns_the_resource():
    reg = lambda **kw: {"2": {"id": 2, "codice": "MP", "nome": "Mana", "colore": "", "campo": "mp", "regen": {"ogni": 6, "quanto": 75}},
                        "9": {"id": 9, "codice": "KI", "nome": "KI", "colore": "", "campo": None, "att": 10, "max": 40,
                              "regen": {"ogni": 6, "quanto": 16.83}}, **kw}
    pg = E.combatant("p1", "Eroe", "alleati", 100, mp=500, sp=200, risorse=reg(), rif="pg:1", mp_cur=0, sp_cur=0)
    lupo = E.combatant("n1", "Lupo sciamano", "nemici", 100, mp=500, risorse=reg(), rif="creatura:x:1", mp_cur=480)  # D29
    cane = E.combatant("n2", "Cane", "nemici", 100, mp=500, mp_cur=0)  # senza risorse: come le creature di oggi
    s = _stato(pg, lupo, cane)
    E.next_turn(s)
    p = s["combattenti"]["p1"]
    assert p["mp"] == 75 and p["sp"] == 0  # la stamina non ha una regola in queste risorse
    assert p["risorse"]["9"]["att"] == pytest.approx(26.83)  # 10 + 16,83: esatto, come sulla scheda (D38)
    E.next_turn(s)
    n = s["combattenti"]["n1"]
    assert n["mp"] == 500 and n["risorse"]["9"]["att"] == pytest.approx(26.83)  # mai oltre il massimo
    E.next_turn(s)
    assert s["combattenti"]["n2"]["mp"] == 0 and "risorse" not in s["combattenti"]["n2"]
    E.next_turn(s)
    assert s["combattenti"]["p1"]["risorse"]["9"]["att"] == 40
    assert [r.__name__ for r in E.REAZIONI_TURNO] == ["rigenera", "scadenze"]  # la seconda è del passo 6b


def test_engine_pays_costs_in_any_catalog_resource():
    costo = lambda ris, v: {"nome": f"Colpo {ris}", "grado": 1, "efficacia": 1, "mech": {
        "v": 1, "tipo": "skill", "tiro_colpire": False, "costi": [{"risorsa": ris, "valore": v, "per": "lancio"}],
        "effetti": [{"bersaglio": {"lato": "se"}, "azione": {"op": "narrativo", "testo": "x"}}]}}
    ruba = {"nome": "Ruba", "grado": 1, "efficacia": 1, "mech": {
        "v": 1, "tipo": "skill", "tiro_colpire": False,
        "effetti": [{"azione": {"op": "risorsa", "risorsa": "rab", "modo": "ruba"}, "formula": {"base": "fissa", "min": 5}}]}}
    reg = lambda att: {"9": {"id": 9, "codice": "RAB", "nome": "Rabbia", "colore": "", "campo": None, "att": att, "max": 30, "regen": None}}
    a = E.combatant("a", "A", "alleati", 100, mp=50, risorse=reg(10), abilita=[costo("RAB", 4), costo("MP", 20), costo("QQ", 1), ruba])
    b = E.combatant("b", "B", "nemici", 100, risorse=reg(8))
    c = E.combatant("c", "C", "nemici", 100)
    s = _stato(a, b, c, codici={"RAB": 9})
    usa = lambda nome, bersagli=("a",): E.act(s, {"attore": "a", "abilita": nome, "bersagli": list(bersagli), "forza": True})
    usa("Colpo RAB")
    usa("Colpo MP")
    assert s["combattenti"]["a"]["risorse"]["9"]["att"] == 6 and s["combattenti"]["a"]["mp"] == 30
    usa("Colpo RAB")
    with pytest.raises(E.EngineError, match="RAB insufficienti"):
        usa("Colpo RAB")
    with pytest.raises(E.EngineError, match="QQ insufficienti"):  # una risorsa che non esiste: nessuno la possiede
        usa("Colpo QQ")
    usa("Ruba", ["b"])
    assert s["combattenti"]["b"]["risorse"]["9"]["att"] == 3 and s["combattenti"]["a"]["risorse"]["9"]["att"] == 7
    usa("Ruba", ["c"])  # chi non possiede la risorsa non ne perde
    assert s["combattenti"]["a"]["risorse"]["9"]["att"] == 7 and "risorse" not in s["combattenti"]["c"]
    # senza la tabella dei codici solo le tre di sistema si trovano (il motore vi si riferisce direttamente)
    assert E.risorsa_di({}, a, "rab") is None and E.risorsa_di({}, a, "mp") == (a, "mp", "mp_max")


def test_scontro_end_of_turn_is_todays_for_a_pg_and_syncs_every_owned_resource(client, master):
    kelvin, corax = cid(client, master, "Kelvin"), cid(client, master, "Corax")
    client.patch(f"/api/characters/{kelvin}", json={"resources": {"mp": 0, "sp": 0}}, headers=master)
    client.patch(f"/api/characters/{corax}", json={"resources": {"mp": 0, "sp": 0, "ki": 5000}}, headers=master)
    r = client.post("/api/scontri", headers=master, json={
        "pg_ids": [kelvin, corax], "creature": [{"name": "Lupo", "count": 1, "level": 1}],
        "tiri": {f"ini:p{kelvin}": 20, f"ini:p{corax}": 1, "ini:n1": 1}})
    assert r.status_code == 200, r.text
    sc = r.json()
    st = sc["state"]
    ki = next(e for e in st["combattenti"][f"p{corax}"]["risorse"].values() if e["codice"] == "KI")
    assert (ki["att"], ki["max"], ki["campo"], ki["colore"]) == (5000, 5932, None, "var(--ki)")
    assert ki["regen"] == {"ogni": 6, "quanto": rules.clean(505 / 30)}
    assert [e["campo"] for e in st["combattenti"][f"p{kelvin}"]["risorse"].values()] == ["hp", "mp", "sp"]
    assert "risorse" not in st["combattenti"]["n1"] and st["codici_risorse"]["KI"] == ki["id"]
    assert "ki" not in st["combattenti"][f"p{corax}"]  # niente più campi dedicati al KI
    for _ in range(3):  # un giro completo: ognuno chiude il suo turno
        sc = client.post(f"/api/scontri/{sc['id']}/fine-turno", json={"version": sc["version"]}, headers=master).json()
    k, c = get(client, master, kelvin), get(client, master, corax)
    assert (k["resources"]["mp"], k["resources"]["sp"]) == (136.5, 840)  # +15% di 910, +25% di 3360: esatti (D38)
    ki_turno = rules.clean(505 / 30)  # KI: VIT 505 / 30 = 16,83 a turno, come sulla scheda
    assert (c["resources"]["mp"], c["resources"]["sp"], c["resources"]["ki"]) == (
        7330 * 15 / 100, 6365 * 25 / 100, rules.clean(5000 + ki_turno))
    # il Master rettifica il KI durante lo scontro (D225; prima lo spendeva il giocatore dalla plancia): lo stato lo
    # rilegge (D226)
    from conftest import rettifica
    assert st["ordine"][0] == f"p{corax}"  # è di nuovo il turno di Corax
    rettifica(client, master, corax, "KI", get(client, master, corax)["resources"]["ki"] - 100)
    sc = client.post(f"/api/scontri/{sc['id']}/fine-turno", json={"version": sc["version"]}, headers=master).json()
    ki = next(e for e in sc["state"]["combattenti"][f"p{corax}"]["risorse"].values() if e["codice"] == "KI")
    assert ki["att"] == pytest.approx(5000 - 100 + 2 * 505 / 30)
    assert get(client, master, corax)["resources"]["ki"] == pytest.approx(5000 - 100 + 2 * 505 / 30)


# ---------------------------------------------------------------- meccaniche: il costo è una risorsa del catalogo

def test_mech_costs_refer_to_catalog_resources_and_fede_is_not_a_cost(client, master):
    v = client.get("/api/forge/meta", headers=master).json()
    assert v["mech"]["resources"] == {"HP": "HP", "MP": "MP", "SP": "SP", "KI": "KI", "LEG": "LEG", "stack": "Stack di status", "cariche": "Cariche"}
    # i modelli dei miracoli non hanno un costo predefinito (D16)
    assert all(k["risorsa"] != "FEDE" for t in TEMPLATES for k in t["mech"].get("costi") or [])
    costo = lambda ris: {"v": 1, "tipo": "skill", "costi": [{"risorsa": ris, "valore": 5}],
                         "effetti": [{"bersaglio": {"lato": "se"}, "azione": {"op": "narrativo", "testo": "x"}}]}
    m, errs = MECH.parse(costo("FEDE"))
    assert errs == [] and MECH.resource_errors(m, ["HP", "MP", "SP", "KI"]) == ["Costo: la risorsa «FEDE» non esiste nel catalogo."]
    assert MECH.resource_errors(MECH.parse(costo("KI"))[0], ["KI"]) == [] and MECH.resource_errors(MECH.parse(costo("stack") | {
        "costi": [{"risorsa": "stack", "status": "Veleno", "valore": 1}]})[0], []) == []
    assert MECH.parse(costo("ki"))[1] and MECH.parse(costo("Mana!"))[1]  # il codice è maiuscolo
    # dove c'è il catalogo (le rotte delle abilità: sulla scheda non se ne scrivono più, D107) il costo si controlla
    nuova = lambda ris, nome="Prova": {"tipo": "skill", "nome": nome, "mech": costo(ris)}
    r = client.post("/api/abilita", json=nuova("FEDE"), headers=master)
    assert r.status_code == 422 and "la risorsa «FEDE» non esiste nel catalogo." in r.json()["detail"]
    assert client.post("/api/abilita", json=nuova("KI"), headers=master).status_code == 201
    # l'azione «risorsa» accetta il codice di qualunque risorsa del catalogo, non un elenco fisso
    az = lambda ris: {"v": 1, "effetti": [{"azione": {"op": "risorsa", "risorsa": ris, "modo": "dai"}, "formula": {"base": "fissa", "min": 5}}]}
    assert MECH.resource_errors(MECH.parse(az("ki"))[0], ["KI"]) == []
    assert MECH.resource_errors(MECH.parse(az("zz"))[0], ["KI"]) == ["Risorse: la risorsa «ZZ» non esiste nel catalogo."]
    # una risorsa creata dal Master entra da sola fra i costi possibili
    with SessionLocal() as db:
        risorse.crea(db, "RAB", "Rabbia", base=10)
        db.commit()
    v = client.get("/api/forge/meta", headers=master).json()
    assert "RAB" in v["mech"]["resources"]
    r = client.post("/api/abilita", json=nuova("RAB", "Prova 2"), headers=master)
    assert r.status_code == 201, r.text


def test_engine_finds_a_resource_by_reference_or_by_code():
    """Passo 7c: una meccanica del catalogo indica la risorsa di un costo per riferimento (`voce:<id>`); i modelli e
    le passive di talenti e titoli la scrivono ancora con il codice. Il motore la trova nello stesso punto in tutti e
    due i modi, e nel registro scrive il codice."""
    from app import engine as E
    a = E.combatant("a", "Aldo", "alleati", 100, mp=50, risorse={"4": {"id": 4, "codice": "KI", "nome": "Ki", "colore": "", "campo": None, "att": 7, "max": 9, "regen": None}})
    s = E.new_state([a], {"HP": 1, "MP": 2, "SP": 3, "KI": 4})
    assert E.risorsa_att(s, a, "voce:2") == E.risorsa_att(s, a, "MP") == 50
    assert E.risorsa_att(s, a, "voce:4") == E.risorsa_att(s, a, "ki") == 7
    assert E.risorsa_att(s, a, "voce:99") == 0 and E.risorsa_di(s, a, "voce:99") is None
    assert (E.nome_risorsa(s, a, "voce:4"), E.nome_risorsa(s, a, "voce:2"), E.nome_risorsa(s, a, "mp")) == ("KI", "MP", "MP")
