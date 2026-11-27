"""D113, pacchetto B (docs/migrazione/archivio/PIANO_D113.md §5, §7.1–§7.4, §11; docs/migrazione/archivio/D113_B.md).

- **Effetti in corso e permanenti** (D113 §2, D17 riscritta): ogni modificatore raccolto porta `effetto`
  (`permanente` o `in_corso`), deciso da chi porta la riga; fra due `imposta` l'effetto in corso prevale, fra pari
  vince l'ultimo attivato. Gli otto casi di §5.4, con la funzione unica e dal vivo;
- la revisione 0037: via `modificatore.fonte`, il bersaglio `contributo` nei due CHECK; avanti e indietro;
- **il contributo di una statistica** (D113 §5): vale in ogni formula che la legge, per ogni statistica e ogni
  valore derivato, scritto in codice o come dato; l'Evasione con due termini; il divisore 0;
- **D116**: il tetto di critico e blocco lo cambia chiunque (un titolo, uno status, una specializzazione).
"""
import re
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, create_engine, inspect, select
from sqlalchemy.exc import IntegrityError

from app import calcolo, config, rules
from app import modificatori as MOD
from app.db import SessionLocal, engine
from app.models import Modificatore, Statistica, Status, Voce
from migrations.runner import _config, prepara, verifica
from migrations.runner import testa as ultima_revisione
from test_passo7b import dai, nuova, scheda
from test_passo8 import (applica, derivata, imposta_stat, nuovo_status, pg_id, skill_al_grado_x, specializza, stat_id,
                         togli)
from test_passo9 import dai as dai_titolo
from test_passo9 import titolo

A = "/api/abilita"
FILE_0037 = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0037_effetti_e_contributo.py"
LCK = 9  # l'id della Fortuna nei test senza database


# ---------------------------------------------------------------- aiuti

def mod(tipo, valore, effetto, ordine=0, nome="x", **bersaglio) -> dict:
    """Un modificatore raccolto, come lo prepara app/modificatori.py: `effetto` lo decide chi porta la riga."""
    b = bersaglio or {"bersaglio_tipo": "derivata", "derivata": "bonusFortuna", "parametro": "divisore"}
    return {"tipo": tipo, "valore": valore, "effetto": effetto, "ordine": ["", ordine],
            "origine": {"tipo": "status" if effetto == "in_corso" else "abilita", "nome": nome}, **b}


def bonus_fortuna(mods, fortuna=1500) -> dict:
    """L'esito del Bonus Fortuna (Fortuna / divisore, divisore 100) con quei modificatori."""
    c = {"stats": [{"code": "LCK", "stat_id": LCK, "flags": ["fortuna"], "iniziale": fortuna}]}
    d = next(x for x in rules.DERIVED if x.get("key") == "bonusFortuna")
    return rules.derivata_esito(d, rules.con_modificatori(c, mods) if mods else c)


def div(valore) -> dict:
    return {"bersaglio_tipo": "derivata", "derivata": "bonusFortuna", "parametro": "divisore", "tipo": "imposta", "valore": valore}


def pct_fortuna(valore) -> dict:
    return {"bersaglio_tipo": "derivata", "derivata": "bonusFortuna", "tipo": "aumenta", "valore": valore}


def contributo(statistica_id, parametro, valore, tipo="imposta") -> dict:
    return {"bersaglio_tipo": "contributo", "statistica_id": statistica_id, "parametro": parametro, "tipo": tipo, "valore": valore}


def sul(statistica_id, parametro) -> dict:
    """Il bersaglio «contributo di quella statistica», senza tipo e valore (per `mod`)."""
    return {"bersaglio_tipo": "contributo", "statistica_id": statistica_id, "parametro": parametro}


def tetto(valore) -> dict:
    return {"bersaglio_tipo": "derivata", "derivata": "critico", "parametro": "tetto", "tipo": "imposta", "valore": valore}


def per_chiave(c: dict) -> dict:
    return {d["key"]: d for d in rules.derived(c)}


# ---------------------------------------------------------------- §5.4: gli otto casi di D17, con la funzione unica

