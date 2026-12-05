"""D391 (revisione 0095): il backlash dai dati. Il livello di lancio è il livello richiesto; lo scarto della sfera
peggiore, la sfera pura e la coppia peggiore sono fattori con un peso che è una regola; i fattori situazionali sono
modificatori (`rischio_backlash`) su status e passive; un solo d100 al lancio; le fasce sono regole e status."""
import importlib.util
import logging
from pathlib import Path

from alembic import command
from sqlalchemy import MetaData, Table, inspect, select

from app import backlash as BL
from app import calcolo, config, regole, rules, status_istanze as SI
from app.db import SessionLocal, engine
from app.models import Character, Modificatore, StatusIstanza, UsoAbilita, Voce, VoceFlag
from app.richieste_abilita import ContenutoIncantesimo
from migrations.runner import _config, prepara, verifica
from test_passo7a import cat, crea, sfera, una
from test_passo7b import dai
from test_passo7c import API, DARDO, conoscenza
from test_sfere_dei import preview, sfere_di
from test_forge import kelvin_id
from test_passo9 import dai as dai_titolo
from test_passo9 import titolo
from conftest import sfere_seed

SENZA_RICARICA = {"valore": 0, "unita": "turni"}  # D465: «nessuna ricarica» è uno 0 scritto


def _revisione():
    percorso = Path(__file__).resolve().parent.parent / "migrations" / "versions" / "0095_backlash.py"
    spec = importlib.util.spec_from_file_location("prova_revisione_0095", percorso)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


def _seme() -> dict:
    with SessionLocal() as db:
        ids = BL.assicura_seed(db)  # idempotente: ritorna gli id di ciò che c'è già
        db.commit()
    return ids


def _dardo(client, master, livello=5, grado_vis=2) -> int:
    """Kelvin conosce un incantesimo di Vis con quel livello richiesto e la conoscenza di Vis a quel grado."""
    c = cat(client, master)
    # D465: senza ricarica scritta prenderebbe quella della regola; qui si lancia più volte di fila
    did = crea(client, master, tipo="incantesimo", nome="Saetta Arcana", mech={**DARDO, "cooldown": SENZA_RICARICA},
               sfere=[sfera(c, "Vis")], livello_lancio=livello)["id"]
    iid = dai(client, master, did, grado=1)["id"]
    dai(client, master, conoscenza(client, master, "Vis"), grado=grado_vis)
    return iid


