"""Le missioni (D244–D255, app/missioni.py, revisione 0060).
- D244: una definizione con allegati per id, obiettivi e finali modello copiati in ogni partecipazione; due limiti.
- D245: obiettivi aggiunti in corso d'opera, a conteggio, segreti finché il Master non li rivela.
- D246: scrive solo il Master; il committente di un finale è un PG, un PNG, il Mondo o nessuno.
- D247: più finali, ognuno con le sue condizioni; il fallimento è un finale; un finale propone la missione successiva.
- D248: la scadenza è di un finale, un'ora dell'orologio della campagna (D261); scaduto si chiude solo lui; gli avvisi.
I test riscritti al passo 1b (D256–D267) lo dicono nel loro testo; le decisioni nuove sono in test_missioni_1b.py.
- D249: il committente morto è un avviso; il Master lo fa ereditare.
- D250: chi conosce, con la regola di partenza e le eccezioni; al giocatore non arriva ciò che non conosce.
- D251: capogruppo, istantanea dei membri, chi incassa se il party è cambiato.
- D252: alla chiusura il Master registra le ricompense vere; il programma il resoconto.
- D253: il punto di estensione (chi detiene una missione aperta).
- D254: il giocatore propone con una richiesta, il Master accetta.
- D255: il diario allega una missione per id.
- La revisione 0060: avanti e indietro, le quest si perdono senza conversione (D59).
Al passo 3 (D275: la rarità è necessaria) `crea` manda la rarità «comune» se il test non ne dice una, e la proposta di
D254 porta la sua; il rifiuto senza rarità è in test_missioni_3.py."""
import logging

from alembic import command
from alembic.migration import MigrationContext
from alembic.operations import Operations
from alembic.script import ScriptDirectory
import pytest
from sqlalchemy import MetaData, Table, inspect, select, update

from app import config, missioni
from app.tempo import ORA_DI_PARTENZA as T0
from app.db import SessionLocal, engine
from app.models import Missione, Npc
from conftest import id_gruppo, login
from migrations.runner import _config, prepara, verifica

M = "/api/missioni"
KELVIN, ERIC = 1, 2


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def crea(client, h, atteso=201, **kw) -> dict:
    # D275: una missione nasce con la sua rarità
    return _ok(client.post(M, json={"titolo": "Prova", "rarita": "comune", **kw}, headers=h), atteso)


def apri(client, h, mid, tipo="pg", tid=KELVIN, atteso=201, **kw) -> dict:
    return _ok(client.post(f"{M}/{mid}/partecipazioni", json={"titolare": {"tipo": tipo, "id": tid}, **kw}, headers=h),
               atteso)


def obiettivo(client, h, atteso=201, **kw) -> dict:
    return _ok(client.post(f"{M}/obiettivi", json=kw, headers=h), atteso)


def finale(client, h, atteso=201, **kw) -> dict:
    return _ok(client.post(f"{M}/finali", json=kw, headers=h), atteso)


def spunta(client, h, oid, **kw) -> dict:
    return _ok(client.patch(f"{M}/obiettivi/{oid}", json={"spuntato": True, **kw}, headers=h))


def chiudi(client, h, pid, fid, atteso=200, **kw) -> dict:
    return _ok(client.post(f"{M}/partecipazioni/{pid}/chiudi", json={"finale_id": fid, **kw}, headers=h), atteso)


def part(m: dict, pid: int) -> dict:
    return next(p for p in m["partecipazioni"] if p["id"] == pid)


def dettaglio(client, h, mid, atteso=200) -> dict:
    return _ok(client.get(f"{M}/{mid}", headers=h), atteso)


def passa(client, master, secondi, char_ids=(KELVIN,)) -> None:
    ctx = client.get("/api/tempo/contesti", headers=master).json()["contesti"][0]["id"]
    _ok(client.post("/api/tempo/avanza", json={"char_ids": list(char_ids), "secondi": secondi, "contesto_id": ctx},
                    headers=master))


def avvisi(client, master) -> list[dict]:
    return _ok(client.get(f"{M}/avvisi", headers=master))["avvisi"]


