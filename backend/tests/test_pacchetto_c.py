"""Pacchetto C: ciò che applica una passiva non si smette (D190); uno in scontro e l'altro no non sono insieme, e la
portata (D192); la formula legge una statistica di chi usa (D193); l'effetto a turno di una passiva fuori dagli
scontri (D198); l'effetto aggiunto a un miracolo usa la sua potenza (D199); i tipi di danno ammessi in un miracolo
(D200); la variante di un miracolo è una fonte come le altre (fine della scelta 3391); la revisione 0054."""
import logging

from alembic import command
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
from sqlalchemy import inspect, select

from app import config, gruppi, risorse
from app import abilita as AB
from app import engine as E
from app import status_istanze as SI
from app import tipi_danno as TD
from app import uso as USO
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, M
from app.models import Abilita, Character, Particolarita, PgAbilita
from conftest import dai_abilita
from migrations.runner import _config, prepara, verifica
from test_d112_e import vincolata
from test_d124_d126 import NOME, aura, con_aura, gruppo, nello_stato
from test_passo7a import cat, crea, dio
from test_passo7b import dai, nodo, nuova, particolare
from test_passo7c import azione
from test_passo7d import fede
from test_passo9 import dai as dai_titolo
from test_passo9 import titolo
from test_scontri import start
from test_status_istanze import chiudi

A = "/api/abilita"


def _contesto(nome: str) -> int:
    with SessionLocal() as db:
        return next(c["id"] for c in risorse.contesti(db) if (nome == "turno") == c["turno_scontro"])


def _passa(client, master, secondi, ids=(1,), contesto="turno") -> list[dict]:
    r = client.post("/api/tempo/avanza", json={"char_ids": list(ids), "secondi": secondi,
                                               "contesto_id": _contesto(contesto)}, headers=master)
    assert r.status_code == 200, r.text
    return r.json()["personaggi"]


def _hp(client, master, pid=1) -> float:
    return client.get(f"/api/characters/{pid}", headers=master).json()["resources"]["hp"]


def _imposta_hp(client, master, hp, pid=1) -> None:
    r = client.patch(f"/api/characters/{pid}", json={"resources": {"hp": hp}}, headers=master)
    assert r.status_code == 200, r.text


def _benedizione(client, master) -> dict:
    """Un'abilità attiva che, usata, tiene «Aura di luce» sugli alleati finché chi la usa la mantiene (D124)."""
    r = client.post("/api/status", json={"nome": NOME, "polarita": "buono"}, headers=master)
    assert r.status_code in (201, 409), r.text
    mech = M(EFF("status_applica", lato="alleato", forma="tutti", status=NOME, finche_origine=True), tiro_colpire=False,
             mp=0)
    return dai_abilita(client, master, 1, "Benedizione", mech, tipo="attiva")


# ================================================================ D190 — ciò che applica una passiva non si smette

def test_what_a_passive_applies_is_not_stopped_voluntarily_in_or_out_of_a_fight(client, master, p1):
    """D190: «smette volontariamente» vale per ciò che mantiene un'attiva. L'aura di una passiva non si smette, né
    dalla plancia né fuori; senza indicare l'abilità resta anche lei. La toglie il Master a mano."""
    a = aura(client, master)
    sc = start(client, master, pg_ids=(1, 2, 3))
    r = client.post(f"/api/scontri/{sc['id']}/mantenuti/smetti",
                    json={"version": sc["version"], "attore": "p1", "abilita": a["chiave"]}, headers=p1)
    assert r.status_code == 422 and "D190" in r.json()["detail"]
    sc = client.get("/api/scontri/attivo", headers=master).json()["scontro"]
    assert all(nello_stato(sc, c) for c in ("p1", "p2", "p3"))
    chiudi(client, master, sc)
    gruppo(client, master, "Scorta", [1, 2, 3])
    r = client.post("/api/gruppi/mantenuti/smetti", json={"tipo": "pg", "id": 1, "abilita_id": a["abilita_id"]},
                    headers=p1)
    assert r.status_code == 422 and "D190" in r.json()["detail"]
    r = client.post("/api/gruppi/mantenuti/smetti", json={"tipo": "pg", "id": 1}, headers=p1)
    assert r.status_code == 200 and r.json()["tolti"] == []
    assert all(con_aura(client, master, i) for i in (1, 2, 3))
    # il Master lo toglie a mano, come ogni status
    st = con_aura(client, master, 2)[0]
    assert client.delete(f"/api/status/istanze/{st['id']}", headers=master).status_code == 200
    assert not con_aura(client, master, 2)