def _lancia(client, h, iid, tiro=None) -> dict:
    body = {"istanza_id": iid, "bersaglio": {"tipo": "voce", "nome": "Golem"}}
    if tiro is not None:
        body["tiri"] = {f"backlash:ist:{iid}": tiro}
    r = client.post("/api/characters/1/abilita", json=body, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def _regola(chiave: str, v: float) -> None:
    with SessionLocal() as db:
        regole.imposta(db, chiave, v)
        db.commit()


# ---------------------------------------------------------------- la funzione unica, pura

def test_scarto_della_sfera_peggiore():
    R = regole.backlash_di({})
    p = rules.backlash_fattori([{"s": "Ignis"}, {"s": "Vis"}], 4, {"Ignis": 4, "Vis": 1}, sfere_seed(), R)
    assert (p["scarto"], p["grado"], p["richiesto"]) == (3, 1, 4)
    assert p["fattori"][0] == {"tipo": "scarto", "label": "Scarto 3 (Vis: grado 1, richiesto 4)", "v": 3}
    # senza i gradi (la Forgia senza un PG) lo scarto non c'è; con il grado pieno nemmeno
    assert rules.backlash_fattori([{"s": "Vis"}], 4, None, sfere_seed(), R)["scarto"] == 0
    assert rules.backlash_fattori([{"s": "Vis"}], 4, {"Vis": 6}, sfere_seed(), R)["fattori"] == []


def test_pesi_letture_e_fasce_sono_regole():
    sf = sfere_seed()
    spheres, gradi = [{"s": "Tempus"}, {"s": "Ignis"}], {"Tempus": 2, "Ignis": 4}
    R = regole.backlash_di({})
    b = rules.backlash_esito(rules.backlash_fattori(spheres, 4, gradi, sf, R), R)
    # scarto 2 + sfera pura 2 + coppia pericolosa 2 = 6; 60%; gravità 4 × 2 + 6 = 14, moderato
    assert (b["punti"], b["probabilita"], b["gravita"], b["fascia_chiave"]) == (6, 60, 14, "moderato")
    R = regole.backlash_di({"backlash_peso_scarto": 3, "backlash_peso_sfera_pura": 0,
                            "backlash_peso_coppia_pericolosa": 5, "backlash_pct_per_punto": 4,
                            "backlash_molt_livello": 1, "backlash_base": 1, "backlash_fascia_minore_max": 20})
    b = rules.backlash_esito(rules.backlash_fattori(spheres, 4, gradi, sf, R), R)
    # scarto 2 × 3 + coppia 5 = 11 (la sfera pura pesa 0 e non compare); 44%; base il grado più basso (2): 2 + 11
    assert [f["tipo"] for f in b["fattori"]] == ["scarto", "coppia"]
    assert (b["punti"], b["probabilita"], b["gravita"], b["fascia_chiave"]) == (11, 44, 13, "minore")
    # la coppia debole ha il suo peso; sopra l'ultima soglia è catastrofico
    R = regole.backlash_di({"backlash_peso_coppia_debole": 7, "backlash_fascia_grave_max": 9})
    b = rules.backlash_esito(rules.backlash_fattori([{"s": "Ignis"}, {"s": "Aqua"}], 1, None, sf, R), R)
    assert (b["punti"], b["gravita"], b["fascia_chiave"]) == (7, 9, "moderato")  # minore arriva a 8
    R = regole.backlash_di({"backlash_fascia_minore_max": 1, "backlash_fascia_moderato_max": 2,
                            "backlash_fascia_maggiore_max": 3, "backlash_fascia_grave_max": 4})
    b = rules.backlash_esito(rules.backlash_fattori([{"s": "Ignis"}, {"s": "Aqua"}], 2, None, sf, R), R)
    assert (b["gravita"], b["fascia_chiave"]) == (5, "catastrofico")


def test_modificatori_probabilita_e_rischio_della_meccanica():
    R = regole.backlash_di({})
    pezzi = rules.backlash_fattori([{"s": "Vis"}], 3, {"Vis": 1}, sfere_seed(), R)  # scarto 2
    mods = [{"tipo": "somma", "valore": 3, "origine": {"nome": "Concentrazione spezzata"}},
            {"tipo": "somma", "valore": -1, "origine": {"nome": "Protezione dal backlash"}}]
    b = rules.backlash_esito(pezzi, R, mods, rischio=5)
    # il rischio della meccanica entra nei punti: 5% / 10% per punto = 0,5; la probabilità è la stessa di prima
    assert (b["punti"], b["probabilita"], b["gravita"]) == (4.5, 45, 10.5)
    assert b["fattori"][1:] == [{"tipo": "meccanica", "label": "Rischio della meccanica 5%", "v": 0.5},
                                {"tipo": "modificatore", "label": "Concentrazione spezzata", "v": 3},
                                {"tipo": "modificatore", "label": "Protezione dal backlash", "v": -1}]
    # tanti punti negativi: la probabilità non va sotto 0 e la gravità nemmeno
    b = rules.backlash_esito(pezzi, R, [{"tipo": "somma", "valore": -20, "origine": {"nome": "x"}}])
    assert (b["probabilita"], b["gravita"]) == (0, 0)
    # un `imposta` vale come ogni modificatore (D17): i punti diventano quel numero, compreso il rischio della meccanica
    b = rules.backlash_esito(pezzi, R, [{"tipo": "imposta", "valore": 0, "origine": {"nome": "Sigillo"}}], rischio=40)
    assert (b["punti"], b["probabilita"]) == (0, 0) and sum(f["v"] for f in b["fattori"]) == 0
    # un `aumenta` vale anche sul rischio della meccanica: (2 + 0,5) × 2 = 5 punti
    b = rules.backlash_esito(pezzi, R, [{"tipo": "aumenta", "valore": 100, "origine": {"nome": "x"}}], rischio=5)
    assert (b["punti"], b["probabilita"]) == (5, 50)
    # con la percentuale per punto a 0 i punti non danno probabilità, e il rischio della meccanica non entra
    assert rules.backlash_esito(pezzi, {**R, "pct_per_punto": 0}, [], rischio=30)["probabilita"] == 0
    # senza regole (un'abilità fuori dal catalogo) conta solo il rischio della meccanica
    assert rules.backlash_esito(None, None, [], rischio=15)["probabilita"] == 15


# ---------------------------------------------------------------- il seme e le regole

def test_seme_del_catalogo_e_regole_della_revisione(client):
    R95 = _revisione()
    assert R95.REGOLE == {k: d["seed"] for k, d in regole.REGOLE.items() if k.startswith(regole.PREFISSO_BACKLASH)}
    ids = _seme()
    assert set(ids["fasce"]) == set(rules.BACKLASH_FASCE) and len(set(ids["fasce"].values())) == 5
    with SessionLocal() as db:
        R = BL.regole_di(db)
        # ogni fascia ha il suo status, trovato dal flag (lo status di base), mai dal nome
        assert {f["chiave"]: f["status_id"] for f in R["fasce"]} == ids["fasce"]
        assert [f["max"] for f in R["fasce"]] == [8, 15, 20, 25, None]
        for k, sid in ids["fasce"].items():
            assert db.get(VoceFlag, (sid, rules.FLAG_FASCIA + k)) is not None
            # D395 (revisione 0097): ciò che fa la fascia è il valore del flag; i malus sono righe della fascia
            assert db.get(VoceFlag, (sid, rules.FLAG_FASCIA + k)).valore is not None
        righe = {vid: [(m.bersaglio_tipo, m.tipo, m.valore) for m in db.scalars(
            select(Modificatore).where(Modificatore.voce_id == vid))] for vid in ids["situazionali"].values()}
        assert sorted(v for r in righe.values() for (_, _, v) in r) == [1, 1, 2, 3]
        assert all(b == calcolo.RISCHIO_BACKLASH and t == "somma" for r in righe.values() for (b, t, _) in r)
        # la protezione (D395): una riga senza valore che toglie l'intensità
        assert [(m.bersaglio_tipo, m.tipo, m.valore, m.fattore_intensita) for m in db.scalars(select(Modificatore).where(
            Modificatore.voce_id == ids["protezione"]))] == [(calcolo.RISCHIO_BACKLASH, "somma", None, -1)]
        # «Apoteosi» (revisione 0096, D395): una riga sola, il tetto 0
        assert [(m.bersaglio_tipo, m.tipo, m.valore) for m in db.scalars(
            select(Modificatore).where(Modificatore.voce_id == ids["apoteosi"]))] == [(calcolo.RISCHIO_BACKLASH, "tetto", 0)]
        # la Forgia li trova dai dati: ogni voce con una riga sul rischio
        assert {f["id"] for f in BL.fonti(db)} == {*ids["situazionali"].values(), ids["protezione"], ids["apoteosi"]}
    assert _seme() == ids  # una seconda volta non cambia nulla
    with SessionLocal() as db:
        assert db.scalar(select(Modificatore.id).where(Modificatore.bersaglio_tipo == calcolo.RISCHIO_BACKLASH)
                         .order_by(Modificatore.id.desc())) is not None
        assert len(db.scalars(select(Modificatore).where(
            Modificatore.bersaglio_tipo == calcolo.RISCHIO_BACKLASH)).all()) == 6


# ---------------------------------------------------------------- al lancio

def test_il_lancio_registra_il_backlash_e_la_regola_lo_cambia(client, master):
    iid = _dardo(client, master)  # richiesto 5, Vis al grado 2: scarto 3
    u = _lancia(client, master, iid, tiro=100)["uso"]
    b = u["backlash"]
    assert (b["punti"], b["probabilita"], b["gravita"], b["tiro"], b["avvenuto"], b["calcolato"]) == (3, 30, 13, 100, False, False)
    assert b["fattori"] == [{"tipo": "scarto", "label": "Scarto 3 (Vis: grado 2, richiesto 5)", "v": 3}]
    assert b["fascia_nome"] == "Backlash moderato" and "ingressi" not in b
    _regola("backlash_pct_per_punto", 5)
    _regola("backlash_base", 1)  # la gravità parte dal grado (2), non dal livello richiesto
    b = _lancia(client, master, iid, tiro=100)["uso"]["backlash"]
    assert (b["probabilita"], b["gravita"]) == (15, 7)


def test_il_d100_applica_lo_status_della_fascia(client, master):
    ids = _seme()
    iid = _dardo(client, master)
    r = _lancia(client, master, iid, tiro=1)
    b = r["uso"]["backlash"]
    assert (b["tiro"], b["avvenuto"], b["calcolato"], b["fascia"]) == (1, True, True, ids["fasce"]["moderato"])
    assert any(e.startswith("Backlash! Saetta Arcana sfugge al controllo di Kelvin: gravità 13") for e in r["eventi"])
    with SessionLocal() as db:
        st = db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == 1,
                                                    StatusIstanza.status_id == ids["fasce"]["moderato"])).one()
        assert st.veicolo == "abilita" and st.origine_pg_abilita_id == iid and st.durata_s == 86400
    # un tiro sopra la probabilità: niente status nuovo
    _lancia(client, master, iid, tiro=31)
    with SessionLocal() as db:
        assert len(db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == 1, StatusIstanza.status_id.in_(
            ids["fasce"].values()))).all()) == 1