def test_the_eight_d17_cases_with_the_single_function():
    perm50 = mod("imposta", 50, "permanente", 1, "Re dei Giochi")
    corso1 = mod("imposta", 1, "in_corso", 2, "All In")
    v = lambda mods: bonus_fortuna(mods)["valore"]  # noqa: E731
    pct = lambda p, o: mod("aumenta", p, "in_corso", o, f"+{p}%", bersaglio_tipo="derivata", derivata="bonusFortuna")  # noqa: E731
    assert v([]) == 15                                                               # 1
    assert v([perm50]) == 30                                                         # 2
    e = bonus_fortuna([perm50, corso1])                                              # 3
    assert e["valore"] == 1500
    [scartato] = e["esiti_parametri"][0]["scartati"]
    assert scartato["motivo"] == "un effetto in corso prevale su uno permanente: All In" == f"{calcolo.MOTIVO_IN_CORSO}: All In"
    assert v([perm50]) == 30                                                         # 4: l'effetto in corso finisce
    assert v([perm50, pct(20, 3), pct(30, 4)]) == pytest.approx(45)                  # 5
    assert v([corso1, pct(50, 3)]) == pytest.approx(2250)                            # 6
    e = bonus_fortuna([corso1, mod("imposta", 10, "in_corso", 3, "Azzardo")])        # 7
    assert e["valore"] == 150 and e["esiti_parametri"][0]["scartati"][0]["motivo"] == "vince l'ultimo attivato: Azzardo"
    # 8 (nuovo): due effetti permanenti, «imposta 50» avuto prima e «imposta 25» avuto dopo → vince l'ultimo avuto
    e = bonus_fortuna([mod("imposta", 50, "permanente", 1, "prima"), mod("imposta", 25, "permanente", 2, "dopo")])
    assert e["valore"] == 60 and e["esiti_parametri"][0]["scartati"][0]["motivo"] == "vince l'ultimo attivato: dopo"
    # l'ordine in cui arrivano non conta: conta il tipo, poi il momento
    assert v([corso1, perm50]) == v([perm50, corso1]) == 1500


def test_every_collected_modifier_says_which_effect_it_is():
    """Il contratto per gli altri pacchetti: ogni modificatore raccolto porta `effetto`."""
    righe = [{"id": 1, "tipo": "aumenta", "bersaglio_tipo": "statistica", "statistica_id": 3, "valore": -10}]
    assert [m["effetto"] for m in calcolo.da_status(righe, nome="Debolezza", status_id=4)] == ["in_corso"]
    assert calcolo.da_modifica(nome="Modifica", status_id=5, valore=10, statistica_id=3)[0]["effetto"] == "in_corso"
    assert calcolo.implicito("Oggetti", 5)[0]["effetto"] == "permanente"
    assert calcolo.EFFETTI == ("permanente", "in_corso") and not hasattr(calcolo, "FONTI")
    assert (MOD.effetto_di("status"), MOD.effetto_di("abilita")) == ("in_corso", "permanente")
    # nessuna chiave `fonte` nei modificatori, nelle spiegazioni, nelle righe per gli editor
    sp = calcolo.spiega(calcolo.calcola(10, [mod("imposta", 1, "in_corso")]))
    assert "fonte" not in sp["applicati"][0] and sp["applicati"][0]["effetto_tipo"] == "in_corso"
    assert sp["applicati"][0]["effetto"] == "= 1"                                    # il testo resta dov'era


