"""Passo 9 della migrazione a entità: titoli, concessioni, rarità con chiave stabile
(docs/migrazione/SCHEMA.md §3.7, §3.7b, §4.5, §10; DECISIONI.md D6, D9, D17, D18, D21, D59; docs/migrazione/archivio/PASSO9.md).

- la rarità: vocabolario chiuso e ordinato con chiave stabile, i dati di regole fuori dal vocabolario, il bestiario;
- il catalogo dei titoli (`/api/titoli`): bonus come righe di `modificatore`, concessioni per id;
- `pg_titolo`: un titolo unico ha un solo possessore, e lo rifiuta anche il database (`unico_blocco`);
- la colonna «Titoli» calcolata dai titoli posseduti (D21); il valore scritto prima non conta;
- le concessioni: una vincolata c'è finché c'è il titolo, una non vincolata viene consegnata e resta (D80);
- un titolo non ha modificatori suoi: un bonus è una passiva concessa (D82);
- «Re dei Giochi» e «All In» (D9) con i numeri di D17, attraverso il titolo vero; l'avviso al Master alla scadenza;
- la Forgia dei titoli, i titoli scritti sulle schede (D59), la revisione 0018 avanti e indietro."""
import pytest
from conftest import ABILITA_PARTENZA
from alembic import command
from alembic.script import ScriptDirectory
from sqlalchemy import MetaData, Table, func, inspect, select, update
from sqlalchemy.exc import IntegrityError

from app import catalogo, config, models, rules, titoli
from app import modificatori as MOD
from app import status_istanze as SI
from app.db import SessionLocal, engine
from app.models import (Abilita, Character, Concessione, Creatura, Modificatore, PgAbilita, PgStatistica, PgTitolo,
                        Status, Ticket, Titolo, Voce, VoceFlag)
from migrations.runner import _config, prepara, verifica
from migrations.runner import testa as ultima_revisione
from test_passo7b import dai as dai_abilita
from test_passo7b import nuova, scheda
from test_passo8 import applica, derivata, div, imposta_stat, pg_id, riga, stat_id, togli
from test_scontri import start

T = "/api/titoli"
A = "/api/abilita"
S = "/api/status"


# ---------------------------------------------------------------- aiuti

