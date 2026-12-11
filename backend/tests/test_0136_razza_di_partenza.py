"""D538, revisione 0136: ogni PG nasce con la razza di partenza; la razza si cambia solo in gioco, con una missione, e
il giocatore non la chiede."""
from alembic import command
import pytest
from sqlalchemy import MetaData, Table, inspect, select, update
from sqlalchemy.exc import IntegrityError

from app import catalogo_json, config, decisioni, razze
from app.db import SessionLocal, engine
from app.models import Character, Razza, User, Voce
from conftest import id_classe, id_razza, id_regno, revisione
from migrations.runner import _config, prepara, verifica
from test_missioni import KELVIN, _ok, apri, chiudi, crea, finale, part

R = "/api/razze"
RC = "/api/richieste-catalogo"


def _segnate(client, master) -> list[str]:
    return [r["nome"] for r in _ok(client.get(R, headers=master))["razze"] if r["di_partenza"]]


def _segna(client, master, nome, vale=True, atteso=200):
    return _ok(client.patch(f"{R}/{id_razza(nome)}", json={"di_partenza": vale}, headers=master), atteso)


def _pg(client, h, nome) -> dict:
    return _ok(client.post("/api/characters", json={
        "name": nome, "classe_id": id_classe("Guerriero"), "stats": {"STR": 20, "DEX": 15, "VIT": 15, "INT": 10},
        "regno_id": id_regno("valeria")}, headers=h), 201)


# ---------------------------------------------------------------- la razza di partenza

def test_una_sola_razza_di_partenza(client, master):
    assert _segnate(client, master) == ["Umano"]
    _segna(client, master, "Nano")
    assert _segnate(client, master) == ["Nano"]
    n = _ok(client.post(R, json={"nome": "Mezzelfo", "di_partenza": True}, headers=master), 201)["id"]
    assert _segnate(client, master) == ["Mezzelfo"]
    # cambiare altro non la toglie
    _ok(client.patch(f"{R}/{n}", json={"descrizione": "x"}, headers=master))
    assert _segnate(client, master) == ["Mezzelfo"]
    _segna(client, master, "Mezzelfo", False)
    assert _segnate(client, master) == []
    with SessionLocal() as db:  # e il database ne ammette una
        db.execute(update(Razza).where(Razza.voce_id == n).values(di_partenza=True))
        with pytest.raises(IntegrityError):
            db.execute(update(Razza).where(Razza.voce_id == id_razza("Elfo")).values(di_partenza=True))


@pytest.mark.parametrize("via", ["razze", "in_blocco"])
def test_archiviata_non_e_piu_di_partenza(client, master, via):
    umano = id_razza("Umano")
    if via == "razze":
        _ok(client.post(f"{R}/{umano}/archivia", headers=master))
    else:
        from app import in_blocco
        with SessionLocal() as db:
            in_blocco._archivia_voce(db, True)(umano)
            db.commit()
    assert _segnate(client, master) == []
    _segna(client, master, "Umano", atteso=422)
    _ok(client.post(f"{R}/{umano}/ripristina", headers=master))
    assert _segnate(client, master) == []


def test_importare_una_razza_di_partenza_prende_il_posto_di_quella_di_prima(client, master):
    with SessionLocal() as db:
        voci = catalogo_json.esporta(db)
        for v in voci["voci"]:
            if v["tipo"] == "razza":
                v["dati"]["di_partenza"] = v["nome"] == "Elfo"
        esito = catalogo_json.importa(db, voci, applica=True)
        assert esito["applicato"], esito
    assert _segnate(client, master) == ["Elfo"]


# ---------------------------------------------------------------- la nascita di un PG

def test_un_pg_nasce_con_la_razza_di_partenza_e_con_cio_che_concede(client, master, p1):
    for p in _ok(client.get("/api/characters", headers=master)):  # i PG di esempio
        assert _ok(client.get(f"/api/characters/{p['id']}", headers=master))["razza"]["nome"] == "Umano"
    with SessionLocal() as db:
        dono = db.scalar(select(Voce.id).where(Voce.tipo == "abilita", Voce.sottotipo == "skill").order_by(Voce.id))
    _segna(client, master, "Nano")
    _ok(client.patch(f"{R}/{id_razza('Nano')}", json={"concessioni": [{"oggetto_id": dono}]}, headers=master))
    c = _pg(client, p1, "Aria")
    assert c["razza"]["nome"] == "Nano"
    assert any(a["abilita_id"] == dono for a in _ok(client.get(f"/api/characters/{c['id']}", headers=p1))["abilita"])
    _segna(client, master, "Nano", False)
    assert _pg(client, p1, "Brog")["razza"] is None  # nessuna razza di partenza: si nasce senza