def test_the_eight_d17_cases_live_with_a_title_and_a_status(client, master):
    """Dal vivo: un titolo concede la passiva «imposta divisore 50» (effetto permanente), gli status sono effetti in
    corso."""
    did = pg_id(client, master, "Dante")
    imposta_stat(client, master, did, "LCK", 1500)
    bf = lambda: derivata(scheda(client, master, did), "bonusFortuna")  # noqa: E731
    assert bf()["value"] == 15                                                       # 1
    passiva = nuova(client, master, "passiva", "Mano del giocatore", modificatori=[div(50)])
    tid = titolo(client, master, "Giocatore d'azzardo", concessioni=[{"oggetto_id": passiva, "vincolata": True}])["id"]
    dai_titolo(client, master, did, tid)
    assert bf()["value"] == 30                                                       # 2
    all_in = nuovo_status(client, master, "Tutto sul tavolo", [div(1)])["id"]
    ist = applica(client, master, did, all_in)
    d = bf()                                                                         # 3
    assert d["value"] == 1500
    [s] = d["modificatori"]["scartati"]
    assert (s["effetto_tipo"], s["motivo"]) == ("permanente", "un effetto in corso prevale su uno permanente: Tutto sul tavolo")
    assert [x["effetto_tipo"] for x in d["modificatori"]["applicati"]] == ["in_corso"]
    togli(client, master, ist)
    assert bf()["value"] == 30                                                       # 4
    a = applica(client, master, did, nuovo_status(client, master, "Più venti", [pct_fortuna(20)])["id"])
    b = applica(client, master, did, nuovo_status(client, master, "Più trenta", [pct_fortuna(30)])["id"])
    assert bf()["value"] == pytest.approx(45)                                        # 5
    togli(client, master, a), togli(client, master, b)
    ist = applica(client, master, did, all_in)
    c = applica(client, master, did, nuovo_status(client, master, "Più cinquanta", [pct_fortuna(50)])["id"])
    assert bf()["value"] == pytest.approx(2250)                                      # 6
    togli(client, master, c)
    dieci = applica(client, master, did, nuovo_status(client, master, "Dieci", [div(10)])["id"])
    assert bf()["value"] == 150                                                      # 7
    togli(client, master, ist), togli(client, master, dieci)
    # 8: due effetti permanenti; la passiva «imposta 25» il personaggio la riceve dopo quella del titolo
    dai(client, master, nuova(client, master, "passiva", "Mano più fine", modificatori=[div(25)]), pid=did)
    d = bf()
    assert d["value"] == 60
    assert [(x["nome"], x["motivo"]) for x in d["modificatori"]["scartati"]] == [
        ("Mano del giocatore", "vince l'ultimo attivato: Mano più fine")]


def test_no_source_uses_the_old_words_for_effects():
    """«Effetto attivo/passivo» e «fonte attiva/passiva» per un modificatore non si dicono più (D113 §2): lo stesso
    controllo di tests/test_d112_parole.py, qui solo per queste parole."""
    vietate = re.compile(r"effett[oi]\s+(?:attiv|passiv)[oi]|font[ei]\s+(?:attiv|passiv)[ae]", re.IGNORECASE)
    app = Path(__file__).resolve().parent.parent / "app"
    trovate = [f"{f.name}: {m.group(0)}" for f in app.rglob("*.py") for m in vietate.finditer(f.read_text(encoding="utf-8"))]
    assert trovate == []
    assert not hasattr(calcolo, "MOTIVO_ATTIVO") and calcolo.MOTIVO_IN_CORSO == "un effetto in corso prevale su uno permanente"


# ---------------------------------------------------------------- la revisione 0037

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0037").module


def _colonne(conn, tabella: str) -> set[str]:
    return {c["name"] for c in inspect(conn).get_columns(tabella)}


def _check(conn) -> dict[str, str]:
    return {k["name"]: k["sqltext"] for k in inspect(conn).get_check_constraints("modificatore")}