def test_what_an_active_ability_maintains_is_stopped_voluntarily(client, master, p1):
    """D124, D190: ciò che mantiene un'abilità attiva (prolungata) si smette, in scontro, e lascia tutti."""
    b = _benedizione(client, master)
    sc = start(client, master, pg_ids=(1, 2, 3))
    sc = azione(client, master, sc, b["chiave"], bersagli=[])
    assert all(nello_stato(sc, c) for c in ("p1", "p2", "p3"))
    r = client.post(f"/api/scontri/{sc['id']}/mantenuti/smetti",
                    json={"version": sc["version"], "attore": "p1", "abilita": b["chiave"]}, headers=p1)
    assert r.status_code == 200, r.text
    assert not any(nello_stato(r.json(), c) for c in ("p1", "p2", "p3"))


# ================================================================ D192 — insieme, e la portata

def test_one_in_a_fight_and_the_other_out_is_not_together(client, master):
    """D192: se uno dei due è in uno scontro e l'altro no non sono insieme, anche nello stesso gruppo; uno status
    «finché l'origine lo mantiene» si toglie. Chi è uscito dallo scontro torna a contare il gruppo."""
    gruppo(client, master, "Scorta", [1, 2, 3])
    with SessionLocal() as db:
        k, e = db.get(Character, 1), db.get(Character, 2)
        stato = {"combattenti": {"p1": {"rif": "pg:1"}}}
        assert gruppi.insieme(db, k, e, None) and not gruppi.insieme(db, k, e, stato)
        stato["combattenti"]["p1"]["uscito"] = True
        assert gruppi.insieme(db, k, e, stato)
    aura(client, master)
    gruppo(client, master, "Scorta di nuovo", [1, 2, 3])  # riallinea: l'aura arriva a tutti
    assert all(con_aura(client, master, i) for i in (1, 2, 3))
    start(client, master, pg_ids=(1, 2))  # il terzo resta fuori dallo scontro
    assert con_aura(client, master, 2) and not con_aura(client, master, 3)


def _convocazione(client, master) -> dict:
    """Il re (PG 1) ha «Invoca»: tiene «Convocato» su un alleato finché lo mantiene. «Convocabile» è la passiva con la
    portata che indica «Invoca» (D192)."""
    r = client.post("/api/status", json={"nome": "Convocato", "polarita": "buono"}, headers=master)
    assert r.status_code == 201, r.text
    mech = M(EFF("status_applica", lato="alleato", status="Convocato", finche_origine=True), tiro_colpire=False, mp=0)
    invoca = dai_abilita(client, master, 1, "Invoca", mech, tipo="attiva")
    r = client.post(A, json={"tipo": "passiva", "nome": "Convocabile", "flags": ["portata"],
                             "dati": {"portata": [{"abilita_id": invoca["abilita_id"]}]}}, headers=master)
    assert r.status_code == 201, r.text
    d = next(x for x in r.json()["abilita"] if x["nome"] == "Convocabile")
    assert d["dati"]["portata"] == [{"abilita_id": invoca["abilita_id"], "nome": "Invoca"}]
    return {"invoca": invoca, "convocabile": d["id"]}


def _convocati(client, master, pid) -> list[dict]:
    return [x for x in client.get(f"/api/characters/{pid}", headers=master).json()["status"] if x["nome"] == "Convocato"]


