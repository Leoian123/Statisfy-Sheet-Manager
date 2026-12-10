"""Mappa dei legami: chi vede cosa, segreti, persone scritte a mano, limiti e attacchi."""
import pytest
from conftest import tipo_legame


def _pg(client, h):
    return client.get("/api/characters", headers=h).json()[0]["id"]


def _npcs(client, master):
    return [n["id"] for n in client.get("/api/npcs", headers=master).json()]


@pytest.fixture
def mondo(client, master, p1, p2):
    a, b = _pg(client, p1), _pg(client, p2)
    n = _npcs(client, master)
    return {"a": a, "b": b, "n1": n[0], "n2": n[1]}


def _post(client, h, **kw):
    body = {"tipo_id": tipo_legame("amicizia"), **kw}
    return client.post("/api/legami", json=body, headers=h)


def test_master_vede_tutto_giocatore_solo_il_visibile(client, master, p1, p2, mondo):
    a, b, n1, n2 = mondo["a"], mondo["b"], mondo["n1"], mondo["n2"]
    r = _post(client, master, da=f"png:{n1}", a=f"pg:{a}", tipo_id=tipo_legame("debito"), nota="gli deve un favore",
              visibilita="alcuni", visibile_a=[a, b])
    assert r.status_code == 201, r.text
    _post(client, master, da=f"png:{n2}", a=f"png:{n1}", tipo_id=tipo_legame("ostilita"), visibilita="nessuno")
    _post(client, master, da=f"png:{n2}", a=f"pg:{b}", tipo_id=tipo_legame("paura"), visibilita="alcuni", visibile_a=[b])

    m = client.get("/api/legami", headers=master).json()
    assert m["vista"] == "master" and len(m["legami"]) == 3

    v1 = client.get(f"/api/legami?char_id={a}", headers=p1).json()
    assert [l["tipo_id"] for l in v1["legami"]] == [tipo_legame("debito")]
    keys = {x["key"] for x in v1["nodi"]}
    assert f"png:{n2}" not in keys and f"pg:{a}" in keys
    v2 = client.get(f"/api/legami?char_id={b}", headers=p2).json()
    assert sorted(l["tipo_id"] for l in v2["legami"]) == sorted([tipo_legame("debito"), tipo_legame("paura")])
    assert all(l["visibile_a"] == [] for l in v2["legami"])   # non vede a chi altro è stato mostrato
    assert all(not l["mio"] for l in v2["legami"])