def per_titolo(client, h, titolo) -> dict:
    return next(m for m in _ok(client.get(M, headers=h))["missioni"] if m["titolo"] == titolo)


# ---------------------------------------------------------------- D244

def test_d244_definizione_e_partecipazione_copia_del_modello(client, master):
    voce = client.get("/api/catalogo/oggetti", headers=master).json()
    vid = (voce[0] if isinstance(voce, list) else voce["oggetti"][0])["id"]
    m = crea(client, master, titolo="  Le  pelli  ", rarita="non_comune", livello_consigliato=20,
             descrizione="Venti pelli per i conciatori.", origine={"tipo": "npc", "id": 1},
             allegati=[{"tipo": "npc", "id": 1, "nota": "chi paga"}, {"tipo": "voce", "id": vid},
                       {"tipo": "pg", "id": ERIC}, {"tipo": "npc", "id": 1}])
    assert (m["titolo"], m["rarita"], m["rarita_nome"], m["livello_consigliato"]) == ("Le pelli", "non_comune",
                                                                                      "Non comune", 20)
    assert m["origine"]["tipo"] == "npc" and m["origine"]["nome"] == "Marta la Locandiera"
    assert [(a["tipo"], a["id"], a["nota"]) for a in m["allegati"]] == [("npc", 1, "chi paga"), ("voce", vid, ""),
                                                                      ("pg", ERIC, "")]  # senza doppioni
    assert crea(client, master, allegati=[{"tipo": "npc", "id": 999}], atteso=422)
    assert crea(client, master, rarita="leggendarissimo", atteso=422)
    o = obiettivo(client, master, missione_id=m["id"], testo="Pelli", conteggio_totale=20)["obiettivo_id"]
    f = finale(client, master, missione_id=m["id"], titolo="Consegnate", condizioni=[o], scadenza_s=600,
               ricompense=[{"testo": "120 Corone", "rarita": "comune"}])["finale_id"]
    # due titolari: ognuno ha la sua copia, con il suo id
    p1 = apri(client, master, m["id"])["partecipazione_id"]
    d = apri(client, master, m["id"], tipo="gruppo", tid=id_gruppo())
    p2 = d["partecipazione_id"]
    a, b = part(d, p1), part(d, p2)
    assert a["obiettivi"][0]["id"] != o and a["obiettivi"][0]["id"] != b["obiettivi"][0]["id"]
    assert a["finali"][0]["condizioni"] == [a["obiettivi"][0]["id"]] and a["finali"][0]["secondi_rimasti"] == 600
    assert a["finali"][0]["ricompense"][0]["testo"] == "120 Corone" and a["finali"][0]["id"] != f
    # spuntare la copia non tocca il modello né l'altra copia
    spunta(client, master, a["obiettivi"][0]["id"])
    d = dettaglio(client, master, m["id"])
    assert d["obiettivi"][0]["spuntato"] is False and part(d, p2)["obiettivi"][0]["spuntato"] is False
    assert part(d, p1)["obiettivi"][0]["spuntato"] is True
    # le quest scritte sulla scheda non ci sono più (D59, revisione 0060)
    r = client.patch(f"/api/characters/{KELVIN}", json={"quests": []}, headers=master)
    assert r.status_code == 422 and "«quests» non esiste più" in r.json()["detail"]
    assert "quests" not in client.get(f"/api/characters/{KELVIN}", headers=master).json()


