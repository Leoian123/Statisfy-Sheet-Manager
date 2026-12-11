"""D406–D409 (revisione 0100): la serata al tavolo.
- D406: la sessione sa chi è al tavolo; le azioni di gruppo toccano solo i presenti.
- D407: Guerriero, Ladro e Chierico concedono la loro abilità di partenza; il bestiario della Valle con ciò che lascia.
- D408: lo scontro chiuso dà l'EXP (la regola del canone, numeri nella tabella `regola`) e il bottino ai presenti.
- D409: il racconto della sessione, filtrato dalla visione per il giocatore."""
import logging
import random

from alembic import command
import pytest
from sqlalchemy import inspect, select

from app import concessioni, config, oggetti, regole, rules, sessioni
from app.db import SessionLocal, engine
from app.models import Character, CreaturaIstanza, Ricompensa, Scontro, SessionePresenza
from conftest import con_bonus_exp, semina_revisioni, ABILITA_PARTENZA, BESTIARIO_SEED, id_classe, id_regno, istanza
from migrations.runner import _config, prepara, verifica

C = "/api/calendario"
S = "/api/scontri"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _sessione(client, h, n=None):
    el = _ok(client.get(f"{C}/sessioni", headers=h))
    return next(s for s in el if s["numero"] == n) if n is not None else next(s for s in el if s["corrente"])


def _aria(client, p2, classe="Guerriero", nome="Aria") -> int:
    body = {"name": nome, "classe_id": id_classe(classe), "stats": {"STR": 20, "DEX": 15, "VIT": 15, "INT": 10},
            "regno_id": id_regno("valeria")}
    return _ok(client.post("/api/characters", json=body, headers=p2), 201)["id"]


def _specie(client, master, nome) -> int:
    return next(x["id"] for x in _ok(client.get("/api/catalogo/creature", headers=master))["creature"]
                if x["nome"] == nome)


def _oggetto(nome) -> int:
    from app.models import Voce
    with SessionLocal() as db:
        return db.scalar(select(Voce.id).where(Voce.tipo == "oggetto", Voce.nome == nome))


def _scontro(client, master, pg_ids, *creature) -> dict:
    tiri = {f"ini:p{i}": 20 for i in pg_ids}
    return _ok(client.post(S, json={"pg_ids": pg_ids, "creature": list(creature), "tiri": tiri}, headers=master))


def _abbatti(client, master, sid, *cids) -> None:
    """I nemici indicati cadono, per mano del Master (la prova riguarda la chiusura, non il combattimento)."""
    for cid in cids:
        v = _ok(client.get(f"{S}/attivo", headers=master))["scontro"]["version"]
        _ok(client.post(f"{S}/{sid}/combattenti/{cid}", json={"version": v, "hp": 0, "vivo": False}, headers=master))


def _chiudi(client, master, sid) -> None:
    v = _ok(client.get(f"{S}/attivo", headers=master))["scontro"]["version"]
    _ok(client.post(f"{S}/{sid}/chiudi", json={"version": v}, headers=master))


# ================================================================ D406: chi è al tavolo

