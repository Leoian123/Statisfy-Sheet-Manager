"""Passo 7b della migrazione a entità: le abilità dei personaggi
(docs/migrazione/DECISIONI.md D1, D2, D10, D11, D20, D32, D59; docs/migrazione/archivio/PASSO7B.md).

- `pg_abilita`: l'istanza indica la definizione per id e non copia né nome né meccanica; due personaggi con la stessa
  abilità hanno lo stesso `abilita_id`; una modifica nel catalogo vale subito per tutti;
- l'albero dei rami: `parent_id` coerente con `abilita.deriva_da_id`, stesso portatore garantito dal database;
- `particolarita`: aggiunge e basta; una skill non ha varianti; una specializzazione nasce solo alla chiusura di un
  ciclo (grado ≥ X) e lo chiude; la variante di un miracolo la concede solo un Master;
- l'abilità effettiva si calcola in lettura ed è sulla scheda del Master e del proprietario;
- la Forgia assegna dando la definizione del catalogo, anche per le voci nate prima del catalogo;
- le abilità di oggi sulle schede non si toccano (D59);
- la revisione 0014 su un DB di prima di Alembic, su uno alla 0013 e ritorno, su uno vuoto."""
import itertools
import pytest
from alembic import command
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.attributes import flag_modified

from app import abilita, config
from app import pg_abilita as PA
from app import tipi_danno as TD
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, F, M
from app.models import Abilita, Character, ForgeEntry, Npc, Particolarita, PgAbilita, User
from conftest import pre_alembic, senza_id_risorse, senza_titoli_di_esempio
from migrations.runner import _config, prepara, testa as ultima_revisione, verifica
from test_forge import save
from test_passo7a import SPELL, cat, crea, dio, modifica, sfera, sid, tabelle, una

API = "/api/abilita"
TABELLE = {"pg_abilita", "particolarita"}

DARDO = M(EFF("danno", F("dadi", tipo="Vis", dadi="2d6")), etichette=["Vis"])
# ciò che una particolarità aggiunge: solo effetti, interazioni, rider, etichette
INSEGUE = {"effetti": [EFF("status_applica", F("fissa", min=5), status="Veleno", turni=2)], "etichette": ["Insegue"]}
# La passiva di un nodo (D105, D106): agisce nelle azioni compiute con quel nodo. Un effetto «sempre» non è di una
# specializzazione: resta ammesso in una variante, che è l'abilità stessa
BONUS = {"effetti": [EFF("stat_mod", lato="se", evento="quando_colpisce", stat="precisione", valore=5, turni=2)]}
SEMPRE = {"effetti": [EFF("stat_mod", lato="se", evento="passivo", stat="precisione", valore=5)]}