def test_d244_i_due_limiti(client, master):
    m = crea(client, master, titolo="Chiamata alle armi", max_per_titolare=1)
    apri(client, master, m["id"])
    assert "massimo per lo stesso titolare" in apri(client, master, m["id"], atteso=409)["detail"]
    apri(client, master, m["id"], tid=ERIC)  # un altro titolare sì
    # la taglia: una sola chiusura che non è un fallimento
    t = crea(client, master, titolo="Taglia", max_chiusure=1)
    finale(client, master, missione_id=t["id"], titolo="Preso")
    finale(client, master, missione_id=t["id"], titolo="Sfuggito", fallimento=True)
    d = apri(client, master, t["id"])
    pk = d["partecipazione_id"]
    pe = apri(client, master, t["id"], tid=ERIC)["partecipazione_id"]
    d = dettaglio(client, master, t["id"])
    preso = lambda pid: next(f["id"] for f in part(d, pid)["finali"] if f["titolo"] == "Preso")  # noqa: E731
    sfuggito = lambda pid: next(f["id"] for f in part(d, pid)["finali"] if f["fallimento"])  # noqa: E731
    chiudi(client, master, pk, preso(pk))
    assert "già stata chiusa 1 volte" in chiudi(client, master, pe, preso(pe), atteso=409)["detail"]
    chiudi(client, master, pe, sfuggito(pe))  # il fallimento non conta
    assert dettaglio(client, master, t["id"])["chiusure"] == 1
    apri(client, master, t["id"], tipo="gruppo", tid=id_gruppo(), atteso=409)  # chiusa: nessuno la prende più


# ---------------------------------------------------------------- D245

def test_d245_obiettivi_in_corso_d_opera_conteggio_e_segreto(client, master, p1):
    m = crea(client, master, titolo="Il nido")
    pid = apri(client, master, m["id"])["partecipazione_id"]
    o = obiettivo(client, master, partecipazione_id=pid, testo="Uova", conteggio_totale=3)["obiettivo_id"]
    s = obiettivo(client, master, partecipazione_id=pid, testo="Il traditore", segreto=True)["obiettivo_id"]
    vista = lambda: part(dettaglio(client, p1, m["id"]), pid)["obiettivi"]  # noqa: E731
    assert [x["id"] for x in vista()] == [o]  # il segreto non arriva affatto
    _ok(client.patch(f"{M}/obiettivi/{o}", json={"conteggio": 2}, headers=master))
    assert vista()[0]["conteggio"] == 2 and vista()[0]["spuntato"] is False
    # D258 (passo 1b): «3 di 3» spunta l'obiettivo (prima del passo 1b non lo spuntava)
    _ok(client.patch(f"{M}/obiettivi/{o}", json={"conteggio": 3}, headers=master))
    assert vista()[0]["conteggio"] == 3 and vista()[0]["spuntato"] is True
    _ok(client.patch(f"{M}/obiettivi/{s}", json={"rivelato": True}, headers=master))
    v = vista()
    assert [x["id"] for x in v] == [o, s] and v[1]["segreto"] and v[1]["rivelato"]


# ---------------------------------------------------------------- D246

def test_d246_scrive_il_master_il_committente_giudica(client, master, p1):
    m = crea(client, master, titolo="Scorta")
    assert client.post(M, json={"titolo": "x"}, headers=p1).status_code == 403
    assert client.patch(f"{M}/{m['id']}", json={"titolo": "x"}, headers=p1).status_code == 403
    for c, atteso in (({"tipo": "npc", "id": 2}, ("npc", "Capitano Orsino")), ({"tipo": "pg", "id": ERIC}, ("pg", "Eric")),
                      ({"tipo": "mondo"}, ("mondo", "il Mondo")), (None, ("nessuno", ""))):
        f = finale(client, master, missione_id=m["id"], titolo="F", committente=c)
        x = next(y for y in f["finali"] if y["id"] == f["finale_id"])["committente"]
        assert (x["tipo"], x["nome"]) == atteso
    finale(client, master, missione_id=m["id"], titolo="F", committente={"tipo": "npc", "id": 999}, atteso=422)


# ---------------------------------------------------------------- D247