def test_the_column_is_gone_and_the_check_accepts_the_contribution(client):
    assert "fonte" not in {c.name for c in Modificatore.__table__.columns}
    with engine.connect() as conn:
        assert "fonte" not in _colonne(conn, "modificatore")
        ck = _check(conn)
        assert "ck_modificatore_fonte" not in ck and "contributo" in ck["ck_modificatore_bersaglio_tipo"]
    with SessionLocal() as db:
        st = db.scalar(select(Status.voce_id).order_by(Status.voce_id))
        stat = db.scalar(select(Statistica.voce_id).order_by(Statistica.voce_id))

        def rifiutata(**campi) -> bool:
            db.add(Modificatore(**{"voce_id": st, "tipo": "imposta", "valore": 2, "bersaglio_tipo": "contributo", **campi}))
            try:
                db.flush()
            except IntegrityError:
                db.rollback()
                return True
            db.rollback()
            return False
        assert not rifiutata(statistica_id=stat, parametro="fattore")
        assert not rifiutata(statistica_id=stat, parametro="divisore")
        assert rifiutata(statistica_id=None, parametro="fattore")                      # senza statistica
        assert rifiutata(statistica_id=stat, parametro=None)                           # senza parametro
        assert rifiutata(statistica_id=stat, parametro="tetto")                        # un altro parametro
        assert rifiutata(statistica_id=stat, parametro="fattore", derivata="evasione")  # due bersagli
        assert rifiutata(statistica_id=stat, parametro="fattore", risorsa_id=1)


def test_revision_0037_back_and_forth(client, master):
    rev = revisione()
    assert rev.revision == "0037" and rev.down_revision in ("0035", "0036")
    kid = pg_id(client, master, "Kelvin")
    prima = client.get(f"/api/characters/{kid}", headers=master).json()
    with SessionLocal() as db:
        st = db.scalar(select(Status.voce_id).order_by(Status.voce_id))
        passiva = db.scalar(select(Voce.id).where(Voce.tipo == "abilita").order_by(Voce.id))
        stat = db.scalar(select(Statistica.voce_id).order_by(Statistica.voce_id))
        # una riga su uno status, una su un'abilità, una sul contributo (che tornando indietro si perde)
        sulla_voce = Modificatore(voce_id=st, bersaglio_tipo="statistica", statistica_id=stat, tipo="aumenta", valore=-1)
        sull_abilita = Modificatore(voce_id=passiva, bersaglio_tipo="statistica", statistica_id=stat, tipo="somma", valore=1)
        contr = Modificatore(voce_id=passiva, bersaglio_tipo="contributo", statistica_id=stat, parametro="fattore",
                             tipo="imposta", valore=2)
        db.add_all([sulla_voce, sull_abilita, contr])
        db.commit()
        ids = {"status": sulla_voce.id, "abilita": sull_abilita.id, "contributo": contr.id}
        n_righe = db.scalar(select(Modificatore.id).order_by(Modificatore.id.desc()).limit(1))
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), rev.down_revision)
    engine.dispose()
    with engine.begin() as conn:
        # la colonna torna, NOT NULL e con il suo vincolo, calcolata da chi porta la riga; il contributo è perso
        col = {c["name"]: c for c in inspect(conn).get_columns("modificatore")}
        assert not col["fonte"]["nullable"]
        ck = _check(conn)
        assert "ck_modificatore_fonte" in ck and "contributo" not in ck["ck_modificatore_bersaglio_tipo"]
        t = Table("modificatore", MetaData(), autoload_with=conn)
        fonti = dict(conn.execute(select(t.c.id, t.c.fonte)).all())
        assert fonti[ids["status"]] == "attiva" and fonti[ids["abilita"]] == "passiva" and ids["contributo"] not in fonti
        assert set(fonti.values()) <= {"attiva", "passiva"}
        assert rev.quanti_contributi(conn) == 0
        assert {f["referred_table"] for f in inspect(conn).get_foreign_keys("modificatore")} == {
            "voce", "abilita", "statistica", "risorsa", "status"}
    engine.dispose()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == (rev.down_revision, ultima_revisione()) and verifica(engine) == []
    with engine.connect() as conn:
        assert "fonte" not in _colonne(conn, "modificatore")
        # il contatore degli id non è tornato indietro: l'id della riga persa non si riusa
        seq = Table("sqlite_sequence", MetaData(), autoload_with=conn)
        assert conn.scalar(select(seq.c.seq).where(seq.c.name == "modificatore")) >= n_righe
        assert {i["name"] for i in inspect(conn).get_indexes("modificatore")} == {"ix_modificatore_voce_id"}
    with SessionLocal() as db:
        assert db.get(Modificatore, ids["contributo"]) is None and db.get(Modificatore, ids["abilita"]) is not None
        db.delete(db.get(Modificatore, ids["status"]))
        db.delete(db.get(Modificatore, ids["abilita"]))
        db.commit()
        nuova_ = Modificatore(voce_id=passiva, bersaglio_tipo="statistica", statistica_id=stat, tipo="somma", valore=1)
        db.add(nuova_)
        db.commit()
        assert nuova_.id > n_righe
        db.delete(nuova_)
        db.commit()
    dopo = client.get(f"/api/characters/{kid}", headers=master).json()
    for k in ("stats", "totals", "resources", "derived"):
        assert dopo[k] == prima[k], k
    assert prepara(config.DATABASE_URL, copia=False)["a"] == ultima_revisione()     # rieseguita
    assert verifica(engine) == []