def scheda(client, h, pg=1) -> dict:
    r = client.get(f"/api/characters/{pg}", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def conosciute(client, h, tipo="pg", pid=1) -> list[dict]:
    r = client.get(f"{API}/portatori/{tipo}/{pid}", headers=h)
    assert r.status_code == 200, r.text
    return r.json()["abilita"]


def dai(client, h, abilita_id, *, tipo="pg", pid=1, atteso=201, **corpo) -> dict:
    r = client.post(f"{API}/portatori/{tipo}/{pid}", json={"abilita_id": abilita_id, **corpo}, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def nodo(risposta: dict, iid: int | None = None) -> dict:
    return next(a for a in risposta["abilita"] if a["id"] == (iid if iid is not None else risposta["id"]))


def imposta(client, h, iid, atteso=200, **corpo) -> dict:
    r = client.patch(f"{API}/istanze/{iid}", json=corpo, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


_maestrie = itertools.count(1)


def concessa_nuova(iid: int, mech: dict | None = None, modificatori=None, *, usando="nodo", tipo="passiva",
                   nome: str | None = None) -> dict:
    """Il corpo di «crea e concedi» (D112): l'abilità nuova che una specializzazione dell'istanza `iid` concede.
    `mech` = ciò che fa, scritto come un'aggiunta (effetti, interazioni, rider, etichette); `usando` = la condizione
    d'uso: "nodo" = l'abilità dell'istanza (ciò che l'interfaccia propone), None = sempre, oppure l'id di un'abilità."""
    if usando == "nodo":
        with SessionLocal() as db:
            r = db.get(PgAbilita, iid)
            usando = r.abilita_id if r is not None else None
    nuova = {"nome": nome or f"Maestria {next(_maestrie)}", "tipo": tipo, "vale_usando_id": usando if tipo == "passiva" else None}
    if mech and any(mech.get(k) for k in mech if k != "v"):
        nuova["mech"] = {"v": 1, "tipo": abilita.tipo_mech(tipo), **{k: v for k, v in mech.items() if k not in ("v", "tipo")}}
    if modificatori:
        nuova["modificatori"] = modificatori
    return {"nuova": nuova}


def particolare(client, h, iid, quale, mech, atteso=201, **corpo) -> dict:
    """Una variante con quella aggiunta, oppure (D112) una specializzazione che concede un'abilità passiva nuova con
    quella meccanica e con la condizione «usando l'abilità dell'istanza»."""
    if quale == "specializzazioni":
        dati = {**concessa_nuova(iid, mech, corpo.pop("modificatori", None), usando=corpo.pop("usando", "nodo")), **corpo}
    else:
        dati = {"mech": mech, **corpo}
    r = client.post(f"{API}/istanze/{iid}/{quale}", json=dati, headers=h)
    assert r.status_code == atteso, r.text
    return r.json()


def nuova(client, h, tipo, nome, **campi) -> int:
    return crea(client, h, tipo=tipo, nome=nome, **campi)["id"]


def npc_id() -> int:
    with SessionLocal() as db:
        return db.scalar(select(Npc.id).order_by(Npc.id))


# ---------------------------------------------------------------- permessi

def test_routes_are_master_only(client, master, p1):
    for metodo, percorso in (("get", f"{API}/portatori/pg/1"), ("post", f"{API}/portatori/pg/1"),
                             ("patch", f"{API}/istanze/1"), ("delete", f"{API}/istanze/1"),
                             ("post", f"{API}/istanze/1/varianti"), ("post", f"{API}/istanze/1/specializzazioni"),
                             ("patch", f"{API}/particolarita/1"), ("delete", f"{API}/particolarita/1")):
        r = getattr(client, metodo)(percorso, headers=p1, **({} if metodo in ("get", "delete") else {"json": {}}))
        assert r.status_code == 403, (metodo, percorso, r.text)
    assert client.get(f"{API}/portatori/pg/1").status_code == 401
    assert client.get(f"{API}/portatori/pg/999999", headers=master).status_code == 404
    assert client.get(f"{API}/portatori/creatura/1", headers=master).status_code == 422  # solo PG e PNG
    assert client.patch(f"{API}/istanze/999999", json={"grado": 2}, headers=master).status_code == 404
    assert client.delete(f"{API}/particolarita/999999", headers=master).status_code == 404


# ---------------------------------------------------------------- l'istanza: nessun nome, nessuna meccanica

def test_instance_points_to_the_definition_and_copies_nothing(client, master, p1, p2):
    """D1: l'istanza ha solo i dati suoi; nome e meccanica si leggono dalla definizione, ogni volta."""
    c = cat(client, master)
    dardo = nuova(client, master, "incantesimo", "Saetta Arcana", descrizione="Un dardo di forza", sfere=[sfera(c, "Vis")], mech=DARDO)
    assert scheda(client, master)["abilita"] == []
    r = dai(client, master, dardo)
    a = nodo(r)
    assert (a["abilita_id"], a["parent_id"], a["profondita"], a["nome"], a["tipo"], a["descrizione"]) == \
        (dardo, None, 0, "Saetta Arcana", "incantesimo", "Un dardo di forza")
    assert (a["grado"], a["pct"], a["cicli_chiusi"], a["usi"], a["x"], a["sfere"]) == (1, 0, 0, 0, 10, ["Vis"])
    assert a["acquisita_at"] and a["varianti"] == [] and a["specializzazioni"] == [] and a["mech_base"] is True
    assert a["mech"] == una(cat(client, master), dardo)["mech"] and "2d6 Vis" in a["mech_testo"]
    assert a["mech_nomi"] == a["mech"]                                      # D368: all'editor per id
    assert r["portatore"] == {"pg_id": 1, "nome": "Kelvin"} and r["avvisi"] == []
    # sulla tabella non c'è posto per un nome o una meccanica
    colonne = {c.name for c in PgAbilita.__table__.columns}
    # `concessione_id` (passo 9): l'istanza esiste perché un titolo la concede come tratto; `provvisoria` (D81): è nata
    # al primo uso di un'abilità concessa; `fuso_in_id` (D100): il nodo padroneggiato con cui si è fusa. Nessun nome,
    # nessuna meccanica; `particolarita_id` (D112): la specializzazione che concede l'istanza
    # `creatura_id` (D346, revisione 0074): le abilità sue di un esemplare
    assert colonne == {"id", "pg_id", "npc_id", "creatura_id", "abilita_id", "parent_id", "grado", "pct", "cicli_chiusi", "usi", "acquisita_at",
                       "concessione_id", "provvisoria", "fuso_in_id", "particolarita_id",
                       "scatto_s"}  # D198: i secondi dall'ultimo scatto a turno della passiva, fuori dagli scontri
    # la scheda la porta al Master e al proprietario; un altro PG che la riceve indica la stessa definizione
    assert scheda(client, master)["abilita"] == r["abilita"] == scheda(client, p1)["abilita"]
    altro = nodo(dai(client, master, dardo, pid=2, grado=4, pct=37.5))
    assert (altro["abilita_id"], altro["grado"], altro["pct"]) == (dardo, 4, 37.5) and altro["id"] != a["id"]
    assert [x["abilita_id"] for x in scheda(client, p2, 2)["abilita"]] == [dardo]
    # la definizione cambia nel catalogo: vale subito per tutti e due, e gli id delle istanze restano
    modifica(client, master, dardo, nome="Dardo di Forza Pura", mech=M(EFF("danno", F("dadi", tipo="Vis", dadi="3d6"))))
    for pg, iid in ((1, a["id"]), (2, altro["id"])):
        ora = scheda(client, master, pg)["abilita"][0]
        assert (ora["id"], ora["nome"]) == (iid, "Dardo di Forza Pura") and "3d6 Vis" in ora["mech_testo"]
    # archiviarla non la toglie a chi la conosce; non si può più dare
    client.post(f"{API}/{dardo}/archivia", headers=master)
    assert scheda(client, master)["abilita"][0]["archiviata"] is True
    assert "archiviata" in dai(client, master, dardo, pid=3, atteso=422)["detail"]


def test_one_instance_per_bearer_and_definition(client, master):
    spada = nuova(client, master, "skill", "Spada")
    primo = dai(client, master, spada)
    assert "conosce già «Spada»" in dai(client, master, spada, atteso=422)["detail"]
    assert "Non è un'abilità del catalogo" in dai(client, master, 999999, atteso=422)["detail"]
    assert dai(client, master, spada, atteso=422, grado=11)["detail"].startswith("Kelvin conosce già")
    with SessionLocal() as db:
        # D62: il database non impone più una sola istanza per portatore e abilità. Una seconda nasce con
        # «torna ai fondamentali» (`riapprendi`, tests/test_d61_d73.py); `dai` resta per ciò che non si conosce ancora
        db.add(PgAbilita(pg_id=1, abilita_id=spada))
        db.flush()
        db.rollback()
        for campi in ({}, {"pg_id": 2, "npc_id": npc_id()}, {"pg_id": 2, "grado": 0}, {"pg_id": 2, "pct": 101},
                      {"pg_id": 2, "cicli_chiusi": -1}, {"pg_id": 2, "abilita_id": 999999}):
            db.add(PgAbilita(**{"abilita_id": spada, **campi}))
            with pytest.raises(IntegrityError):
                db.flush()
            db.rollback()
    assert [a["id"] for a in conosciute(client, master)] == [primo["id"]]


def test_npc_is_a_bearer_too(client, master):
    nid = npc_id()
    spada = nuova(client, master, "skill", "Spada")
    r = dai(client, master, spada, tipo="npc", pid=nid, grado=7)
    assert r["portatore"]["npc_id"] == nid and nodo(r)["grado"] == 7
    assert [a["nome"] for a in conosciute(client, master, "npc", nid)] == ["Spada"]
    assert conosciute(client, master) == []  # il PG con lo stesso numero non c'entra
    with SessionLocal() as db:
        riga = db.scalar(select(PgAbilita).where(PgAbilita.npc_id.is_not(None)))  # D407: i PG hanno quelle di classe
        assert (riga.pg_id, riga.npc_id) == (None, nid)
        db.delete(db.get(Npc, nid))  # eliminato il PNG, le sue istanze se ne vanno con lui
        db.commit()
        assert db.scalar(select(func.count()).select_from(PgAbilita).where(PgAbilita.npc_id.is_not(None))) == 0


def test_grade_pct_and_cycles_are_set_by_the_master(client, master):
    corta = nuova(client, master, "skill", "Arte Breve", x_ciclo=5)
    iid = dai(client, master, corta)["id"]
    a = nodo(imposta(client, master, iid, grado=4, pct=62.5), iid)
    assert (a["grado"], a["pct"], a["x"], a["cicli_chiusi"]) == (4, 62.5, 5, 0)
    assert nodo(imposta(client, master, iid, pct=10), iid)["grado"] == 4  # cambia solo ciò che è indicato
    assert "da 1 a 5" in imposta(client, master, iid, 422, grado=6)["detail"]      # il grado X è della definizione
    assert "da 1 a 5" in dai(client, master, corta, pid=2, atteso=422, grado=6)["detail"]
    assert imposta(client, master, iid, 422, grado=0)["detail"] and imposta(client, master, iid, 422, pct=100.5)["detail"]
    assert imposta(client, master, iid, 422)["detail"] == "Niente da modificare."
    assert client.patch(f"{API}/istanze/{iid}", json={"nome": "Altro"}, headers=master).status_code == 422
    assert nodo(imposta(client, master, iid, cicli_chiusi=2), iid)["cicli_chiusi"] == 2


# ---------------------------------------------------------------- l'albero dei rami (D2, D20)

def test_branches_follow_the_derivation_of_the_catalog(client, master):
    spada = nuova(client, master, "skill", "Spada")
    iaido = nuova(client, master, "skill", "Spada: Iaido", deriva_da_id=spada)
    fulmine = nuova(client, master, "skill", "Spada Iaido: Fulmine", deriva_da_id=iaido)
    scherma = nuova(client, master, "skill", "Spada: Scherma", deriva_da_id=spada)
    arco = nuova(client, master, "skill", "Arco")
    # un ramo non si dà a chi non conosce la skill da cui nasce
    assert "deve prima conoscere «Spada»" in dai(client, master, iaido, atteso=422)["detail"]
    radice = dai(client, master, spada)["id"]
    dai(client, master, arco)
    # aprire un ramo = dare la definizione che deriva: il padre lo decide il catalogo, non chi chiama
    r = dai(client, master, iaido)
    ramo = nodo(r)
    assert (ramo["parent_id"], ramo["profondita"], ramo["deriva_da_id"], ramo["grado"]) == (radice, 1, spada, 1)
    assert len(r["avvisi"]) == 1 and "di norma un ramo si apre quando la skill madre chiude un ciclo" in r["avvisi"][0]
    assert client.post(f"{API}/portatori/pg/1", json={"abilita_id": scherma, "parent_id": ramo["id"]}, headers=master).status_code == 422
    foglia = nodo(dai(client, master, fulmine))
    assert (foglia["parent_id"], foglia["profondita"]) == (ramo["id"], 2)
    imposta(client, master, radice, grado=10)
    r = dai(client, master, scherma)   # secondo ramo con la madre al grado X e nessun ciclo chiuso: ancora un avviso
    assert len(r["avvisi"]) == 1
    secondo = r["id"]
    # l'albero arriva già ordinato: ogni radice seguita dai suoi rami
    assert [(a["nome"], a["profondita"]) for a in r["abilita"]] == [
        ("Arco", 0), ("Spada", 0), ("Spada: Iaido", 1), ("Spada Iaido: Fulmine", 2), ("Spada: Scherma", 1)]
    # ogni nodo ha grado e cicli propri
    assert nodo(imposta(client, master, ramo["id"], grado=6), ramo["id"])["grado"] == 6
    assert nodo(r, radice)["grado"] == 10
    # il servizio garantisce che la definizione di un ramo derivi da quella della madre
    with SessionLocal() as db:
        for riga in db.scalars(select(PgAbilita)):
            madre = db.get(PgAbilita, riga.parent_id) if riga.parent_id is not None else None
            assert db.get(Abilita, riga.abilita_id).deriva_da_id == (madre.abilita_id if madre else None)
    # e il catalogo non lascia spostare un ramo che qualcuno conosce
    r = modifica(client, master, iaido, 422, deriva_da_id=arco)
    assert "già conosciuta da 1 personaggio" in r["detail"]
    assert modifica(client, master, iaido, deriva_da_id=spada, descrizione="Estrazione fulminea")["id"] == iaido  # uguale: va bene
    # togliere una skill che ha rami: serve dirlo
    r = client.delete(f"{API}/istanze/{radice}", headers=master)
    assert r.status_code == 409 and "Ha 3 rami" in r.json()["detail"]
    r = client.delete(f"{API}/istanze/{foglia['id']}", headers=master)
    assert r.status_code == 200 and r.json()["tolte"] == [foglia["id"]]
    r = client.delete(f"{API}/istanze/{radice}?rami=true", headers=master)
    assert r.status_code == 200 and sorted(r.json()["tolte"]) == sorted([radice, ramo["id"], secondo])
    assert [a["nome"] for a in r.json()["abilita"]] == ["Arco"]
    # tolta a tutti, la derivazione torna modificabile; le definizioni sono ancora nel catalogo
    assert modifica(client, master, iaido, deriva_da_id=arco)["id"] == iaido
    assert {spada, iaido, fulmine, scherma} <= {a["id"] for a in cat(client, master)["abilita"]}


def test_database_keeps_a_branch_on_the_same_bearer(client, master):
    """Le foreign key composte: un ramo non può stare sotto l'istanza di un altro personaggio, né di un PNG."""
    spada = nuova(client, master, "skill", "Spada")
    iaido = nuova(client, master, "skill", "Spada: Iaido", deriva_da_id=spada)
    di_kelvin = dai(client, master, spada)["id"]
    del_png = dai(client, master, spada, tipo="npc", pid=npc_id())["id"]
    with SessionLocal() as db:
        for campi in ({"pg_id": 2, "parent_id": di_kelvin}, {"pg_id": 1, "parent_id": del_png},
                      {"npc_id": npc_id(), "parent_id": di_kelvin}, {"pg_id": 1, "parent_id": 999999}):
            db.add(PgAbilita(abilita_id=iaido, **campi))
            with pytest.raises(IntegrityError):
                db.flush()
            db.rollback()
        db.add(PgAbilita(abilita_id=iaido, pg_id=1, parent_id=di_kelvin))
        db.flush()
        db.rollback()


def test_a_second_branch_on_one_cycle_warns_and_one_after_relearning_does_not(client, master):
    spada = nuova(client, master, "skill", "Spada")
    iaido = nuova(client, master, "skill", "Spada: Iaido", deriva_da_id=spada)
    scherma = nuova(client, master, "skill", "Spada: Scherma", deriva_da_id=spada)
    radice = dai(client, master, spada, grado=10)["id"]
    assert dai(client, master, iaido)["avvisi"] == []          # al grado X: è il momento
    particolare(client, master, radice, "specializzazioni", BONUS)   # il ciclo si chiude, Spada resta a X (D62)
    assert len(dai(client, master, scherma)["avvisi"]) == 1    # un ciclo chiuso, due rami
    # D62: per un altro ramo il personaggio torna ai fondamentali; il ramo nasce sotto la nuova istanza, a ciclo chiuso
    due_mani = nuova(client, master, "skill", "Spada: Due Mani", deriva_da_id=spada)
    r = client.post(f"{API}/istanze/{radice}/riapprendi", headers=master)
    assert r.status_code == 201, r.text
    seconda = r.json()["id"]
    imposta(client, master, seconda, grado=10)
    r = dai(client, master, due_mani)
    # D100: la seconda, a X, è un percorso del nodo: il ramo sta sotto il nodo e ricorda il percorso da cui nasce
    assert r["avvisi"] == [] and (nodo(r, r["id"])["parent_id"], nodo(r, r["id"])["nato_da_id"]) == (radice, seconda)


# ---------------------------------------------------------------- particolarità: invarianti

def test_a_skill_has_no_variants(client, master):
    spada = dai(client, master, nuova(client, master, "skill", "Spada"), grado=10)["id"]
    r = particolare(client, master, spada, "varianti", SEMPRE, 422)
    assert "Una skill non ha varianti" in r["detail"]
    passiva = dai(client, master, nuova(client, master, "passiva", "Occhio del Falco"))["id"]
    assert "Solo incantesimi e miracoli hanno varianti" in particolare(client, master, passiva, "varianti", SEMPRE, 422)["detail"]
    assert "Solo incantesimi, miracoli e skill" in particolare(client, master, passiva, "specializzazioni", BONUS, 422)["detail"]
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Particolarita)) == 0


def test_a_specialization_is_born_only_when_a_cycle_closes(client, master):
    """D2, D11: serve il grado X della definizione (10 se non indicato). Nascendo chiude il ciclo."""
    c = cat(client, master)
    lunga = dai(client, master, nuova(client, master, "incantesimo", "Saetta Arcana", sfere=[sfera(c, "Vis")], mech=DARDO))["id"]
    corta = dai(client, master, nuova(client, master, "skill", "Arte Breve", x_ciclo=5), grado=4, pct=99)["id"]
    r = particolare(client, master, lunga, "specializzazioni", BONUS, 422)
    assert "nasce solo alla chiusura di un ciclo: «Saetta Arcana» è al grado 1, il ciclo si chiude al grado 10" in r["detail"]
    imposta(client, master, lunga, grado=9, pct=100)
    assert "è al grado 9" in particolare(client, master, lunga, "specializzazioni", BONUS, 422)["detail"]
    assert "il ciclo si chiude al grado 5" in particolare(client, master, corta, "specializzazioni", BONUS, 422)["detail"]
    imposta(client, master, lunga, grado=10, pct=40)
    imposta(client, master, corta, grado=5)
    for iid, x in ((lunga, 10), (corta, 5)):
        r = particolare(client, master, iid, "specializzazioni", BONUS)
        a = nodo(r, iid)
        (s,) = a["specializzazioni"]
        assert (s["id"], s["tipo"], s["grado_nascita"], s["ciclo"], s["concessa_da_nome"], s["ticket_id"]) == \
            (r["id"], "specializzazione", x, 1, "Il Narratore", None)
        # D62: il ciclo è chiuso e l'istanza resta al grado X, con la sua percentuale: non torna al grado I
        assert (a["cicli_chiusi"], a["grado"], a["pct"], a["ciclo_chiuso"]) == (1, x, 40 if iid == lunga else 99, True)
        assert "Precisione" in s["mech_testo"] or "precisione" in s["mech_testo"]
    # un'istanza chiude un ciclo solo: la passiva successiva nasce su un'istanza nuova (D62)
    assert "ha già chiuso il suo ciclo" in particolare(client, master, corta, "specializzazioni", BONUS, 422)["detail"]
    r = client.post(f"{API}/istanze/{corta}/riapprendi", headers=master)
    assert r.status_code == 201, r.text
    seconda = r.json()["id"]
    assert (nodo(r.json(), seconda)["grado"], nodo(r.json(), seconda)["cicli_chiusi"], nodo(r.json(), corta)["grado"]) == (1, 0, 5)
    assert "è al grado 1" in particolare(client, master, seconda, "specializzazioni", BONUS, 422)["detail"]
    imposta(client, master, seconda, grado=5)
    r = particolare(client, master, seconda, "specializzazioni", BONUS)
    # D100: arrivata a X la seconda si è fusa con la prima: un nodo solo, con le due passive, ognuna sul suo percorso
    a = nodo(r, corta)
    assert [(s["percorso_id"], s["ciclo"], s["ciclo_nodo"], s["grado_nascita"]) for s in a["specializzazioni"]] == \
        [(corta, 1, 1, 5), (seconda, 1, 2, 5)]
    assert [(p["id"], p["cicli_chiusi"]) for p in a["percorsi"]] == [(corta, 1), (seconda, 1)]
    assert (a["grado_abilita"], a["grado_nodo"], a["istanze"], a["istanza_n"]) == (10, 10, 1, 1)  # due percorsi a X: 5 + 5
    # i cicli chiusi non scendono sotto l'ultima specializzazione; tolta quella, sì
    assert "specializzazione del ciclo 1" in imposta(client, master, seconda, 422, cicli_chiusi=0)["detail"]
    r = client.delete(f"{API}/particolarita/{a['specializzazioni'][1]['id']}", headers=master)
    assert r.status_code == 200 and [s["percorso_id"] for s in nodo(r.json(), corta)["specializzazioni"]] == [corta]
    assert nodo(r.json(), corta)["percorsi"][1]["cicli_chiusi"] == 1  # togliere una particolarità non riapre il ciclo da solo
    assert nodo(imposta(client, master, seconda, cicli_chiusi=0), corta)["percorsi"][1]["cicli_chiusi"] == 0
    # la specializzazione non entra nella meccanica dell'incantesimo: è una passiva a parte
    a = nodo(conosciute_r(client, master), lunga)
    assert a["mech"] == una(cat(client, master), a["abilita_id"])["mech"] and a["varianti"] == []


def conosciute_r(client, h) -> dict:
    return {"abilita": conosciute(client, h)}


def test_a_miracle_variant_is_granted_only_by_a_master(client, master, p1):
    """D1: è il dio a donarla. Lo verifica il servizio, chiunque lo chiami (dal passo 7d: gli esecutori delle richieste)."""
    c = cat(client, master)
    cura = dai(client, master, nuova(client, master, "miracolo", "Mano che Risana", dio_id=dio(c, "Luxor"),
                                     mech=M(EFF("cura", F("fissa", min=20), lato="alleato"), tipo="miracolo")))["id"]
    dardo = dai(client, master, nuova(client, master, "incantesimo", "Saetta Arcana", sfere=[sfera(c, "Vis")], mech=DARDO))["id"]
    with SessionLocal() as db:
        giocatore = db.scalar(select(User).where(User.role == "player").order_by(User.id))
        il_master = db.scalar(select(User).where(User.role == "master"))
        with pytest.raises(PA.IstanzaNonValida, match="può concederla solo il Master"):
            PA.aggiungi_variante(db, db.get(PgAbilita, cura), INSEGUE, concessa_da=giocatore)
        with pytest.raises(PA.IstanzaNonValida, match="registra sempre chi"):
            PA.aggiungi_variante(db, db.get(PgAbilita, cura), INSEGUE, concessa_da=None)
        # la variante di un incantesimo nasce dall'uso del giocatore: chi la concede può non essere un Master
        v = PA.aggiungi_variante(db, db.get(PgAbilita, dardo), INSEGUE, concessa_da=giocatore)
        assert (v.tipo, v.concessa_da, v.grado_nascita, v.ciclo) == ("variante", giocatore.id, 1, 1)
        m = PA.aggiungi_variante(db, db.get(PgAbilita, cura), INSEGUE, concessa_da=il_master, contesto_dio="Luxor è soddisfatto")
        assert m.contesto_dio == "Luxor è soddisfatto"
        # il rapporto con il dio si annota solo sui miracoli
        with pytest.raises(PA.IstanzaNonValida, match="solo sui miracoli"):
            PA.aggiungi_variante(db, db.get(PgAbilita, dardo), INSEGUE, concessa_da=il_master, contesto_dio="Luxor")
        with pytest.raises(PA.IstanzaNonValida, match="richiesta indicata non esiste"):
            PA.aggiungi_variante(db, db.get(PgAbilita, dardo), INSEGUE, concessa_da=il_master, ticket_id=999999)
        db.commit()
    # dalla rotta (solo Master) la variante del miracolo nasce; un giocatore non ci arriva nemmeno
    r = particolare(client, master, cura, "varianti", SEMPRE, contesto_dio="  Dono per la veglia  ")
    assert [v["contesto_dio"] for v in nodo(r, cura)["varianti"]] == ["Luxor è soddisfatto", "Dono per la veglia"]
    assert client.post(f"{API}/istanze/{cura}/varianti", json={"mech": SEMPRE}, headers=p1).status_code == 403
    # chi ha concesso una particolarità non si elimina: resta il riferimento
    with SessionLocal() as db:
        gid = db.scalar(select(User.id).where(User.role == "player").order_by(User.id))
    r = client.delete(f"/api/admin/users/{gid}", headers=master)
    assert r.status_code == 409 and "varianti o specializzazioni concesse" in r.json()["detail"]


def test_a_particolarita_only_adds_to_the_base(client, master):
    """D1: nessuna particolarità può togliere o riscrivere campi della base. L'abilità effettiva si calcola in lettura."""
    c = cat(client, master)
    dardo = nuova(client, master, "incantesimo", "Saetta Arcana", sfere=[sfera(c, "Vis")], mech=DARDO)
    iid = dai(client, master, dardo)["id"]
    base = una(cat(client, master), dardo)["mech"]
    for vietato, nome in ((("costi", [{"risorsa": "MP", "valore": 1}]), "i costi"), (("tipo", "passiva"), "il tipo"),
                          (("cooldown", {"valore": 0}), "la ricarica"), (("tiro_colpire", False), "il tiro per colpire"),
                          (("durata", {"tipo": "mantenuto"}), "la durata"), (("usi", None), "gli usi"),
                          (("rischio", 0), "il rischio"), (("fusione", []), "la fusione"), (("timing", "reazione"), "il momento d'uso"),
                          (("azione", "bonus"), "il tipo di azione"), (("nome", "Dardo Mio"), "«nome»")):
        r = particolare(client, master, iid, "varianti", {**INSEGUE, vietato[0]: vietato[1]}, 422)
        assert "aggiunge alla base e non la riscrive" in r["detail"] and nome in r["detail"], r["detail"]
    assert "non aggiunge nulla" in particolare(client, master, iid, "varianti", {"effetti": []}, 422)["detail"]
    assert "è un elenco" in particolare(client, master, iid, "varianti", {"effetti": "tanti"}, 422)["detail"]
    assert "Meccanica:" in particolare(client, master, iid, "varianti", {"effetti": [{"azione": {"op": "danno"}}]}, 422)["detail"]
    assert "Tipo di danno sconosciuto" in particolare(
        client, master, iid, "varianti", {"effetti": [EFF("danno", F("fissa", tipo="Plasma", min=3))]}, 422)["detail"]
    # la somma con la base deve restare una meccanica valida (al massimo 8 effetti)
    troppi = {"effetti": [EFF("danno", F("fissa", min=1)) for _ in range(8)]}
    assert "Meccanica:" in particolare(client, master, iid, "varianti", troppi, 422)["detail"]
    assert nodo(conosciute_r(client, master), iid)["varianti"] == []

    r = particolare(client, master, iid, "varianti", INSEGUE, nome="Dardo che insegue il bersaglio")
    a = nodo(r, iid)
    (v,) = a["varianti"]
    # D113: la variante è una fonte. Non scrive nulla sull'istanza: concede un'abilità passiva del catalogo, con un
    # nome suo, che ha ciò che la variante aggiungeva (con i riferimenti al posto dei nomi, D41) e vale usando Dardo
    assert v["abilita_id"] == r["abilita_id"] and v["mech"]["effetti"] == [] and "Applica Veleno" in v["mech_testo"]
    assert (v["grado_nascita"], v["ciclo"], v["concessa_da_nome"]) == (1, 1, "Il Narratore")
    with SessionLocal() as db:
        passiva = db.get(Abilita, v["abilita_id"])
        assert (passiva.voce.nome, passiva.sottotipo, passiva.vale_usando_id) == ("Dardo che insegue il bersaglio", "passiva", dardo)
        assert passiva.mech["effetti"][0]["azione"]["applicazione"]["status_id"] == sid("Veleno")  # la forma comune (D131)
        from app import etichette  # D368: l'etichetta è una voce del catalogo, nata abbozzo
        assert passiva.mech["etichette"] == [TD.rif_voce(etichette.trova(db, "Insegue").id)]
        assert db.get(Abilita, dardo).mech == base                       # la base non è stata toccata
    # l'abilità effettiva di Dardo resta la base; il personaggio ha in più l'abilità concessa dalla variante
    assert a["mech"]["effetti"] == base["effetti"]
    concessa = next(x for x in r["abilita"] if x["abilita_id"] == v["abilita_id"])
    assert concessa["particolarita_id"] == v["id"] and concessa["vale_usando_id"] == dardo
    # un altro PG con la stessa definizione non ha la variante; ma l'abilità si può dare anche a lui (D113)
    altro = dai(client, master, dardo, pid=2)
    assert nodo(altro)["mech"] == base and not any(x["abilita_id"] == v["abilita_id"] for x in altro["abilita"])
    assert any(x["abilita_id"] == v["abilita_id"] for x in dai(client, master, v["abilita_id"], pid=2)["abilita"])
    # ciò che fa si corregge nel catalogo, non sulla variante
    r = client.patch(f"{API}/particolarita/{v['id']}", json={"mech": SEMPRE}, headers=master)
    assert r.status_code == 422 and "Mondo → Abilità" in r.json()["detail"]
    # tolta la variante, se ne va l'istanza che teneva in vita; l'abilità resta nel catalogo
    r = client.delete(f"{API}/particolarita/{v['id']}", headers=master)
    assert r.status_code == 200 and not any(x["abilita_id"] == v["abilita_id"] for x in r.json()["abilita"])
    assert nodo(r.json(), iid)["varianti"] == [] and una(cat(client, master), v["abilita_id"])["nome"] == "Dardo che insegue il bersaglio"
    # senza un nome, quello di partenza dice di che cosa e di chi è la variante
    r = particolare(client, master, iid, "varianti", INSEGUE)
    assert "Saetta Arcana: variante di" in nodo(r, iid)["varianti"][0]["abilita"]["nome"]


def test_effective_mechanics_is_pure_and_tolerant():
    base = {"v": 1, "tipo": "incantesimo", "effetti": [{"azione": {"op": "narrativo", "testo": "a"}}], "etichette": ["X"]}
    agg = {"v": 1, "effetti": [{"azione": {"op": "narrativo", "testo": "b"}}], "interazioni": [], "rider": [], "etichette": ["Y"]}
    copia = {**base, "effetti": list(base["effetti"])}
    m = PA.effettiva(base, [agg], "incantesimo")
    assert [e["azione"]["testo"] for e in m["effetti"]] == ["a", "b"] and m["etichette"] == ["X", "Y"] and base == copia
    assert PA.effettiva(None, [], "skill") is None and PA.effettiva(base, [], "incantesimo")["effetti"][0]["azione"]["testo"] == "a"
    # se la somma non è più una meccanica valida (qui: troppi effetti) torna l'unione così com'è, senza errori
    tanti = {**agg, "effetti": agg["effetti"] * 9}
    assert len(PA.effettiva(base, [tanti], "incantesimo")["effetti"]) == 10


# ---------------------------------------------------------------- la Forgia e le abilità di oggi

def test_forge_assigns_old_library_entries_through_the_catalog(client, master):
    """Una voce della libreria nata prima del catalogo non ha `abilita_id`: assegnandola ci entra, una volta sola.
    Una voce così indica le sfere per codice e tiene la sua meccanica con i nomi: diventano id in un punto solo
    (`libreria_forgia.riferimenti`), e dopo l'assegnazione la voce non ne tiene più copia."""
    r = save(client, master, "spells", SPELL)
    eid, definizione = r.json()["entry"]["id"], r.json()["entry"]["abilita_id"]
    mostrata = r.json()["entry"]["data"]
    with SessionLocal() as db:
        e = db.get(ForgeEntry, eid)
        # come una voce salvata prima del passo 7a: nessuna definizione, sfere per codice, effetto e meccanica nella voce
        e.abilita_id = None
        e.data = {**e.data, "effect": mostrata["effect"], "mech": mostrata["mech"],
                  "spheres": [{"sphere": x["sphere"], "role": x["role"], "traverso": x["traverso"]} for x in mostrata["spheres"]]}
        vecchia = ForgeEntry(kind="spells", name="Vecchio Dardo", summary="", session=1, created_at="",
                             data={**e.data, "name": "Vecchio Dardo"})
        db.add(vecchia)
        flag_modified(e, "data")
        db.commit()
        vid = vecchia.id
        prima = db.scalar(select(func.count()).select_from(Abilita))
    # stesso nome di una definizione che c'è: usa quella, nessun doppione
    r = client.post(f"/api/forge/entries/{eid}/assign", json={"char_id": 1}, headers=master)
    assert r.status_code == 200, r.text
    assert r.json()["entry"]["abilita_id"] == definizione and r.json()["messages"] == ["Aggiunto al grimorio di Kelvin: Grado I · 1%."]
    # nessuna definizione con quel nome: nasce adesso, dalla voce
    r = client.post(f"/api/forge/entries/{vid}/assign", json={"char_id": 1}, headers=master)
    assert r.status_code == 200, r.text
    nuova_def = r.json()["entry"]["abilita_id"]
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Abilita)) == prima + 1
        assert db.get(Abilita, nuova_def).voce.nome == "Vecchio Dardo"
        for voce_id, aid in ((eid, definizione), (vid, nuova_def)):  # collegate per id, senza più copie né codici
            voce = db.get(ForgeEntry, voce_id)
            assert voce.abilita_id == aid and not {"mech", "effect", "abilita_id"} & set(voce.data)
            assert [set(x) for x in voce.data["spheres"]] == [{"sfera_id", "role", "traverso"}]
    sue = scheda(client, master)["abilita"]
    assert [(a["nome"], a["abilita_id"], a["grado"], a["pct"]) for a in sue] == [
        ("Dardo di Forza", definizione, 1, 1), ("Vecchio Dardo", nuova_def, 1, 1)]
    # l'anteprima per un altro PG non crea nulla
    pv = client.get(f"/api/forge/entries/{vid}/assign-preview?char_id=2", headers=master).json()
    assert pv["error"] == ""
    assert client.get(f"/api/forge/entries/{vid}/assign-preview?char_id=1", headers=master).json()["error"] == "Kelvin conosce già «Vecchio Dardo»."