def cat(client, h) -> dict:
    r = client.get(T, headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def titolo(client, h, nome, atteso=201, **campi) -> dict:
    r = client.post(T, json={"nome": nome, **campi}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def def_titolo(risposta: dict, tid: int | None = None) -> dict:
    return next(t for t in risposta["titoli"] if t["id"] == (tid if tid is not None else risposta["id"]))


def dai(client, h, pid, tid, atteso=201) -> dict:
    r = client.post(f"{T}/pg/{pid}", json={"titolo_id": tid}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def togli_titolo(client, h, pid, tid, atteso=200) -> dict:
    r = client.delete(f"{T}/pg/{pid}/{tid}", headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def bonus_di(t: dict) -> list[dict]:
    """I bonus di un titolo: le righe delle passive che concede (D82)."""
    return [m for c in t["concessioni"] for m in c["modificatori"]]


def somma_stat(sid, valore) -> dict:
    return {"bersaglio_tipo": "statistica", "statistica_id": sid, "tipo": "somma", "valore": valore}


def nuovo_status(client, h, nome, mods) -> int:
    r = client.post(S, json={"nome": nome, "polarita": "buono", "modificatori": mods}, headers=h)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def re_dei_giochi(client, h) -> dict:
    return next(t for t in cat(client, h)["titoli"] if t["nome"] == "Re dei Giochi")


def status_id(nome: str) -> int:
    with SessionLocal() as db:
        return db.scalar(select(Status.voce_id).join(Voce, Voce.id == Status.voce_id).where(Voce.nome == nome))


# ---------------------------------------------------------------- la rarità (D18, SCHEMA §10)

def test_rarity_is_a_closed_ordered_vocabulary_with_stable_keys():
    assert rules.rarita_chiavi() == tuple(r["chiave"] for r in rules.scala_rarita())  # D413: il catalogo delle rarità
    assert rules.rarita_chiavi() == ("comune", "non_comune", "raro", "epico", "unico", "leggendario", "mitico", "divino")
    assert [r["nome"] for r in rules.rarita_vocabolario()][:2] == ["Comune", "Non comune"]
    assert [r["grado"] for r in rules.rarita_vocabolario()] == list(range(1, 9))
    # un nome di prima si riconosce in un punto solo; ciò che non è una rarità resta tale
    assert [rules.rarita_chiave(x) for x in ("Non Comune", "non comune", "non_comune", "LEGGENDARIO")] == \
        ["non_comune", "non_comune", "non_comune", "leggendario"]
    assert rules.rarita_chiave("Rarissimo") is None and rules.rarita_chiave(None) is None
    # i dati di regole sono indicizzati per chiave, fuori dal vocabolario
    assert rules.rarity_info("Non Comune")["creature_mult"] == 8 == next(r for r in rules.scala_rarita() if r["chiave"] == "non_comune")["molt_creatura"]
    assert rules.rarita_grado("divino") == 8 and rules.rarity_step("Raro", 1) == "Epico"
    assert rules.rules_config()["rarita"] == rules.rarita_vocabolario()


def test_the_database_keeps_only_keys_as_creature_and_title_rarity(client):
    with SessionLocal() as db:
        v = catalogo.crea(db, "creatura", "Basilisco", stato="definita")
        db.add(Creatura(voce_id=v.id, rarita_id=999))  # D464: un id che non è una rarità
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()
        v = catalogo.crea(db, "titolo", "Titolo strano", stato="definita")
        db.add(Titolo(voce_id=v.id, rarita_id=999))
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()


# ---------------------------------------------------------------- il catalogo dei titoli

def test_title_catalog_crud_by_id(client, master, p1):
    assert client.get(T, headers=p1).status_code == 403
    c = cat(client, master)
    assert c["rarita"] == rules.rarita_vocabolario() and set(c["concedibili"]) == {"abilita", "status", "oggetti"}  # D170: anche gli oggetti
    s_str = stat_id(client, master, "STR")
    spada = nuova(client, master, "skill", "Spada")
    r = titolo(client, master, "Ammazzadraghi", rarita="epico", descrizione="Ha ucciso un drago.", alias=["Draghicida"],
               bonus=[{"modificatori": [somma_stat(s_str, 10)]}],
               concessioni=[{"oggetto_id": spada, "parametri": {"grado": 3}}])
    t = def_titolo(r)
    assert (t["rarita"], t["rarita_nome"], t["unico"], t["alias"], t["possessori"]) == ("epico", "Epico", False, ["Draghicida"], [])
    # D82: il titolo non ha modificatori suoi. Il bonus è una passiva con il nome del titolo, che il titolo concede
    assert "modificatori" not in t
    [cc, bb] = t["concessioni"]
    assert (cc["oggetto_id"], cc["oggetto"], cc["vincolata"], cc["parametri"]) == (spada, "Spada", False, {"grado": 3})  # D80: predefinito
    assert (bb["oggetto"], bb["oggetto_tipo"], bb["oggetto_sottotipo"], bb["vincolata"]) == ("Ammazzadraghi", "abilita", "passiva", False)
    [m] = bb["modificatori"]
    assert (m["statistica_id"], m["tipo"], m["effetto"], m["valore"]) == (s_str, "somma", "permanente", 10)
    passiva = next(a for a in client.get(A, headers=master).json()["abilita"] if a["id"] == bb["oggetto_id"])
    assert (passiva["nome"], passiva["tipo"]) == ("Ammazzadraghi", "passiva")
    # l'API rifiuta i modificatori diretti su una fonte, e il servizio pure
    rr = client.patch(f"{T}/{t['id']}", json={"modificatori": [somma_stat(s_str, 1)]}, headers=master)
    assert rr.status_code == 422 and "bonus" in rr.json()["detail"]
    with SessionLocal() as db:
        with pytest.raises(MOD.ModificatoreNonValido, match="non porta modificatori diretti"):
            MOD.imposta_di_voce(db, t["id"], [somma_stat(s_str, 1)])
    # «tratto» e «dotazione» non ci sono più
    assert client.patch(f"{T}/{t['id']}", json={"concessioni": [{"oggetto_id": spada, "modo": "tratto"}]},
                        headers=master).status_code == 422
    # rarità e concessioni si validano
    assert "rarità" in titolo(client, master, "Altro", 422, rarita="Epicissimo")["detail"]  # D464: il nome «Epico» invece vale, alla soglia
    assert client.patch(f"{T}/{t['id']}", json={"concessioni": [{"oggetto_id": s_str, "vincolata": True}]},
                        headers=master).status_code == 422  # una statistica non si concede
    assert client.patch(f"{T}/{t['id']}", json={"concessioni": [{"oggetto_id": spada, "vincolata": True, "parametri": {"durata_s": 5}}]},
                        headers=master).status_code == 422
    assert client.patch(f"{T}/{t['id']}", json={"concessioni": [{"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 99}}]},
                        headers=master).status_code == 422  # oltre il grado che chiude il ciclo
    # cambiano solo i campi indicati: le concessioni non mandate restano. I numeri del bonus si cambiano sulla passiva
    r = client.patch(f"{T}/{t['id']}", json={"rarita": None, "nome": "Uccisore di draghi"}, headers=master)
    assert r.status_code == 200, r.text
    assert client.patch(f"{A}/{bb['oggetto_id']}", json={"modificatori": [{**somma_stat(s_str, 15), "id": m["id"]}]},
                        headers=master).status_code == 200
    t2 = def_titolo(cat(client, master), t["id"])
    assert (t2["nome"], t2["rarita"], [c["id"] for c in t2["concessioni"]]) == ("Uccisore di draghi", None, [cc["id"], bb["id"]])
    assert [(x["id"], x["valore"]) for x in bonus_di(t2)] == [(m["id"], 15)]
    # un secondo bonus: la passiva prende il nome che il titolo ha adesso
    r = client.patch(f"{T}/{t['id']}", json={"bonus": [{"vincolata": True, "modificatori": [somma_stat(s_str, 2)]}]}, headers=master)
    assert r.status_code == 200, r.text
    terzo = def_titolo(r.json(), t["id"])["concessioni"][-1]
    assert (terzo["oggetto"], terzo["vincolata"]) == ("Uccisore di draghi", True)
    # un altro ancora: il nome del titolo è preso, la passiva prende anche il bonus nel nome
    r = client.patch(f"{T}/{t['id']}", json={"bonus": [{"modificatori": [somma_stat(s_str, 9)]}]}, headers=master)
    assert def_titolo(r.json(), t["id"])["concessioni"][-1]["oggetto"] == "Uccisore di draghi: STR +9"
    # e con un nome scelto
    r = client.patch(f"{T}/{t['id']}", json={"bonus": [{"nome": "Sangue di drago", "modificatori": [somma_stat(s_str, 1)]}]}, headers=master)
    assert def_titolo(r.json(), t["id"])["concessioni"][-1]["oggetto"] == "Sangue di drago"
    assert client.patch(f"{T}/{t['id']}", json={"bonus": [{"modificatori": []}]}, headers=master).status_code == 422
    # archiviato: non si dà più, e si riporta nel catalogo
    assert def_titolo(client.post(f"{T}/{t['id']}/archivia", headers=master).json(), t["id"])["archiviata"]
    assert "archiviato" in dai(client, master, 1, t["id"], 422)["detail"]
    assert not def_titolo(client.post(f"{T}/{t['id']}/ripristina", headers=master).json(), t["id"])["archiviata"]
    assert client.patch(f"{T}/999999", json={"descrizione": "x"}, headers=master).status_code == 404


def test_a_unique_title_has_one_holder_and_the_database_says_so(client, master):
    tid = titolo(client, master, "Primo fra tutti", unico=True)["id"]
    dai(client, master, 1, tid)
    assert "lo possiede già Kelvin" in dai(client, master, 2, tid, 422)["detail"]
    with SessionLocal() as db:
        # il database rifiuta un secondo possessore anche senza passare dal servizio (UNIQUE(unico_blocco))
        db.add(PgTitolo(pg_id=2, titolo_id=tid, acquisito_at="", unico_blocco=tid))
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()
        db.add(PgTitolo(pg_id=2, titolo_id=tid, acquisito_at="", unico_blocco=tid + 1))  # solo il proprio id
        with pytest.raises(IntegrityError):
            db.flush()
        db.rollback()
        # un servizio che prova lo stesso, se il controllo leggibile non lo ferma, lo ferma il database
        c = db.get(Character, 2)
        with pytest.raises(titoli.TitoloNonValido):
            titoli.dai(db, c, tid)
    # renderlo comune e di nuovo unico: con due possessori è rifiutato
    assert client.patch(f"{T}/{tid}", json={"unico": False}, headers=master).status_code == 200
    dai(client, master, 2, tid)
    r = client.patch(f"{T}/{tid}", json={"unico": True}, headers=master)
    assert r.status_code == 422 and "Kelvin" in r.json()["detail"] and "Eric" in r.json()["detail"]


# ---------------------------------------------------------------- la colonna «Titoli» (D21)

def test_the_titles_column_is_computed_from_held_titles(client, master, p1):
    did = pg_id(client, master, "Dante")
    s_str = stat_id(client, master, "STR")
    prima = scheda(client, master, did)
    assert prima["titoli"] == [] and riga(prima, "STR")["titoli"] == 0
    # il numero scritto a mano prima del catalogo non c'è più, né sulla riga né nel modello (revisione 0035, D107)
    assert "titoli_vecchi" not in riga(prima, "STR") and not hasattr(PgStatistica, "titoli_vecchi")
    creato = titolo(client, master, "Forzuto", bonus=[{"nome": "Braccia forti", "vincolata": True, "modificatori": [somma_stat(s_str, 10)]}])
    tid = creato["id"]
    passiva = def_titolo(creato)["concessioni"][0]["oggetto_id"]
    out = dai(client, master, did, tid)["character"]
    r = riga(out, "STR")
    assert out["totals"]["STR"] == prima["totals"]["STR"] + 10 and r["titoli"] == 10
    # D82: la spiegazione mostra la passiva con il suo nome, sotto il titolo che la concede
    [x] = [v for v in r["modificatori"]["applicati"] if v["origine"] == "abilita"]
    assert (x["nome"], x["effetto_tipo"], x["effetto"], x["origine_id"]) == ("Braccia forti", "permanente", "+10", passiva)
    assert (x["concessa_da"], x["concessa_da_id"], x["concessa_da_tipo"], x["vincolata"]) == ("Forzuto", tid, "titolo", True)
    [mio] = out["titoli"]
    assert (mio["titolo_id"], mio["nome"], bonus_di(mio)[0]["valore"]) == (tid, "Forzuto", 10)
    # mandare la colonna dalla scheda non la scrive: si calcola
    stats = [{**s, "titoli": 999} for s in out["stats"]]
    assert client.patch(f"/api/characters/{did}", json={"stats": stats}, headers=master).status_code == 200
    assert scheda(client, master, did)["totals"]["STR"] == prima["totals"]["STR"] + 10
    # cambiare il titolo vale subito (D6); toglierlo lo toglie
    # cambiare i numeri della passiva vale subito per chi la ha (il contenuto segue il catalogo); il bonus è
    # vincolato: togliendo il titolo sparisce
    assert client.patch(f"{A}/{passiva}", json={"modificatori": [somma_stat(s_str, 4)]}, headers=master).status_code == 200
    assert scheda(client, master, did)["totals"]["STR"] == prima["totals"]["STR"] + 4
    togli_titolo(client, master, did, tid)
    assert scheda(client, master, did)["totals"]["STR"] == prima["totals"]["STR"]
    # un bonus NON vincolato (il predefinito, D80) viene consegnato: tolto il titolo resta al personaggio. Non è più
    # «del titolo»: sta nel totale, non nella colonna «Titoli»
    libero = titolo(client, master, "Veterano", bonus=[{"modificatori": [somma_stat(s_str, 3)]}])["id"]
    out = dai(client, master, did, libero)["character"]
    assert out["totals"]["STR"] == prima["totals"]["STR"] + 3 and riga(out, "STR")["titoli"] == 3
    [x] = [v for v in riga(out, "STR")["modificatori"]["applicati"] if v["origine"] == "abilita"]
    assert (x["nome"], x["concessa_da"], x["vincolata"]) == ("Veterano", "Veterano", False)
    out = togli_titolo(client, master, did, libero)["character"]
    assert out["totals"]["STR"] == prima["totals"]["STR"] + 3 and riga(out, "STR")["titoli"] == 0
    [x] = [v for v in riga(out, "STR")["modificatori"]["applicati"] if v["origine"] == "abilita"]
    assert x["nome"] == "Veterano" and "concessa_da" not in x
    assert "non ha questo titolo" in togli_titolo(client, master, did, tid, 422)["detail"]


# ---------------------------------------------------------------- le concessioni (D6, D18)

def test_trait_grants_exist_while_the_title_is_held(client, master):
    did = pg_id(client, master, "Dante")
    s_dex = stat_id(client, master, "DEX")
    r = client.post(A, json={"tipo": "passiva", "nome": "Occhio di falco",
                             "modificatori": [{"bersaglio_tipo": "derivata", "derivata": "precisione", "tipo": "somma", "valore": 5}]},
                    headers=master)
    assert r.status_code == 201, r.text
    occhio = r.json()["id"]
    assert next(a for a in r.json()["abilita"] if a["id"] == occhio)["modificatori"][0]["valore"] == 5
    # solo una passiva porta modificatori
    assert client.post(A, json={"tipo": "skill", "nome": "Sbirciare", "modificatori": [somma_stat(s_dex, 1)]},
                       headers=master).status_code == 422
    benedizione = nuovo_status(client, master, "Benedizione del cacciatore", [somma_stat(s_dex, 7)])
    prima = scheda(client, master, did)
    tid = titolo(client, master, "Cacciatore", concessioni=[
        {"oggetto_id": occhio, "vincolata": True}, {"oggetto_id": benedizione, "vincolata": True, "parametri": {"stack": 2}}])["id"]
    c = dai(client, master, did, tid)["character"]
    [ab] = [a for a in c["abilita"] if a["abilita_id"] == occhio]
    assert ab["concessa_da"] == {"concessione_id": ab["concessione_id"], "fonte_id": tid, "fonte": "Cacciatore", "fonte_tipo": "titolo",
                                 "vincolata": True}
    [st] = [s for s in c["status"] if s["status_id"] == benedizione]
    assert st["id"] is None and st["tratto"]["fonte"] == "Cacciatore" and st["stack"] == 2 and st["durata_s"] is None
    assert c["totals"]["DEX"] == prima["totals"]["DEX"] + 14                                   # 7 × 2 stack
    # la passiva concessa cambia la precisione (che legge anche la DEX alzata dallo status)
    assert [(x["nome"], x["effetto"]) for x in derivata(c, "precisione")["modificatori"]["applicati"]] == [("Occhio di falco", "+5")]
    with SessionLocal() as db:  # lo status di tratto non è una riga: si legge dalle concessioni
        assert db.scalar(select(func.count()).select_from(models.StatusIstanza).where(models.StatusIstanza.status_id == benedizione)) == 0
    # l'abilità di tratto non si toglie a mano: si perde con il titolo
    r = client.delete(f"{A}/istanze/{ab['id']}", headers=master)
    assert r.status_code == 409 and "Cacciatore" in r.json()["detail"]
    c = togli_titolo(client, master, did, tid)["character"]
    assert not [a for a in c["abilita"] if a["abilita_id"] == occhio] and not [s for s in c["status"] if s["status_id"] == benedizione]
    assert c["totals"] == prima["totals"]


def test_an_endowment_comes_once_and_stays(client, master):
    did = pg_id(client, master, "Dante")
    spada = nuova(client, master, "skill", "Spada")
    tid = titolo(client, master, "Schermidore", concessioni=[{"oggetto_id": spada, "parametri": {"grado": 3}}])["id"]
    out = dai(client, master, did, tid)
    [ab] = [a for a in out["character"]["abilita"] if a["abilita_id"] == spada]
    assert (ab["grado"], ab["concessione_id"]) == (3, None) and any("Spada" in n for n in out["note"])
    assert (ab["concessa_da"]["fonte"], ab["concessa_da"]["vincolata"]) == ("Schermidore", False)  # da dove viene, finché ha il titolo
    c = togli_titolo(client, master, did, tid)["character"]
    [ab] = [a for a in c["abilita"] if a["abilita_id"] == spada]
    assert ab["grado"] == 3 and ab["concessa_da"] is None  # consegnata: resta, ed è solo sua
    # scelta 1000: una concessione non vincolata aggiunta dopo viene consegnata anche a chi il titolo lo ha già
    dai(client, master, 1, tid)
    lancia = nuova(client, master, "skill", "Lancia")
    conc = def_titolo(cat(client, master), tid)["concessioni"]
    r = client.patch(f"{T}/{tid}", json={"concessioni": [{"id": conc[0]["id"], "oggetto_id": spada, "parametri": {"grado": 3}},
                                                          {"oggetto_id": lancia}]}, headers=master)
    assert r.status_code == 200 and any("Lancia" in n for n in r.json()["note"])
    assert [a["concessione_id"] for a in scheda(client, master, 1)["abilita"] if a["abilita_id"] == lancia] == [None]
    # tolta dalla fonte, ciò che è stato consegnato resta
    client.patch(f"{T}/{tid}", json={"concessioni": []}, headers=master)
    assert {a["abilita_id"] for a in scheda(client, master, 1)["abilita"]} >= {spada, lancia}
    # uno status non vincolato: applicato una volta, con la durata scritta (vuota = perenne), e resta
    veleno = nuovo_status(client, master, "Sigillo del veterano", [])
    client.patch(f"{T}/{tid}", json={"concessioni": [{"oggetto_id": veleno, "parametri": {"durata_s": 60}}]}, headers=master)
    [st] = [s for s in scheda(client, master, 1)["status"] if s["status_id"] == veleno]
    assert st["id"] is not None and st["durata_s"] == 60 and not st.get("tratto")
    togli_titolo(client, master, 1, tid)
    assert [s["durata_s"] for s in scheda(client, master, 1)["status"] if s["status_id"] == veleno] == [60]
    perenne = titolo(client, master, "Marchiato", concessioni=[{"oggetto_id": veleno}])["id"]
    c2 = dai(client, master, 2, perenne)["character"]
    assert [s["durata_s"] for s in c2["status"] if s["status_id"] == veleno] == [None]


def test_a_grant_changes_between_bound_and_unbound(client, master):
    """D80: «vincolata» si decide per ogni concessione, e si può cambiare."""
    bussola = nuova(client, master, "skill", "Bussola")
    tid = titolo(client, master, "Navigatore", concessioni=[{"oggetto_id": bussola, "vincolata": True}])["id"]
    dai(client, master, 1, tid)
    [ab] = [a for a in scheda(client, master, 1)["abilita"] if a["abilita_id"] == bussola]
    assert ab["concessione_id"] is not None
    riga_c = def_titolo(cat(client, master), tid)["concessioni"][0]
    # da vincolata a non vincolata: ciò che aveva gli viene consegnato (la stessa istanza diventa sua)
    client.patch(f"{T}/{tid}", json={"concessioni": [{"id": riga_c["id"], "oggetto_id": bussola, "vincolata": False}]}, headers=master)
    [ab2] = [a for a in scheda(client, master, 1)["abilita"] if a["abilita_id"] == bussola]
    assert (ab2["id"], ab2["concessione_id"]) == (ab["id"], None)
    # da non vincolata a vincolata: ciò che è già suo resta suo, anche perdendo il titolo
    client.patch(f"{T}/{tid}", json={"concessioni": [{"id": riga_c["id"], "oggetto_id": bussola, "vincolata": True}]}, headers=master)
    togli_titolo(client, master, 1, tid)
    assert [a["id"] for a in scheda(client, master, 1)["abilita"] if a["abilita_id"] == bussola] == [ab["id"]]
    # chi riceve il titolo adesso la ha vincolata: la perde con il titolo, e la ritrova riprendendolo
    dai(client, master, 2, tid)
    assert [a["concessione_id"] for a in scheda(client, master, 2)["abilita"] if a["abilita_id"] == bussola] == [riga_c["id"]]
    togli_titolo(client, master, 2, tid)
    assert not [a for a in scheda(client, master, 2)["abilita"] if a["abilita_id"] == bussola]
    with SessionLocal() as db:  # la concessione non si cancella: si calcola in lettura
        assert db.get(Concessione, riga_c["id"]).vincolata is True
    dai(client, master, 2, tid)
    assert len([a for a in scheda(client, master, 2)["abilita"] if a["abilita_id"] == bussola]) == 1


def test_changing_trait_grants_realigns_every_holder(client, master):
    tid = titolo(client, master, "Esploratore")["id"]
    dai(client, master, 1, tid)
    dai(client, master, 2, tid)
    bussola = nuova(client, master, "skill", "Orientamento")
    r = client.patch(f"{T}/{tid}", json={"concessioni": [{"oggetto_id": bussola, "vincolata": True, "parametri": {"grado": 2}}]}, headers=master)
    assert r.status_code == 200, r.text
    for pid in (1, 2):
        [ab] = [a for a in scheda(client, master, pid)["abilita"] if a["abilita_id"] == bussola]
        assert ab["grado"] == 2 and ab["concessa_da"]["fonte_id"] == tid
    client.patch(f"{T}/{tid}", json={"concessioni": []}, headers=master)
    for pid in (1, 2):
        assert not [a for a in scheda(client, master, pid)["abilita"] if a["abilita_id"] == bussola]
    # chi conosce già l'abilità per conto suo la tiene come sua, anche perdendo il titolo. D81: accanto ha il livello
    # concesso, che è un'altra riga e se ne va con il titolo; l'abilità si usa al più alto dei due
    dai_abilita(client, master, bussola, pid=1, grado=5)
    client.patch(f"{T}/{tid}", json={"concessioni": [{"oggetto_id": bussola, "vincolata": True}]}, headers=master)
    sue = {a["concessione_id"] is None: a for a in scheda(client, master, 1)["abilita"] if a["abilita_id"] == bussola}
    assert (sue[True]["grado"], sue[False]["grado"]) == (5, 1) and sue[True]["grado_abilita"] == sue[False]["grado_abilita"] == 5
    assert not sue[True]["provvisoria"] and sue[True]["livello_concesso"] == 1
    togli_titolo(client, master, 1, tid)
    assert [(a["grado"], a["concessione_id"]) for a in scheda(client, master, 1)["abilita"] if a["abilita_id"] == bussola] == [(5, None)]


# ---------------------------------------------------------------- «Re dei Giochi» e «All In» (D9, D17)

def test_d17_numbers_through_the_real_title(client, master):
    """LCK 1500, base LCK / 100. Il titolo è quello del seed; D59: il Dante vero non lo riceve, questo sì, nel test.
    Dalla 0039 (D113 §4) il titolo dà Fortuna +10 e le righe sono sul contributo della Fortuna."""
    did = pg_id(client, master, "Dante")
    imposta_stat(client, master, did, "LCK", 1500)
    bf = lambda: derivata(scheda(client, master, did), "bonusFortuna")  # noqa: E731
    rdg = re_dei_giochi(client, master)
    assert rdg["unico"] and rdg["possessori"] == [] and rdg["rarita"] is None
    # D80: le abilità di «Re dei Giochi» sono vincolate al titolo
    assert {(c["oggetto"], c["oggetto_sottotipo"], c["vincolata"]) for c in rdg["concessioni"]} == {
        ("Re dei Giochi", "passiva", True), ("All In", "attiva", True)}
    # nessun modificatore → 15
    assert bf()["value"] == 15
    # il titolo → Fortuna 1510 e la passiva «Re dei Giochi» (fattore 2 sul contributo) → 30,2
    c = dai(client, master, did, rdg["id"])["character"]
    assert {a["nome"]: a["tipo"] for a in c["abilita"] if a["concessa_da"] and a["nome"] not in ABILITA_PARTENZA} == {
        "Re dei Giochi": "passiva", "All In": "attiva"}  # D407: la classe di Dante concede la sua
    assert bf()["value"] == pytest.approx(30.2) and bf()["formula"] == "LCK / 100"
    # più lo status «All In» (divisore 1 e fattore 1, in corso) → 1510, con la passiva scartata
    all_in = status_id("All In")
    ist = applica(client, master, did, all_in)
    d = bf()
    assert d["value"] == 1510
    [scartata] = d["modificatori"]["scartati"]
    assert (scartata["nome"], scartata["effetto_tipo"], scartata["valore"]) == ("Re dei Giochi", "permanente", 2)
    assert scartata["motivo"] == "un effetto in corso prevale su uno permanente: All In"
    # «All In» finisce → 30,2
    togli(client, master, ist)
    assert bf()["value"] == pytest.approx(30.2)
    # senza il titolo torna 15, e passiva e attiva non ci sono più
    c = togli_titolo(client, master, did, rdg["id"])["character"]
    assert bf()["value"] == 15 and not [a for a in c["abilita"] if a["nome"] in ("Re dei Giochi", "All In")]
def test_a_status_with_the_warning_flag_warns_the_master_when_it_expires(client, master):
    """Il flag `avvisa_scadenza` (passo 9, D9). Dalla 0039 «All In» non lo ha più (la sua conseguenza è la «Sfortuna»,
    D113 §4): lo prova uno status del Master."""
    did = pg_id(client, master, "Dante")
    all_in = status_id("All In")
    with SessionLocal() as db:
        assert [f.flag for f in db.scalars(select(VoceFlag).where(VoceFlag.voce_id == all_in))] == []
        assert db.get(Status, all_in).durata_suggerita_s == 10 * rules.turno_secondi()
    r = client.post(S, json={"nome": "Presagio", "polarita": "cattivo", "flags": ["avvisa_scadenza"],
                             "durata_suggerita_s": 10 * rules.turno_secondi()}, headers=master)
    assert r.status_code == 201, r.text
    presagio = r.json()["id"]
    applica(client, master, did, presagio, perenne=False)  # la durata suggerita: 10 turni
    with SessionLocal() as db:
        esito = SI.passa_tempo(db, db.get(Character, did), 10 * rules.turno_secondi())
        db.commit()
        assert [x["nome"] for x in esito["scaduti"]] == ["Presagio"]
        [tk] = db.scalars(select(Ticket).where(Ticket.kind == "avviso")).all()
        assert (tk.autore_tipo, tk.char_id, tk.status) == ("sistema", did, "aperta") and "Presagio" in tk.title
        avviso = tk.id
    # il Master lo vede fra le richieste; uno status senza il flag non avvisa, «All In» nemmeno
    r = client.get("/api/tickets?kind=avviso", headers=master)
    assert r.status_code == 200, r.text
    assert [t["id"] for t in r.json()["items"]] == [avviso]
    with SessionLocal() as db:
        SI.applica(db, db.get(Character, did), status_id("Veleno"), durata_s=6)
        SI.applica(db, db.get(Character, did), all_in, durata_s=6)
        SI.passa_tempo(db, db.get(Character, did), 6)
        db.commit()
        assert db.scalar(select(func.count()).select_from(Ticket).where(Ticket.kind == "avviso")) == 1
def test_a_status_with_the_warning_flag_expiring_in_a_fight_warns_the_master(client, master):
    r = client.post(S, json={"nome": "Presagio", "polarita": "cattivo", "flags": ["avvisa_scadenza"]}, headers=master)
    assert r.status_code == 201, r.text
    applica(client, master, 1, r.json()["id"], perenne=False, durata_s=rules.turno_secondi())  # un turno
    sc = start(client, master, pg_ids=(1,))
    assert sc["state"]["ordine"][sc["state"]["turno"]] == "p1"
    r = client.post(f"/api/scontri/{sc['id']}/fine-turno", json={"version": sc["version"]}, headers=master)
    assert r.status_code == 200, r.text
    with SessionLocal() as db:
        [tk] = db.scalars(select(Ticket).where(Ticket.kind == "avviso")).all()
        assert "Presagio" in tk.title and "Kelvin" in tk.title


# ---------------------------------------------------------------- la Forgia, i tiri, i titoli scritti prima

def test_the_forge_title_wizard_creates_a_catalog_title(client, master):
    did = pg_id(client, master, "Dante")
    draft = {"name": "Ammazzalupi", "rarity": "Non Comune", "how": "Cento lupi", "bonus": [{"code": "STR", "val": 6}],
             "effType": "nessuno", "trigger": "Il centesimo lupo", "charId": did}
    prima = scheda(client, master, did)["totals"]["STR"]
    r = client.post("/api/forge/entries", json={"kind": "titles", "draft": draft}, headers=master)
    assert r.status_code == 201, r.text
    t = next(x for x in cat(client, master)["titoli"] if x["nome"] == "Ammazzalupi")
    # D113 §3: i bonus sono righe della lista di statistiche del titolo, vincolate (vanno via con il titolo, scelta 718)
    assert (t["rarita"], [(x["codice"], x["valore"], x["vincolata"]) for x in t["statistiche"]]) == ("non_comune", [("STR", 6, True)])
    assert t["concessioni"] == []
    assert r.json()["entry"]["titolo_id"] == t["id"] and t["possessori"] == [{"tipo": "pg", "id": did, "nome": "Dante"}]  # D282: con il tipo (riscritto)
    assert scheda(client, master, did)["totals"]["STR"] == prima + 6
    # lo stesso nome di un titolo del catalogo ferma il wizard
    pv = client.post("/api/forge/preview", json={"kind": "titles", "draft": {**draft, "charId": None}}, headers=master).json()
    assert "esiste già" in pv["steps"][0] or "catalogo dei titoli" in pv["steps"][0]


def test_a_roll_carries_a_held_title_by_id(client, master, p1):
    tid = titolo(client, master, "Fortunello")["id"]
    url = "/api/table/characters/1/rolls"
    r = client.post(url, json={"call": "sopra", "mods": [{"kind": "Titolo", "titolo_id": tid, "mod": 5}]}, headers=p1)
    assert r.status_code == 422  # Kelvin non lo possiede
    dai(client, master, 1, tid)
    r = client.post(url, json={"call": "sopra", "mods": [{"kind": "Titolo", "titolo_id": tid, "mod": 5, "text": "fortuna"}]}, headers=p1)
    assert r.status_code == 201, r.text
    [m] = [x for x in r.json()["mods"] if x["kind"] == "Titolo"]
    assert (m["titolo_id"], m["name"], m["mod"]) == (tid, "Fortunello", 5) and r.json()["total"] == r.json()["natural"] + 5
    client.patch(f"{T}/{tid}", json={"nome": "Fortunato"}, headers=master)  # il nome si legge adesso dal catalogo
    tiri = client.get("/api/table/rolls?char_id=1", headers=p1).json()
    assert [x["name"] for x in tiri[0]["mods"] if x["kind"] == "Titolo"] == ["Fortunato"]


def test_old_sheet_titles_are_gone(client, master):
    """D107: i titoli scritti sulla scheda prima del catalogo non esistono più; restano quelli del catalogo."""
    c = scheda(client, master, 1)
    assert "titles" not in c and len(c["titoli"]) == 3
    r = client.patch("/api/characters/1", json={"titles": []}, headers=master)
    assert r.status_code == 422 and "catalogo" in r.json()["detail"]


# ---------------------------------------------------------------- la revisione 0018

def revisione():
    return ScriptDirectory.from_config(_config()).get_revision("0018").module


def test_revision_constants_equal_the_app_seed():
    """Le costanti della 0018 sono il seed di prima della 0039 (D113 §4): la 0039 le riconosce (`PRIMA`) e le porta a
    quelle di `titoli.SEED`. Turni e ricarica non cambiano."""
    rev, s = revisione(), titoli.SEED
    r39 = ScriptDirectory.from_config(_config()).get_revision("0039").module
    assert rev.TURNO_SECONDI == rules.TURNO_SECONDI_SEME and rev.TURNI_ALL_IN == titoli.SEED_TURNI_ALL_IN == r39.TURNI_ALL_IN
    st = rev.SEED_STATUS
    assert {k: st[k] for k in ("nome", "polarita", "stack_max", "durata_suggerita_s")} == \
        {k: s["status"][k] for k in ("nome", "polarita", "stack_max", "durata_suggerita_s")}
    assert (st["flags"], st["descrizione"], st["divisore"]) == ([r39.FLAG_AVVISO], r39.PRIMA["status"], r39.DIVISORE_A)
    assert (rev.DERIVATA, rev.PARAMETRO) == (r39.DERIVATA, r39.PARAMETRO)
    assert rev.SEED_PASSIVA["divisore"] == r39.DIVISORE_R
    assert (rev.SEED_PASSIVA["nome"], rev.SEED_PASSIVA["descrizione"]) == (s["passiva"]["nome"], r39.PRIMA["passiva"])
    assert (rev.SEED_ATTIVA["nome"], rev.SEED_ATTIVA["descrizione"]) == (s["attiva"]["nome"], r39.PRIMA["attiva"])
    assert {k: rev.SEED_TITOLO[k] for k in ("nome", "unico", "descrizione")} == {k: s["titolo"][k] for k in ("nome", "unico", "descrizione")}
    assert rev.RARITA == rules.rarita_chiavi() and set(rev.NOMI_DI_PRIMA) == set(rules.rarita_chiavi())
def test_revision_mech_equals_what_the_ability_catalog_saves(client, master):
    """La meccanica che la 0018 scrive per l'attiva «All In» è quella che il catalogo delle abilità salva."""
    from app import abilita as AB
    with SessionLocal() as db:
        sid = status_id("All In")
        salvata = AB.mech_da_nomi(db, titoli.seed_mech_attiva("All In"), "attiva")
        # la ricarica di un giorno (D73) è della revisione 0022: la 0018 scrive il resto
        assert salvata["cooldown"] == titoli.SEED_RICARICA_ALL_IN
        # D131: la 0052 porta l'applicazione nella forma comune
        r52 = ScriptDirectory.from_config(_config()).get_revision("0052").module
        assert {**salvata, "cooldown": {"valore": 0, "unita": "turni"}} == r52.avanti(revisione().mech_attiva(sid))[0]


def _seme(db) -> dict:
    """Ciò che è «Re dei Giochi» nel DB, confrontabile fra due copie (gli id diventano nomi)."""
    t = db.scalar(select(Titolo).join(Voce, Voce.id == Titolo.voce_id).where(Voce.nome == "Re dei Giochi"))
    conc = list(db.scalars(select(Concessione).where(Concessione.fonte_id == t.voce_id).order_by(Concessione.id)))
    out = {"titolo": (t.voce.nome, t.voce.descrizione, t.voce.stato, t.unico, t.rarita), "concessioni": []}
    for c in conc:
        a = db.get(Abilita, c.oggetto_id)
        mods = [(m.bersaglio_tipo, m.derivata, m.parametro, m.tipo, m.valore)
                for m in db.scalars(select(Modificatore).where(Modificatore.voce_id == a.voce_id))]
        mech = a.mech
        if mech:
            az = mech["effetti"][0]["azione"]
            sid = az["applicazione"]["status_id"]  # D131: l'applicazione nella forma comune, con l'id
            s = db.get(Status, sid)
            mech = {**mech, "effetti": [{**mech["effetti"][0], "azione": {
                **az, "applicazione": {**az["applicazione"], "status_id": s.voce.nome}}}]}
            out["status"] = (s.voce.nome, s.voce.descrizione, s.polarita, s.durata_suggerita_s, s.stack_max, s.dispellabile,
                             [f.flag for f in db.scalars(select(VoceFlag).where(VoceFlag.voce_id == sid))],
                             [(m.bersaglio_tipo, m.derivata, m.parametro, m.tipo, m.valore)
                              for m in db.scalars(select(Modificatore).where(Modificatore.voce_id == sid))])
        out["concessioni"].append((c.vincolata, c.parametri or None, a.voce.nome, a.sottotipo, a.voce.descrizione, a.voce.stato,
                                   a.mech_versione, mech, mods))
    return out


def test_revision_0018_back_and_forth_and_the_creation_path(client, master):
    with SessionLocal() as db:
        dal_seed = _seme(db)
    tid = re_dei_giochi(client, master)["id"]
    dai(client, master, 1, tid)
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0017")
    engine.dispose()
    nomi = set(inspect(engine).get_table_names())
    assert not {"titolo", "concessione", "pg_titolo", "roll_titolo"} & nomi
    assert "concessione_id" not in {c["name"] for c in inspect(engine).get_columns("pg_abilita")}
    with engine.begin() as conn:
        vf, v = Table("voce_flag", MetaData(), autoload_with=conn), Table("voce", MetaData(), autoload_with=conn)
        assert conn.scalar(select(func.count()).select_from(vf).where(vf.c.flag == "avvisa_scadenza")) == 0
        # le voci restano: rinominate, la revisione deve crearne di nuove uguali al seed (il percorso di creazione)
        for nome in ("All In", "Re dei Giochi"):
            conn.execute(update(v).where(v.c.nome == nome).values(nome=f"{nome} (vecchio)", nome_norm=f"{catalogo.norm(nome)} (vecchio)"))
    engine.dispose()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == ("0017", ultima_revisione()) and verifica(engine) == []
    with SessionLocal() as db:
        assert _seme(db) == dal_seed
        assert db.scalar(select(func.count()).select_from(PgTitolo)) == 0  # i titoli dati si perdono (D59)
        prima = [db.scalar(select(func.count()).select_from(x)) for x in (Voce, Concessione, Modificatore, Titolo)]
    engine.dispose()
    with engine.begin() as conn:  # rieseguita, la trasformazione non aggiunge nulla
        nuovo = revisione().re_dei_giochi(conn)
    with SessionLocal() as db:
        assert [db.scalar(select(func.count()).select_from(x)) for x in (Voce, Concessione, Modificatore, Titolo)] == prima
        assert db.get(Titolo, nuovo).voce.nome == "Re dei Giochi"
    # il programma funziona: il titolo nuovo si dà
    assert dai(client, master, 1, nuovo)["character"]["titoli"][-1]["nome"] == "Re dei Giochi"


def test_revision_0018_on_an_empty_db(tmp_path):
    from sqlalchemy import create_engine
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)
    with eng.connect() as c:
        assert {"titolo", "concessione", "pg_titolo", "roll_titolo"} <= set(inspect(c).get_table_names())
        assert {x["name"] for x in inspect(c).get_check_constraints("pg_titolo")} == {"ck_pg_titolo_unico_blocco", "ck_pg_titolo_portatore"}  # D282 (0066): PG o PNG
        assert "rarita" in {fk["referred_table"] for fk in inspect(c).get_foreign_keys("creatura")}  # D413 (0101): FK, non CHECK
        t, v = Table("titolo", MetaData(), autoload_with=c), Table("voce", MetaData(), autoload_with=c)
        # il catalogo degli status nasce già con le revisioni (0008): «Re dei Giochi» c'è anche qui
        assert c.execute(select(v.c.nome, t.c.unico).join(t, t.c.voce_id == v.c.id)).all() == [("Re dei Giochi", True)]
    assert verifica(eng) == []
    eng.dispose()


@pytest.mark.storico  # la conversione della revisione 0018, congelata (tests/conftest.py)
def test_creature_rarity_names_become_keys_and_back(client, master):
    with SessionLocal() as db:
        v = catalogo.crea(db, "creatura", "Grifone", stato="definita")
        db.add(Creatura(voce_id=v.id, rarita="non_comune"))
        db.commit()
        gid = v.id
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0017")
    with engine.begin() as conn:
        cr = Table("creatura", MetaData(), autoload_with=conn)
        assert conn.scalar(select(cr.c.rarita).where(cr.c.voce_id == gid)) == "Non Comune"  # il nome di prima
    engine.dispose()
    prepara(config.DATABASE_URL, copia=False)
    with SessionLocal() as db:
        assert db.get(Creatura, gid).rarita == "non_comune"
