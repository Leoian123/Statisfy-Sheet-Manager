"""D224: un solo gesto, *chi* usa *quale abilità* su *uno o più bersagli*, stimato o applicato (app/gesto.py,
`POST /api/gesto`). Chi agisce e i bersagli sono voci di un'unica lista di entità; il Master vede tutto e fa agire
chiunque, un giocatore agisce con il suo PG."""
import pytest
from sqlalchemy import select

from conftest import dai_abilita, login

from app.db import SessionLocal
from app.mech_templates import TEMPLATES, E as EFF, F, M
from app.models import Npc, StatusIstanza

TPL = {t["cat"]: t["mech"] for t in TEMPLATES}
COLPO = M(EFF("danno", F("fissa", tipo="fisico", min=50)), tipo="skill", mp=0, tiro_colpire=False)
VELENO = M(EFF("status_applica", status="Veleno", valore=5, turni=3, forma="area", bers={"n": 5}), tipo="skill", mp=0,
           tiro_colpire=False)


# D341: la maledizione di esempio di Kelvin (uno status addosso) non è ciò che questi test contano
pytestmark = pytest.mark.usefixtures("senza_maledizioni")


def chiave(client, master, pid, nome, mech, portatore="pg") -> str:
    return dai_abilita(client, master, pid, nome, mech, grado=3, portatore=portatore)["chiave"]