def test_a_new_ability_changes_only_the_abilities_of_the_sheet(client, master, p1):
    """Dare un'abilità del catalogo e specializzarla tocca solo `abilita` (D107: le liste scritte non esistono più)."""
    prima = scheda(client, master)
    assert "skills" not in prima and "active_skills" not in prima and prima["abilita"] == []
    spada = nuova(client, master, "skill", "Cooking")
    iid = dai(client, master, spada, grado=10)["id"]
    particolare(client, master, iid, "specializzazioni", BONUS)
    dopo = scheda(client, master)
    assert senza_id_risorse({**dopo, "abilita": []}) == senza_id_risorse(prima)


# ---------------------------------------------------------------- la revisione 0014

def test_revision_on_a_pre_alembic_db(client, master):
    senza_titoli_di_esempio()  # i titoli del catalogo dati dal seed non esistono prima del passo 9 (D59)
    prima = [scheda(client, master, i) for i in (1, 2, 3)]
    engine.dispose()
    pre_alembic(config.DATABASE_URL)
    assert not TABELLE & tabelle()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert esito["da"] is None and esito["a"] == ultima_revisione() and esito["a"] >= "0014" and verifica(engine) == []
    assert TABELLE <= tabelle()
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(PgAbilita)) == 0
    engine.dispose()
    dopo = [scheda(client, master, i) for i in (1, 2, 3)]
    assert [senza_id_risorse(c) for c in dopo] == [senza_id_risorse(c) for c in prima]  # nessun valore dei personaggi cambia


