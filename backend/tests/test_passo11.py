"""Passo 11 (D6, D18, D59; SCHEMA §3.7, §4.5b, §4.8): classi (albero e rarità), `pg_classe`, razze, `razza_id` di
personaggi e PNG, la richiesta `voce_catalogo`.

- una classe e una razza sono voci del catalogo, indicate per id; ciò che danno sono solo concessioni, vincolate o
  no (D80, D82), e una specializzazione eredita le vincolate della madre. Nessun flag (D83: tests/test_d83.py);
- il personaggio ha un elenco di classi acquisite: l'attuale è l'ultima; la razza è una sola;
- il Master sceglie dal catalogo o crea al volo scrivendo un nome; il giocatore propone, e solo l'esito applica;
- classe e razza scritte prima sulle schede si buttano (D107): si assegnano solo dal catalogo.
"""
from pathlib import Path

import pytest
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, func, inspect, select
from sqlalchemy.exc import IntegrityError

from app import classi, config, razze, rules
from app.db import SessionLocal, engine
from app.models import Character, Classe, Concessione, Npc, PgClasse, Razza, Voce, VoceAlias, VoceFlag
from conftest import id_classe, id_regno, id_razza, login, KIT_COMUNE
from migrations.runner import _config, prepara, verifica
from migrations.runner import testa as ultima_revisione
from test_passo7b import nuova, scheda
from test_passo8 import pg_id, stat_id
from test_passo9 import nuovo_status, somma_stat

K = "/api/classi"
R = "/api/razze"
RC = "/api/richieste-catalogo"
T = "/api/tickets"


# ---------------------------------------------------------------- aiuti