def test_segreto_e_rivelazione(client, master, p1, p2, mondo):
    a, b, n1 = mondo["a"], mondo["b"], mondo["n1"]
    lid = _post(client, master, da=f"png:{n1}", a=f"pg:{a}", tipo_id=tipo_legame("amicizia"), nota="sembra un amico",
                visibilita="alcuni", visibile_a=[a, b]).json()["id"]
    r = client.post("/api/legami/segreti", json={"legame_id": lid, "tipo_id": tipo_legame("ostilita"), "nota": "lo vende alla gilda"}, headers=master)
    assert r.status_code == 201, r.text
    sid = r.json()["id"]
    assert r.json()["legame"]["a"] == f"pg:{a}" and r.json()["legame"]["a_nome"] == "Kelvin"
    for h, c in ((p1, a), (p2, b)):
        l = client.get(f"/api/legami?char_id={c}", headers=h).json()["legami"][0]
        assert l["segreto"] is None and l["tipo_id"] == tipo_legame("amicizia")
    assert client.get("/api/legami", headers=master).json()["legami"][0]["segreto"]["nota"] == "lo vende alla gilda"
    prev = client.get(f"/api/legami?come={a}", headers=master).json()
    assert prev["anteprima"] and prev["legami"][0]["segreto"] is None
    # rivela a b: lo vede solo lui, senza sapere a chi altro e' stato rivelato
    assert client.post(f"/api/legami/segreti/{sid}/rivela", json={"char_ids": [b]}, headers=master).status_code == 200
    lb = client.get(f"/api/legami?char_id={b}", headers=p2).json()["legami"][0]
    assert lb["segreto"]["tipo_id"] == tipo_legame("ostilita") and lb["scoperto"] and "rivelato_a" not in lb["segreto"]
    assert client.get(f"/api/legami?char_id={a}", headers=p1).json()["legami"][0]["segreto"] is None
    assert [x["id"] for x in client.get(f"/api/legami/segreti?char_id={b}", headers=master).json()] == [sid]
    # nascondi, versione, doppione, segreto vuoto
    assert client.post(f"/api/legami/segreti/{sid}/nascondi", json={"char_ids": [b]}, headers=master).json()["rivelato_a"] == []
    v = client.get(f"/api/legami/segreti/{sid}", headers=master).json()["version"]
    assert client.patch(f"/api/legami/segreti/{sid}", json={"nota": "x", "version": v - 1}, headers=master).status_code == 409
    assert client.post("/api/legami/segreti", json={"legame_id": lid, "nota": "altro"}, headers=master).status_code == 409
    assert client.patch(f"/api/legami/segreti/{sid}", json={"stesso_tipo": True, "nota": ""}, headers=master).status_code == 422
    assert client.post("/api/legami/segreti", json={"legame_id": 99999, "nota": "x"}, headers=master).status_code == 404
    # i giocatori non toccano le rotte dei segreti
    for h in (p1, p2):
        assert client.get("/api/legami/segreti", headers=h).status_code == 403
        assert client.post("/api/legami/segreti", json={"legame_id": lid, "nota": "x"}, headers=h).status_code == 403
        assert client.post(f"/api/legami/segreti/{sid}/rivela", json={"char_ids": [b]}, headers=h).status_code == 403
    # togliere il legame toglie il segreto
    assert client.delete(f"/api/legami/{lid}", headers=master).status_code == 204
    assert client.get(f"/api/legami/segreti/{sid}", headers=master).status_code == 404


def test_giocatore_compone_la_sua_mappa(client, master, p1, p2, mondo):
    a, b, n1 = mondo["a"], mondo["b"], mondo["n1"]
    # PNG non ancora conosciuto: no
    r = _post(client, p1, char_id=a, da=f"pg:{a}", a=f"png:{n1}")
    assert r.status_code == 422 and "persona nuova" in r.json()["detail"]
    # persona scritta a mano
    per = client.post("/api/legami/persone", json={"char_id": a, "nome": "  il   fabbro ", "nota": "barba rossa"}, headers=p1)
    assert per.status_code == 201 and per.json()["nome"] == "il fabbro"
    pk = per.json()["key"]
    r = _post(client, p1, char_id=a, da=f"pg:{a}", a=pk, tipo_id=tipo_legame("lavoro"), nota="mi ripara la lancia")
    assert r.status_code == 201 and r.json()["mio"]
    # la visibilita' la decide il Master
    assert _post(client, p1, char_id=a, da=f"pg:{a}", a=f"pg:{b}", tipo_id=tipo_legame("rivalita"), visibilita="alcuni",
                 visibile_a=[b]).status_code == 403
    r = _post(client, p1, char_id=a, da=f"pg:{a}", a=f"pg:{b}", tipo_id=tipo_legame("rivalita"))
    assert r.status_code == 201 and r.json()["visibilita"] == "nessuno"
    # doppione → 409
    assert _post(client, p1, char_id=a, da=f"pg:{b}", a=f"pg:{a}", tipo_id=tipo_legame("rivalita")).status_code == 409
    # l'altro giocatore non vede i legami privati né la persona
    v2 = client.get(f"/api/legami?char_id={b}", headers=p2).json()
    assert v2["legami"] == [] and pk not in {n["key"] for n in v2["nodi"]}
    # il Master li vede tutti e sa chi li ha scritti
    m = client.get("/api/legami", headers=master).json()
    assert {l["autore"] for l in m["legami"]} == {"Kelvin"}
    assert [p["nome"] for p in m["da_collegare"]] == ["il fabbro"]
    # D370: «tutti» non c'è più; il Master lo rivela a b → b lo vede ma non può toccarlo
    lid = [l for l in m["legami"] if l["tipo_id"] == tipo_legame("rivalita")][0]["id"]
    assert client.patch(f"/api/legami/{lid}", json={"visibilita": "tutti"}, headers=master).status_code == 422
    rivela = {"visibilita": "alcuni", "visibile_a": [b]}
    assert client.patch(f"/api/legami/{lid}", json=rivela, headers=p1).status_code == 403
    assert client.patch(f"/api/legami/{lid}", json=rivela, headers=master).status_code == 200
    v2 = client.get(f"/api/legami?char_id={b}", headers=p2).json()
    assert len(v2["legami"]) == 1 and v2["legami"][0]["autore"] == "Kelvin" and not v2["legami"][0]["mio"]
    assert client.patch(f"/api/legami/{lid}", json={"nota": "hack"}, headers=p2).status_code == 404
    assert client.delete(f"/api/legami/{lid}", headers=p2).status_code == 404
    # non può scrivere nella mappa del PG di un altro
    assert _post(client, p2, char_id=a, da=f"pg:{a}", a=f"pg:{b}").status_code == 404
    assert client.post("/api/legami/persone", json={"char_id": a, "nome": "x"}, headers=p2).status_code == 404