def test_the_reach_keeps_what_an_ability_maintains_wherever_the_bearer_is(client, master):
    """D192: la portata la porta il bersaglio (una passiva da una fonte: il titolo di cavaliere) e indica per id le
    abilità che lo raggiungono ovunque. Il cavaliere esce dallo scontro e poi resta lontano dal re, in un altro
    gruppo: «Convocato» resta. Chi non ha la portata lo perde."""
    x = _convocazione(client, master)
    dai_titolo(client, master, 3, titolo(client, master, "Cavaliere del re", concessioni=[vincolata(x["convocabile"])])["id"])
    gruppo(client, master, "Corte", [1])
    gruppo(client, master, "Lontani", [2, 3])
    sc = start(client, master, pg_ids=(1, 2, 3))
    for bersaglio in ("p2", "p3"):
        sc = azione(client, master, sc, x["invoca"]["chiave"], bersagli=[bersaglio])
    assert _convocati(client, master, 2) and _convocati(client, master, 3)
    for cid in ("p2", "p3"):
        r = client.post(f"/api/scontri/{sc['id']}/combattenti/{cid}/esce", json={"version": sc["version"]},
                        headers=master)
        assert r.status_code == 200, r.text
        sc = r.json()
    assert not nello_stato(sc, "p2") and [s["nome"] for s in sc["state"]["combattenti"]["p3"]["status"]] == ["Convocato"]
    assert not _convocati(client, master, 2) and _convocati(client, master, 3)
    chiudi(client, master, sc)  # fuori dagli scontri: altro gruppo, la portata lo tiene
    assert _convocati(client, master, 3)
    with SessionLocal() as db:
        assert SI.raggiunto_da(db, db.get(Character, 3), x["invoca"]["abilita_id"])
        assert not SI.raggiunto_da(db, db.get(Character, 2), x["invoca"]["abilita_id"])
        assert SI.controlla_mantenuti(db) == []


def test_the_reach_needs_its_datum(client, master):
    """D121, D192: la portata chiede una o più abilità del catalogo, per id."""
    r = client.post(A, json={"tipo": "passiva", "nome": "Convocabile", "flags": ["portata"]}, headers=master)
    assert r.status_code == 422 and "abilità" in r.json()["detail"]
    r = client.post(A, json={"tipo": "passiva", "nome": "Convocabile", "flags": ["portata"],
                             "dati": {"portata": [{"abilita_id": 999999}]}}, headers=master)
    assert r.status_code == 422


# ================================================================ D193 — una statistica di chi usa

def test_a_formula_reads_a_stat_of_the_user_by_id_with_a_coefficient(client, master):
    """D113, D193: «Smite» è un'attiva il cui danno fisico cresce con la Fede di chi la usa: la formula indica la
    statistica per id (in ingresso il codice) e un coefficiente. Il motore legge il totale della scheda; chi non ha la
    statistica la ha a 0."""
    fede(client, master, 1, 40)
    smite = {"v": 1, "tipo": "skill", "tiro_colpire": False, "effetti": [
        {"azione": {"op": "danno"}, "formula": {"base": "fissa", "min": 10, "molt": "statistica", "stat": "FED",
                                                "coeff": 0.5, "tipo": "fisico"}}]}
    a = dai_abilita(client, master, 1, "Smite", smite, tipo="attiva")
    with SessionLocal() as db:
        f = db.get(Abilita, a["abilita_id"]).mech["effetti"][0]["formula"]
        fid = TD.voce_di(f["stat"])
        assert (f["molt"], f["coeff"]) == ("statistica", 0.5) and fid is not None
        [ab] = [x for x in USO.per_motore(db, db.get(Character, 1)) if x["nome"] == "Smite"]
        assert ab["statistiche"] == {str(fid): 40}
        # le formule degli altri effetti non cambiano: niente `stat` né `coeff`
        assert "coeff" not in AB.mech_da_nomi(db, {"v": 1, "tipo": "skill", "effetti": [
            {"azione": {"op": "danno"}, "formula": {"base": "fissa", "min": 1, "tipo": "fisico"}}]}, "attiva")["effetti"][0]["formula"]
    s = E.new_state([E.combatant("a", "Paladino", "alleati", 100, abilita=[ab]),
                     E.combatant("b", "Bersaglio", "nemici", 1000)])
    E.start(s, tiri={"ini:a": 20, "ini:b": 1})
    E.act(s, {"attore": "a", "abilita": ab["id"], "bersagli": ["b"], "forza": True}, tiri={"crit:a.0:b": 100})
    assert s["combattenti"]["b"]["hp"] == 1000 - 10 * 0.5 * 40
    # una creatura non ha statistiche: 0
    senza = {**ab, "statistiche": {}}
    s = E.new_state([E.combatant("a", "Lupo", "alleati", 100, abilita=[senza]), E.combatant("b", "B", "nemici", 1000)])
    E.start(s, tiri={"ini:a": 20, "ini:b": 1})
    E.act(s, {"attore": "a", "abilita": ab["id"], "bersagli": ["b"], "forza": True}, tiri={"crit:a.0:b": 100})
    assert s["combattenti"]["b"]["hp"] == 1000
    # la statistica è del catalogo: non una di combattimento, non un tipo di danno
    smite["effetti"][0]["formula"]["stat"] = "precisione"
    assert "D193" in crea(client, master, atteso=422, tipo="attiva", nome="Smite rotta", mech=smite)["detail"]