def classe(client, h, nome, atteso=201, **campi) -> dict:
    r = client.post(K, json={"nome": nome, **campi}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def razza(client, h, nome, atteso=201, **campi) -> dict:
    r = client.post(R, json={"nome": nome, **campi}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def voce(risposta: dict, chiave: str, vid: int | None = None) -> dict:
    return next(x for x in risposta[chiave] if x["id"] == (vid if vid is not None else risposta["id"]))


def dai(client, h, pid, atteso=201, **corpo) -> dict:
    r = client.post(f"{K}/pg/{pid}", json=corpo, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def assegna(client, h, pid, atteso=200, tipo="pg", **corpo) -> dict:
    r = client.put(f"{R}/{tipo}/{pid}", json=corpo, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def decidi(client, h, tid, esito, atteso=200, **corpo) -> dict:
    r = client.post(f"{T}/{tid}/decisione", json={"esito": esito, **corpo}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


# ---------------------------------------------------------------- il catalogo delle classi

def test_starting_catalog_is_the_seed_and_nothing_else(client, master, p1):
    cat = client.get(K, headers=master).json()
    per_nome = {k["nome"]: k for k in cat["classi"]}
    for s in classi.SEED:  # le quattro classi che il programma offriva alla creazione (D6: dati iniziali)
        k = per_nome[s["nome"]]
        assert (k["scelta_creazione"], k["descrizione"], k["rarita"], k["parent_id"]) == \
            (s["scelta_creazione"], s["descrizione"], None, None)
        # D170 (revisione 0050): l'equipaggiamento iniziale è una concessione di oggetti della classe, non vincolata
        assert sorted((x["oggetto"], x["vincolata"]) for x in k["concessioni"] if x["oggetto_tipo"] == "oggetto") == \
            sorted([(x["name"], False) for x in s["equip_iniziale"]] + [(n, False) for n in KIT_COMUNE])  # D459, 0105
        assert "equip_iniziale" not in k
        assert "flags" not in k and "flags" not in k["ereditati"]  # D83: una classe non ha flag
    # D83: «Mago» è la sola che concede la passiva «Incantatore»; D397: e la conoscenza di Vis e «Dardo arcano»
    assert {k["nome"]: [x["oggetto"] for x in k["concessioni"] if x["oggetto_tipo"] != "oggetto"] for k in cat["classi"]
            if any(x["oggetto_tipo"] != "oggetto" for x in k["concessioni"])} == {"Mago": ["Incantatore", "Vis", "Dardo arcano"],
                                                                                 # D407: le abilità di partenza
                                                                                 "Guerriero": ["Attacco Possente"],
                                                                                 "Ladro": ["Colpo Furtivo"], "Chierico": ["Cura Minore"]}
    assert "flag" not in cat and len(cat["rarita"]) == 8
    # chi crea un personaggio legge solo quelle che si scelgono alla creazione; il catalogo è del Master
    scelte = client.get(f"{K}/creazione", headers=p1).json()
    assert [k["nome"] for k in scelte] == ["Chierico", "Guerriero", "Ladro", "Mago"] and "Spada di Ferro" in scelte[1]["equip"]  # D170: gli oggetti che concede
    assert client.get(K, headers=p1).status_code == 403 and client.get(f"{K}/creazione").status_code == 401
    assert "classes" not in client.get("/api/rules").json()
    # le razze: quelle che il programma già nominava, con gli altri nomi di D6
    rz = {r["nome"]: r for r in client.get(R, headers=master).json()["razze"]}
    assert set(rz) == {s["nome"] for s in razze.SEED} and rz["Umano"]["alias"] == ["Umana", "Umani"]
    assert rz["Dragonide"]["alias"] == ["Dragonborn"] and all("modificatori" not in r and not r["concessioni"] for r in rz.values())
    assert client.get(R, headers=p1).status_code == 403
    assert {r["nome"] for r in client.get(f"{R}/scelte", headers=p1).json()} == set(rz)


def test_class_catalog_crud_tree_and_rarity(client, master):
    guerriero = id_classe("Guerriero")
    r = classe(client, master, "Berserker", parent_id=guerriero, rarita="non_comune", descrizione="Furia", alias=["Furioso"])
    b = voce(r, "classi")
    assert (b["madre"], b["rarita"], b["rarita_nome"], b["stato"], b["alias"]) == ("Guerriero", "non_comune", "Non comune", "definita", ["Furioso"])
    bid = b["id"]
    # il nome è unico fra le classi, anche contro gli altri nomi; la rarità è una chiave; la madre esiste
    assert classe(client, master, "furioso", atteso=422)
    assert "rarità" in client.post(K, json={"nome": "X", "rarita": "Non comune"}, headers=master).json()["detail"]
    assert client.post(K, json={"nome": "X", "parent_id": 999999}, headers=master).status_code == 422
    for flags in (["fede"], ["incantatore"], ["scelta_creazione"]):  # D83: nessun flag su una classe
        r = client.post(K, json={"nome": "X", "flags": flags}, headers=master)
        assert r.status_code == 422 and "non porta flag" in r.json()["detail"]
    # niente cicli: una classe non deriva da se stessa né da una sua specializzazione
    r = client.patch(f"{K}/{guerriero}", json={"parent_id": bid}, headers=master)
    assert r.status_code == 422 and "derivare da se stessa" in r.json()["detail"]
    assert client.patch(f"{K}/{bid}", json={"parent_id": bid}, headers=master).status_code == 422
    with SessionLocal() as db:  # … e comunque il database rifiuta la classe madre di se stessa e una rarità inventata
        for campi in ({"parent_id": bid}, {"rarita": "Non comune"}):
            k = db.get(Classe, bid)
            for c, v in campi.items():
                setattr(k, c, v)
            with pytest.raises(IntegrityError):
                db.flush()
            db.rollback()
    # si rinomina (l'id resta), si archivia e si riporta nel catalogo; nulla si cancella
    r = client.patch(f"{K}/{bid}", json={"nome": "Berserker di Frostland", "rarita": None}, headers=master)
    assert r.status_code == 200 and (voce(r.json(), "classi", bid)["nome"], voce(r.json(), "classi", bid)["rarita"]) == ("Berserker di Frostland", None)
    assert voce(client.post(f"{K}/{bid}/archivia", headers=master).json(), "classi", bid)["archiviata"]
    assert bid not in [k["id"] for k in client.get(f"{K}/scelte", headers=master).json()]
    assert not voce(client.post(f"{K}/{bid}/ripristina", headers=master).json(), "classi", bid)["archiviata"]
    assert client.patch(f"{K}/999999", json={"nome": "Y"}, headers=master).status_code == 404


# ---------------------------------------------------------------- le classi di un personaggio

def test_a_character_has_a_list_of_classes_and_the_last_is_current(client, master, p1):
    did = pg_id(client, master, "Dante")
    c = scheda(client, master, did)
    assert c["classe"] == "Ladro" and [k["attuale"] for k in c["classi"]] == [True] and "classe_vecchia" not in c
    mago = id_classe("Mago")
    out = dai(client, master, did, classe_id=mago, livello=60)
    c = out["character"]
    assert c["classe"] == "Mago" and out["creata"] is False
    assert [(k["nome"], k["livello_ottenuta"], k["attuale"]) for k in c["classi"]] == [("Ladro", 1, False), ("Mago", 60, True)]
    assert "flags" not in c["classi"][1] and [x["oggetto"] for x in c["classi"][1]["concessioni"] if x["oggetto_tipo"] != "oggetto"] == ["Incantatore", "Vis", "Dardo arcano"]
    # negli elenchi il nome si legge dal catalogo: rinominata la classe, cambia ovunque (è indicata per id)
    client.patch(f"{K}/{mago}", json={"nome": "Arcanista"}, headers=master)
    assert scheda(client, master, did)["classe"] == "Arcanista"
    assert next(x for x in client.get("/api/characters", headers=master).json() if x["id"] == did)["classe"] == "Arcanista"
    # senza livello vale quello di adesso; due volte la stessa classe no; una archiviata non si dà
    assert dai(client, master, did, classe_id=mago, atteso=422)
    out = dai(client, master, did, classe_id=id_classe("Chierico"))
    assert out["character"]["classi"][-1]["livello_ottenuta"] == out["character"]["level"]
    client.post(f"{K}/{id_classe('Guerriero')}/archivia", headers=master)
    assert "archiviata" in client.post(f"{K}/pg/{did}", json={"classe_id": id_classe("Guerriero")}, headers=master).json()["detail"]
    # il Master corregge il livello e toglie una classe; l'attuale torna la precedente
    r = client.patch(f"{K}/pg/{did}/{mago}", json={"livello": 55}, headers=master)
    assert r.status_code == 200 and r.json()["character"]["classi"][1]["livello_ottenuta"] == 55
    c = client.delete(f"{K}/pg/{did}/{id_classe('Chierico')}", headers=master).json()["character"]
    assert c["classe"] == "Arcanista" and len(c["classi"]) == 2
    assert client.delete(f"{K}/pg/{did}/{id_classe('Chierico')}", headers=master).status_code == 422
    # il giocatore non dà classi; id e nome insieme, o nessuno dei due, sono rifiutati
    assert client.post(f"{K}/pg/1", json={"classe_id": mago}, headers=p1).status_code == 403
    assert client.post(f"{K}/pg/{did}", json={"classe_id": mago, "nome": "X"}, headers=master).status_code == 422
    assert client.post(f"{K}/pg/{did}", json={}, headers=master).status_code == 422
    assert client.post(f"{K}/pg/999999", json={"classe_id": mago}, headers=master).status_code == 404
    with SessionLocal() as db:  # eliminato il personaggio, le sue righe spariscono con lui
        assert db.scalar(select(func.count()).select_from(PgClasse).where(PgClasse.pg_id == did)) == 2
    assert client.delete(f"/api/characters/{did}", headers=master).status_code == 204
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(PgClasse).where(PgClasse.pg_id == did)) == 0


def test_creating_on_the_fly_searches_first_then_makes_a_draft(client, master):
    did = pg_id(client, master, "Dante")
    with SessionLocal() as db:
        prima = db.scalar(select(func.count()).select_from(Classe))
    # «Monaco» c'è già (dai dati di esempio): scriverne il nome usa quella, per id; maiuscole e spazi non contano
    out = dai(client, master, did, nome="  monaco ")
    assert out["creata"] is False and out["classe_id"] == id_classe("Monaco") and out["character"]["classe"] == "Monaco"
    # un nome nuovo nasce come abbozzo e viene assegnato, con un solo gesto (D6)
    out = dai(client, master, did, nome="Cartografo")
    assert out["creata"] is True and out["character"]["classe"] == "Cartografo"
    k = voce(client.get(K, headers=master).json(), "classi", out["classe_id"])
    assert (k["stato"], k["abbozzo"], [p["nome"] for p in k["possessori"]]) == ("abbozzo", True, ["Dante"])
    # curato dal Master, l'abbozzo diventa una voce definita
    assert voce(client.patch(f"{K}/{k['id']}", json={"descrizione": "Disegna mappe"}, headers=master).json(), "classi", k["id"])["stato"] == "definita"
    # se l'assegnazione fallisce, la voce scritta al volo non resta nel catalogo
    assert dai(client, master, did, nome="Cartografo", atteso=422)
    assert client.post(f"{K}/pg/{did}", json={"nome": "Alchimista", "livello": 0}, headers=master).status_code == 422
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Classe)) == prima + 1 and classi.per_nome(db, "Alchimista") is None
    # lo stesso per la razza, anche con un altro nome
    out = assegna(client, master, did, nome="umana")
    assert out["creata"] is False and out["character"]["razza"]["id"] == id_razza("Umano")
    out = assegna(client, master, did, nome="Mezzodrago")
    assert out["creata"] is True and out["character"]["razza"]["nome"] == "Mezzodrago"


def test_what_a_class_gives_bound_and_unbound(client, master):
    """D79, D80, D82. Una classe dà solo ciò che concede. Le concessioni non vincolate si consegnano e restano; le
    vincolate valgono finché la classe attuale è quella o una sua specializzazione. Una specializzazione eredita le
    vincolate della madre, non le altre. Un bonus è una passiva concessa."""
    did = pg_id(client, master, "Dante")
    s_str, s_dex = stat_id(client, master, "STR"), stat_id(client, master, "DEX")
    spada, scudo, passo = (nuova(client, master, "skill", n) for n in ("Spada", "Scudo", "Passo felpato"))
    furia = nuovo_status(client, master, "Furia", [somma_stat(s_str, 4)])
    madre = classe(client, master, "Combattente",
                   bonus=[{"nome": "Tempra", "vincolata": True, "modificatori": [somma_stat(s_str, 10)]}],
                   concessioni=[{"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 2}},
                                {"oggetto_id": scudo, "parametri": {"grado": 2}}])["id"]
    r = classe(client, master, "Furioso", parent_id=madre, bonus=[{"nome": "Slancio", "modificatori": [somma_stat(s_dex, 3)]}],
               concessioni=[{"oggetto_id": furia, "vincolata": True}, {"oggetto_id": passo, "parametri": {"grado": 3}}])
    figlia = r["id"]
    e = voce(r, "classi")["ereditati"]
    # dalla madre: le sole concessioni vincolate (lo «Scudo», non vincolato, no)
    assert "flags" not in e and [x["oggetto"] for x in e["concessioni"]] == ["Spada", "Tempra"]
    assert "modificatori" not in e and "modificatori" not in voce(r, "classi")
    assert client.patch(f"{K}/{madre}", json={"modificatori": [somma_stat(s_str, 1)]}, headers=master).status_code == 422  # D82
    prima = scheda(client, master, did)
    ha = lambda c, aid: [a for a in c["abilita"] if a["abilita_id"] == aid]  # noqa: E731
    # data la specializzazione: ciò che lei concede, più le vincolate della madre. Non lo «Scudo» della madre
    out = dai(client, master, did, classe_id=figlia)
    c = out["character"]
    assert c["totals"]["STR"] == prima["totals"]["STR"] + 10 + 4 and c["totals"]["DEX"] == prima["totals"]["DEX"] + 3
    [ab] = ha(c, spada)
    assert ab["grado"] == 2 and ab["concessione_id"] is not None
    assert (ab["concessa_da"]["fonte"], ab["concessa_da"]["fonte_tipo"], ab["concessa_da"]["vincolata"]) == ("Combattente", "classe", True)
    assert not ha(c, scudo)
    [st] = [s for s in c["status"] if s["status_id"] == furia]
    assert st["id"] is None and st["tratto"]["fonte"] == "Furioso"
    assert [(a["grado"], a["concessione_id"]) for a in ha(c, passo)] == [(3, None)] and any("Passo felpato" in n for n in out["note"])
    attuale = c["classi"][-1]
    assert "flags" not in attuale and "modificatori" not in attuale
    assert {(x["oggetto"], x["ereditata"], x["vale"]) for x in attuale["concessioni"]} == {
        ("Furia", False, True), ("Passo felpato", False, True), ("Slancio", False, True), ("Spada", True, True), ("Tempra", True, True)}
    # la spiegazione del numero dice la passiva con il suo nome, e la fonte che la concede (D82)
    riga = next(s for s in c["stats"] if s["code"] == "STR")
    assert {x["nome"] for x in riga["modificatori"]["applicati"]} == {"Tempra", "Furia (Furioso)"}
    [x] = [x for x in riga["modificatori"]["applicati"] if x["nome"] == "Tempra"]
    assert (x["concessa_da"], x["concessa_da_tipo"], x["vincolata"]) == ("Combattente", "classe", True)
    # acquisita anche la madre, l'attuale è lei: riceve il suo «Scudo»; le sue vincolate non contano due volte; le
    # vincolate della figlia (la «Furia») smettono di valere, perché l'attuale non è più la figlia
    c = dai(client, master, did, classe_id=madre)["character"]
    assert c["totals"]["STR"] == prima["totals"]["STR"] + 10 and len(ha(c, spada)) == 1 and [a["grado"] for a in ha(c, scudo)] == [2]
    assert not [s for s in c["status"] if s["status_id"] == furia]
    assert c["totals"]["DEX"] == prima["totals"]["DEX"] + 3  # «Slancio» gli è stato consegnato: resta
    di = lambda c, nome: next(k for k in c["classi"] if k["nome"] == nome)  # noqa: E731  (Dante ha già la classe dei dati di esempio)
    assert {(x["oggetto"], x["vale"]) for x in di(c, "Furioso")["concessioni"] if x["oggetto"] == "Furia"} == {("Furia", False)}
    # passa a un altro albero: le vincolate della classe lasciata smettono di valere. Non si cancellano
    altra = classe(client, master, "Erudito")["id"]
    c = dai(client, master, did, classe_id=altra)["character"]
    assert c["classe"] == "Erudito" and [k["nome"] for k in c["classi"]][-3:] == ["Furioso", "Combattente", "Erudito"]
    assert c["totals"]["STR"] == prima["totals"]["STR"] and not ha(c, spada)
    assert ha(c, scudo) and ha(c, passo) and c["totals"]["DEX"] == prima["totals"]["DEX"] + 3  # ciò che è suo resta
    assert {(x["oggetto"], x["vale"]) for x in di(c, "Combattente")["concessioni"]} == {("Spada", False), ("Scudo", True), ("Tempra", False)}
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Concessione).where(Concessione.fonte_id == madre)) == 3
    # ... e tornano se il personaggio torna a quella classe
    c = client.delete(f"{K}/pg/{did}/{altra}", headers=master).json()["character"]
    assert c["classe"] == "Combattente" and c["totals"]["STR"] == prima["totals"]["STR"] + 10 and [a["grado"] for a in ha(c, spada)] == [2]
    # una concessione non vincolata aggiunta dopo viene consegnata a chi ha acquisito la classe (scelta 1000)
    lancia = nuova(client, master, "skill", "Lancia")
    conc = voce(client.get(K, headers=master).json(), "classi", madre)["concessioni"]
    tutte = [{"id": x["id"], "oggetto_id": x["oggetto_id"], "vincolata": x["vincolata"], "parametri": x["parametri"]} for x in conc]
    r = client.patch(f"{K}/{madre}", json={"concessioni": [*tutte, {"oggetto_id": lancia}]}, headers=master)
    assert r.status_code == 200 and ha(scheda(client, master, did), lancia)
    # togliere tutto dalla madre: le vincolate spariscono per chi le aveva, ciò che è stato consegnato resta
    r = client.patch(f"{K}/{madre}", json={"concessioni": []}, headers=master)
    assert r.status_code == 200, r.text
    c = scheda(client, master, did)
    assert c["totals"]["STR"] == prima["totals"]["STR"] and not ha(c, spada) and ha(c, scudo) and ha(c, lancia)
    # tolta la madre dall'elenco, l'attuale torna la figlia: la sua «Furia» vale di nuovo
    c = client.delete(f"{K}/pg/{did}/{madre}", headers=master).json()["character"]
    assert c["classe"] == "Furioso" and c["totals"]["STR"] == prima["totals"]["STR"] + 4
    # tolte tutte le classi: le vincolate non valgono più, ciò che è stato consegnato resta
    c = client.delete(f"{K}/pg/{did}/{figlia}", headers=master).json()["character"]
    assert c["totals"]["STR"] == prima["totals"]["STR"] and c["totals"]["DEX"] == prima["totals"]["DEX"] + 3
    assert not [s for s in c["status"] if s["status_id"] == furia] and [a["grado"] for a in ha(c, passo)] == [3]
    # spostare una classe sotto un'altra madre cambia ciò che eredita chi la ha come attuale
    guardia = classe(client, master, "Guardia", concessioni=[{"oggetto_id": spada, "vincolata": True}])["id"]
    dai(client, master, did, classe_id=figlia)
    assert not ha(scheda(client, master, did), spada)
    assert client.patch(f"{K}/{figlia}", json={"parent_id": guardia}, headers=master).status_code == 200
    assert ha(scheda(client, master, did), spada)
    assert client.patch(f"{K}/{figlia}", json={"parent_id": None}, headers=master).status_code == 200
    assert not ha(scheda(client, master, did), spada)


def test_creation_takes_a_catalog_class_by_id(client, master, p2):
    body = {"name": "Aria", "stats": {"STR": 20, "DEX": 15, "VIT": 15, "INT": 10}, "regno_id": id_regno("valeria")}
    # una classe del catalogo che non si sceglie alla creazione è rifiutata, come un id che non c'è
    assert client.post("/api/characters", json={**body, "classe_id": id_classe("Monaco")}, headers=p2).status_code == 422
    assert client.post("/api/characters", json={**body, "classe_id": "guerriero"}, headers=p2).status_code == 422
    # il Master la rende sceglibile e le fa concedere un'abilità in dotazione: il personaggio nasce con quella
    pugno = nuova(client, master, "skill", "Pugno")
    monaco = id_classe("Monaco")
    r = client.patch(f"{K}/{monaco}", json={"scelta_creazione": True, "concessioni": [{"oggetto_id": pugno}]}, headers=master)
    assert r.status_code == 200, r.text
    assert "Monaco" in [k["nome"] for k in client.get(f"{K}/creazione", headers=p2).json()]
    r = client.post("/api/characters", json={**body, "classe_id": monaco}, headers=p2)
    assert r.status_code == 201, r.text
    c = r.json()
    assert c["classe"] == "Monaco" and [(k["classe_id"], k["livello_ottenuta"]) for k in c["classi"]] == [(monaco, 1)]
    assert [a["abilita_id"] for a in c["abilita"]] == [pugno] and "active_skills" not in c
    assert c["oggetti"] == []  # il Monaco non concede oggetti: l'equipaggiamento iniziale è una concessione (D170)


# ---------------------------------------------------------------- le razze

def test_race_is_one_per_bearer_and_its_traits_count(client, master, p1):
    did = pg_id(client, master, "Dante")
    s_vit = stat_id(client, master, "VIT")
    visione = nuova(client, master, "passiva", "Scurovisione")
    nano = id_razza("Nano")
    lingua = nuova(client, master, "skill", "Lingua nanica")
    # scelta 1000: «Scurovisione» e la tempra sono natura del corpo (vincolate); la lingua è bagaglio (resta)
    r = client.patch(f"{R}/{nano}", json={"bonus": [{"nome": "Tempra dei nani", "vincolata": True, "modificatori": [somma_stat(s_vit, 30)]}],
                                           "concessioni": [{"oggetto_id": visione, "vincolata": True}, {"oggetto_id": lingua}]}, headers=master)
    assert r.status_code == 200, r.text
    assert client.patch(f"{R}/{nano}", json={"modificatori": [somma_stat(s_vit, 1)]}, headers=master).status_code == 422  # D82
    prima = scheda(client, master, did)
    assert prima["razza"] is None
    c = assegna(client, master, did, razza_id=nano)["character"]
    assert c["razza"]["nome"] == "Nano" and c["totals"]["VIT"] == prima["totals"]["VIT"] + 30
    assert "modificatori" not in c["razza"] and [x["oggetto"] for x in c["razza"]["concessioni"]] == ["Scurovisione", "Lingua nanica", "Tempra dei nani"]
    [ab] = [a for a in c["abilita"] if a["abilita_id"] == visione]
    assert ab["concessa_da"]["fonte_tipo"] == "razza"
    assert voce(client.get(R, headers=master).json(), "razze", nano)["possessori"] == [{"id": did, "nome": "Dante", "tipo": "pg"}]
    assert assegna(client, master, did, razza_id=nano, atteso=422)
    # una sola razza: la nuova prende il posto di quella di prima, con i suoi tratti
    c = assegna(client, master, did, razza_id=id_razza("Elfo"))["character"]
    assert c["razza"]["nome"] == "Elfo" and c["totals"] == prima["totals"] and not [a for a in c["abilita"] if a["abilita_id"] == visione]
    assert [a["concessa_da"] for a in c["abilita"] if a["abilita_id"] == lingua] == [None]  # la lingua resta, ed è sua (D81)
    c = assegna(client, master, did)["character"]  # senza nulla: la toglie
    assert c["razza"] is None
    # il nome è unico fra le razze, contro nomi e altri nomi; archiviata non si dà
    assert razza(client, master, "Umana", atteso=422) and razza(client, master, "dragonborn", atteso=422)
    client.post(f"{R}/{nano}/archivia", headers=master)
    assert assegna(client, master, did, razza_id=nano, atteso=422)
    assert client.put(f"{R}/pg/{did}", json={"razza_id": nano, "nome": "X"}, headers=master).status_code == 422
    assert client.put(f"{R}/pg/1", json={"razza_id": id_razza("Elfo")}, headers=p1).status_code == 403
    assert client.put(f"{R}/pg/999999", json={}, headers=master).status_code == 404
    with SessionLocal() as db:  # il database rifiuta una razza che non c'è
        db.get(Character, did).razza_id = 999999
        with pytest.raises(IntegrityError):
            db.commit()


def test_npc_race_is_a_catalog_entry(client, master):
    npcs = client.get("/api/npcs", headers=master).json()
    marta = next(n for n in npcs if n["name"].startswith("Marta"))
    # nei dati di esempio «Umana» è la razza «Umano», per id: un altro nome, una voce sola
    assert marta["razza"] == {"id": id_razza("Umano"), "nome": "Umano"} and marta["race"] == "Umano" and "race_vecchia" not in marta
    out = assegna(client, master, marta["id"], tipo="png", razza_id=id_razza("Halfling"))
    assert out["npc"]["race"] == "Halfling" and out["creata"] is False
    out = assegna(client, master, marta["id"], tipo="png", nome="Fata")
    assert out["npc"]["razza"]["nome"] == "Fata" and out["creata"] is True
    assert assegna(client, master, marta["id"], tipo="png")["npc"]["razza"] is None
    # creando un PNG la razza è un id, o un nome da creare al volo; il testo di prima non si scrive più
    r = client.post("/api/npcs", json={"name": "Brog", "razza_id": id_razza("Goblin")}, headers=master)
    assert r.status_code == 201 and r.json()["race"] == "Goblin"
    assert client.post("/api/npcs", json={"name": "Brog2", "razza_id": 999999}, headers=master).status_code == 422
    assert client.post("/api/npcs", json={"name": "Brog3", "razza_id": 1, "razza_nome": "X"}, headers=master).status_code == 422
    assert client.patch(f"/api/npcs/{marta['id']}", json={"race": "Elfa"}, headers=master).status_code == 422
    assert not hasattr(Npc, "race")  # la colonna del testo non c'è più (D107)
    # un PNG nato dai preset prende la razza del catalogo dalla chiave del suo preset, in un punto solo
    r = client.post("/api/png/nuovo", json={"ruolo": "cittadino", "eta": "adulto", "razza": "elementale_minore", "regno": "qadesh",
                                            "insediamento": "villaggio", "seme": 7, "salva": True, "nome": "Sabbia"}, headers=master)
    assert r.status_code == 200, r.text
    assert r.json()["npc"]["razza"] == {"id": id_razza("Elementale minore"), "nome": "Elementale minore"}
    assert r.json()["npc"]["scheda"]["razza"] == "elementale_minore"  # lo strato del preset resta quello


# ---------------------------------------------------------------- senza classe e senza razza (D107)

def test_without_catalog_class_and_race_the_sheet_has_none(client, master, p1):
    with SessionLocal() as db:  # come su un DB reale dopo la contrazione: nessuna classe e nessuna razza del catalogo
        c = db.get(Character, 1)
        for kid in list(db.scalars(select(PgClasse.classe_id).where(PgClasse.pg_id == 1))):
            classi.togli(db, c, kid)
        db.commit()
    c = scheda(client, master)
    assert (c["classe"], c["classi"], c["razza"]) == ("", [], None)
    assert "classe_vecchia" not in c and "razza" not in c["profile"]
    riga = next(x for x in client.get("/api/characters", headers=master).json() if x["id"] == 1)
    assert riga["classe"] == "" and "classe_vecchia" not in riga
    # i testi di prima non si scrivono: i campi non esistono più, per nessuno
    for h in (p1, master):
        assert client.patch("/api/characters/1", json={"classe": "Mago"}, headers=h).status_code == 422
        assert client.patch("/api/characters/1", json={"profile": {"razza": "Elfo"}}, headers=h).status_code == 422
    r = client.patch("/api/characters/1", json={"profile": {"eta": "24"}}, headers=master)
    assert r.status_code == 200 and r.json()["profile"]["eta"] == "24" and "razza" not in r.json()["profile"]
    # senza classe non è un incantatore
    bozza = {"kind": "spells", "draft": {"name": "Prova", "charId": 1}}
    assert client.post("/api/forge/preview", json=bozza, headers=master).json()["computed"]["char"]["mage"] is False


# ---------------------------------------------------------------- la richiesta `voce_catalogo`

def proponi(client, h, atteso=201, **corpo) -> dict:
    r = client.post(RC, json=corpo, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def test_a_player_proposes_and_only_the_outcome_applies(client, master, p1, p2):
    # una classe nuova per il proprio personaggio
    t = proponi(client, p1, tipo="classe", nome="  Domatore di   Draghi ", descrizione="Cavalca i draghi", pg_id=1, motivazione="L'ho fatto in gioco")
    assert (t["kind"], t["decisione_tipo"], t["autore_tipo"], t["status"], t["char_id"]) == ("decisione", "voce_catalogo", "giocatore", "aperta", 1)
    assert t["contenuto"] == {"tipo": "classe", "voce_id": None, "nome": "Domatore di Draghi", "descrizione": "Cavalca i draghi",
                              "codice": None, "parent_id": None, "pg_id": 1, "livello": None}
    with SessionLocal() as db:  # finché il Master non decide non esiste nulla
        assert classi.per_nome(db, "Domatore di Draghi") is None
    ctx = client.get(f"{RC}/{t['id']}/contesto", headers=p1).json()
    assert ["Voce", "Domatore di Draghi (nuova)"] in ctx["righe"] and ctx["avviso"] == "" and ctx["tipo"] == "classe"
    assert client.get(f"{RC}/{t['id']}/contesto", headers=p2).status_code == 404
    # chi propone: solo per i propri PG, sempre per un PG; un nome già nel catalogo si sceglie, non si crea
    assert proponi(client, p1, tipo="classe", nome="X", pg_id=2, atteso=404)
    assert proponi(client, p1, tipo="classe", nome="X", atteso=422)
    assert "va scelta" in client.post(RC, json={"tipo": "razza", "nome": "umana", "pg_id": 1}, headers=p1).json()["detail"]
    for corpo in ({"tipo": "classe", "pg_id": 1}, {"tipo": "classe", "voce_id": 1, "nome": "X", "pg_id": 1}, {"tipo": "dio", "nome": "X", "pg_id": 1},
                  {"tipo": "abilita", "nome": "X", "pg_id": 1}, {"tipo": "creatura", "nome": "X", "pg_id": 1},
                  {"tipo": "razza", "nome": "X", "parent_id": 1, "pg_id": 1}, {"tipo": "razza", "voce_id": id_razza("Elfo")},
                  {"tipo": "classe", "voce_id": id_razza("Elfo"), "pg_id": 1}, {"tipo": "classe", "voce_id": id_classe("Domatore"), "pg_id": 1}):
        assert client.post(RC, json=corpo, headers=p1).status_code == 422, corpo
    # il giocatore non decide
    assert client.post(f"{T}/{t['id']}/decisione", json={"esito": "accettata"}, headers=p1).status_code == 403
    # accettata: la voce nasce (creata da chi l'ha proposta) e il personaggio la riceve, al livello di adesso
    fatto = decidi(client, master, t["id"], "accettata")
    ris = fatto["esito"]["risultato"]
    assert (ris["tipo"], ris["nome"], ris["creata"], ris["pg"]) == ("classe", "Domatore di Draghi", True, "Kelvin") and fatto["status"] == "risolta"
    c = scheda(client, master)
    assert c["classe"] == "Domatore di Draghi" and c["classi"][-1]["classe_id"] == ris["voce_id"] and c["classi"][-1]["livello_ottenuta"] == c["level"]
    with SessionLocal() as db:
        v = db.get(Voce, ris["voce_id"])
        assert (v.tipo, v.stato, v.descrizione) == ("classe", "definita", "Cavalca i draghi") and v.creata_da == t["author_id"]
    assert decidi(client, master, t["id"], "accettata", atteso=409)  # una volta sola


def test_the_master_links_a_proposal_to_an_existing_entry_or_refuses(client, master, p1):
    # il giocatore propone «Uomo-drago» come razza nuova: il Master la collega a «Dragonide», che c'è già (D6)
    t = proponi(client, p1, tipo="razza", nome="Uomo-drago", pg_id=1)
    dragonide = id_razza("Dragonide")
    fatto = decidi(client, master, t["id"], "accettata_modificata", contenuto={"tipo": "razza", "voce_id": dragonide, "pg_id": 1})
    assert fatto["esito"]["risultato"]["creata"] is False and fatto["esito"]["contenuto"]["voce_id"] == dragonide
    assert scheda(client, master)["razza"]["id"] == dragonide
    with SessionLocal() as db:
        assert razze.per_nome(db, "Uomo-drago") is None
    assert ["Voce", "Dragonide (già nel catalogo)"] in client.get(f"{RC}/{t['id']}/contesto", headers=p1).json()["righe"]
    # il giocatore sceglie una voce che c'è già: è comunque una richiesta, e rifiutata non cambia nulla
    t = proponi(client, p1, tipo="classe", voce_id=id_classe("Mago"), pg_id=1, livello=50)
    assert decidi(client, master, t["id"], "rifiutata", motivazione="Non ancora")["status"] == "respinta"
    assert scheda(client, master)["classe"] == "Domatore"
    # se nel frattempo la voce è nata, così com'è non si esegue: il contesto lo dice, e il Master la collega
    t = proponi(client, p1, tipo="classe", nome="Druido", pg_id=1)
    druido = classe(client, master, "Druido")["id"]
    assert "va scelta" in client.get(f"{RC}/{t['id']}/contesto", headers=master).json()["avviso"]
    assert decidi(client, master, t["id"], "accettata", atteso=422)
    assert scheda(client, master)["classe"] == "Domatore"  # nulla a metà
    decidi(client, master, t["id"], "accettata_modificata", contenuto={"tipo": "classe", "voce_id": druido, "pg_id": 1, "livello": 70})
    assert [(k["nome"], k["livello_ottenuta"]) for k in scheda(client, master)["classi"]][-1] == ("Druido", 70)
    # una specializzazione proposta nasce sotto la madre; il Master può proporre una voce per il solo catalogo
    t = proponi(client, p1, tipo="classe", nome="Domatore di lupi", parent_id=id_classe("Domatore"), pg_id=1)
    kid = decidi(client, master, t["id"], "accettata")["esito"]["risultato"]["voce_id"]
    assert voce(client.get(K, headers=master).json(), "classi", kid)["madre"] == "Domatore"
    t = proponi(client, master, tipo="razza", nome="Gnomo")
    ris = decidi(client, master, t["id"], "accettata")["esito"]["risultato"]
    assert (ris["creata"], ris["pg_id"]) == (True, None)
    with SessionLocal() as db:
        assert razze.per_nome(db, "Gnomo").voce.stato == "abbozzo"  # senza descrizione: da completare


# ---------------------------------------------------------------- la revisione 0020

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0020").module


def test_revision_constants_equal_the_app_seed():
    rev = revisione()
    # la 0020 scriveva i due flag sulle classi; la 0026 li porta dove stanno oggi (D83): `scelta_creazione` è una
    # colonna, `incantatore` è la concessione della passiva. D397: la 0098 rinomina «Dardo Magico» in «Dardo arcano»
    # nei testi. Tradotti così, i valori sono quelli dell'app
    import json
    come_oggi = json.loads(json.dumps(
        [{"nome": s["nome"], "descrizione": s["descrizione"], "scelta_creazione": rev.FLAG_CREAZIONE in s["flags"],
          "concede_incantatore": rev.FLAG_INCANTATORE in s["flags"], "equip_iniziale": s["equip_iniziale"]}
         for s in rev.SEED_CLASSI]).replace("Dardo Magico", "Dardo arcano"))
    assert come_oggi == classi.SEED and rev.SEED_RAZZE == razze.SEED
    assert rev.RARITA == rules.rarita_chiavi()


def _seme(db) -> dict:
    """Le classi e le razze di partenza com'è nel DB, confrontabili fra due copie (senza gli id)."""
    out = {"classi": {}, "razze": {}}
    for s in classi.SEED:
        k = classi.per_nome(db, s["nome"])
        concede = sorted(db.scalars(select(Voce.nome).join(Concessione, Concessione.oggetto_id == Voce.id)
                                    .where(Concessione.fonte_id == k.voce_id)))
        out["classi"][s["nome"]] = (k.voce.descrizione, k.voce.stato, k.parent_id, k.rarita,
                                    k.scelta_creazione, concede,
                                    sorted(db.scalars(select(VoceFlag.flag).where(VoceFlag.voce_id == k.voce_id))))
    for s in razze.SEED:
        r = razze.per_nome(db, s["nome"])
        out["razze"][s["nome"]] = (r.voce.descrizione, r.voce.stato,
                                   sorted(db.scalars(select(VoceAlias.testo).where(VoceAlias.voce_id == r.voce_id))))
    return out


def test_revision_0020_back_and_forth(client, master):
    with SessionLocal() as db:
        dal_seed = _seme(db)
    did = pg_id(client, master, "Dante")
    spada = nuova(client, master, "skill", "Spada")
    kid = classe(client, master, "Spadaccino", concessioni=[{"oggetto_id": spada, "vincolata": True}])["id"]
    dai(client, master, did, classe_id=kid)
    assegna(client, master, did, razza_id=id_razza("Elfo"))
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), revisione().down_revision)
    engine.dispose()
    nomi = set(inspect(engine).get_table_names())
    assert not {"classe", "razza", "pg_classe"} & nomi
    for tabella, colonne in revisione().TABELLE_CON_COLONNE:
        assert not set(colonne) & {c["name"] for c in inspect(engine).get_columns(tabella)}
    with engine.begin() as conn:
        vf, pa = Table("voce_flag", MetaData(), autoload_with=conn), Table("pg_abilita", MetaData(), autoload_with=conn)
        v, co = Table("voce", MetaData(), autoload_with=conn), Table("concessione", MetaData(), autoload_with=conn)
        assert conn.scalar(select(func.count()).select_from(vf).where(vf.c.flag.in_(revisione().FLAG_CLASSE))) == 0
        # l'abilità che la classe concedeva resta al personaggio, come sua; la concessione non c'è più
        assert conn.execute(select(pa.c.concessione_id).where(pa.c.pg_id == did, pa.c.abilita_id == spada)).all() == [(None,)]
        assert conn.scalar(select(func.count()).select_from(co).where(co.c.fonte_id == kid)) == 0
        assert conn.scalar(select(v.c.nome).where(v.c.id == kid)) == "Spadaccino"  # le voci restano nel catalogo
    engine.dispose()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == (revisione().down_revision, ultima_revisione()) and verifica(engine) == []
    with SessionLocal() as db:
        assert _seme(db) == dal_seed
        assert db.scalar(select(func.count()).select_from(PgClasse)) == 0 and db.get(Character, did).razza_id is None  # D59
        prima = [db.scalar(select(func.count()).select_from(x)) for x in (Voce, Classe, Razza, VoceAlias, VoceFlag)]
    engine.dispose()
    with engine.begin() as conn:  # rieseguita, la trasformazione non aggiunge nulla
        assert revisione().dati_iniziali(conn) == (0, 0)
    with SessionLocal() as db:
        assert [db.scalar(select(func.count()).select_from(x)) for x in (Voce, Classe, Razza, VoceAlias, VoceFlag)] == prima
    # il programma funziona: una classe di partenza si dà
    assert dai(client, master, did, classe_id=id_classe("Guerriero"))["character"]["classe"] == "Guerriero"