def test_d247_finali_condizioni_fallimento_e_catena(client, master):
    dopo = crea(client, master, titolo="Il ritorno")
    m = crea(client, master, titolo="L'andata")
    a = obiettivo(client, master, missione_id=m["id"], testo="Arriva")["obiettivo_id"]
    b = obiettivo(client, master, missione_id=m["id"], testo="Parla")["obiettivo_id"]
    finale(client, master, missione_id=m["id"], titolo="Pace", condizioni=[a, b], apre_missione_id=dopo["id"])
    finale(client, master, missione_id=m["id"], titolo="Guerra", condizioni=[a])
    finale(client, master, missione_id=m["id"], titolo="Fuga", fallimento=True)
    altra = crea(client, master, titolo="Altro")
    oa = obiettivo(client, master, missione_id=altra["id"], testo="X")["obiettivo_id"]
    finale(client, master, missione_id=m["id"], titolo="Storto", condizioni=[oa], atteso=422)  # di un'altra missione
    d = apri(client, master, m["id"])
    pid = d["partecipazione_id"]
    p = part(d, pid)
    fin = {f["titolo"]: f for f in p["finali"]}
    obs = {o["testo"]: o["id"] for o in p["obiettivi"]}
    assert not fin["Pace"]["pronto"] and fin["Fuga"]["pronto"]
    r = chiudi(client, master, pid, fin["Pace"]["id"], atteso=409)
    assert "«Arriva»" in r["detail"] and "«Parla»" in r["detail"]
    spunta(client, master, obs["Arriva"])
    spunta(client, master, obs["Parla"])
    r = chiudi(client, master, pid, fin["Pace"]["id"])
    p = part(r, pid)
    assert p["stato"] == "chiusa" and p["finale_raggiunto"]["titolo"] == "Pace"
    # D259 (passo 1b): la successiva non si apre da sola, è proposta al Master (vedi test_missioni_1b)
    assert r["successiva"] == {"id": dopo["id"], "titolo": "Il ritorno"} and "Il ritorno" in r["note"][-1]
    assert dettaglio(client, master, dopo["id"])["partecipazioni"] == []
    chiudi(client, master, pid, fin["Guerra"]["id"], atteso=409)  # già chiusa
    obiettivo(client, master, partecipazione_id=pid, testo="tardi", atteso=409)
    # il fallimento è un finale come gli altri
    pid2 = apri(client, master, m["id"], tid=ERIC)["partecipazione_id"]
    f2 = next(f for f in part(dettaglio(client, master, m["id"]), pid2)["finali"] if f["titolo"] == "Fuga")
    assert part(chiudi(client, master, pid2, f2["id"]), pid2)["finale_raggiunto"]["fallimento"] is True


# ---------------------------------------------------------------- D248

def test_d248_il_tempo_e_di_un_finale_sull_orologio_della_campagna(client, master):
    """D248 con D261 (passo 1b): la scadenza è un'ora dell'orologio della campagna, uguale per tutti; prima scalava
    con il tempo dei titolari, una volta per passaggio."""
    m = crea(client, master, titolo="Corsa")
    finale(client, master, missione_id=m["id"], titolo="Presto", scadenza_s=100)
    finale(client, master, missione_id=m["id"], titolo="Tardi", scadenza_s=1000)
    pid = apri(client, master, m["id"], tipo="gruppo", tid=id_gruppo())["partecipazione_id"]
    pk = apri(client, master, m["id"], tid=ERIC)["partecipazione_id"]
    # passano 60 secondi per tre membri del gruppo: l'orologio avanza di 60, una volta
    passa(client, master, 60, (KELVIN, 3, 4))
    p = part(dettaglio(client, master, m["id"]), pid)
    assert [f["secondi_rimasti"] for f in p["finali"]] == [40, 940] and p["secondi_trascorsi"] == 60
    assert [f["scade_a"] for f in p["finali"]] == [T0 + 100, T0 + 1000]  # D269: l'orologio parte dal giorno 100
    # anche per Eric: l'orologio è uno solo (D261)
    assert part(dettaglio(client, master, m["id"]), pk)["secondi_trascorsi"] == 60
    passa(client, master, 50)
    p = part(dettaglio(client, master, m["id"]), pid)
    assert [(f["stato"], f["secondi_rimasti"]) for f in p["finali"]] == [("scaduto", 0), ("aperto", 890)]
    assert p["stato"] == "aperta"  # niente fallisce da solo
    av = [a for a in avvisi(client, master) if a["partecipazione_id"] == pid]
    assert [(a["tipo"], a["evidente"]) for a in av] == [("finale_scaduto", False)]
    presto = p["finali"][0]["id"]
    chiudi(client, master, pid, presto, atteso=409)  # scaduto: non si raggiunge più
    _ok(client.patch(f"{M}/finali/{presto}", json={"scadenza_vista": True}, headers=master))
    passa(client, master, 900)
    av = [a for a in avvisi(client, master) if a["partecipazione_id"] == pid]
    assert [(a["tipo"], a["evidente"]) for a in av] == [("finale_scaduto", False), ("nessun_finale_aperto", True)]
    # il Master ridà tempo a un finale: torna aperto
    _ok(client.patch(f"{M}/finali/{presto}", json={"secondi_rimasti": 30}, headers=master))
    assert part(dettaglio(client, master, m["id"]), pid)["finali"][0]["stato"] == "aperto"