# ================================================================ D198 — l'effetto a turno di una passiva fuori dagli scontri

def test_a_passive_tick_acts_out_of_fights_one_turn_at_a_time(client, master):
    """D48, D198: fuori dagli scontri la cura a turno di una passiva scatta per il tempo trascorso, un turno alla
    volta: 18 secondi = 3 scatti. Non dipende da come si divide il tempo (3 + 3 secondi = uno scatto) e non scade."""
    rigenera = nuova(client, master, "passiva", "Sangue di troll", flags=["tick_cura"])
    dai_titolo(client, master, 1, titolo(client, master, "Troll", concessioni=[vincolata(rigenera, 25)])["id"])
    _imposta_hp(client, master, 10)
    [esito] = _passa(client, master, 18)
    assert _hp(client, master) == 10 + 3 * 25
    assert [(x["nome"], x["scatti"], x["hp"]) for x in esito["scatti"]] == [("Sangue di troll", 3, 75)]
    _passa(client, master, 3)
    assert _hp(client, master) == 85  # metà turno: ancora nessuno scatto
    _passa(client, master, 3)
    assert _hp(client, master) == 110
    _passa(client, master, 600)
    assert _hp(client, master) == 110 + 100 * 25  # una passiva non scade
    with SessionLocal() as db:
        assert db.scalar(select(PgAbilita.scatto_s).where(PgAbilita.abilita_id == rigenera)) == 0


def test_a_passive_tick_with_a_usage_condition_does_not_act_out_of_an_action(client, master):
    """D112, D198: una passiva con una condizione d'uso vale solo durante un'azione: il tempo che passa non la fa
    scattare."""
    spada = nuova(client, master, "skill", "Spada")
    rigenera = nuova(client, master, "passiva", "Rabbia del troll", flags=["tick_cura"], vale_usando_id=spada)
    dai_titolo(client, master, 1, titolo(client, master, "Troll furioso", concessioni=[vincolata(rigenera, 25)])["id"])
    _imposta_hp(client, master, 10)
    _passa(client, master, 18)
    assert _hp(client, master) == 10


# ================================================================ D199, D200 — miracoli e varianti

def _raggio(client, master, nome="Raggio sacro", tipo="", dio_nome="Luxor"):
    c = cat(client, master)
    formula = {"base": "potenza", "pct": 100, **({"tipo": tipo} if tipo else {})}
    return crea(client, master, tipo="miracolo", nome=nome, dio_id=dio(c, dio_nome), potenza_a=50, potenza_b=0.1,
                mech={"v": 1, "tipo": "miracolo", "effetti": [{"azione": {"op": "danno"}, "formula": formula}]})