def test_master_collega_persona_a_png_senza_svelare_il_nome(client, master, p1, p2, mondo):
    a, n1 = mondo["a"], mondo["n1"]
    per = client.post("/api/legami/persone", json={"char_id": a, "nome": "il fabbro"}, headers=p1).json()
    _post(client, p1, char_id=a, da=f"pg:{a}", a=per["key"], tipo_id=tipo_legame("lavoro"))
    # il giocatore non può collegarla da solo
    assert client.patch(f"/api/legami/persone/{per['id']}", json={"npc_id": n1}, headers=p1).status_code == 403
    r = client.patch(f"/api/legami/persone/{per['id']}", json={"npc_id": n1}, headers=master)
    assert r.status_code == 200
    m = client.get("/api/legami", headers=master).json()
    assert m["legami"][0]["a"] == f"png:{n1}" and m["da_collegare"] == []
    nodo = next(n for n in m["nodi"] if n["key"] == f"png:{n1}")
    assert [x["nome"] for x in nodo["alias"]] == ["il fabbro"]
    v = client.get(f"/api/legami?char_id={a}", headers=p1).json()
    vero = next(x["name"] for x in client.get("/api/npcs", headers=master).json() if x["id"] == n1)
    # per il giocatore la persona resta una persona: stessa chiave, suo nome, nessun indizio sul PNG
    assert [n["key"] for n in v["nodi"] if n["tipo"] != "pg"] == [per["key"]]
    assert v["legami"][0]["a"] == per["key"] and vero not in str(v) and f"png:{n1}" not in str(v)
    # il PNG non diventa «conosciuto»; e cancellare la persona non rivela niente
    assert _post(client, p1, char_id=a, da=f"png:{n1}", a=f"pg:{a}", tipo_id=tipo_legame("debito")).status_code == 422
    assert client.delete(f"/api/legami/persone/{per['id']}", headers=p1).status_code == 204
    assert vero not in str(client.get(f"/api/legami?char_id={a}", headers=p1).json())
    # il Master vede chi lo chiamava così
    m = client.get("/api/legami", headers=master).json()
    assert all("alias" not in n or n["alias"] == [] for n in m["nodi"] if n["tipo"] == "png")


