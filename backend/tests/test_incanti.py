"""Richieste di incantesimo e di miracolo: il giocatore compone con il wizard della Forgia, e la bozza diventa una
richiesta di decisione (D6, D13, D16)."""
import copy

import pytest

from test_ki import char_id

T = "/api/tickets"
I = "/api/tickets/incanti"

MECH = {"v": 1, "effetti": [{"azione": {"op": "danno"}, "formula": {"base": "incantesimo", "tipo": "Vis"}}]}


def spell(cid, **kw):
    return {"name": "Dardo di Forza", "effect": "Un proiettile di energia pura", "origin": "grimorio", "mech": copy.deepcopy(MECH),
            "spheres": [{"s": "Vis", "role": "forma", "trav": False}], "combo": False, "level": 1, "meta": [],
            "env": {"zone": "", "ley": 0, "anti": False}, "risk": {"overcast": "auto", "protections": 0},
            "cost": None, "cd": None, "charId": cid, **kw}


def miracle(cid, **kw):
    return {"god": "luxor", "name": "Luce che Risana", "nature": "guarigione", "effect": "Chiude le ferite di un alleato",
            "level": 1, "potenzaA": 50, "potenzaB": 0.1, "cost": None, "cd": None, "vows": ["Non mentire sotto giuramento"],
            "customVows": "", "against": "indebolito", "againstNote": "", "charId": cid,
            "mech": {"v": 1, "effetti": [{"bersaglio": {"lato": "alleato", "forma": "singolo"}, "azione": {"op": "cura"},
                                          "formula": {"base": "potenza", "pct": 100}}]}, **kw}


def send(client, h, kind, draft, note=""):
    return client.post(I, json={"kind": kind, "draft": draft, "note": note}, headers=h)


def skills(client, h, cid):
    """Le abilità del catalogo che il PG conosce (passo 7b): un incantesimo approvato arriva qui, non sulla scheda."""
    return [s["nome"] for s in client.get(f"/api/characters/{cid}", headers=h).json()["abilita"]]


def test_player_meta_and_preview_see_only_own_characters(client, p1, p2):
    kid = char_id(client, p1, "Kelvin")
    m = client.get(f"{I}/meta", headers=p1).json()
    assert [c["name"] for c in m["characters"]] == ["Kelvin"] and "cleric" not in m["characters"][0]  # nessun blocco per classe (D16)
    assert set(m["steps"]) == {"spells", "miracles"} and m["spell_origins"] and m["gods"] and m["mech"]
    assert m["library_skills"] == [] and m["known_titles"] == []
    pv = client.post(f"{I}/preview", json={"kind": "spells", "draft": spell(kid)}, headers=p1).json()
    assert pv["first_bad"] == -1 and pv["computed"]["char"]["name"] == "Kelvin" and pv["computed"]["cost"] == 20
    # un PG altrui non entra nel contesto: l'anteprima non ne rivela i dati
    eric = char_id(client, p2, "Eric")
    pv = client.post(f"{I}/preview", json={"kind": "spells", "draft": spell(eric)}, headers=p1).json()
    assert pv["computed"]["char"] is None
    # il giocatore non può assegnare né forzare: i campi vengono ignorati
    pv = client.post(f"{I}/preview", json={"kind": "spells", "draft": spell(kid, assign=True, force=True,
                     spheres=[{"s": "Vis", "role": "forma", "trav": False}, {"s": "Ignis", "role": "sostanza", "trav": False}])},
                     headers=p1).json()
    assert pv["first_bad"] == -1  # sfere mancanti: non bloccano l'invio, le valuta il Master
    assert client.get(f"{I}/meta").status_code == 401


def decidi(client, h, tid, esito, **corpo):
    return client.post(f"{T}/{tid}/decisione", json={"esito": esito, **corpo}, headers=h)


