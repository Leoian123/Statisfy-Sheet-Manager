"""D558 (domanda 12 del tavolo di gruppo): il programma propone al Master di chiudere quando le condizioni di un
finale sono fatte (non chiude da solo), e la chiusura ritira le offerte rimaste aperte."""
from test_missioni import (ERIC, KELVIN, M, _ok, apri, avvisi, chiudi, crea, dettaglio, finale, obiettivo, part,
                           spunta)


def _pronti(client, master, pid) -> list[dict]:
    return [a for a in avvisi(client, master) if a["tipo"] == "finale_pronto" and a["partecipazione_id"] == pid]


def test_d558_le_condizioni_fatte_propongono_la_chiusura(client, master):
    m = crea(client, master, titolo="Il pozzo")
    o = obiettivo(client, master, missione_id=m["id"], testo="Scendi nel pozzo")["obiettivo_id"]
    finale(client, master, missione_id=m["id"], titolo="Il fondo", condizioni=[o])
    d = apri(client, master, m["id"])
    pid = d["partecipazione_id"]
    assert _pronti(client, master, pid) == []
    spunta(client, master, part(d, pid)["obiettivi"][0]["id"])
    p = part(dettaglio(client, master, m["id"]), pid)
    (a,) = _pronti(client, master, pid)
    assert a["finale_id"] == p["finali"][0]["id"] and "Il fondo" in a["testo"] and p["stato"] == "aperta"
    chiudi(client, master, pid, p["finali"][0]["id"])
    assert _pronti(client, master, pid) == []


def test_d558_chiudere_ritira_le_offerte_aperte(client, master, p1, p2):
    m = crea(client, master, titolo="La lettera")
    o = obiettivo(client, master, missione_id=m["id"], testo="Consegna la lettera")["obiettivo_id"]
    finale(client, master, missione_id=m["id"], titolo="Consegnata", condizioni=[o])
    d = apri(client, master, m["id"])
    pid = d["partecipazione_id"]
    off = _ok(client.post(f"{M}/partecipazioni/{pid}/condividi", json={"da_pg_id": KELVIN, "a_pg_id": ERIC},
                          headers=p1), 201)
    spunta(client, master, part(d, pid)["obiettivi"][0]["id"])
    p = part(dettaglio(client, master, m["id"]), pid)
    esito = chiudi(client, master, pid, p["finali"][0]["id"])
    assert [(x["id"], x["stato"]) for x in _ok(client.get(f"{M}/offerte", headers=p2))["offerte"]] == [
        (off["id"], "ritirata")]
    _ok(client.post(f"{M}/offerte/{off['id']}", json={"esito": "accetta"}, headers=p2), 409)
    assert any("Ritirate le offerte" in n for n in esito["note"])


def test_d558_chiudere_ritira_anche_l_offerta_che_porta_la_missione(client, master, p1):
    """D500: la missione può stare dentro un'offerta con oggetti; a chi non l'ha chiusa resta."""
    m = crea(client, master, titolo="Il mulino")
    finale(client, master, missione_id=m["id"], titolo="Fatto")
    d = apri(client, master, m["id"])  # per Kelvin
    pid = d["partecipazione_id"]
    npc = _ok(client.get("/api/npcs", headers=master))[0]["id"]

    def offri(pg, **altro):
        return _ok(client.post("/api/offerte", headers=master, json={
            "da": {"tipo": "npc", "id": npc}, "a": {"tipo": "pg", "id": pg}, "missione_id": m["id"], **altro}), 201)["id"]
    sua, altrui = offri(KELVIN), offri(ERIC)
    esito = chiudi(client, master, pid, part(dettaglio(client, master, m["id"]), pid)["finali"][0]["id"])
    stati = {x["id"]: x["stato"] for x in _ok(client.get("/api/offerte", headers=master))}
    assert stati[sua] == "ritirata" and stati[altrui] == "aperta"
    assert any("Ritirate le offerte" in n for n in esito["note"])
    _ok(client.post(f"/api/offerte/{sua}", json={"esito": "accetta"}, headers=p1), 422)


def test_d558_il_giocatore_dice_fatto_un_passo_e_il_master_lo_spunta(client, master, p1, p2):
    m = crea(client, master, titolo="Il faro")
    obiettivo(client, master, missione_id=m["id"], testo="Accendi il faro")
    d = apri(client, master, m["id"])  # per Kelvin, il PG di giocatore1
    pid = d["partecipazione_id"]
    oid = part(d, pid)["obiettivi"][0]["id"]
    # un altro giocatore non lo vede; il suo
    _ok(client.post(f"{M}/obiettivi/{oid}/fatto", json={"pg_id": ERIC}, headers=p2), 404)
    tk = _ok(client.post(f"{M}/obiettivi/{oid}/fatto", json={"pg_id": KELVIN, "nota": "Ho acceso la lanterna"},
                         headers=p1), 201)
    assert tk["decisione_tipo"] == "passo_missione" and "Accendi il faro" in tk["title"]
    assert part(dettaglio(client, master, m["id"]), pid)["obiettivi"][0]["spuntato"] is False  # decide il Master
    _ok(client.post(f"/api/tickets/{tk['id']}/decisione", json={"esito": "accettata"}, headers=master))
    assert part(dettaglio(client, master, m["id"]), pid)["obiettivi"][0]["spuntato"] is True
    _ok(client.post(f"{M}/obiettivi/{oid}/fatto", json={"pg_id": KELVIN}, headers=p1), 409)  # già fatto