def test_revision_0037_is_idempotent_on_an_empty_db(tmp_path):
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)
    rev = revisione()
    with eng.connect() as c:
        command.downgrade(_config(c), rev.down_revision)
    with eng.begin() as c:
        assert "fonte" in _colonne(c, "modificatore")
        with Operations.context(MigrationContext.configure(c)):
            rev.downgrade()                                                          # c'è già: non fa nulla
            assert "fonte" in _colonne(c, "modificatore")
            rev.upgrade()
            assert "fonte" not in _colonne(c, "modificatore")
            rev.upgrade()                                                            # già fatta: non fa nulla
            assert "fonte" not in _colonne(c, "modificatore") and "contributo" in _check(c)["ck_modificatore_bersaglio"]
    with eng.connect() as c:
        command.upgrade(_config(c), "head")
    assert verifica(eng) == []
    eng.dispose()


def test_revision_0037_has_no_app_imports_and_no_textual_sql():
    testo = FILE_0037.read_text(encoding="utf-8")
    assert "from app" not in testo and "import app" not in testo
    assert "text(" not in testo and "exec_driver_sql" not in testo
    assert "down_revision = '0036'" in testo  # la catena ricucita all'unione: 0035 → 0036 → 0037


# ---------------------------------------------------------------- §7.1–§7.3: il contributo di una statistica

def test_a_factor_on_vit_doubles_its_contribution_in_every_formula(client, master):
    """Una passiva «fattore 2 sulla VIT»: raddoppia la VIT nella difesa (tutti e due i termini), nel massimo di una
    risorsa scritto come dato (HP: 100 + VIT×15) e nella resistenza ai veleni. Qualunque statistica, qualunque
    formula: nessuna formula è scritta per lei."""
    kid = pg_id(client, master, "Kelvin")
    vit = stat_id(client, master, "VIT")
    prima = scheda(client, master, kid)
    V = prima["totals"]["VIT"]
    d0 = derivata(prima, "difesa")
    equip = (d0["base"] - V / 10) / (1 + V / 100)                                   # la difesa dell'equipaggiamento
    dai(client, master, nuova(client, master, "passiva", "Pelle di ferro", modificatori=[contributo(vit, "fattore", 2)]), pid=kid)
    dopo = scheda(client, master, kid)
    assert dopo["totals"]["VIT"] == V                                                # la statistica non cambia: il suo contributo sì
    d = derivata(dopo, "difesa")
    assert d["base"] == pytest.approx(2 * V / 10 + equip * (1 + 2 * V / 100), abs=1e-6)
    assert [(t["codice"], t["fattore"], t["divisore"]) for t in d["contributi"]] == [("VIT", 2, 10), ("VIT", 2, 100)]
    assert d["explain"].startswith(f"{V}×2/10 + ")
    assert derivata(dopo, "hp")["base"] == pytest.approx(100 + 2 * V * 15)          # una formula-dato
    assert derivata(dopo, "resVeleni")["base"] == pytest.approx(2 * V / 5)
    for chiave in ("precisione", "carico", "critico", "moltFis"):                     # le formule che non leggono la VIT
        assert derivata(dopo, chiave)["value"] == derivata(prima, chiave)["value"], chiave
    # la spiegazione della derivata nomina la passiva
    assert any(x["nome"] == "Pelle di ferro" and x["parametro"] == "fattore" for x in d["modificatori"]["applicati"])
    # le righe di contributo per l'editor
    with SessionLocal() as db:
        [r] = MOD.di_voci(db, [db.scalar(select(Voce.id).where(Voce.nome == "Pelle di ferro"))]).values()
    assert (r[0]["testo"], r[0]["effetto"]) == ("Contributo di VIT: fattore = 2", "permanente")