def test_la_sessione_sa_chi_e_al_tavolo(client, master, p1):
    assert _sessione(client, master)["presenti"] is None  # non dichiarata: vale ciò che c'era prima
    _ok(client.put(f"{C}/sessioni/15/presenti", json={"pg_ids": [1, 2]}, headers=p1), 403)
    _ok(client.put(f"{C}/sessioni/15/presenti", json={"pg_ids": [1, 999999]}, headers=master), 404)
    _ok(client.put(f"{C}/sessioni/16/presenti", json={"pg_ids": [1]}, headers=master), 404)
    assert _sessione(client, master, 15)["presenti"] is None
    el = _ok(client.put(f"{C}/sessioni/15/presenti", json={"pg_ids": [2, 1, 2]}, headers=master))
    assert next(s for s in el if s["numero"] == 15)["presenti"] == [1, 2]
    # la sessione nuova parte con i presenti di prima; con `presenti` li dice lei
    _ok(client.post("/api/campaign/session", headers=master))
    assert _sessione(client, master, 16)["presenti"] == [1, 2]
    _ok(client.post("/api/campaign/session", json={"presenti": [3]}, headers=master))
    assert _sessione(client, master, 17)["presenti"] == [3] and _sessione(client, master, 16)["presenti"] == [1, 2]
    # D444: la lista vuota è «nessuno al tavolo», uno stato a sé; null toglie la dichiarazione («tutti»)
    _ok(client.put(f"{C}/sessioni/17/presenti", json={"pg_ids": []}, headers=master))
    assert _sessione(client, master, 17)["presenti"] == []
    _ok(client.put(f"{C}/sessioni/17/presenti", json={"pg_ids": None}, headers=master))
    assert _sessione(client, master, 17)["presenti"] is None


def test_il_riposo_e_lo_scontro_di_tutti_toccano_solo_i_presenti(client, master):
    tutti = sorted(x["id"] for x in _ok(client.post("/api/forge/party/rest", json={"secondi": 60}, headers=master))["rested"]
                   if isinstance(x.get("id"), int))
    assert {1, 2, 3} <= set(tutti)
    _ok(client.put(f"{C}/sessioni/15/presenti", json={"pg_ids": [1, 3]}, headers=master))
    r = _ok(client.post("/api/forge/party/rest", json={"secondi": 60}, headers=master))
    with SessionLocal() as db:
        pg = {c.id for c in db.scalars(select(Character))}
    assert {x["id"] for x in r["rested"] if x["id"] in pg and x.get("tipo", "pg") == "pg"} <= {1, 3}
    # lo scontro «di tutti» mette in campo i soli PG al tavolo
    sc = _ok(client.post(S, json={"tutti": True, "creature": [{"name": "Bandito", "level": 1}]}, headers=master))
    pgs = sorted(c["rif"] for c in sc["state"]["combattenti"].values() if c.get("tipo") == "pg")
    assert pgs == ["pg:1", "pg:3"]
    cand = _ok(client.get(f"{S}/candidati", headers=master))
    assert {c["id"]: c["presente"] for c in cand["characters"]}[2] is False


# ================================================================ D407: il contenuto di partenza

def test_le_classi_concedono_la_loro_abilita_di_partenza(client, master, p2):
    for classe, nome in (("Guerriero", "Attacco Possente"), ("Ladro", "Colpo Furtivo"), ("Chierico", "Cura Minore")):
        pid = _aria(client, p2, classe, f"Nuovo{classe}")
        sue = {a["nome"]: a for a in _ok(client.get(f"/api/characters/{pid}", headers=master))["abilita"]}
        assert nome in sue and sue[nome]["grado"] == 1, (classe, list(sue))
        assert not (set(ABILITA_PARTENZA) - {nome}) & set(sue)
    # il seme è uno solo: rieseguirlo non aggiunge nulla, e gli id sono quelli del catalogo
    with SessionLocal() as db:
        ids = semina_revisioni(db, "0100")
        assert ids == semina_revisioni(db, "0100")
        assert set(ids["abilita"]) == set(ABILITA_PARTENZA) and set(ids["specie"]) == set(BESTIARIO_SEED)


