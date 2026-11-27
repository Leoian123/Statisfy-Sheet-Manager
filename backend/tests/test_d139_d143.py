"""D139, D140, D141, D143 applicate al codice (docs/migrazione/archivio/D139_D143.md):
- D139: arrivare a X apre la richiesta di specializzazione, qualunque sia la via: il Master, un insight, una salita, il
  progresso oltre X. Un livello concesso non chiude cicli (D89): non la apre. Una sola in attesa per istanza;
- D140: la Fede conta tutta nella potenza di un miracolo, oggetti compresi;
- D141: un dio creato senza dominio prende «Luce»; il dominio non si svuota, si cambia;
- D143: un PNG ha talenti con le stesse regole dei PG, e il Master li gestisce dalla sua pagina (le stesse rotte)."""
import pytest
from sqlalchemy import select

from app import dei
from app import pg_abilita as PA
from app.db import SessionLocal
from app.models import Character, Npc, PgAbilita, Ticket
from test_api import kelvin_id
from test_d88_d90 import avanza, consegna
from test_d61_d73 import riapprendi
from test_passo7a import cat, crea, dio
from test_passo7b import dai as dai_abilita
from test_passo7b import imposta, nodo, nuova, scheda
from test_passo7d import CURA, aperte, fede
from test_passo9 import titolo
from test_passo9 import dai as dai_titolo
from test_passo10 import talento

pytestmark = pytest.mark.usefixtures("senza_esempi")
SPEC = "specializzazione"


def _richieste(istanza_id: int) -> list[Ticket]:
    return [t for t in aperte(SPEC) if (t.contenuto or {}).get("istanza_id") == istanza_id]


def _istanze(abilita_id: int, pg: int = 1) -> list[PgAbilita]:
    with SessionLocal() as db:
        return list(db.scalars(select(PgAbilita).where(PgAbilita.pg_id == pg, PgAbilita.abilita_id == abilita_id)
                               .order_by(PgAbilita.id)))


# ================================================================ D139

def test_an_insight_that_brings_an_instance_to_x_opens_the_request(client, master):
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=9)["id"]
    assert aperte(SPEC) == []
    consegna(client, master, spada, 9, "Scuola di scherma")  # stesso grado: un grado intero (D88), IX → X
    [r] = _istanze(spada)
    assert (r.id, r.grado, r.concessione_id) == (mia, 10, None)
    [t] = _richieste(mia)
    assert (t.autore_tipo, t.contenuto["abilita_id"]) == ("sistema", None)


def test_a_climb_that_brings_an_instance_to_x_opens_the_request(client, master):
    spada = nuova(client, master, "skill", "Spada")
    mia = dai_abilita(client, master, spada, grado=5)["id"]
    consegna(client, master, spada, 10, "Maestro d'armi")  # consegnata più in alto: sale al grado X (D91)
    assert next(r for r in _istanze(spada) if r.id == mia).grado == 10
    assert len(_richieste(mia)) == 1


def test_the_master_bringing_an_instance_to_x_still_opens_it(client, master):
    spada = nuova(client, master, "skill", "Spada")
    a = dai_abilita(client, master, spada, grado=9, pct=50)["id"]
    r = avanza(client, master, a, 100)  # dal Master: IX 50% + 100 → X, e l'eccesso passa oltre (D93)
    assert r["richiesta_id"] == _richieste(a)[0].id
    b = dai_abilita(client, master, nuova(client, master, "skill", "Lancia"), grado=9)["id"]
    assert imposta(client, master, b, grado=10)["richiesta_id"] == _richieste(b)[0].id


def test_a_granted_level_reaching_x_does_not_open_it(client, master):
    spada = nuova(client, master, "skill", "Spada")
    t = titolo(client, master, "Lama del re", concessioni=[{"oggetto_id": spada, "vincolata": True, "parametri": {"grado": 10}}])["id"]
    dai_titolo(client, master, 1, t)
    [r] = _istanze(spada)
    assert (r.grado, r.concessione_id is not None) == (10, True)  # il livello concesso, al grado X
    assert aperte(SPEC) == []
    # un prestito più alto della sua istanza non è un insight né una salita: niente richiesta (D89)
    lancia = nuova(client, master, "skill", "Lancia")
    dai_abilita(client, master, lancia, grado=3)
    t = titolo(client, master, "Picca del re", concessioni=[{"oggetto_id": lancia, "vincolata": True, "parametri": {"grado": 10}}])["id"]
    dai_titolo(client, master, 1, t)
    assert aperte(SPEC) == []


def test_one_pending_request_per_instance_and_each_instance_its_own(client, master):
    spada = nuova(client, master, "skill", "Spada")
    prima = dai_abilita(client, master, spada, grado=10)["id"]  # data già a X: la richiesta nasce
    assert len(_richieste(prima)) == 1
    assert imposta(client, master, prima, pct=50).get("richiesta_id") is None  # resta una sola
    with SessionLocal() as db:  # chi la chiama di nuovo non la raddoppia
        from app import richieste_abilita as RA
        assert RA.alla_chiusura(db, db.get(PgAbilita, prima)) is None
        PA.imposta(db, db.get(PgAbilita, prima), pct=60)
        db.commit()
    assert len(_richieste(prima)) == 1
    # un nuovo percorso che arriva a X con un insight si fonde con il nodo (D100) e chiude il suo ciclo: la sua richiesta
    seconda = riapprendi(client, master, prima)["id"]
    imposta(client, master, seconda, grado=9)
    consegna(client, master, spada, 9, "Scuola di scherma")
    assert next(r for r in _istanze(spada) if r.id == seconda).grado == 10
    assert len(_richieste(prima)) == 1 and len(_richieste(seconda)) == 1 and len(aperte(SPEC)) == 2