def test_attacchi_del_red_team(client, master, p1, p2, mondo):
    a, b, n1 = mondo["a"], mondo["b"], mondo["n1"]
    per = client.post("/api/legami/persone", json={"char_id": a, "nome": "Tek"}, headers=p1).json()
    pid = per["id"]
    # cifre Unicode: non sono la stessa persona e non passano
    assert _post(client, p1, char_id=a, da=per["key"], a=f"per:{str(pid)[:-1]}٠" if pid >= 10 else f"per:١").status_code == 422
    assert _post(client, master, da=f"pg:{a}", a="pg:١").status_code == 422
    # stesso messaggio per «non esiste» e «non lo conosci»
    msgs = {_post(client, p1, char_id=a, da=f"pg:{a}", a=k).json()["detail"] for k in (f"png:{n1}", "png:99999", "per:99999")}
    p2per = client.post("/api/legami/persone", json={"char_id": b, "nome": "Zed"}, headers=p2).json()
    msgs.add(_post(client, p1, char_id=a, da=f"pg:{a}", a=p2per["key"]).json()["detail"])
    assert len(msgs) == 1
    # rinomina su un nome già usato
    client.post("/api/legami/persone", json={"char_id": a, "nome": "Gemello"}, headers=p1)
    assert client.patch(f"/api/legami/persone/{pid}", json={"nome": "gemello"}, headers=p1).status_code == 409
    # «Alcuni» senza nessuno
    assert _post(client, master, da=f"pg:{a}", a=f"pg:{b}", visibilita="alcuni", visibile_a=[]).status_code == 422
    assert _post(client, master, da=f"pg:{a}", a=f"pg:{b}", visibilita="alcuni", visibile_a=[424242]).status_code == 422


def test_id_riusato_non_eredita_segreti(client, master, p1, mondo):
    a, b, n1 = mondo["a"], mondo["b"], mondo["n1"]
    lid = _post(client, master, da=f"pg:{a}", a=f"png:{n1}", visibilita="alcuni", visibile_a=[a, b]).json()["id"]
    sid = client.post("/api/legami/segreti", json={"legame_id": lid, "nota": "SEGRETO", "rivelato_a": [b]}, headers=master).json()["id"]
    solo_b = _post(client, master, da=f"png:{n1}", a=f"pg:{a}", tipo_id=tipo_legame("paura"), visibilita="alcuni", visibile_a=[b]).json()["id"]
    assert client.delete(f"/api/characters/{b}", headers=master).status_code == 204
    from app.db import SessionLocal
    from app.routers.legami import Ctx
    from app.models import Legame, SegretoLegame
    with SessionLocal() as db:  # D373: le righe di visione se ne vanno con il PG
        ctx = Ctx(db)
        assert ctx.rivelati(db.get(Legame, lid)) == [a] and ctx.rivelati(db.get(SegretoLegame, sid)) == []
        assert ctx.rivelati(db.get(Legame, solo_b)) == []


def test_capi_non_validi(client, master, p1, mondo):
    a = mondo["a"]
    for da, to in ((f"pg:{a}", f"pg:{a}"), ("pg:999999", f"pg:{a}"), ("x:1", f"pg:{a}"), (f"pg:{a}", "pg:0"),
                   (f"pg:{a}", "pg:" + "9" * 25), (f"pg:{a}", "per:1 OR 1=1")):
        r = _post(client, master, da=da, a=to)
        assert r.status_code == 422, (da, to, r.text)
    assert _post(client, master, da=f"pg:{a}", a=f"pg:{mondo['b']}", tipo="boh").status_code == 422
    assert _post(client, master, da=f"pg:{a}", a=f"pg:{mondo['b']}", nota="x" * 301).status_code == 422
    # giocatore senza char_id
    assert _post(client, p1, da=f"pg:{a}", a=f"pg:{mondo['b']}").status_code == 422
    # id enormi nei percorsi
    assert client.patch("/api/legami/" + "9" * 30, json={}, headers=master).status_code in (404, 422)
    assert client.delete("/api/legami/99999999999", headers=master).status_code == 404