def test_le_creature_della_valle_portano_cio_che_lasciano(client, master):
    b = _ok(client.get("/api/catalogo/creature", headers=master))
    lupo = next(x for x in b["creature"] if x["nome"] == "Lupo di prateria")
    assert (lupo["livello_base"], lupo["rarita"], lupo["taglia"]) == (3, "comune", "Normale")
    sc = _scontro(client, master, [1], {"creatura_id": lupo["id"]})
    (n,) = [c for c in sc["state"]["combattenti"].values() if c["lato"] == "nemici"]
    with SessionLocal() as db:
        borsa = sorted(x["nome"] for x in oggetti.di(db, db.get(CreaturaIstanza, n["creatura_id"])))
    assert borsa == ["Carne", "Pelle di lupo"]
    # la taglia proposta dalla specie vale per l'esemplare; il Master la cambia
    r = _ok(client.patch(f"/api/catalogo/creature/{lupo['id']}", json={"taglia": "Robusta"}, headers=master))
    assert next(x for x in r["creature"] if x["id"] == lupo["id"])["taglia"] == "Robusta"
    _ok(client.patch(f"/api/catalogo/creature/{lupo['id']}", json={"taglia": "Enorme"}, headers=master), 422)


# ================================================================ D408: l'EXP e il bottino

def test_la_regola_dell_exp_e_nei_dati(client):
    reg = {k.removeprefix("exp_"): float(v) for k, v in regole.EXP.items()}
    g = lambda *a, **k: rules.exp_gain(*a, **k)["pct"]  # noqa: E731
    assert g(1, 1, reg) == 2 and g(1, 3, reg) == 4 and g(5, 1, reg) == 0
    assert g(1, 30, reg) == 10                                   # il tetto
    assert g(1, 1, reg, inerme=True) == 1                        # inerme: metà
    assert g(10, 10, reg) == 1 and g(50, 50, reg) == 0.5  # gli scalini
    assert g(1, 1, {**reg, "pari_livello": 3}) == 3              # cambia il dato, cambia l'esito
    with SessionLocal() as db:
        assert regole.exp(db) == reg


def test_lo_scontro_chiuso_da_exp_e_bottino_una_volta(client, master, p2, monkeypatch):
    caso = random.Random(1)
    caso.random = lambda: 0.99  # il «Dente di topo» è un drop raro (D458): qui non cade mai
    monkeypatch.setattr(concessioni, "CASO", caso)
    aria = _aria(client, p2)
    _ok(client.put("/api/regole/exp_pari_livello", json={"valore": 3}, headers=master))  # un dato del Master
    topo, lupo = _specie(client, master, "Topo gigante"), _specie(client, master, "Lupo di prateria")
    sc = _scontro(client, master, [aria], {"creatura_id": topo}, {"creatura_id": lupo})
    sid = sc["id"]
    nem = {c["nome"]: c["id"] for c in sc["state"]["combattenti"].values() if c["lato"] == "nemici"}
    _abbatti(client, master, sid, nem["Topo gigante"])
    _ok(client.post(f"{S}/{sid}/ricompense", json={}, headers=master), 422)  # prima si chiude
    _chiudi(client, master, sid)
    pv = _ok(client.get(f"{S}/{sid}/ricompense", headers=master))
    # contato solo il topo (sconfitto): livello 1 contro 1 → 3% con la regola cambiata
    assert [(n["nome"], n["contato"]) for n in pv["nemici"]] == [("Topo gigante", True), ("Lupo di prateria", False)]
    assert [(r["pg_id"], r["pct"]) for r in pv["exp"]] == [(aria, con_bonus_exp(aria, 3))]
    pelle = next(x for x in pv["bottino"] if x["nome"] == "Pelle di topo")
    assert {x["nome"] for x in pv["bottino"]} == {"Pelle di topo"}  # il lupo non è caduto: la sua borsa resta sua
    # i presenti: chi non è al tavolo e non ha combattuto non prende il bottino; D434: Aria non è al tavolo ma ha
    # combattuto, e lo prende
    _ok(client.put(f"{C}/sessioni/15/presenti", json={"pg_ids": [1]}, headers=master))
    corpo = {"nemici": [{"cid": nem["Topo gigante"]}, {"cid": nem["Lupo di prateria"], "inerme": True}],
             "bottino": [{"a": aria, "istanza_id": pelle["istanza_id"]}, {"a": aria, "oggetto_id": _oggetto("Carne"),
                                                                          "quantita": 2}]}
    altro = {**corpo, "bottino": [{"a": 2, "oggetto_id": _oggetto("Carne")}]}
    assert "al tavolo" in _ok(client.post(f"{S}/{sid}/ricompense", json=altro, headers=master), 422)["detail"]
    assert aria in [d["id"] for d in _ok(client.get(f"{S}/{sid}/ricompense", headers=master))["destinatari"]]
    out = _ok(client.post(f"{S}/{sid}/ricompense", json=corpo, headers=master))
    # topo 3% + lupo inerme (3 + 2 livelli = 5%, metà) 2,5% = 5,5%
    preso = con_bonus_exp(aria, 5.5)
    assert [(r["pg_id"], r["pct"]) for r in out["exp"]] == [(aria, preso)]
    assert sorted((b["oggetto"], b["quantita"]) for b in out["bottino"]) == [("Carne", 2), ("Pelle di topo", 1)]
    a = _ok(client.get(f"/api/characters/{aria}", headers=master))
    assert a["exp_pct"] == round(preso, 2)
    with SessionLocal() as db:
        righe = db.scalars(select(Ricompensa).where(Ricompensa.scontro_id == sid).order_by(Ricompensa.id)).all()
        assert [(r.pg_id, r.exp_pct, r.quantita, r.sessione) for r in righe] == [
            (aria, preso, None, 15), (aria, None, 1, 15), (aria, None, 2, 15)]
        borsa = {x["nome"]: x["quantita"] for x in oggetti.di(db, db.get(Character, aria))}
        assert borsa.get("Pelle di topo") == 1 and borsa.get("Carne", 0) >= 2
    # una volta sola; e solo il Master
    _ok(client.post(f"{S}/{sid}/ricompense", json={}, headers=master), 409)
    _ok(client.get(f"{S}/{sid}/ricompense", headers=p2), 403)