def test_d248_d261_la_scadenza_e_la_stessa_per_chiunque_faccia_passare_il_tempo(client, master):
    """Prima del passo 1b la scadenza di Eric scalava solo con il tempo di Eric (o del suo gruppo); con D261 l'orologio
    della campagna la muoveva per tutti. **D482** (rivede D261 per i PG): la scadenza di un PG si legge al suo presente:
    il tempo che il Master fa passare per Kelvin, fuori dal gruppo, non conta per Eric; il suo sì."""
    m = crea(client, master, titolo="Solo Eric")
    finale(client, master, missione_id=m["id"], titolo="F", scadenza_s=100)
    pid = apri(client, master, m["id"], tid=ERIC)["partecipazione_id"]
    with SessionLocal() as db:
        from app import gruppi
        from app.models import Character
        gruppi.togli(db, db.get(Character, KELVIN))
        db.commit()
    passa(client, master, 30)
    assert part(dettaglio(client, master, m["id"]), pid)["finali"][0]["secondi_rimasti"] == 100
    passa(client, master, 30, (ERIC,))
    assert part(dettaglio(client, master, m["id"]), pid)["finali"][0]["secondi_rimasti"] == 70


# ---------------------------------------------------------------- D249

def test_d249_il_committente_che_muore(client, master):
    m = crea(client, master, titolo="Per Orsino")
    finale(client, master, missione_id=m["id"], titolo="Fatto", committente={"tipo": "npc", "id": 2})
    pid = apri(client, master, m["id"])["partecipazione_id"]
    assert not [a for a in avvisi(client, master) if a["partecipazione_id"] == pid]
    with SessionLocal() as db:
        db.get(Npc, 2).scheda = {"stato": {"1": {"vivo": False}}}
        db.commit()
    av = [a for a in avvisi(client, master) if a["partecipazione_id"] == pid]
    assert [a["tipo"] for a in av] == ["committente_morto"] and "Capitano Orsino" in av[0]["testo"]
    fid = part(dettaglio(client, master, m["id"]), pid)["finali"][0]["id"]
    _ok(client.patch(f"{M}/finali/{fid}", json={"committente": {"tipo": "npc", "id": 3}}, headers=master))  # eredita
    assert not [a for a in avvisi(client, master) if a["partecipazione_id"] == pid]
    # un committente che non c'è più (eliminato) resta come nome, ed è un avviso
    with SessionLocal() as db:
        db.delete(db.get(Npc, 3))
        db.commit()
    av = [a for a in avvisi(client, master) if a["partecipazione_id"] == pid]
    assert [a["tipo"] for a in av] == ["committente_morto"] and "Fra' Teodoro" in av[0]["testo"]


# ---------------------------------------------------------------- D250