def gesto(client, h, atteso=200, **corpo) -> dict:
    r = client.post("/api/gesto", json=corpo, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def _hp(client, master, pid) -> float:
    return client.get(f"/api/characters/{pid}", headers=master).json()["resources"]["hp"]


def _esemplare(client, master, nome="Bandito") -> int:
    r = client.post("/api/scontri", json={"pg_ids": [3], "creature": [{"name": nome, "level": 80, "rarity": "Raro"}]},
                    headers=master)
    assert r.status_code == 200, r.text
    return next(c["creatura_id"] for c in r.json()["state"]["combattenti"].values() if c.get("creatura_id"))


def test_the_estimate_changes_nothing_and_the_application_hits_every_target(client, master):
    """Stima: minimo e massimo per ogni bersaglio, nessuna tabella cambia. Applica: tutti i bersagli scelti
    ricevono l'effetto (un esemplare e un PG), e gli status restano sulle loro righe."""
    k = chiave(client, master, 1, "Nube velenosa", VELENO)
    eid = _esemplare(client, master)
    bersagli = [{"tipo": "creatura", "id": eid}, {"tipo": "pg", "id": 2, "lato": "nemico"}]
    s = gesto(client, master, chi={"tipo": "pg", "id": 1}, abilita=k, bersagli=bersagli, modo="stima")
    assert [b["nome"] for b in s["bersagli"]][0] == "Bandito" and len(s["bersagli"]) == 2
    with SessionLocal() as db:
        assert not list(db.scalars(select(StatusIstanza)))
    out = gesto(client, master, chi={"tipo": "pg", "id": 1}, abilita=k, bersagli=bersagli, modo="applica")
    assert out["character"]["id"] == 1 and len(out["bersagli"]) == 2
    with SessionLocal() as db:
        righe = list(db.scalars(select(StatusIstanza)))
        assert {(r.creatura_id, r.pg_id) for r in righe} == {(eid, None), (None, 2)}
        assert all(r.usata_da_pg_id == 1 for r in righe)


def test_a_png_acts_and_a_png_is_a_target(client, master):
    """D224: un PNG è un'entità come le altre: agisce (il Master lo fa agire) ed è un bersaglio."""
    from app import risorse
    with SessionLocal() as db:
        n = Npc(name="Oste", level=3)
        db.add(n)
        db.flush()
        risorse.assegna(db, n, risorse.per_codice(db, "HP")["id"], attuale=40)
        db.commit()
        npc = n.id
    k = chiave(client, master, npc, "Colpo secco", COLPO, portatore="npc")
    prima = _hp(client, master, 1)
    out = gesto(client, master, chi={"tipo": "npc", "id": npc}, abilita=k, bersagli=[{"tipo": "pg", "id": 1}],
                modo="applica")
    assert "character" not in out and _hp(client, master, 1) < prima
    k2 = chiave(client, master, 1, "Colpo secco", COLPO)
    s = gesto(client, master, chi={"tipo": "pg", "id": 1}, abilita=k2, bersagli=[{"tipo": "npc", "id": npc}])
    assert s["bersagli"][0]["stima"]["danno"][0] > 0


def test_the_list_is_a_filter_of_the_same_entities(client, master):
    """D224: il Master vede tutto il catalogo e fa agire chiunque; il giocatore agisce solo con il suo PG e ha fra i
    bersagli anche i PNG, di cui vede solo il nome (D231)."""
    m = client.get("/api/gesto/entita", headers=master).json()
    assert {e["tipo"] for e in m["chi"]} >= {"pg", "npc"} and any(e["tipo"] == "npc" for e in m["bersagli"])
    p1 = login(client, "giocatore1")
    g = client.get("/api/gesto/entita", headers=p1).json()
    assert [e["id"] for e in g["chi"]] == [1]
    png = [e for e in g["bersagli"] if e["tipo"] == "npc"]
    assert png and all(e["hp"] is None and e["livello"] is None and e["sotto"] == "" and e["fascia"] for e in png)
    k = chiave(client, master, 2, "Colpo secco", COLPO)
    gesto(client, p1, 403, chi={"tipo": "pg", "id": 2}, abilita=k, bersagli=[{"tipo": "voce", "nome": "Golem"}])
    gesto(client, p1, 403, chi={"tipo": "voce", "nome": "Lupo", "livello": 10}, abilita="Attacco", bersagli=[])


def test_a_player_cannot_hurt_another_players_pg(client, master):
    k = chiave(client, master, 1, "Colpo secco", COLPO)
    p1 = login(client, "giocatore1")
    gesto(client, p1, 403, chi={"tipo": "pg", "id": 1}, abilita=k, bersagli=[{"tipo": "pg", "id": 2, "lato": "nemico"}],
          modo="applica")
    assert gesto(client, p1, chi={"tipo": "pg", "id": 1}, abilita=k,
                 bersagli=[{"tipo": "voce", "nome": "Golem", "difesa": 10}], modo="applica")["eventi"]


def test_hypotheses_are_only_for_the_masters_estimate(client, master):
    k = chiave(client, master, 1, "Colpo secco", COLPO)
    p1 = login(client, "giocatore1")
    corpo = {"chi": {"tipo": "pg", "id": 1}, "abilita": k, "bersagli": [{"tipo": "voce"}], "ipotesi": {"grado": 5}}
    assert client.post("/api/gesto", json=corpo, headers=p1).status_code == 403
    assert client.post("/api/gesto", json={**corpo, "modo": "applica"}, headers=master).status_code == 422
    assert client.post("/api/gesto", json=corpo, headers=master).status_code == 200


def test_an_item_use_is_the_same_gesture(client, master):
    """D166 con D224: l'uso di un oggetto è il gesto con l'abilità «ogg:<istanza>», nella lista delle abilità."""
    from test_oggetti_b import BERE, comportamenti
    from test_oggetti_a import dai as dai_oggetto, nuovo
    from test_passo7b import nuova
    bere = nuova(client, master, "attiva", "Bere la pozione", mech=BERE)
    oid = nuovo(client, master, nome="Pozione minore", impilabile=True)["id"]
    comportamenti(client, master, oid, uso={"abilita_id": bere, "consuma": True})
    ist = dai_oggetto(client, master, oid, "pg", 1, 2)["ids"][0]
    lista = client.get("/api/gesto/abilita", params={"tipo": "pg", "id": 1}, headers=master).json()["abilita"]
    k = next(a["id"] for a in lista if a["id"].startswith("ogg:"))
    out = gesto(client, master, chi={"tipo": "pg", "id": 1}, abilita=k, bersagli=[], modo="applica")
    assert out["consumata"] is True and ist


def test_a_single_target_ability_takes_one_target_and_the_list_says_how_many(client, master):
    """Prova al tavolo dell'01/12: un'abilità a bersaglio singolo non accetta un secondo bersaglio che il motore poi
    ignorerebbe; la lista delle abilità dice quanti bersagli ognuna raggiunge (un'area con un numero quel numero)."""
    k = chiave(client, master, 1, "Colpo secco", COLPO)
    v = chiave(client, master, 1, "Nube velenosa", VELENO)
    due = [{"tipo": "pg", "id": 2, "lato": "nemico"}, {"tipo": "pg", "id": 3, "lato": "nemico"}]
    r = gesto(client, master, 422, chi={"tipo": "pg", "id": 1}, abilita=k, bersagli=due)
    assert r["detail"] == "Colpo secco raggiunge un solo bersaglio."
    assert len(gesto(client, master, chi={"tipo": "pg", "id": 1}, abilita=v, bersagli=due)["bersagli"]) == 2
    lista = {a["nome"]: a["max_bersagli"] for a in
             client.get("/api/gesto/abilita", params={"tipo": "pg", "id": 1}, headers=master).json()["abilita"]}
    assert lista["Colpo secco"] == 1 and lista["Nube velenosa"] == 5 and lista["Attacco"] == 1


def test_a_downed_target_is_named_in_the_refusal(client, master):
    """Un bersaglio a terra non si sceglie, e il rifiuto dice chi e perché."""
    k = chiave(client, master, 1, "Colpo secco", COLPO)
    nid = _png_a_mano(client, master)
    hp = next(r for r in _risorse_png(client, master, nid) if r["code"] == "hp")
    r = client.post("/api/rettifiche", json={"portatore": {"tipo": "npc", "id": nid}, "risorsa_id": hp["id"], "valore": 0},
                    headers=master)
    assert r.status_code == 200, r.text
    r = gesto(client, master, 422, chi={"tipo": "pg", "id": 1}, abilita=k, bersagli=[{"tipo": "npc", "id": nid}])
    assert r["detail"] == "Comparsa è a terra: non può essere scelto come bersaglio."


def _png_a_mano(client, master, livello=40) -> int:
    """Un PNG scritto a mano: un livello, nessuna statistica (come quelli di prima della sezione PNG)."""
    with SessionLocal() as db:
        n = Npc(name="Comparsa", level=livello)
        db.add(n)
        db.commit()
        return n.id


def _risorse_png(client, master, nid) -> list[dict]:
    with SessionLocal() as db:
        from app import serialize
        return serialize.bearer_input(db.get(Npc, nid))["risorse"]


def test_d233_a_png_without_statistics_has_the_numbers_of_its_level(client, master):
    """D233: un PNG senza statistiche ha i numeri di una creatura della scala del suo livello: la vita (anche nella
    lista delle entità, e la rettifica la porta fino a quel massimo), e si colpisce e agisce come una creatura."""
    from app import rules
    nid = _png_a_mano(client, master, 40)
    sc = rules.scala_del_livello(40)
    voce = next(e for e in client.get("/api/gesto/entita", headers=master).json()["bersagli"]
                if e["tipo"] == "npc" and e["id"] == nid)
    assert voce["hp"] == voce["hp_max"] == sc["hp"] > 0
    k = chiave(client, master, 1, "Colpo secco", COLPO)
    out = gesto(client, master, chi={"tipo": "pg", "id": 1}, abilita=k, bersagli=[{"tipo": "npc", "id": nid}],
                modo="applica")
    assert any("Comparsa subisce" in e for e in out["eventi"])
    voce = next(e for e in client.get("/api/gesto/entita", headers=master).json()["bersagli"]
                if e["tipo"] == "npc" and e["id"] == nid)
    assert 0 < voce["hp"] < sc["hp"] and voce["hp_max"] == sc["hp"]
    s = gesto(client, master, chi={"tipo": "npc", "id": nid}, abilita="Attacco",
              bersagli=[{"tipo": "pg", "id": 2, "lato": "nemico"}], modo="stima")
    assert s["colpire"] > 0 and s["max"] > 0


def test_d243_a_player_sees_name_and_level_band_of_an_adversary(client, master):
    """D243: di un esemplare (e di un PNG) il giocatore vede il nome e la fascia della scala in cui cade il suo
    livello, non il livello, la vita né il ruolo; il Master vede tutto."""
    from app import rules
    assert rules.fascia_di_livello(60) == (60, 119) and rules.fascia_di_livello(24) == (1, 24)
    assert rules.fascia_di_livello(25) == (25, 59) and rules.fascia_di_livello(800) == (500, None)
    eid = _esemplare(client, master)  # un Bandito di livello 80
    p1 = login(client, "giocatore1")
    b = next(e for e in client.get("/api/gesto/entita", headers=p1).json()["bersagli"]
             if e["tipo"] == "creatura" and e["id"] == eid)
    # D371: in più la vita a parole (illeso) e i gradi con cui la vede (`vista`)
    assert b == {"tipo": "creatura", "id": eid, "nome": b["nome"], "livello": None, "fascia": [60, 119], "sotto": "",
                 "hp": None, "hp_max": None, "stato_vita": "Illeso", "vita_pct": 100,  # D506: la barra a occhio
                 "vista": {"entita": 2, "livello": 2, "vita": 2}}
    m = next(e for e in client.get("/api/gesto/entita", headers=master).json()["bersagli"]
             if e["tipo"] == "creatura" and e["id"] == eid)
    assert m["livello"] == 80 and m["hp"] > 0
    # la stima del giocatore non dice quanti lanci servono (direbbe la vita); quella del Master sì
    k = chiave(client, master, 1, "Colpo secco", COLPO)
    corpo = {"chi": {"tipo": "pg", "id": 1}, "abilita": k, "bersagli": [{"tipo": "creatura", "id": eid}], "modo": "stima"}
    assert gesto(client, p1, **corpo)["lanci"] is None
    assert gesto(client, master, **corpo)["lanci"] > 0


def test_le_letture_della_stima_non_crescono_con_le_abilita(client, master):
    """La stima di una sola abilità legge il DB quasi lo stesso numero di volte con 2 abilità o con 12 (la scheda di
    chi agisce non costa letture per ogni abilità che conosce), e quella di tutte cresce in proporzione, non con il
    quadrato: chi agisce si ricalcola una volta per richiesta."""
    from sqlalchemy import event
    from app.db import engine
    chi, bersagli = {"tipo": "pg", "id": 1}, [{"tipo": "voce", "nome": "Golem"}]

    def letture(**corpo) -> int:
        n = [0]

        def conta(*_):
            n[0] += 1
        gesto(client, master, chi=chi, bersagli=bersagli, **corpo)  # riscalda la memoria del catalogo
        event.listen(engine, "before_cursor_execute", conta)
        try:
            gesto(client, master, chi=chi, bersagli=bersagli, **corpo)
        finally:
            event.remove(engine, "before_cursor_execute", conta)
        return n[0]
    k = [chiave(client, master, 1, f"Colpo {i}", COLPO) for i in range(2)][0]
    una, tutte = letture(abilita=k), letture()
    for i in range(2, 12):
        chiave(client, master, 1, f"Colpo {i}", COLPO)
    una_dopo, tutte_dopo = letture(abilita=k), letture()
    assert una_dopo - una <= 10, (una, una_dopo)
    assert tutte_dopo - tutte <= 10 * 30, (tutte, tutte_dopo)