def test_evasion_has_two_terms_and_a_contribution_on_luck_changes_only_its_own():
    c = {"stats": [{"code": "DEX", "stat_id": 2, "iniziale": 139}, {"code": "LCK", "stat_id": LCK, "flags": ["fortuna"], "iniziale": 1333}]}
    d = per_chiave(c)["evasione"]
    assert d["value"] == pytest.approx(73.6) and (d["formula"], d["explain"]) == ("DEX / 20 + LCK / 20 %", "139 / 20 + 1333 / 20")
    assert [(t["codice"], t["contributo"]) for t in d["contributi"]] == [("DEX", 6.95), ("LCK", 66.65)]
    doppia = per_chiave(rules.con_modificatori(c, [mod("imposta", 2, "permanente", 1, "Re", **sul(LCK, "fattore"))]))
    e = doppia["evasione"]
    assert e["value"] == pytest.approx(6.95 + 133.3) and [t["contributo"] for t in e["contributi"]] == [6.95, 133.3]
    assert e["explain"] == "139 / 20 + 1333×2 / 20"
    assert doppia["bonusFortuna"]["value"] == pytest.approx(26.66)                  # ovunque la legga
    assert doppia["precisione"]["value"] == per_chiave(c)["precisione"]["value"]
    # un effetto in corso «fattore 1, divisore 1» prevale sul fattore 2 permanente: il valore pieno
    integrale = [mod("imposta", 2, "permanente", 1, "Re", **sul(LCK, "fattore")),
                 mod("imposta", 1, "in_corso", 2, "All In", **sul(LCK, "fattore")),
                 mod("imposta", 1, "in_corso", 2, "All In", **sul(LCK, "divisore"))]
    tutto = per_chiave(rules.con_modificatori(c, integrale))
    assert tutto["evasione"]["value"] == pytest.approx(6.95 + 1333) and tutto["bonusFortuna"]["value"] == 1333
    [lck] = [t for t in tutto["bonusFortuna"]["contributi"]]
    assert (lck["fattore"], lck["divisore"], lck["divisore_formula"]) == (1, 1, 100)
    assert lck["esiti"]["fattore"]["scartati"] == [{"effetto": "= 2", "effetto_tipo": "permanente",
                                                    "motivo": "un effetto in corso prevale su uno permanente"}]
    # con il segno: fattore −1 (nessun tetto e nessun minimo, D113 §5)
    sfortuna = [mod("imposta", -1, "in_corso", 3, "Sfortuna", **sul(LCK, "fattore")),
                mod("imposta", 1, "in_corso", 3, "Sfortuna", **sul(LCK, "divisore"))]
    assert per_chiave(rules.con_modificatori(c, sfortuna))["bonusFortuna"]["value"] == -1333


def test_without_luck_the_evasion_reads_only_dex():
    d = per_chiave({"stats": [{"code": "DEX", "stat_id": 2, "iniziale": 139}]})["evasione"]
    assert (d["formula"], d["explain"], d["value"]) == ("DEX / 20 %", "139 / 20", 6.95)
    assert [t["codice"] for t in d["contributi"]] == ["DEX"]