def test_d250_chi_conosce(client, master, p1, p2):
    p6 = login(client, "giocatore6")  # Dante
    # i dati di esempio: la taglia è pubblica, e Dante non la conosce; l'ambasceria è di Eric
    assert per_titolo(client, p1, "Taglia su Dante")
    assert all(m["titolo"] != "Taglia su Dante" for m in _ok(client.get(M, headers=p6))["missioni"])
    assert all(m["titolo"] != "Ambasceria a Qadesh" for m in _ok(client.get(M, headers=p1))["missioni"])
    m = crea(client, master, titolo="Segreta")
    dettaglio(client, p1, m["id"], atteso=404)  # di ciò che non conosce non sa nemmeno che esiste
    o = obiettivo(client, master, missione_id=m["id"], testo="Pubblico")["obiettivo_id"]
    pid = apri(client, master, m["id"])["partecipazione_id"]
    d = dettaglio(client, p1, m["id"])  # titolare: la conosce
    assert "conoscenza" not in d and "resoconto" not in part(d, pid)
    assert [x["testo"] for x in d["obiettivi"]] == ["Pubblico"]
    dettaglio(client, p2, m["id"], atteso=404)
    # le eccezioni: Eric la conosce senza esserne titolare, ma non la partecipazione di Kelvin
    _ok(client.put(f"{M}/conoscenza", json={"pg_id": ERIC, "missione_id": m["id"], "conosce": True}, headers=master))
    d = dettaglio(client, p2, m["id"])
    assert d["partecipazioni"] == [] and [x["id"] for x in d["obiettivi"]] == [o]
    # Kelvin non conosce un obiettivo della sua partecipazione (non segreto), poi torna la regola di partenza
    po = part(dettaglio(client, master, m["id"]), pid)["obiettivi"][0]["id"]
    _ok(client.put(f"{M}/conoscenza", json={"pg_id": KELVIN, "obiettivo_id": po, "conosce": False}, headers=master))
    assert part(dettaglio(client, p1, m["id"]), pid)["obiettivi"] == []
    assert len(dettaglio(client, master, m["id"])["conoscenza"]) == 2
    _ok(client.put(f"{M}/conoscenza", json={"pg_id": KELVIN, "obiettivo_id": po, "conosce": None}, headers=master))
    assert [x["id"] for x in part(dettaglio(client, p1, m["id"]), pid)["obiettivi"]] == [po]
    _ok(client.put(f"{M}/conoscenza", json={"pg_id": KELVIN, "missione_id": m["id"], "obiettivo_id": po,
                                            "conosce": True}, headers=master), 422)


# ---------------------------------------------------------------- D251

def test_d251_capogruppo_e_chi_incassa(client, master):
    g = _ok(client.patch(f"/api/gruppi/{id_gruppo()}", json={"capogruppo": {"tipo": "pg", "id": ERIC}}, headers=master))
    assert next(x for x in g["gruppi"] if x["id"] == id_gruppo())["capogruppo"]["nome"] == "Eric"
    r = client.patch(f"/api/gruppi/{id_gruppo()}", json={"capogruppo": {"tipo": "npc", "id": 1}}, headers=master)
    assert r.status_code == 422  # non è un membro
    m = crea(client, master, titolo="Del party")
    finale(client, master, missione_id=m["id"], titolo="Fine", ricompense=[
        {"testo": "Oro", "per_ciascuno": True}, {"testo": "La spada", "per_ciascuno": False}])
    apri(client, master, m["id"], tid=KELVIN, incassano="apertura", atteso=422)  # solo per un gruppo
    pid = apri(client, master, m["id"], tipo="gruppo", tid=id_gruppo())["partecipazione_id"]
    d = dettaglio(client, master, m["id"])
    assert len(part(d, pid)["membri_apertura"]) == 6
    # il party cambia: Kelvin esce
    membri = [x for x in next(x for x in client.get("/api/gruppi", headers=master).json()["gruppi"]
                              if x["id"] == id_gruppo())["membri"] if x["id"] != KELVIN]
    _ok(client.patch(f"/api/gruppi/{id_gruppo()}", json={"membri": [{"tipo": x["tipo"], "id": x["id"]} for x in membri]},
                     headers=master))
    fid = part(d, pid)["finali"][0]["id"]
    assert "Il party è cambiato" in chiudi(client, master, pid, fid, atteso=409)["detail"]
    r = chiudi(client, master, pid, fid, incassano="apertura",
               ricompense=[{"testo": "La spada di Orsino", "per_ciascuno": False}])
    p = part(r, pid)
    assert p["incassano"] == "apertura" and len(p["membri_chiusura"]) == 5
    assert len(p["resoconto"]["incassano"]) == 6 and p["resoconto"]["capogruppo"]["nome"] == "Eric"
    # chi esce dal gruppo smette di essere capogruppo
    _ok(client.patch(f"/api/gruppi/{id_gruppo()}", json={"membri": [{"tipo": x["tipo"], "id": x["id"]} for x in membri
                                                       if x["id"] != ERIC]}, headers=master))
    assert next(x for x in client.get("/api/gruppi", headers=master).json()["gruppi"] if x["id"] == id_gruppo())["capogruppo"] is None


