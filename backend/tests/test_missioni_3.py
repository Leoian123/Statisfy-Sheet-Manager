"""Le missioni, passo 3 (le schermate del giocatore e il diario; D275, revisione 0064; scelte tecniche 3926–3949).
- D275: una missione nasce con la sua rarità: crearla, cambiarla, proporla o accettarla senza è rifiutato (422).
- Scelta 3927: `GET /api/missioni?pg_id=` dà ciò che conosce un PG soltanto (la scheda del PG), anche al Master.
- Scelta 3928: `GET /api/missioni/destinatari` dice a chi si può offrire una missione (i PG degli altri, i gruppi).
- Scelta 3929: l'ora dell'orologio della campagna arriva anche al giocatore.
- La revisione 0064: avanti (la missione senza rarità prende «comune», con il registro) e indietro."""
import logging

from alembic import command
from alembic.script import ScriptDirectory
import pytest
from sqlalchemy import MetaData, Table, inspect, insert, select

from app import config, decisioni
from app.db import SessionLocal, engine
from app.models import Missione, User
from migrations.runner import _config, prepara, verifica
from test_missioni import ERIC, KELVIN, M, _ok, apri, crea, per_titolo


# ---------------------------------------------------------------- D275

def test_d275_la_rarita_e_necessaria(client, master):
    for corpo in ({"titolo": "Senza"}, {"titolo": "Vuota", "rarita": ""}, {"titolo": "Nulla", "rarita": None}):
        r = client.post(M, json=corpo, headers=master)
        assert r.status_code == 422 and "rarità" in r.json()["detail"], r.text
    m = crea(client, master, titolo="Con", rarita="raro")
    assert (m["rarita"], m["rarita_nome"]) == ("raro", "Raro")
    # cambiarla sì, toglierla no
    r = client.patch(f"{M}/{m['id']}", json={"rarita": None}, headers=master)
    assert r.status_code == 422 and "rarità" in r.json()["detail"]
    assert _ok(client.patch(f"{M}/{m['id']}", json={"rarita": "epico"}, headers=master))["rarita"] == "epico"
    assert _ok(client.patch(f"{M}/{m['id']}", json={"titolo": "Con, rinominata"}, headers=master))["rarita"] == "epico"


def test_d275_la_proposta_porta_la_rarita(client, master, p1):
    r = client.post(f"{M}/proposte", json={"pg_id": KELVIN, "titolo": "Senza rarità"}, headers=p1)
    assert r.status_code == 422 and "rarità" in r.json()["detail"], r.text
    tk = _ok(client.post(f"{M}/proposte", json={"pg_id": KELVIN, "titolo": "Il pozzo", "rarita": "non_comune"},
                         headers=p1), 201)
    # il Master che la ritocca togliendo la rarità non la accetta
    r = client.post(f"/api/tickets/{tk['id']}/decisione", json={
        "esito": "accettata_modificata", "contenuto": {"pg_id": KELVIN, "titolo": "Il pozzo", "rarita": None}},
        headers=master)
    assert r.status_code == 422 and "rarità" in r.json()["detail"], r.text
    _ok(client.post(f"/api/tickets/{tk['id']}/decisione", json={"esito": "accettata"}, headers=master))
    assert per_titolo(client, p1, "Il pozzo")["rarita"] == "non_comune"
    # una proposta di prima, senza rarità: accettarla così è rifiutato con un messaggio chiaro; scelta la rarità, sì
    with SessionLocal() as db:
        vecchia = decisioni.proponi(db, "missione", {"pg_id": KELVIN, "titolo": "Di prima"}, autore_tipo="giocatore",
                                    autore_id=db.scalar(select(User.id).where(User.username == "giocatore1")),
                                    titolo="Missione: Di prima (Kelvin)", char_id=KELVIN)
        db.commit()
        vid = vecchia.id
    r = client.post(f"/api/tickets/{vid}/decisione", json={"esito": "accettata"}, headers=master)
    assert r.status_code == 422 and "Accetta con modifiche" in r.json()["detail"], r.text
    _ok(client.post(f"/api/tickets/{vid}/decisione", json={
        "esito": "accettata_modificata", "contenuto": {"pg_id": KELVIN, "titolo": "Di prima", "rarita": "comune"}},
        headers=master))
    assert per_titolo(client, p1, "Di prima")["rarita"] == "comune"


# ---------------------------------------------------------------- scelte 3927–3929: la vista del giocatore