def test_testo_ripulito_e_persona_vuota(client, master, p1, mondo):
    a = mondo["a"]
    assert client.post("/api/legami/persone", json={"char_id": a, "nome": "   "}, headers=p1).status_code == 422
    assert client.post("/api/legami/persone", json={"char_id": a, "nome": "‮​"}, headers=p1).status_code == 422
    r = _post(client, master, da=f"pg:{a}", a=f"pg:{mondo['b']}", nota="ciao‮  mondo\x00")
    assert r.json()["nota"] == "ciao mondo"
    client.post("/api/legami/persone", json={"char_id": a, "nome": "Tek"}, headers=p1)
    assert client.post("/api/legami/persone", json={"char_id": a, "nome": "tek"}, headers=p1).status_code == 409


def test_eliminare_persona_e_pg_pulisce_i_legami(client, master, p1, p2, mondo):
    a, b = mondo["a"], mondo["b"]
    per = client.post("/api/legami/persone", json={"char_id": a, "nome": "Tek"}, headers=p1).json()
    _post(client, p1, char_id=a, da=f"pg:{a}", a=per["key"])
    assert client.delete(f"/api/legami/persone/{per['id']}", headers=p1).status_code == 204
    assert client.get(f"/api/legami?char_id={a}", headers=p1).json()["legami"] == []
    _post(client, master, da=f"pg:{a}", a=f"pg:{b}", visibilita="alcuni", visibile_a=[b])
    assert client.delete(f"/api/characters/{a}", headers=master).status_code == 204
    assert client.get("/api/legami", headers=master).json()["legami"] == []
    assert client.get(f"/api/legami?char_id={b}", headers=p2).json()["legami"] == []


def test_limite_persone(client, p1, mondo, monkeypatch):
    from app.routers import legami
    monkeypatch.setattr(legami, "MAX_PERSONE_PG", 3)
    for i in range(3):
        assert client.post("/api/legami/persone", json={"char_id": mondo["a"], "nome": f"P{i}"}, headers=p1).status_code == 201
    assert client.post("/api/legami/persone", json={"char_id": mondo["a"], "nome": "P9"}, headers=p1).status_code == 422


def test_campi_extra_e_anteprima_sola_lettura(client, master, p1, mondo):
    a = mondo["a"]
    assert _post(client, master, da=f"pg:{a}", a=f"pg:{mondo['b']}", char_id=None, autore_id=1).status_code == 422
    # il Master può rimettere un legame nella mappa di un PG (Annulla), non in quella di un PG che non c'è
    r = _post(client, master, char_id=a, da=f"pg:{a}", a=f"pg:{mondo['b']}", tipo_id=tipo_legame("lavoro"))
    assert r.status_code == 201 and r.json()["char_id"] == a
    assert _post(client, master, char_id=424242, da=f"pg:{a}", a=f"pg:{mondo['b']}").status_code == 404
    _post(client, master, da=f"pg:{a}", a=f"pg:{mondo['b']}", visibilita="alcuni", visibile_a=[a])
    prev = client.get(f"/api/legami?come={a}", headers=master).json()
    assert all(not l["mio"] for l in prev["legami"])
    assert client.get("/api/legami?come=424242", headers=master).status_code == 404
    # un giocatore non può usare l'anteprima per spiare un altro PG
    assert client.get(f"/api/legami?come={mondo['b']}", headers=p1).json()["pg"] == a
    assert client.get(f"/api/legami?char_id={mondo['b']}", headers=p1).status_code == 404


def test_giocatore_non_vede_classe_altrui_ne_morte_dei_png(client, master, p1, mondo):
    a, b, n1 = mondo["a"], mondo["b"], mondo["n1"]
    _post(client, master, da=f"png:{n1}", a=f"pg:{b}", visibilita="alcuni", visibile_a=[a])
    from app.db import SessionLocal
    from app.models import Npc
    with SessionLocal() as db:
        n = db.get(Npc, n1)
        n.scheda = {"stato": {"p1": {"vivo": False}}}
        db.commit()
    v = client.get(f"/api/legami?char_id={a}", headers=p1).json()
    nodi = {x["key"]: x for x in v["nodi"]}
    assert "Liv." not in nodi[f"pg:{b}"]["sotto"] and "Liv." in nodi[f"pg:{a}"]["sotto"]
    assert nodi[f"png:{n1}"]["morto"] is False
    m = {x["key"]: x for x in client.get("/api/legami", headers=master).json()["nodi"]}
    assert m[f"png:{n1}"]["morto"] is True and "Liv." in m[f"pg:{b}"]["sotto"]