# ---------------------------------------------------------------- D252

def test_d252_ricompense_vere_e_resoconto(client, master):
    v = client.get("/api/catalogo/oggetti", headers=master).json()
    vid = (v[0] if isinstance(v, list) else v["oggetti"][0])["id"]
    m = crea(client, master, titolo="Valutata")
    obiettivo(client, master, missione_id=m["id"], testo="A")
    obiettivo(client, master, missione_id=m["id"], testo="B", segreto=True)
    finale(client, master, missione_id=m["id"], titolo="Vinta", ricompense=[{"testo": "Qualcosa", "rarita": "epico"}])
    finale(client, master, missione_id=m["id"], titolo="Lenta", scadenza_s=10, segreto=True)
    d = apri(client, master, m["id"])
    pid = d["partecipazione_id"]
    p = part(d, pid)
    oa, ob = (o["id"] for o in p["obiettivi"])
    vinta, lenta = (f["id"] for f in p["finali"])
    spunta(client, master, oa)
    _ok(client.patch(f"{M}/obiettivi/{ob}", json={"rivelato": True}, headers=master))
    passa(client, master, 20)
    chiudi(client, master, pid, vinta, ricompense=[{"testo": "", "rarita": "raro"}], atteso=422)  # né testo né voce
    r = chiudi(client, master, pid, vinta, ricompense=[{"voce_id": vid, "quantita": 2, "rarita": "raro"},
                                                       {"testo": "Gratitudine del villaggio"}])
    p = part(r, pid)
    assert [(x["voce"] and x["voce"]["id"], x["quantita"], x["testo"]) for x in p["ricompense"]] == [
        (vid, 2, ""), (None, None, "Gratitudine del villaggio")]
    res = p["resoconto"]
    assert res["obiettivi"] == 2 and res["obiettivi_fatti"] == [oa]
    assert res["segreti"] == {"obiettivi": [ob], "finali": [lenta]}
    assert res["segreti_rivelati"] == {"obiettivi": [ob], "finali": []}
    assert res["finali_scaduti"] == [lenta] and res["secondi_impiegati"] == 20
    assert res["incassano"] == [{"tipo": "pg", "id": KELVIN, "nome": "Kelvin"}] and res["capogruppo"] is None
    # D262 (passo 1b): la ricompensa con una voce del catalogo è arrivata davvero (prima no); il testo resta un testo
    assert [(c["voce_id"], c["a"]["id"], c["consegnata"]) for c in res["consegne"]] == [(vid, KELVIN, True)]


# ---------------------------------------------------------------- D253

def test_d253_chi_detiene_una_missione_aperta(client, master):
    m = crea(client, master, titolo="Benedetta")
    apri(client, master, m["id"], tid=ERIC)
    apri(client, master, m["id"], tipo="gruppo", tid=id_gruppo())
    with SessionLocal() as db:
        chi = missioni.titolari_aperti(db, db.get(Missione, m["id"]))
        assert len(chi) == 6 and chi[0].name == "Eric"  # Eric una volta sola, poi gli altri del gruppo


# ---------------------------------------------------------------- D254