def test_revision_0020_on_an_empty_db(tmp_path):
    from sqlalchemy import create_engine
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)
    with eng.connect() as c:
        assert {"classe", "razza", "pg_classe"} <= set(inspect(c).get_table_names())
        assert {x["name"] for x in inspect(c).get_check_constraints("classe")} == {"ck_classe_non_se_stessa"}  # D413 (0101): FK
        assert "rarita" in {fk["referred_table"] for fk in inspect(c).get_foreign_keys("classe")}
        assert {x["name"] for x in inspect(c).get_unique_constraints("pg_classe")} == {"uq_pg_classe_pg_id_classe_id", "uq_pg_classe_npc_id_classe_id"}  # D282 (0066): anche i PNG
        assert {f["name"] for f in inspect(c).get_foreign_keys("characters")} >= {"fk_characters_razza_id_razza"}
        assert {f["name"] for f in inspect(c).get_foreign_keys("npcs")} == {"fk_npcs_razza_id_razza"}
        k, v = Table("classe", MetaData(), autoload_with=c), Table("voce", MetaData(), autoload_with=c)
        # il catalogo degli status nasce già con le revisioni: le classi e le razze di partenza ci sono anche qui
        assert sorted(c.scalars(select(v.c.nome).join(k, k.c.voce_id == v.c.id))) == sorted(s["nome"] for s in classi.SEED)
        assert c.scalar(select(func.count()).select_from(v).where(v.c.tipo == "razza")) == len(razze.SEED)
    assert verifica(eng) == []
    eng.dispose()