def test_revision_on_a_0013_db_and_back(client, master):
    senza_titoli_di_esempio()  # i titoli del catalogo dati dal seed non esistono prima del passo 9 (D59)
    spada = nuova(client, master, "skill", "Spada")
    iid = dai(client, master, spada, grado=10)["id"]
    particolare(client, master, iid, "specializzazioni", BONUS)
    prima = [scheda(client, master, i) for i in (2, 3)]
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0013")
    engine.dispose()
    assert not TABELLE & tabelle() and "abilita" in tabelle()
    esito = prepara(config.DATABASE_URL, copia=False)
    assert (esito["da"], esito["a"]) == ("0013", ultima_revisione()) and verifica(engine) == []
    with engine.connect() as conn:
        fk = {f["name"] for f in inspect(conn).get_foreign_keys("pg_abilita")}
        assert {"fk_pg_abilita_parent_id_pg_id_pg_abilita", "fk_pg_abilita_parent_id_npc_id_pg_abilita"} <= fk
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(PgAbilita)) == 0   # le istanze si sono perse tornando indietro
        assert db.get(Abilita, spada).voce.nome == "Spada"                    # il catalogo no
    engine.dispose()
    assert scheda(client, master)["abilita"] == []
    assert [senza_id_risorse(x) for x in (scheda(client, master, i) for i in (2, 3))] == [senza_id_risorse(x) for x in prima]


def test_revision_on_an_empty_db(tmp_path):
    from sqlalchemy import create_engine
    url = f"sqlite:///{(tmp_path / 'vuoto.db').as_posix()}"
    assert prepara(url)["a"] == ultima_revisione()
    eng = create_engine(url)
    with eng.connect() as c:
        nomi = set(inspect(c).get_table_names())
        assert TABELLE <= nomi
        unici = {u["name"] for u in inspect(c).get_unique_constraints("pg_abilita")}
        # D62 (revisione 0022): non c'è più l'unicità su portatore e abilità; D346 (0074): il terzo portatore
        assert unici == {"uq_pg_abilita_id_pg_id", "uq_pg_abilita_id_npc_id", "uq_pg_abilita_id_creatura_id"}
    assert verifica(eng) == []
    eng.dispose()
    assert abilita.x_predefinito() == 10


# I PG di esempio senza i titoli del seed: i loro bonus sono passive concesse (D82), e qui si contano le abilità.
pytestmark = pytest.mark.usefixtures("senza_esempi")