def test_d254_il_giocatore_propone_il_master_accetta(client, master, p1):
    r = client.post(f"{M}/proposte", json={"pg_id": ERIC, "titolo": "Mia"}, headers=p1)
    assert r.status_code == 404  # non è il suo PG
    tk = _ok(client.post(f"{M}/proposte", json={"pg_id": KELVIN, "titolo": "Riportare il gatto di Marta",
                                                 "descrizione": "L'ho promesso.", "rarita": "non_comune",
                                                 "motivazione": "per l'affinità"},
                         headers=p1), 201)
    assert tk["kind"] == "decisione"
    assert all(m["titolo"] != "Riportare il gatto di Marta" for m in _ok(client.get(M, headers=p1))["missioni"])
    r = _ok(client.post(f"/api/tickets/{tk['id']}/decisione", json={
        "esito": "accettata_modificata", "contenuto": {"pg_id": KELVIN, "titolo": "Il gatto di Marta",
                                                       "descrizione": "L'ho promesso.", "rarita": "comune"}},
        headers=master))
    assert r["status"] == "risolta"
    m = per_titolo(client, p1, "Il gatto di Marta")
    assert m["origine"]["tipo"] == "pg" and m["origine"]["id"] == KELVIN and m["rarita"] == "comune"
    assert [p["titolare"]["id"] for p in m["partecipazioni"]] == [KELVIN]


# ---------------------------------------------------------------- D255

def test_d255_il_diario_allega_una_missione_per_id(client, master, p1):
    m = crea(client, master, titolo="Annotata")
    apri(client, master, m["id"])
    a = _ok(client.get("/api/journal/attachables", params={"char_id": KELVIN}, headers=p1))["quest"]
    assert {"ref": str(m["id"]), "label": "Annotata"}.items() <= next(x for x in a if x["ref"] == str(m["id"])).items()
    r = _ok(client.post("/api/journal", json={"title": "Note", "char_id": KELVIN,
                                              "attachments": [{"kind": "quest", "ref": str(m["id"])}]}, headers=p1), 201)
    assert r["attachments"][0]["label"] == "Annotata"
    # il titolo cambia: l'allegato è una fotografia; la missione sparisce: la pagina resta com'era
    _ok(client.patch(f"{M}/{m['id']}", json={"titolo": "Rinominata"}, headers=master))
    assert client.delete(f"{M}/{m['id']}", headers=master).status_code == 204
    e = _ok(client.get(f"/api/journal/{r['id']}", headers=p1))
    assert e["attachments"][0]["label"] == "Annotata"
    r2 = client.patch(f"/api/journal/{r['id']}", json={"version": e["version"], "title": "Note 2",
                                                       "attachments": [{"kind": "quest", "ref": str(m["id"])}]},
                      headers=p1)
    assert r2.status_code == 200, r2.text


# ---------------------------------------------------------------- la revisione 0060

@pytest.mark.revisione
def test_revisione_0060_avanti_e_indietro(client, master, caplog):
    rev = ScriptDirectory.from_config(_config()).get_revision("0060").module
    assert (rev.revision, rev.down_revision) == ("0060", "0059")
    testo = open(rev.__file__, encoding="utf-8").read()
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo
    _ok(client.patch(f"/api/gruppi/{id_gruppo()}", json={"capogruppo": {"tipo": "pg", "id": ERIC}}, headers=master))
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0059")
    assert "missioni si perdono" in caplog.text
    with engine.begin() as conn:
        t = inspect(conn).get_table_names()
        assert "missione" not in t and "capogruppo" not in {c["name"] for c in inspect(conn).get_columns("gruppo_membro")}
        pg = Table("characters", MetaData(), autoload_with=conn)
        assert all(q == [] for q in conn.scalars(select(pg.c.quests)))  # tornano vuote
        # il programma di prima scrive delle quest: tornando avanti si perdono, con il registro (D59)
        conn.execute(update(pg).where(pg.c.id == KELVIN).values(quests=[{"name": "Vecchia"}]))
    engine.dispose()
    caplog.clear()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        assert prepara(config.DATABASE_URL, copia=False)["da"] == "0059"
    assert "si perdono 1 quest scritte sulle schede" in caplog.text
    assert verifica(engine) == []
    with engine.connect() as conn:
        assert "quests" not in {c["name"] for c in inspect(conn).get_columns("characters")}
        with Operations.context(MigrationContext.configure(conn)):  # rieseguita: nulla da fare
            rev.upgrade()
    engine.dispose()
    assert verifica(engine) == []