def test_png_sul_momento_e_persona_in_png(client, master, p1, mondo):
    a = mondo["a"]
    r = client.post("/api/legami/png", json={"nome": "  Oste   Gualtiero ", "ruolo": "oste", "luogo": "Porto"}, headers=master)
    assert r.status_code == 201 and r.json()["nome"] == "Oste Gualtiero" and r.json()["key"].startswith("png:")
    assert client.post("/api/legami/png", json={"nome": "x"}, headers=p1).status_code == 403
    assert client.post("/api/legami/png", json={"nome": "   "}, headers=master).status_code == 422
    assert any(n["name"] == "Oste Gualtiero" for n in client.get("/api/npcs", headers=master).json())
    per = client.post("/api/legami/persone", json={"char_id": a, "nome": "la guardia zoppa", "nota": "porta est"}, headers=p1).json()
    _post(client, p1, char_id=a, da=f"pg:{a}", a=per["key"], tipo_id=tipo_legame("paura"))
    assert client.post(f"/api/legami/persone/{per['id']}/png", headers=p1).status_code == 403
    r = client.post(f"/api/legami/persone/{per['id']}/png", headers=master)
    assert r.status_code == 201 and r.json()["nome"] == "la guardia zoppa"
    assert client.post(f"/api/legami/persone/{per['id']}/png", headers=master).status_code == 409
    m = client.get("/api/legami", headers=master).json()
    assert m["legami"][0]["a"] == r.json()["key"] and m["da_collegare"] == []
    # per il giocatore non cambia nulla
    assert client.get(f"/api/legami?char_id={a}", headers=p1).json()["legami"][0]["a"] == per["key"]


def test_disposizione_salvata_per_utente(client, master, p1, p2, mondo):
    a, b = mondo["a"], mondo["b"]
    pos = {f"pg:{a}": {"x": 10.123, "y": -5}, f"pg:{b}": {"x": 200, "y": 40}}
    assert client.put("/api/legami/disposizione", json={"vista": f"pg:{a}", "pos": pos}, headers=p1).status_code == 204
    v = client.get(f"/api/legami?char_id={a}", headers=p1).json()
    assert v["chiave_disposizione"] == f"pg:{a}" and v["disposizione"][f"pg:{a}"] == {"x": 10.1, "y": -5}
    # il Master ha la sua, separata
    assert client.get("/api/legami", headers=master).json()["disposizione"] == {}
    assert client.get(f"/api/legami?come={a}", headers=master).json()["chiave_disposizione"] == f"come:{a}"
    # niente viste altrui, chiavi strane o numeri infiniti
    assert client.put("/api/legami/disposizione", json={"vista": f"pg:{b}", "pos": {}}, headers=p1).status_code == 404
    assert client.put("/api/legami/disposizione", json={"vista": "master", "pos": {}}, headers=p1).status_code == 403
    assert client.put("/api/legami/disposizione", json={"vista": "../x", "pos": {}}, headers=p1).status_code == 422
    for bad in ({"pg:1 or 1": {"x": 1, "y": 1}}, {f"pg:{a}": {"x": 1}}, {f"pg:{a}": {"x": 1e300 * 10, "y": 0}}):
        assert client.put("/api/legami/disposizione", json={"vista": f"pg:{a}", "pos": bad}, headers=p1).status_code == 422
    # vuota = rimetti in ordine
    assert client.put("/api/legami/disposizione", json={"vista": f"pg:{a}", "pos": {}}, headers=p1).status_code == 204
    assert client.get(f"/api/legami?char_id={a}", headers=p1).json()["disposizione"] == {}