def test_uno_status_e_una_protezione_cambiano_il_rischio(client, master):
    ids = _seme()
    iid = _dardo(client, master)
    with SessionLocal() as db:
        SI.applica_con_regole(db, db.get(Character, 1), ids["situazionali"]["Concentrazione spezzata"])
        db.commit()
    b = _lancia(client, master, iid, tiro=100)["uso"]["backlash"]
    assert (b["punti"], b["probabilita"]) == (6, 60)
    assert {"tipo": "modificatore", "label": "Concentrazione spezzata", "v": 3} in b["fattori"]
    t = titolo(client, master, "Protetto", concessioni=[{"oggetto_id": ids["protezione"], "vincolata": True,
                                                         "parametri": {"valore": 1}}])
    dai_titolo(client, master, kelvin_id(client, master), t["id"])  # concessa con intensità 1: −1
    b = _lancia(client, master, iid, tiro=100)["uso"]["backlash"]
    assert (b["punti"], b["probabilita"], b["gravita"]) == (5, 50, 15)


def test_il_master_corregge_se_e_avvenuto(client, master, p1):
    iid = _dardo(client, master)
    u = _lancia(client, master, iid, tiro=100)["uso"]
    assert client.patch(f"{API}/usi/{u['id']}", json={"backlash_avvenuto": True}, headers=p1).status_code == 403
    r = client.patch(f"{API}/usi/{u['id']}", json={"backlash_avvenuto": True}, headers=master)
    assert r.status_code == 200, r.text
    b = r.json()["uso"]["backlash"]
    assert (b["avvenuto"], b["calcolato"], b["tiro"], r.json()["uso"]["overcast"]) == (True, False, 100, True)
    b = client.patch(f"{API}/usi/{u['id']}", json={"backlash_avvenuto": None}, headers=master).json()["uso"]["backlash"]
    assert (b["avvenuto"], b["calcolato"]) == (None, False)
    # un uso senza backlash (nessun livello richiesto, nessun rischio) non ha nulla da correggere
    with SessionLocal() as db:
        x = db.get(UsoAbilita, u["id"])
        x.backlash = None
        db.commit()
    assert client.patch(f"{API}/usi/{u['id']}", json={"backlash_avvenuto": True}, headers=master).status_code == 422