# ================================================================ D140

def test_an_item_with_faith_raises_the_miracle_power(client, master, p1):
    kid = kelvin_id(client, master)
    aid = crea(client, master, tipo="miracolo", nome="Cura Minore", dio_id=dio(cat(client, master), "Solaria"), mech=CURA,
               potenza_a=50, potenza_b=0.1)["id"]
    iid = dai_abilita(client, master, aid, pid=kid)["id"]
    fede(client, master, kid, 120)
    base = {"a": 50.0, "b": 0.1, "c": 1.0, "grado": 1}
    assert nodo({"abilita": scheda(client, p1, kid)["abilita"]}, iid)["potenza"] == {**base, "fede": 120, "valore": 62.0}
    with SessionLocal() as db:  # un oggetto equipaggiato con +30 Fede: la colonna «Oggetti» della Fede
        c = db.get(Character, kid)
        inv = [dict(x) for x in c.inventory]
        i = next(n for n, x in enumerate(inv) if x.get("slot"))
        inv[i] = {**inv[i], "stats": {**(inv[i].get("stats") or {}), "FED": 30}}
        c.inventory = inv
        db.commit()
    fed = next(s for s in scheda(client, master, kid)["stats"] if s["code"] == "FED")
    assert fed["oggetti"] == 30
    # (1 + c × (grado − 1)) × (a + b × Fede) = 1 × (50 + 0,1 × 150) = 65
    assert nodo({"abilita": scheda(client, p1, kid)["abilita"]}, iid)["potenza"] == {**base, "fede": 150, "valore": 65.0}
    with SessionLocal() as db:
        assert PA.fede_di(db, db.get(Character, kid)) == 150
        assert PA.potenza_di(db, db.get(PgAbilita, iid))["valore"] == 65.0


# ================================================================ D141

C = "/api/catalogo"


def _luce(db) -> int:
    return dei.trova_o_crea_dominio(db, "Luce").voce_id


def test_a_god_created_without_a_domain_gets_light(client, master):
    with SessionLocal() as db:
        g = dei.crea(db, "aurora", "Aurora")
        assert g.dominio_id == _luce(db) and g.dominio_rif.voce.nome == "Luce"
        db.rollback()
    r = client.post(f"{C}/dei", json={"nome": "Entropia"}, headers=master)
    assert r.status_code == 201, r.text
    g = next(x for x in r.json()["dei"] if x["nome"] == "Entropia")
    assert g["dominio"] == "Luce"
    # «Luce» si ritrova anche rinominata: il nome di prima resta fra gli altri nomi
    with SessionLocal() as db:
        luce = _luce(db)
    assert client.patch(f"{C}/domini/{luce}", json={"nome": "Aurora prima"}, headers=master).status_code == 200
    r = client.post(f"{C}/dei", json={"nome": "Lucore"}, headers=master)
    assert next(x for x in r.json()["dei"] if x["nome"] == "Lucore")["dominio_id"] == luce


def test_the_domain_of_a_god_cannot_be_emptied_only_changed(client, master):
    r = client.post(f"{C}/dei", json={"nome": "Entropia"}, headers=master).json()
    g = next(x for x in r["dei"] if x["nome"] == "Entropia")
    r = client.patch(f"{C}/dei/{g['id']}", json={"dominio_id": None}, headers=master)
    assert r.status_code == 422, r.text
    with SessionLocal() as db:
        with pytest.raises(dei.DioNonValido, match="dominio"):
            dei.modifica(db, g["id"], dominio_id=None)
        ombra = dei.trova_o_crea_dominio(db, "Ombra").voce_id
        db.rollback()
    r = client.patch(f"{C}/dei/{g['id']}", json={"dominio_id": ombra}, headers=master)
    assert r.status_code == 200, r.text
    assert next(x for x in r.json()["dei"] if x["id"] == g["id"])["dominio"] == "Ombra"
    # gli altri campi si cambiano senza toccare il dominio
    r = client.patch(f"{C}/dei/{g['id']}", json={"tono": "Capriccioso"}, headers=master)
    assert r.status_code == 200 and next(x for x in r.json()["dei"] if x["id"] == g["id"])["dominio"] == "Ombra"


# ================================================================ D143

def test_the_master_manages_npc_talents_with_the_same_routes(client, master, p1):
    tid = talento(client, master, "Pelle dura", rarita="comune")["id"]
    with SessionLocal() as db:
        png = db.scalars(select(Npc).order_by(Npc.id)).first().id
    T = f"/api/talenti/png/{png}"
    assert client.get(T, headers=master).json() == {"talenti": [], "note": []}
    assert client.post(T, json={"talento_id": tid}, headers=p1).status_code == 403  # solo il Master
    r = client.post(T, json={"talento_id": tid}, headers=master)
    assert r.status_code == 201, r.text
    assert "character" not in r.json() and [t["nome"] for t in r.json()["talenti"]] == ["Pelle dura"]
    assert client.post(T, json={"talento_id": tid}, headers=master).status_code == 422  # lo ha già
    r = client.patch(f"{T}/{tid}", json={"rarita": "raro"}, headers=master)
    assert r.status_code == 200 and r.json()["talenti"][0]["rarita"] == "raro"
    assert client.get(T, headers=master).json()["talenti"][0]["rarita_nome"] == "Raro"
    r = client.delete(f"{T}/{tid}", headers=master)
    assert r.status_code == 200 and r.json()["talenti"] == []
    assert client.get("/api/talenti/png/999999", headers=master).status_code == 404
    # per un PG la risposta porta anche la scheda, come sempre
    r = client.post("/api/talenti/pg/1", json={"talento_id": tid}, headers=master)
    assert r.status_code == 201 and r.json()["character"]["talenti"] == r.json()["talenti"]