def test_nodi_della_mappa_nel_diario(client, master, p1, mondo):
    a, n1, n2 = mondo["a"], mondo["n1"], mondo["n2"]
    _post(client, master, da=f"png:{n1}", a=f"pg:{a}", tipo_id=tipo_legame("debito"), visibilita="alcuni", visibile_a=[a])
    per = client.post("/api/legami/persone", json={"char_id": a, "nome": "il fabbro"}, headers=p1).json()
    att = client.get(f"/api/journal/attachables?char_id={a}", headers=p1).json()["png"]
    assert {x["ref"] for x in att} == {f"png:{n1}", per["key"]}
    body = {"title": "Al porto", "char_id": a, "attachments": [{"kind": "png", "ref": f"png:{n1}"}, {"kind": "png", "ref": per["key"]}]}
    r = client.post("/api/journal", json=body, headers=p1)
    assert r.status_code == 201, r.text
    assert [x["label"] for x in r.json()["attachments"]][1] == "il fabbro"
    # un PNG che il PG non conosce non si allega
    body["attachments"] = [{"kind": "png", "ref": f"png:{n2}"}]
    assert client.post("/api/journal", json=body, headers=p1).status_code == 422
    body["char_id"] = None
    body["attachments"] = [{"kind": "png", "ref": f"png:{n1}"}]
    assert client.post("/api/journal", json=body, headers=p1).status_code == 422
    # il Master allega qualunque PNG
    assert client.post("/api/journal", json={"title": "Note", "attachments": [{"kind": "png", "ref": f"png:{n2}"}]}, headers=master).status_code == 201


def test_gettoni_dei_png(client, master, p1, mondo):
    a, n1, n2 = mondo["a"], mondo["n1"], mondo["n2"]
    img = "data:image/png;base64,iVBORw0KGgo="
    from app.db import SessionLocal
    from app.models import Npc
    with SessionLocal() as db:
        for i in (n1, n2):
            db.get(Npc, i).scheda = {"ritratto": {"descrizione": "", "immagini": [
                {"id": "x", "src": "data:image/png;base64,AAAA", "principale": False}, {"id": "y", "src": img, "principale": True}]}}
        db.commit()
    _post(client, master, da=f"png:{n1}", a=f"pg:{a}", visibilita="alcuni", visibile_a=[a])
    _post(client, master, da=f"png:{n2}", a=f"pg:{a}", tipo_id=tipo_legame("paura"), visibilita="nessuno")
    m = {n["key"]: n for n in client.get("/api/legami", headers=master).json()["nodi"]}
    assert m[f"png:{n1}"]["gettone"] and m[f"png:{n1}"]["gettone"] == m[f"png:{n2}"]["gettone"]
    assert client.get(f"/api/legami/gettoni?keys=png:{n1},png:{n2}", headers=master).json() == {f"png:{n1}": img, f"png:{n2}": img}
    # il giocatore solo i PNG che conosce; niente gettoni senza personaggio o di PG altrui
    assert client.get(f"/api/legami/gettoni?keys=png:{n1},png:{n2},pg:{a},png:99999&char_id={a}", headers=p1).json() == {f"png:{n1}": img}
    assert client.get(f"/api/legami/gettoni?keys=png:{n1}", headers=p1).status_code == 422
    assert client.get(f"/api/legami/gettoni?keys=png:{n1}&char_id={mondo['b']}", headers=p1).status_code == 404
    # anteprima del Master: come la vede quel PG
    assert client.get(f"/api/legami/gettoni?keys=png:{n2}&come={a}", headers=master).json() == {}
    # immagine non valida: nessun gettone
    with SessionLocal() as db:
        db.get(Npc, n1).scheda = {"ritratto": {"immagini": [{"src": "javascript:alert(1)", "principale": True}]}}
        db.commit()
    assert client.get(f"/api/legami/gettoni?keys=png:{n1}", headers=master).json() == {}