def test_togliere_l_overcast_rilegge_avvenuto_dallo_stesso_tiro(client, master):
    """Prova «Magia»: tolto l'overcast, la probabilità scende e «è avvenuto» si rilegge dallo stesso tiro (D391);
    `calcolato` resta ciò che il programma aveva deciso al lancio. D395 (supera la scelta 5115): lo status della
    fascia segue la correzione."""
    ids = _seme()
    iid = _dardo(client, master)
    with SessionLocal() as db:  # 2 punti in più che non sono lo scarto: senza overcast restano 20%
        SI.applica_con_regole(db, db.get(Character, 1), ids["situazionali"]["Fatica magica"])
        SI.applica_con_regole(db, db.get(Character, 1), ids["situazionali"]["Fatica magica"])
        db.commit()
    u = _lancia(client, master, iid, tiro=25)["uso"]
    assert (u["backlash"]["probabilita"], u["backlash"]["avvenuto"]) == (50, True)
    b = client.patch(f"{API}/usi/{u['id']}", json={"overcast": False}, headers=master).json()["uso"]["backlash"]
    assert (b["probabilita"], b["tiro"], b["avvenuto"], b["calcolato"]) == (20, 25, False, True)
    with SessionLocal() as db:  # D395: non è più avvenuto, lo status della fascia si toglie
        assert db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == 1, StatusIstanza.status_id.in_(
            ids["fasce"].values()))).first() is None
    # rimesso l'overcast, lo stesso tiro dice di nuovo sì
    b = client.patch(f"{API}/usi/{u['id']}", json={"overcast": True}, headers=master).json()["uso"]["backlash"]
    assert (b["probabilita"], b["avvenuto"], b["calcolato"]) == (50, True, True)
    # nella stessa correzione, ciò che il Master dice di «avvenuto» vince sul tiro
    b = client.patch(f"{API}/usi/{u['id']}", json={"overcast": False, "backlash_avvenuto": True},
                     headers=master).json()["uso"]["backlash"]
    assert (b["probabilita"], b["avvenuto"]) == (20, True)