# ---------------------------------------------------------------- la razza si cambia in gioco

def test_il_giocatore_non_chiede_una_razza(client, master, p1):
    elfo = id_razza("Elfo")
    for corpo in ({"voce_id": elfo}, {"nome": "Uomo-drago"}):
        r = client.post(RC, json={"tipo": "razza", "pg_id": KELVIN, **corpo}, headers=p1)
        assert r.status_code == 422 and "non si chiede" in r.json()["detail"], r.text

    def tipi(h):
        return {t["tipo"] for t in _ok(client.get(f"{RC}/tipi", headers=h))["tipi"]}
    assert "razza" not in tipi(p1) and "classe" in tipi(p1) and "razza" in tipi(master)
    # una richiesta di prima resta decidibile
    with SessionLocal() as db:
        autore = db.scalar(select(User).where(User.username == "giocatore1"))
        tk = decisioni.proponi(db, "voce_catalogo", {"tipo": "razza", "voce_id": elfo, "pg_id": KELVIN},
                               autore_tipo="giocatore", autore_id=autore.id, titolo="Razza: Elfo", char_id=KELVIN)
        db.commit()
        tid = tk.id
    _ok(client.post(f"/api/tickets/{tid}/decisione", json={"esito": "accettata"}, headers=master))
    assert _ok(client.get(f"/api/characters/{KELVIN}", headers=p1))["razza"]["nome"] == "Elfo"


def test_una_missione_cambia_la_razza(client, master, p1):
    m = crea(client, master, titolo="Il sangue del drago")
    finale(client, master, missione_id=m["id"], titolo="Fine")
    d = apri(client, master, m["id"])
    pid = d["partecipazione_id"]
    r = chiudi(client, master, pid, part(d, pid)["finali"][0]["id"], ricompense=[{"voce_id": id_razza("Dragonide")}])
    assert [x["consegnata"] for x in r["consegne"]] == [True]
    assert _ok(client.get(f"/api/characters/{KELVIN}", headers=p1))["razza"]["nome"] == "Dragonide"


# ---------------------------------------------------------------- la revisione

def _giu():
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0135")
    engine.dispose()
    with engine.connect() as conn:
        assert "di_partenza" not in {c["name"] for c in inspect(conn).get_columns("razza")}


@pytest.mark.revisione
def test_revisione_0136_avanti_indietro_avanti(client, master):
    altro = _ok(client.get("/api/characters", headers=master))[1]["id"]
    _ok(client.put(f"{R}/pg/{altro}", json={"razza_id": id_razza("Nano")}, headers=master))
    npc = _ok(client.post("/api/npcs", json={"name": "Brog"}, headers=master), 201)["id"]
    _giu()
    with engine.begin() as conn:
        t = Table("characters", MetaData(), autoload_with=conn)
        conn.execute(update(t).where(t.c.id == KELVIN).values(razza_id=None))
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0135"
    assert verifica(engine) == []
    assert _segnate(client, master) == ["Umano"]
    with SessionLocal() as db:
        assert db.get(Character, KELVIN).razza_id == id_razza("Umano")
        assert db.get(Character, altro).razza_id == id_razza("Nano")
        assert revisione("0136").semina(db.connection()) == 0
    assert next(n for n in _ok(client.get("/api/npcs", headers=master)) if n["id"] == npc)["razza"] is None


@pytest.mark.revisione
def test_revisione_0136_senza_umano(client, master):
    _giu()
    with engine.begin() as conn:
        v = Table("voce", MetaData(), autoload_with=conn)
        conn.execute(update(v).where(v.c.id == id_razza_umano(conn, v)).values(stato="archiviata"))
        t = Table("characters", MetaData(), autoload_with=conn)
        conn.execute(update(t).where(t.c.id == KELVIN).values(razza_id=None))
    engine.dispose()
    prepara(config.DATABASE_URL, copia=False)
    assert verifica(engine) == [] and _segnate(client, master) == []
    with SessionLocal() as db:
        assert razze.di_partenza(db) is None and db.get(Character, KELVIN).razza_id is None


def id_razza_umano(conn, voce) -> int:
    return conn.scalar(select(voce.c.id).where(voce.c.tipo == "razza", voce.c.nome == "Umano"))