def test_mentore(client, master, mondo):
    r = _post(client, master, da=f"pg:{mondo['a']}", a=f"pg:{mondo['b']}", tipo_id=tipo_legame("mentore"))
    assert r.status_code == 201 and r.json()["tipo_id"] == tipo_legame("mentore")
    assert {"id": tipo_legame("mentore"), "nome": "Mentore di", "tono": "positivo", "archiviata": False} in client.get("/api/legami", headers=master).json()["tipi"]


def test_organizzazioni_e_possedimenti_nella_mappa(client, master, p1, p2, mondo):
    """D496: un legame può avere per capo un'organizzazione (regni compresi) o un possedimento. Il giocatore li sceglie
    solo se li conosce da un legame che vede; un regno nascosto che non conosce resta «????»."""
    a, n1 = mondo["a"], mondo["n1"]
    regni = {r["nome"]: r for r in client.get("/api/regni", headers=master).json()}
    ab = regni["Abyssos"]["id"]
    pos = client.get("/api/regni/possedimenti", headers=master).json()[0]
    m = client.get("/api/legami", headers=master).json()
    scelte = {s["key"]: s for s in m["scelte"]}
    assert scelte[f"org:{ab}"]["tipo"] == "org" and scelte[f"org:{ab}"]["nome"] == "Abyssos"
    assert scelte[f"pos:{pos['id']}"]["tipo"] == "pos" and scelte[f"pos:{pos['id']}"]["nome"] == pos["nome"]
    # il giocatore non li conosce: non li sceglie, e non li usa
    v = client.get(f"/api/legami?char_id={a}", headers=p1).json()
    assert not [s for s in v["scelte"] if s["tipo"] in ("org", "pos")]
    assert _post(client, p1, char_id=a, da=f"pg:{a}", a=f"org:{ab}").status_code == 422
    # il Master lega un PNG al regno e il PG al possedimento, e glieli mostra
    assert _post(client, master, da=f"png:{n1}", a=f"org:{ab}", visibilita="alcuni", visibile_a=[a]).status_code == 201
    r = _post(client, master, da=f"pg:{a}", a=f"pos:{pos['id']}", tipo_id=tipo_legame("debito"), visibilita="alcuni", visibile_a=[a])
    assert r.status_code == 201, r.text
    v = client.get(f"/api/legami?char_id={a}", headers=p1).json()
    nodi = {x["key"]: x for x in v["nodi"]}
    assert nodi[f"org:{ab}"]["nome"] == "Abyssos" and nodi[f"pos:{pos['id']}"]["nome"] == pos["nome"]
    assert {s["key"] for s in v["scelte"]} >= {f"org:{ab}", f"pos:{pos['id']}"}
    assert _post(client, p1, char_id=a, da=f"pg:{a}", a=f"org:{ab}", tipo_id=tipo_legame("ostilita")).status_code == 201
    # nascosto: per chi non ne è parte né lo ha visto è «????»
    assert client.patch("/api/regni/in-blocco", json={"ids": [ab], "campi": {"accesso": "nascosto"}}, headers=master).status_code == 200
    v = client.get(f"/api/legami?char_id={a}", headers=p1).json()
    nodo = next(x for x in v["nodi"] if x["key"] == f"org:{ab}")
    assert nodo["nome"] == "????" and nodo["sotto"] == "" and "Abyssos" not in str(v)
    assert next(x for x in client.get("/api/legami", headers=master).json()["nodi"] if x["key"] == f"org:{ab}")["nome"] == "Abyssos"
    # togliere il possedimento toglie i suoi legami
    assert client.delete(f"/api/regni/possedimenti/{pos['id']}", headers=master).status_code in (200, 204)
    m = client.get("/api/legami", headers=master).json()
    assert not [l for l in m["legami"] if f"pos:{pos['id']}" in (l["da"], l["a"])]