def test_a_spell_proposal_is_a_decision_request_accepted_only_by_its_route(client, p1, p2, master):
    """D6, D13: la proposta di un incantesimo è una richiesta di decisione `incantesimo`, nel canale unico, con l'esito
    strutturato; finché non è accettata l'incantesimo non esiste."""
    kid = char_id(client, p1, "Kelvin")
    # bozza incompleta: errore del passo
    r = send(client, p1, "spells", spell(kid, mech=None))
    assert r.status_code == 422 and "Passo 2" in r.json()["detail"]
    # PG altrui
    assert send(client, p1, "spells", spell(char_id(client, p2, "Eric"))).status_code == 404
    assert send(client, p1, "spells", spell("")).status_code == 422
    r = send(client, p1, "spells", spell(kid), note="Lo uso contro i golem")
    assert r.status_code == 201, r.text
    t = r.json()
    assert (t["kind"], t["decisione_tipo"], t["autore_tipo"]) == ("decisione", "incantesimo", "giocatore")
    assert t["title"] == "Incantesimo: Dardo di Forza (Kelvin)" and t["char_name"] == "Kelvin"
    assert "Lo uso contro i golem" in t["body"] and t["meta"] is None
    c = t["contenuto"]
    # ogni riferimento è un id: la sfera e il PG
    assert c["pg_id"] == kid and isinstance(c["sfere"][0]["sfera_id"], int) and c["forgia"]["costo"] == 20
    assert client.get(f"{T}/summary", headers=master).json()["count"] == 1
    # il contesto con i nomi accanto agli id, per chi decide e per chi l'ha scritta
    ctx = client.get(f"/api/richieste-abilita/{t['id']}/contesto", headers=p1).json()
    assert ["Sfere", "Vis (forma)"] in ctx["righe"] and ctx["avviso"] == ""
    # «Risolvi» non vale: l'unica via è la decisione, e la prende solo il Master
    assert client.patch(f"{T}/{t['id']}", json={"status": "risolta", "answer": "ok"}, headers=master).status_code == 422
    assert decidi(client, p1, t["id"], "accettata").status_code == 403
    assert client.post(f"{I}/{t['id']}/approva", json={}, headers=master).status_code in (404, 405)  # la rotta di prima non c'è più
    assert "Dardo di Forza" not in skills(client, master, kid)
    r = decidi(client, master, t["id"], "accettata")
    assert r.status_code == 200, r.text
    done = r.json()
    assert done["status"] == "risolta" and done["esito"]["esito"] == "accettata"
    ris = done["esito"]["risultato"]
    assert ris["definizione_creata"] is True and ris["pg_id"] == kid and ris["voce_forgia_id"]
    sk = next(s for s in client.get(f"/api/characters/{kid}", headers=master).json()["abilita"] if s["nome"] == "Dardo di Forza")
    assert (sk["tipo"], sk["sfere"], sk["grado"], sk["pct"]) == ("incantesimo", ["Vis"], 1, 1)
    lib = client.get("/api/forge/library?kind=spells", headers=master).json()
    assert [e["name"] for e in lib] == ["Dardo di Forza"] and lib[0]["assigned_to"] == kid
    assert client.get(T, headers=p1).json()["items"][0]["unread"] is True
    assert decidi(client, master, t["id"], "accettata").status_code == 409
    # stesso nome già nel grimorio: non si propone di nuovo
    r = send(client, p1, "spells", spell(kid))
    assert r.status_code == 422 and "conosce già" in r.json()["detail"]


def test_the_master_accepts_a_spell_modified_or_rejects_it(client, p1, master):
    """D13, D16: accettata con modifiche si esegue il contenuto finale; rifiutata, non nasce nulla. Un incantesimo che
    il catalogo ha già con quel nome e la stessa idea vale quello (D1, D405)."""
    kid = char_id(client, p1, "Kelvin")
    two = spell(kid, name="Fiamma di Forza",
                spheres=[{"s": "Vis", "role": "forma", "trav": False}, {"s": "Ignis", "role": "sostanza", "trav": False}])
    t = send(client, p1, "spells", two).json()
    finale = {**t["contenuto"], "nome": "Fiamma Minore", "descrizione": "Più debole"}
    r = decidi(client, master, t["id"], "accettata_modificata", contenuto=finale, motivazione="Va bene, ma più debole.")
    assert r.status_code == 200, r.text
    assert r.json()["esito"]["contenuto"]["nome"] == "Fiamma Minore" and t["contenuto"]["nome"] == "Fiamma di Forza"
    sk = next(s for s in client.get(f"/api/characters/{kid}", headers=master).json()["abilita"] if s["nome"] == "Fiamma Minore")
    assert (sk["tipo"], sk["sfere"]) == ("incantesimo", ["Ignis", "Vis"])
    # rifiutata: nulla cambia
    t = send(client, p1, "spells", spell(kid, name="Dardo Minore")).json()
    assert decidi(client, master, t["id"], "rifiutata", motivazione="Troppo forte per ora.").json()["status"] == "respinta"
    assert "Dardo Minore" not in skills(client, master, kid)
    # il Master propone per un altro PG lo stesso incantesimo (stesse sfere, stessa meccanica): accettando, vale la
    # definizione che c'è già (D1; con sfere o meccanica diverse sarebbe una variante collegata, D405)
    eric = char_id(client, master, "Eric")
    t = send(client, master, "spells", spell(eric, name="Fiamma Minore", spheres=two["spheres"])).json()
    assert t["autore_tipo"] == "master"
    ris = decidi(client, master, t["id"], "accettata").json()["esito"]["risultato"]
    assert ris["definizione_creata"] is False and ris["abilita_id"] == sk["abilita_id"]