def test_a_miracle_damage_type_is_chosen_among_the_god_types_and_stays_written(client, master):
    """D41, D200: il tipo di danno di un miracolo si sceglie scrivendolo, fra i tipi di sistema, le sfere, il dominio
    del dio e il suo ramo; non un dominio fratello. Scritto, resta quello: cambiare il dio non lo cambia. Un danno
    senza tipo prende il dominio del dio."""
    c = cat(client, master)
    for tipo in ("Ignis", "puro", "Luce", "Sole"):  # una sfera, un tipo di sistema, il dominio di Luxor, un suo figlio
        aid = _raggio(client, master, f"Raggio {tipo}", tipo)["id"]
        with SessionLocal() as db:
            assert TD.nome(SI.ST.tipi_danno(db), db.get(Abilita, aid).mech["effetti"][0]["formula"]["tipo"]) == tipo
    r = crea(client, master, atteso=422, tipo="miracolo", nome="Raggio d'ombra", dio_id=dio(c, "Luxor"), potenza_a=50,
             potenza_b=0.1, mech={"v": 1, "tipo": "miracolo", "effetti": [
                 {"azione": {"op": "danno"}, "formula": {"base": "potenza", "tipo": "Ombra"}}]})
    assert "D200" in r["detail"]
    vuoto = _raggio(client, master, "Raggio senza tipo")["id"]
    d = next(x for x in cat(client, master)["abilita"] if x["id"] == vuoto)
    assert d["mech_nomi"] == d["mech"] and "Luce" in d["mech_testo"]  # D368: all'editor per id; il nome nel testo
    # resta quello scritto: un dio della stessa linea non lo cambia, uno che non lo ammette è rifiutato
    ignis = next(x for x in cat(client, master)["abilita"] if x["nome"] == "Raggio Ignis")["id"]
    ombra = next(g for g in c["dei"] if g["dominio"] == "Ombra")
    d = next(x for x in client.patch(f"{A}/{ignis}", json={"dio_id": ombra["id"]}, headers=master).json()["abilita"]
             if x["id"] == ignis)
    assert d["mech_nomi"] == d["mech"] and "Ignis" in d["mech_testo"] and "Ombra" not in d["mech_testo"]  # D368
    r = client.patch(f"{A}/{vuoto}", json={"dio_id": ombra["id"]}, headers=master)
    assert r.status_code == 422 and "D200" in r.json()["detail"]


def test_a_miracle_variant_is_a_source_and_its_damage_type_is_chosen_among_the_god_types(client, master):
    """D113 con D199, D200 (fine della scelta 3391): la variante di un miracolo che usa la potenza o infligge danno
    concede un'abilità passiva come ogni variante. Il tipo del danno che aggiunge si sceglie fra quelli ammessi dal dio
    e resta quello; senza, è il dominio del dio."""
    mid = _raggio(client, master)["id"]
    iid = dai(client, master, mid)["id"]
    r = particolare(client, master, iid, "varianti",
                    {"effetti": [{"azione": {"op": "danno"}, "formula": {"base": "potenza", "pct": 20, "tipo": "Vis"}}]})
    concessa = r["abilita_id"]
    with SessionLocal() as db:
        a = db.get(Abilita, concessa)
        assert a.sottotipo == "passiva" and a.vale_usando_id == mid
        assert TD.nome(SI.ST.tipi_danno(db), a.mech["effetti"][0]["formula"]["tipo"]) == "Vis"
        part = db.scalar(select(Particolarita).where(Particolarita.abilita_id == concessa))
        assert part.mech["effetti"] == []
    assert len(nodo(r, iid)["mech"]["effetti"]) == 1  # la base non porta più ciò che la variante aggiunge
    r = particolare(client, master, iid, "varianti", {"effetti": [{"azione": {"op": "danno"}, "formula": {"base": "potenza"}}]})
    with SessionLocal() as db:
        luce = AB.definizione(db, mid)["dominio_id"]
        assert db.get(Abilita, r["abilita_id"]).mech["effetti"][0]["formula"]["tipo"] == TD.rif_voce(luce)
    r = particolare(client, master, iid, "varianti", atteso=422,
                    mech={"effetti": [{"azione": {"op": "danno"}, "formula": {"base": "potenza", "tipo": "Ombra"}}]})
    assert "D200" in r["detail"]


