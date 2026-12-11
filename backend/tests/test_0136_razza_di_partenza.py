"""D538, revisione 0136: ogni PG nasce con la razza di partenza; la razza si cambia solo in gioco, con una missione, e
il giocatore non la chiede."""
import pytest
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError

from app import catalogo_json, decisioni, razze
from app.db import SessionLocal
from app.models import Razza, User, Voce
from conftest import id_classe, id_razza, id_regno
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