def test_miracle_request(client, p1, master):
    kid = char_id(client, p1, "Kelvin")
    t = send(client, p1, "miracles", miracle(kid)).json()
    # D16: il wizard del giocatore produce una richiesta di decisione `miracolo`, non una richiesta «incanto»
    assert t["title"] == "Miracolo: Luce che Risana (Kelvin)" and (t["kind"], t["decisione_tipo"]) == ("decisione", "miracolo")
    assert t["meta"] is None and t["contenuto"]["pg_id"] == kid and t["contenuto"]["potenza_a"] == 50
    # non si approva dalla via degli incantesimi: l'unica via è la decisione
    assert client.post(f"{I}/{t['id']}/approva", json={}, headers=master).status_code in (404, 405)
    assert skills(client, master, kid) == []
    r = client.post(f"/api/tickets/{t['id']}/decisione", json={"esito": "accettata"}, headers=master)
    assert r.status_code == 200, r.text
    sk = client.get(f"/api/characters/{kid}", headers=master).json()["abilita"][-1]
    assert sk["nome"] == "Luce che Risana" and sk["tipo"] == "miracolo" and sk["dio"] == "Luxor" and sk["potenza"]["valore"] == 50


def test_request_limits_shared_with_tickets(client, p1, monkeypatch):
    from app import config
    monkeypatch.setattr(config, "TICKET_MAX_ACTIVE", 1)
    kid = char_id(client, p1, "Kelvin")
    assert send(client, p1, "spells", spell(kid)).status_code == 201
    assert send(client, p1, "spells", spell(kid, name="Altro Dardo")).status_code == 429


# I PG di esempio senza i titoli del seed: i loro bonus sono passive concesse (D82), e qui si contano le abilità.
pytestmark = pytest.mark.usefixtures("senza_esempi")


def test_changing_the_cast_level_on_acceptance_redoes_cost_cooldown_and_backlash(client, p1, master):
    """Prova «Magia» e «Crescita», B1: il Master accetta con modifiche cambiando il livello di lancio; costo Mana,
    ricarica, tempo di lancio e stima del backlash si rifanno dal livello deciso (le funzioni della Forgia), salvo il
    costo o la ricarica che il Master ha cambiato lui."""
    kid = char_id(client, p1, "Kelvin")
    t = send(client, p1, "spells", spell(kid, name="Corrente Guida")).json()
    c0 = t["contenuto"]
    assert (c0["livello_lancio"], c0["forgia"]["costo"], c0["forgia"]["ricarica"]) == (1, 20, 1)
    r = decidi(client, master, t["id"], "accettata_modificata", contenuto={**c0, "livello_lancio": 3})
    assert r.status_code == 200, r.text
    fin = r.json()["esito"]["contenuto"]
    # 10 × 3 × 4 = 120 MP, ricarica ⌈3/2⌉ = 2, la stima rifatta al livello 3
    assert (fin["forgia"]["costo"], fin["forgia"]["ricarica"], fin["forgia"]["turni"]) == (120, 2, 1)
    assert fin["forgia"]["backlash"]["gravita"] != c0["forgia"]["backlash"]["gravita"]
    sk = next(s for s in client.get(f"/api/characters/{kid}", headers=master).json()["abilita"]
              if s["nome"] == "Corrente Guida")
    assert sk["livello_lancio"] == 3 and [k["valore"] for k in sk["mech"]["costi"]] == [120]
    assert sk["mech"]["cooldown"]["valore"] == 2
    lib = next(e for e in client.get("/api/forge/library?kind=spells", headers=master).json() if e["name"] == "Corrente Guida")
    assert "120 MP" in lib["summary"] or lib.get("cost") == 120, lib
    # il costo scritto dal Master vince; la ricarica, che non ha toccato, si rifà
    t = send(client, p1, "spells", spell(kid, name="Marea Lenta")).json()
    c0 = t["contenuto"]
    mech = copy.deepcopy(c0["mech"])
    mech["costi"][0]["valore"] = 50
    fin = decidi(client, master, t["id"], "accettata_modificata",
                 contenuto={**c0, "livello_lancio": 5, "mech": mech}).json()["esito"]["contenuto"]
    assert (fin["forgia"]["costo"], fin["forgia"]["ricarica"]) == (50, 3)
    assert fin["mech"]["costi"][0]["valore"] == 50 and fin["mech"]["cooldown"]["valore"] == 3
    # accettata senza modifiche: i numeri restano quelli della proposta
    t = send(client, p1, "spells", spell(kid, name="Goccia")).json()
    assert decidi(client, master, t["id"], "accettata").json()["esito"]["contenuto"] is None