def test_an_effect_added_to_a_miracle_in_use_uses_the_power_of_that_miracle(client, master):
    """D199: l'effetto che una passiva aggiunge a un miracolo in uso (qui la variante) ha come base la potenza di quel
    miracolo: (a + b × Fede) del miracolo, con la Fede di chi lo invoca. Fuori da un miracolo vale 0, e lo dice."""
    fede(client, master, 1, 200)
    cura = {"v": 1, "tipo": "miracolo", "tiro_colpire": False, "effetti": [
        {"bersaglio": {"lato": "se"}, "azione": {"op": "cura"}, "formula": {"base": "potenza"}}]}
    c = dai_abilita(client, master, 1, "Cura", cura, tipo="miracolo", potenza_a=50, potenza_b=0.1)
    particolare(client, master, c["istanza_id"], "varianti",
                {"effetti": [{"bersaglio": {"lato": "se"}, "azione": {"op": "cura"},
                              "formula": {"base": "potenza", "pct": 20}}]})
    _imposta_hp(client, master, 10)
    sc = start(client, master)
    sc = azione(client, master, sc, c["chiave"], bersagli=[])
    assert sc["state"]["combattenti"]["p1"]["hp"] == 10 + 70 + 0.2 * 70  # 50 + 0,1 × 200, e il 20% di quella
    # la stessa passiva, data a chi non usa un miracolo: nessuna potenza
    with SessionLocal() as db:
        [variante] = [a for a in USO.per_motore(db, db.get(Character, 1)) if a["tipo_abilita"] == "passiva"
                      and "variante" in a["nome"]]
    preghiera = {"nome": "Preghiera", "mech": {"v": 1, "tipo": "skill", "tiro_colpire": False, "effetti": [
        {"bersaglio": {"lato": "se"}, "azione": {"op": "narrativo", "testo": "prega"}}]}}
    s = E.new_state([E.combatant("a", "Chierico", "alleati", 1000, hp_cur=10,
                                 abilita=[preghiera, {**variante, "vale_usando": None}])])
    E.start(s, tiri={"ini:a": 20})
    E.act(s, {"attore": "a", "abilita": "Preghiera", "bersagli": [], "forza": True})
    assert s["combattenti"]["a"]["hp"] == 10
    assert any("nessun miracolo in uso" in r["t"] for r in s["registro"])


# ================================================================ la revisione 0054

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0054").module


def test_revision_0054_goes_back_and_forth(client, master, caplog):
    """La 0054 aggiunge il dato «portata» e i secondi dell'ultimo scatto di una passiva; converte la variante di un
    miracolo rimasta sull'istanza in una fonte, con il tipo di danno che l'istanza le dava; e torna indietro."""
    rev = revisione()
    assert (rev.revision, rev.down_revision) == ("0054", "0053")
    testo = open(rev.__file__, encoding="utf-8").read()
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo
    x = _convocazione(client, master)
    mid = _raggio(client, master, "Raggio 0054")["id"]
    iid = dai(client, master, mid)["id"]
    concessa = particolare(client, master, iid, "varianti",
                           {"effetti": [{"azione": {"op": "danno"}, "formula": {"base": "potenza", "pct": 20}}]})["abilita_id"]
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0053")
    assert "portata" in caplog.text and "tornano una meccanica sull'istanza" in caplog.text
    with engine.connect() as conn:
        assert "abilita_indicata_id" not in {c["name"] for c in inspect(conn).get_columns("abilita_dato")}
        assert "scatto_s" not in {c["name"] for c in inspect(conn).get_columns("pg_abilita")}
    engine.dispose()
    with SessionLocal() as db:
        part = db.scalar(select(Particolarita).where(Particolarita.istanza_id == iid))
        assert part.abilita_id is None and part.mech["effetti"]  # di nuovo sull'istanza, come voleva la 0053
    caplog.clear()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        assert prepara(config.DATABASE_URL, copia=False)["da"] == "0053"
    assert "Varianti di miracoli (D199, D200): 1 convertite" in caplog.text
    assert verifica(engine) == []
    with SessionLocal() as db:
        part = db.scalar(select(Particolarita).where(Particolarita.istanza_id == iid))
        assert part.abilita_id is not None and part.abilita_id != concessa and part.mech["effetti"] == []
        nuova_ = db.get(Abilita, part.abilita_id)
        luce = AB.definizione(db, mid)["dominio_id"]
        assert nuova_.vale_usando_id == mid and nuova_.mech["effetti"][0]["formula"]["tipo"] == TD.rif_voce(luce)
        assert db.scalar(select(PgAbilita.particolarita_id).where(PgAbilita.abilita_id == part.abilita_id)) == part.id
        assert db.get(Abilita, x["convocabile"]) is not None
    with engine.connect() as conn:  # rieseguita: tutto c'è già, nulla da fare
        with Operations.context(MigrationContext.configure(conn)):
            rev.upgrade()
    engine.dispose()
    assert verifica(engine) == []