def test_a_zero_divisor_is_refused_and_one_brought_to_zero_gives_zero(client, master):
    vit = stat_id(client, master, "VIT")
    r = client.post(A, json={"tipo": "passiva", "nome": "Divisore zero", "modificatori": [contributo(vit, "divisore", 0)]}, headers=master)
    assert r.status_code == 422 and "divisore non può essere 0" in r.json()["detail"]
    for sbagliata in (contributo(vit, "tetto", 2), {**contributo(vit, "fattore", 2), "statistica_id": None},
                      {**contributo(vit, "fattore", 2), "statistica_id": 10 ** 6}):
        r = client.post(A, json={"tipo": "passiva", "nome": "Sbagliata", "modificatori": [sbagliata]}, headers=master)
        assert r.status_code == 422, sbagliata
    # un divisore portato a 0 da una percentuale: contributo 0, non un errore
    c = {"stats": [{"code": "DEX", "stat_id": 2, "iniziale": 139}, {"code": "LCK", "stat_id": LCK, "flags": ["fortuna"], "iniziale": 1333}]}
    zero = mod("aumenta", -100, "in_corso", 1, "Nulla", **sul(LCK, "divisore"))
    d = per_chiave(rules.con_modificatori(c, [zero]))
    assert d["bonusFortuna"]["value"] == 0 and d["evasione"]["value"] == pytest.approx(6.95)


def test_the_vocabulary_offers_the_contribution_and_it_is_read_in_an_action(client, master):
    voc = client.get("/api/catalogo/modificatori", headers=master).json()
    assert {"v": "contributo", "nome": "Contributo di una statistica"} in voc["bersagli"]
    assert [p["nome"] for p in voc["contributo"]["parametri"]] == ["fattore", "divisore"]
    # D113 §7.1: niente avviso «non avrebbe mai effetto» su un contributo né sul Bonus Fortuna (D117) con una condizione
    assert "contributo" in voc["in_azione"]["bersagli"] and "bonusFortuna" in voc["in_azione"]["derivate"]


# ---------------------------------------------------------------- §11, D116: il tetto non guarda la fonte

def test_a_cap_raised_by_a_title_a_status_or_a_specialization_counts(client, master):
    did = pg_id(client, master, "Dante")
    imposta_stat(client, master, did, "DEX", 3400)                                   # 5 + 3400/40 = 90
    crit = lambda: derivata(scheda(client, master, did), "critico")  # noqa: E731
    assert (crit()["value"], crit()["cap"]) == (75, 75)
    # un titolo che concede «tetto del critico = 100»
    passiva = nuova(client, master, "passiva", "Occhio lungo", modificatori=[tetto(100)])
    tid = titolo(client, master, "Cecchino", concessioni=[{"oggetto_id": passiva, "vincolata": True}])["id"]
    dai_titolo(client, master, did, tid)
    d = crit()
    assert (d["value"], d["cap"]) == (90, 100)
    assert d["tetto"]["cambiato_da"] == [{"id": tid, "nome": "Cecchino", "passiva": "Occhio lungo", "origine": "abilita"}]
    client.delete(f"/api/titoli/pg/{did}/{tid}", headers=master)
    assert crit()["value"] == 75
    # uno status addosso
    ist = applica(client, master, did, nuovo_status(client, master, "Mira perfetta", [tetto(100)])["id"])
    d = crit()
    assert (d["value"], d["cap"]) == (90, 100) and len(d["tetto"]["cambiato_da"]) == 1
    togli(client, master, ist)
    assert crit()["value"] == 75
    # una specializzazione che concede l'abilità
    iid = skill_al_grado_x(client, master, did, "Tiro mirato")
    specializza(client, master, iid, [tetto(100)], usando=None)
    assert (crit()["value"], crit()["cap"]) == (90, 100)


def test_no_code_checks_who_grants_a_cap():
    """D116: tolti `FONTE_DEL_TETTO`, `MOTIVO_TETTO`, `_tetto_ammesso`, `fonti_non_talento`, `tocca_tetto`."""
    from app import concessioni, pg_abilita
    assert not hasattr(rules, "FONTE_DEL_TETTO") and not hasattr(rules, "MOTIVO_TETTO")
    assert not hasattr(concessioni, "_tetto_ammesso") and not hasattr(concessioni, "fonti_non_talento")
    assert not hasattr(MOD, "tocca_tetto") and not hasattr(MOD, "_tetto_di_voce") and not hasattr(MOD, "FONTE_PER_TIPO")
    testo = (Path(pg_abilita.__file__)).read_text(encoding="utf-8")
    assert "solo un talento" not in testo and "tocca_tetto" not in testo