def test_la_forgia_chiusa_scrive_la_ricompensa(client, master):
    chars = _ok(client.get("/api/forge/meta", headers=master))["characters"]
    eric = next(c["id"] for c in chars if c["name"] == "Eric")
    d = {"name": "Al guado", "place": "Guado", "env": "Foresta", "party": [eric], "level": 110,
         "creatures": [{"name": "Lupo grigio", "level": 110, "rarity": "Comune", "size": "Normale", "count": 1}]}
    eid = _ok(client.post("/api/forge/entries", json={"kind": "encounters", "draft": d}, headers=master), 201)["entry"]["id"]
    _ok(client.post(f"/api/forge/encounters/{eid}/close", json={"mode": "intera"}, headers=master))
    with SessionLocal() as db:
        (r,) = db.scalars(select(Ricompensa).where(Ricompensa.incontro_id == eid)).all()
        assert (r.pg_id, r.exp_pct, r.scontro_id, r.sessione) == (eric, con_bonus_exp(eric, 0.5), None, 15)  # 110 = 110: 2% × ¼


# ================================================================ D409: il racconto della serata

def test_il_racconto_della_sessione(client, master, p1, p2):
    aria = _aria(client, p2)
    _ok(client.put(f"{C}/sessioni/15/presenti", json={"pg_ids": [1, aria]}, headers=master))
    # un gesto fuori dagli scontri
    ap = istanza(client, aria, "Attacco Possente")
    _ok(client.post("/api/gesto", headers=p2, json={"chi": {"tipo": "pg", "id": aria}, "abilita": f"ist:{ap}",
                                                    "bersagli": [{"tipo": "voce", "nome": "Fantoccio", "hp": 500}],
                                                    "modo": "applica"}))
    # uno scontro vinto, con le ricompense
    topo = _specie(client, master, "Topo gigante")
    sc = _scontro(client, master, [aria], {"creatura_id": topo})
    (n,) = [c["id"] for c in sc["state"]["combattenti"].values() if c["lato"] == "nemici"]
    _abbatti(client, master, sc["id"], n)
    _chiudi(client, master, sc["id"])
    _ok(client.post(f"{S}/{sc['id']}/ricompense", json={}, headers=master))
    # il diario: una pagina privata di Aria, una del gruppo
    _ok(client.post("/api/journal", json={"title": "Segreto", "char_id": aria}, headers=p2), 201)
    _ok(client.post("/api/journal", json={"title": "Il granaio", "visibility": "gruppo"}, headers=p2), 201)

    m = _ok(client.get(f"{C}/sessioni/15/racconto", headers=master))
    assert m["numero"] == 15 and m["corrente"] and [p["id"] for p in m["presenti"]] == [1, aria]
    assert [(g["chi"], g["abilita"], g["bersagli"]) for g in m["gesti"]] == [("Aria", "Attacco Possente", ["Fantoccio"])]
    (s,) = m["scontri"]
    assert (s["esito"], s["sconfitti"], s["fuggiti"], s["in_piedi"]) == ("vittoria", ["Topo gigante"], [], [])
    assert s["ora_fine"] is not None and s["ora_inizio"] is not None
    assert [(r["pg"], r["exp_pct"]) for r in m["ricompense"]] == [("Aria", con_bonus_exp(aria, 2))]
    assert {d["titolo"] for d in m["diario"]} == {"Il granaio"}  # il Master non legge la pagina privata altrui
    # il giocatore di Aria vede ciò che riguarda i suoi PG; l'altro giocatore no
    g2 = _ok(client.get(f"{C}/sessioni/15/racconto", headers=p2))
    assert len(g2["gesti"]) == 1 and len(g2["scontri"]) == 1 and len(g2["ricompense"]) == 1
    assert {d["titolo"] for d in g2["diario"]} == {"Segreto", "Il granaio"}
    g1 = _ok(client.get(f"{C}/sessioni/15/racconto", headers=p1))
    # D423: Kelvin era al tavolo: vede il gesto di Aria (senza esito, l'abilità secondo la visione) e lo scontro;
    # le ricompense di Aria no
    assert [(g["chi"], g["esito"], g.get("presente")) for g in g1["gesti"]] == [("Aria", "", True)]
    assert len(g1["scontri"]) == 1 and g1["ricompense"] == [] and "regole" not in g1
    assert {d["titolo"] for d in g1["diario"]} == {"Il granaio"}
    _ok(client.get(f"{C}/sessioni/99/racconto", headers=p1), 404)