def test_3927_le_missioni_di_un_pg(client, master, p1, p2):
    tutto = _ok(client.get(M, headers=p1))
    solo = _ok(client.get(M, params={"pg_id": KELVIN}, headers=p1))
    assert [m["id"] for m in solo["missioni"]] == [m["id"] for m in tutto["missioni"]]  # giocatore1 ha solo Kelvin
    assert set(solo) == {"missioni", "offerte", "offerte_png", "storico", "ora_gioco"}  # D509: offerte_png
    # il PG di un altro: per lui non esiste
    assert client.get(M, params={"pg_id": ERIC}, headers=p1).status_code == 404
    assert client.get(M, params={"pg_id": 9999}, headers=master).status_code == 404
    # il Master vede ciò che conosce Eric, come lo vede il suo giocatore: niente resoconti né chi conosce
    eric = _ok(client.get(M, params={"pg_id": ERIC}, headers=master))
    assert [m["titolo"] for m in eric["missioni"]] == [m["titolo"] for m in _ok(client.get(M, headers=p2))["missioni"]]
    assert "Ambasceria a Qadesh" in [m["titolo"] for m in eric["missioni"]]
    assert "Il Wyrm che non brucia" not in [m["titolo"] for m in eric["missioni"]]
    assert all("conoscenza" not in m for m in eric["missioni"]) and "avvisi" not in eric
    # le offerte di quel PG soltanto
    m = crea(client, master, titolo="Da dividere")
    pk = apri(client, master, m["id"])["partecipazione_id"]
    _ok(client.post(f"{M}/partecipazioni/{pk}/condividi", json={"da_pg_id": KELVIN, "a_pg_id": ERIC}, headers=p1), 201)
    assert [o["a"]["id"] for o in _ok(client.get(M, params={"pg_id": ERIC}, headers=p2))["offerte"]] == [ERIC]
    assert _ok(client.get(M, params={"pg_id": 3}, headers=master))["offerte"] == []


def test_3928_a_chi_si_offre(client, master, p1):
    d = _ok(client.get(f"{M}/destinatari", headers=p1))
    with SessionLocal() as db:
        u1 = db.scalar(select(User.id).where(User.username == "giocatore1"))
        from app.models import Character
        altri = {c.id for c in db.scalars(select(Character).where(Character.owner_id != u1))}
        tutti = {c.id for c in db.scalars(select(Character))}
    assert {x["id"] for x in d["pg"]} == altri and KELVIN not in {x["id"] for x in d["pg"]}
    eric = next(x for x in d["pg"] if x["id"] == ERIC)
    assert eric["nome"] == "Eric" and eric["giocatore"]
    assert {"id", "nome"} == set(d["gruppi"][0])
    assert {x["id"] for x in _ok(client.get(f"{M}/destinatari", headers=master))["pg"]} == tutti
    assert client.get(f"{M}/destinatari").status_code == 401


def test_3929_l_orologio_anche_al_giocatore(client, master, p1):
    ora = _ok(client.get("/api/tempo/orologio", headers=master))["ora_gioco"]
    assert _ok(client.get(M, headers=p1))["ora_gioco"] == ora


# ---------------------------------------------------------------- la revisione 0064

@pytest.mark.revisione
def test_revisione_0064_avanti_e_indietro(client, master, caplog):
    rev = ScriptDirectory.from_config(_config()).get_revision("0064").module
    assert (rev.revision, rev.down_revision) == ("0064", "0063")
    testo = open(rev.__file__, encoding="utf-8").read()
    assert "from app" not in testo and "import app" not in testo
    assert "sa.text(" not in testo and "exec_driver_sql" not in testo and "op.execute" not in testo
    m = crea(client, master, titolo="Rara", rarita="mitico")
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0063")
    with engine.begin() as conn:
        col = next(c for c in inspect(conn).get_columns("missione") if c["name"] == "rarita")
        assert col["nullable"]
        t = Table("missione", MetaData(), autoload_with=conn)
        conn.execute(insert(t).values(titolo="Da stimare, di prima", rarita=None, origine_nome="", pubblica=False,
                                      creata_at=""))
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        assert prepara(config.DATABASE_URL, copia=False)["da"] == "0063"
    assert "senza rarità prendono «comune»" in caplog.text and "Da stimare, di prima" in caplog.text
    assert verifica(engine) == []
    with SessionLocal() as db:
        assert db.scalar(select(Missione).where(Missione.titolo == "Da stimare, di prima")).rarita == "comune"
        assert db.get(Missione, m["id"]).rarita == "mitico"
    with engine.begin() as conn:  # alla testa la colonna è `rarita_id` (D464, revisione 0107)
        col = next(c for c in inspect(conn).get_columns("missione") if c["name"] == "rarita_id")
        assert not col["nullable"]
    # rieseguita non fa nulla; il nuovo id non riusa quelli di prima (AUTOINCREMENT tenuto). Riscritto con la 0065:
    # rieseguita parte dalla testa, qualunque sia (prima diceva «0064», che era la testa)
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == ScriptDirectory.from_config(_config()).get_current_head()
    nuova = crea(client, master, titolo="Dopo")
    assert nuova["id"] > m["id"] + 1