def test_uso_registrato_a_mano_ha_il_calcolo_senza_tiro(client, master):
    iid = _dardo(client, master)
    r = client.post(f"{API}/istanze/{iid}/usi", json={"esito": "a voce"}, headers=master)
    assert r.status_code == 201, r.text
    b = r.json()["uso"]["backlash"]
    assert (b["punti"], b["probabilita"], b["tiro"], b["avvenuto"]) == (3, 30, None, None)


# ---------------------------------------------------------------- la Forgia

def test_la_forgia_stima_con_la_stessa_funzione(client, master):
    ids = _seme()
    kid = kelvin_id(client, master)
    fatica = ids["situazionali"]["Fatica magica"]
    d = {**sfere_di("Tempus", "Ignis", charId=kid), "risk": {"fonti": [{"id": fatica, "n": 2},
                                                                     {"tipo": "abilita", "id": ids["protezione"], "n": 1}]}}
    c = preview(client, master, "spells", d)["computed"]
    with SessionLocal() as db:
        R = BL.regole_di(db)
        fonti = BL.fonti(db)
    L = c["levels"]["cast"]
    pezzi = rules.backlash_fattori([{"s": "Tempus"}, {"s": "Ignis"}], L, {"Tempus": 0, "Ignis": 0}, sfere_seed(), R)
    atteso = rules.backlash_esito(pezzi, R, rules.backlash_mods_ipotetici(d["risk"]["fonti"], fonti))
    assert {k: c["backlash"][k] for k in ("punti", "probabilita", "gravita", "fascia", "fattori")} == \
        {k: atteso[k] for k in ("punti", "probabilita", "gravita", "fascia", "fattori")}
    assert {"tipo": "modificatore", "label": "Fatica magica ×2", "v": 2} in c["backlash"]["fattori"]
    assert any(f["tipo"] == "modificatore" and f["v"] == -1 for f in c["backlash"]["fattori"])  # la passiva, per tipo e id
    assert {f["id"] for f in c["backlash"]["fonti"]} >= {fatica, ids["protezione"]}
    assert c["backlash"]["fascia_nome"] == next(f"Backlash {k}" for k, v in ids["fasce"].items() if v == atteso["fascia"])
    # una fonte che non è nel catalogo non conta, e un numero fuori dall'intervallo è un errore del passo
    d2 = {**d, "risk": {"fonti": [{"id": 999999, "n": 1}]}}
    assert preview(client, master, "spells", d2)["computed"]["backlash"]["punti"] == pezzi["fattori"][0]["v"] + sum(
        f["v"] for f in pezzi["fattori"][1:])
    assert preview(client, master, "spells", {**d, "risk": {"fonti": [{"id": fatica, "n": 0}]}})["steps"][4] == "Fattori del backlash: ognuno da 1 a 99 volte."