# ================================================================ la revisione 0100

@pytest.mark.revisione
def test_revisione_0100_avanti_e_indietro(client, master, p2, caplog):
    """Indietro: presenze e ricompense si perdono (con un avviso), la taglia delle specie anche. Avanti di nuovo: le
    tabelle tornano, il seme non nasce due volte."""
    aria = _aria(client, p2)
    _ok(client.put(f"{C}/sessioni/15/presenti", json={"pg_ids": [aria]}, headers=master))
    with SessionLocal() as db:
        db.add(Ricompensa(pg_id=aria, exp_pct=1.0, sessione_id=sessioni.id_di(db, 15)))
        db.commit()
        prima = semina_revisioni(db, "0100")
        db.commit()
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0099")
    assert "ricompense registrate si perdono" in caplog.text
    with engine.begin() as conn:
        tabelle = set(inspect(conn).get_table_names())
        assert not {"ricompensa", "sessione_presenza"} & tabelle
        assert "taglia" not in {c["name"] for c in inspect(conn).get_columns("creatura")}
        assert "sessione" not in {c["name"] for c in inspect(conn).get_columns("scontri")}
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0099"
    assert verifica(engine) == []
    with SessionLocal() as db:
        assert semina_revisioni(db, "0100") == prima
        assert db.scalar(select(SessionePresenza.id)) is None