# ---------------------------------------------------------------- la revisione

def test_revisione_0095_avanti_e_indietro(client, master, caplog):
    iid = _dardo(client, master)
    uid = _lancia(client, master, iid, tiro=100)["uso"]["id"]
    ids = _seme()
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0094")
    assert "modificatori sul rischio di backlash tolti" in caplog.text
    with engine.begin() as conn:
        assert "backlash" not in {c["name"] for c in inspect(conn).get_columns("uso_abilita")}
        flag = Table("voce_flag", MetaData(), autoload_with=conn)
        assert not conn.execute(select(flag).where(flag.c.flag.like("backlash_%"))).all()
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0094"
    assert verifica(engine) == []
    with SessionLocal() as db:
        assert db.get(UsoAbilita, uid).backlash is None  # nessuna conversione
        # le fasce tornano con il loro flag (gli status c'erano ancora); le righe sul rischio tolte non tornano
        assert {f["chiave"]: f["status_id"] for f in BL.regole_di(db)["fasce"]} == ids["fasce"]
        assert not db.scalars(select(Modificatore).where(Modificatore.bersaglio_tipo == calcolo.RISCHIO_BACKLASH)).all()


# ---------------------------------------------------------------- 2026-12-04: la libertà della magia (revisione 0096)

def test_le_sfere_di_un_incantesimo_sono_quante_si_vuole():
    """Nessun numero massimo di sfere: le coppie, la peggiore e la sfera pura si contano su tutte."""
    sf, R = sfere_seed(), regole.backlash_di({})
    quattro = [{"s": k} for k in ("Vis", "Mens", "Terra", "Ventus")]
    assert len(rules.compat_pairs([x["s"] for x in quattro], sf)) == 6
    # la coppia peggiore è fra la terza e la quarta sfera
    p = rules.backlash_fattori(quattro, 3, None, sf, R)
    assert p["fattori"] == [{"tipo": "coppia", "label": "Coppia debole Terra + Ventus", "v": 1}]
    # la quinta, Tempus, è pura e pericolosa con tutte e quattro
    p = rules.backlash_fattori([*quattro, {"s": "Tempus"}], 3, {"Vis": 3, "Mens": 3, "Terra": 3, "Ventus": 3,
                                                               "Tempus": 1}, sf, R)
    assert [f["label"] for f in p["fattori"]] == ["Scarto 2 (Tempus: grado 1, richiesto 3)", "Sfera pura (Tempus)",
                                                 "Coppia pericolosa Vis + Tempus"]
    # anche la richiesta del giocatore ne accetta quante si vuole (almeno una)
    assert len(ContenutoIncantesimo(nome="Convergenza", sfere=[{"sfera_id": i} for i in range(1, 7)]).sfere) == 6


def test_un_incantesimo_con_cinque_sfere_si_crea_e_si_lancia(client, master):
    c = cat(client, master)
    codici = ("Vis", "Mens", "Terra", "Ventus", "Tempus")
    a = una(crea(client, master, tipo="incantesimo", nome="Convergenza", mech=DARDO, sfere=[sfera(c, k) for k in codici],
             livello_lancio=3))
    assert sorted(s["codice"] for s in a["sfere"]) == sorted(codici)
    iid = dai(client, master, a["id"], grado=1)["id"]
    b = _lancia(client, master, iid, tiro=100)["uso"]["backlash"]
    tipi = {f["tipo"]: f["label"] for f in b["fattori"]}
    assert tipi["sfera_pura"] == "Sfera pura (Tempus)"
    assert tipi["coppia"].startswith("Coppia pericolosa") and "Tempus" in tipi["coppia"]
    assert b["probabilita"] > 0


def _squarcio(client, master) -> int:
    """Un incantesimo ad alto rischio: Tempus (pura, pericolosa con Ignis), livello richiesto 8 senza conoscenza
    delle sfere (scarto 8) e il 20% di rischio nella meccanica."""
    c = cat(client, master)
    did = crea(client, master, tipo="incantesimo", nome="Squarcio",
               mech={**DARDO, "rischio": 20, "cooldown": SENZA_RICARICA}, sfere=[sfera(c, "Tempus"), sfera(c, "Ignis")], livello_lancio=8)["id"]
    return dai(client, master, did, grado=1)["id"]


def test_apoteosi_azzera_il_rischio_con_un_modificatore(client, master):
    ids = _seme()
    iid = _squarcio(client, master)
    with SessionLocal() as db:
        SI.applica_con_regole(db, db.get(Character, 1), ids["apoteosi"])
        db.commit()
    b = _lancia(client, master, iid, tiro=1)["uso"]["backlash"]
    # tutto il rischio, compreso quello della meccanica, è nei punti: «tetto 0» (D395) li azzera, e non si tira
    assert (b["punti"], b["probabilita"], b["tiro"], b["avvenuto"]) == (0, 0, None, False)
    assert {f["tipo"] for f in b["fattori"]} >= {"scarto", "sfera_pura", "coppia", "meccanica", "modificatore"}
    assert {"tipo": "modificatore", "label": "Apoteosi (tetto 0)", "v": -14} in b["fattori"]  # 8 + 2 + 2 + 2
    with SessionLocal() as db:
        assert not db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == 1, StatusIstanza.status_id.in_(
            ids["fasce"].values()))).all()
        # tolto lo status, il rischio torna
        SI.rimuovi(db, db.scalars(select(StatusIstanza).where(StatusIstanza.pg_id == 1,
                                                              StatusIstanza.status_id == ids["apoteosi"])).one())
        db.commit()
    b = _lancia(client, master, iid, tiro=100)["uso"]["backlash"]
    assert (b["punti"], b["probabilita"]) == (14, 100)


def test_la_forgia_stima_l_apoteosi_come_ogni_fonte(client, master):
    ids = _seme()
    kid = kelvin_id(client, master)
    d = {**sfere_di("Tempus", "Ignis", charId=kid, mech={**DARDO, "rischio": 30})}
    assert preview(client, master, "spells", d)["computed"]["backlash"]["probabilita"] > 0
    d["risk"] = {"fonti": [{"id": ids["apoteosi"], "n": 1}]}
    b = preview(client, master, "spells", d)["computed"]["backlash"]
    assert (b["punti"], b["probabilita"]) == (0, 0)


def test_revisione_0096_semina_l_apoteosi(client, master):
    ids = _seme()
    with SessionLocal() as db:  # lo status di prima cambia nome: è del Master, e la revisione ne semina uno nuovo
        v = db.get(Voce, ids["apoteosi"])
        v.nome, v.nome_norm = "Ascesa", "ascesa"
        db.commit()
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0095")
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0095"
    assert verifica(engine) == []
    with SessionLocal() as db:
        nuovo = db.scalar(select(Voce.id).where(Voce.tipo == "status", Voce.nome_norm == "apoteosi"))
        assert nuovo is not None and nuovo != ids["apoteosi"]
        assert [(m.bersaglio_tipo, m.tipo, m.valore) for m in db.scalars(
            select(Modificatore).where(Modificatore.voce_id == nuovo))] == [(calcolo.RISCHIO_BACKLASH, "tetto", 0)]
        assert db.get(Voce, ids["apoteosi"]).nome == "Ascesa"  # quello del Master non si tocca
    assert _seme()["apoteosi"] == nuovo  # idempotente
