"""D527, terza parte (revisione 0131).

- la **dotazione**: una fonte che ogni PG ha dalla nascita; «Dotazione comune» ha il kit delle quattro classi di
  partenza, e chi lo ha già non lo riceve di nuovo;
- «Incantatore» del Mago è **vincolata**: si eredita, e cambiando classe si perde;
- un PG può **partire da un luogo**, e allora regno di partenza e cittadinanza restano vuoti;
- una **missione rifiutata** resta ferma per intero, titolo e descrizione compresi;
- la revisione 0131 avanti, indietro e di nuovo avanti.
"""
import pytest
import sqlalchemy as sa
from alembic import command
from sqlalchemy import select

from app import config
from app.db import SessionLocal, engine
from app.models import Character, Concessione, Consegna, MissioneOffertaPng, PgAbilita, Voce
from conftest import KIT_COMUNE, id_classe, id_regno
from migrations.runner import _config, prepara, verifica
from test_blocco3_oggetti import _nuovo_pg
from test_d525 import _offri_e_rifiuta, _vista
from test_d83 import ha, mago, passiva_incantatore
from test_missioni import KELVIN, M, _ok, crea, finale, obiettivo
from test_passo8 import pg_id
from test_passo11 import classe
from test_passo11 import dai as dai_classe

PG = "/api/characters"
D = "/api/catalogo/dotazioni"
R = "/api/regni"
STATS = {"STR": 20, "DEX": 15, "VIT": 15, "INT": 10}
QUATTRO = {"Guerriero", "Mago", "Ladro", "Chierico"}


def _comune() -> int:
    with SessionLocal() as db:
        [vid] = db.scalars(select(Voce.id).where(Voce.tipo == "dotazione", Voce.nome == "Dotazione comune"))
        return vid


def _kit(fonte_id: int) -> list[str]:
    with SessionLocal() as db:
        return sorted(db.get(Voce, c.oggetto_id).nome
                      for c in db.scalars(select(Concessione).where(Concessione.fonte_id == fonte_id)))


def _borse(client, master) -> dict[int, dict[str, int]]:
    out = {}
    for c in _ok(client.get(PG, headers=master)):
        s = _ok(client.get(f"{PG}/{c['id']}", headers=master))
        out[c["id"]] = {x["nome"]: x["quantita"] for x in s["oggetti"]}
    return out


def _scrivi(client, master, did: int, righe: list[dict]) -> dict:
    return _ok(client.put(f"/api/fonti/dotazione/{did}/concessioni", json={"concessioni": righe}, headers=master))


def _righe(client, master, did: int) -> list[dict]:
    d = _ok(client.get(f"/api/fonti/dotazione/{did}/concessioni", headers=master))
    return [{"id": x["id"], "oggetto_id": x["oggetto_id"], "vincolata": x["vincolata"],
             **({"quantita": x["quantita"]} if x.get("quantita") else {})} for x in d["concessioni"]]


# ================================================================ la dotazione

def test_il_kit_sta_nella_dotazione_comune_e_non_nelle_classi(client, master, p2):
    assert _kit(_comune()) == sorted(KIT_COMUNE)
    for nome in QUATTRO:
        assert not set(_kit(id_classe(nome))) & set(KIT_COMUNE), nome
    # la creazione dice comunque tutto ciò che si riceve
    scelte = _ok(client.get("/api/classi/creazione", headers=p2))
    assert all(set(KIT_COMUNE) <= set(k["equip"]) for k in scelte)


def test_ogni_pg_nasce_con_le_dotazioni_anche_con_una_classe_nuova(client, master, p2):
    druido = classe(client, master, "Druido", scelta_creazione=True)["id"]
    c = _ok(client.post(PG, json={"name": "Elna", "classe_id": druido, "stats": STATS, "regno_id": id_regno("valeria")},
                        headers=p2), 201)
    q = {x["nome"]: x["quantita"] for x in c["oggetti"]}
    assert sorted(q) == sorted(KIT_COMUNE) and (q["Corona"], q["Razione"], q["Frecce"]) == (20, 2, 20)


def test_cambiare_classe_o_archiviare_la_dotazione_non_consegna_di_nuovo_il_kit(client, master, p2):
    pid = _nuovo_pg(client, p2, "Odo", "Ladro")["id"]
    prima = _borse(client, master)
    dai_classe(client, master, pid, classe_id=id_classe("Guerriero"))
    did = _comune()
    _ok(client.post(f"{D}/{did}/archivia", headers=master))
    altro = _nuovo_pg(client, p2, "Ivo", "Ladro")
    assert "Corona" not in {x["nome"] for x in altro["oggetti"]}  # archiviata, chi nasce non la riceve
    _ok(client.post(f"{D}/{did}/ripristina", headers=master))
    dopo = _borse(client, master)
    for k, q in prima.items():
        assert all(dopo[k].get(n) == q.get(n) for n in KIT_COMUNE), k
    assert dopo[altro["id"]]["Corona"] == 20  # tornata, la riceve chi non l'aveva avuta


def test_il_master_crea_rinomina_e_riempie_una_dotazione(client, master, p1, p2):
    assert client.get(D, headers=p1).status_code == 403
    did = _ok(client.post(D, json={"nome": "Dono della festa"}, headers=master), 201)["id"]
    assert client.post(D, json={"nome": "Dono della festa"}, headers=master).status_code == 422
    d = _ok(client.patch(f"{D}/{did}", json={"nome": "Dono d'inverno", "descrizione": "A tutti"}, headers=master))
    assert next(x for x in d["dotazioni"] if x["id"] == did)["nome"] == "Dono d'inverno"
    assert client.patch(f"{D}/{id_classe('Mago')}", json={"nome": "X"}, headers=master).status_code == 404
    with SessionLocal() as db:
        mappa = db.scalar(select(Voce.id).where(Voce.tipo == "oggetto", Voce.nome == "Mappa grezza"))
    _scrivi(client, master, did, [{"oggetto_id": mappa, "vincolata": False}])
    kel = pg_id(client, master, "Kelvin")
    assert _borse(client, master)[kel]["Mappa grezza"] == 1  # ciò che si aggiunge arriva a chi c'è già (D135)
    _scrivi(client, master, did, _righe(client, master, did))
    assert _borse(client, master)[kel]["Mappa grezza"] == 1  # salvata di nuovo, niente di nuovo
    assert "Mappa grezza" in {x["nome"] for x in _nuovo_pg(client, p2, "Odo", "Ladro")["oggetti"]}


# ================================================================ «Incantatore» vincolata

def test_incantatore_si_eredita_e_si_perde_cambiando_classe(client, master):
    inc, did = passiva_incantatore(), pg_id(client, master, "Dante")
    evocatore = classe(client, master, "Evocatore", parent_id=id_classe("Mago"))["id"]
    [p] = ha(dai_classe(client, master, did, classe_id=evocatore)["character"], inc)
    assert p["concessa_da"]["fonte"] == "Mago" and p["concessione_id"] is not None and mago(client, master, did)
    c = dai_classe(client, master, did, classe_id=id_classe("Guerriero"))["character"]
    assert not ha(c, inc) and not mago(client, master, did)


# ================================================================ la partenza da un luogo

def test_si_parte_da_un_luogo_senza_cittadinanza(client, master, p2):
    luogo = _ok(client.get(f"{R}/possedimenti", headers=master))[0]
    corpo = {"name": "Elna", "classe_id": id_classe("Ladro"), "stats": STATS}
    prova = lambda **k: client.post(PG, json={**corpo, **k}, headers=p2)  # noqa: E731
    assert luogo["partenza"] is False and _ok(client.get(f"{R}/partenza/luoghi", headers=p2)) == []
    assert prova(luogo_id=luogo["id"]).status_code == 422  # da lì non si parte
    out = _ok(client.patch(f"{R}/possedimenti/{luogo['id']}", json={"partenza": True}, headers=master))
    assert out["partenza"] is True
    [l] = _ok(client.get(f"{R}/partenza/luoghi", headers=p2))
    assert (l["id"], l["nome"], l["tipo"]) == (luogo["id"], luogo["nome"], luogo["tipo"]["nome"])
    assert prova().status_code == 422
    assert prova(luogo_id=luogo["id"], regno_id=id_regno("valeria")).status_code == 422  # o l'uno o l'altro
    c = _ok(prova(luogo_id=luogo["id"]), 201)
    assert c["luogo_di_partenza"] == {"id": luogo["id"], "nome": luogo["nome"]}
    assert c["regno_di_partenza"] is None and c["cittadinanza"] is None
    assert _ok(client.get(f"{R}/pg/{c['id']}", headers=p2))["luogo_di_partenza"]["id"] == luogo["id"]


# ================================================================ la missione rifiutata

def _riscrivi(client, master, mid: int, **campi):
    return _ok(client.patch(f"{M}/{mid}", json=campi, headers=master))


def test_la_missione_rifiutata_si_ferma_per_intero(client, master, p1):
    m = crea(client, master, titolo="La cantina di Piero", descrizione="Topi.")
    ob = obiettivo(client, master, missione_id=m["id"], testo="Scendere in cantina")["obiettivo_id"]
    finale(client, master, missione_id=m["id"], titolo="Fatto")
    _offri_e_rifiuta(client, master, p1, m["id"])
    prima = _vista(client, p1, m["id"])
    assert prima["titolo"] == "La cantina di Piero" and [f["titolo"] for f in prima["finali"]] == ["Fatto"]
    _riscrivi(client, master, m["id"], titolo="Il covo", descrizione="Non erano topi.")
    _ok(client.patch(f"{M}/obiettivi/{ob}", json={"testo": "Bruciare la cantina"}, headers=master))
    finale(client, master, missione_id=m["id"], titolo="Tradito")
    assert _vista(client, p1, m["id"]) == prima
    assert _ok(client.get(f"{M}/{m['id']}", headers=master))["titolo"] == "Il covo"


def test_un_rifiuto_di_prima_senza_istantanea_si_legge_come_prima(client, master, p1):
    m = crea(client, master, titolo="La fiera")
    oid = _offri_e_rifiuta(client, master, p1, m["id"])
    with SessionLocal() as db:
        o = db.get(MissioneOffertaPng, oid)
        assert o.istantanea["titolo"] == "La fiera"
        o.istantanea = None
        db.commit()
    _riscrivi(client, master, m["id"], titolo="Il mercato")
    v = _vista(client, p1, m["id"])
    assert v["titolo"] == "Il mercato" and v["ferma_al"]


def test_la_riga_del_master_vince_sull_istantanea(client, master, p1, monkeypatch):
    from app import missioni as MI
    m = crea(client, master, titolo="La fiera")
    a = obiettivo(client, master, missione_id=m["id"], testo="Andare")["obiettivo_id"]
    b = obiettivo(client, master, missione_id=m["id"], testo="Tornare")["obiettivo_id"]
    _offri_e_rifiuta(client, master, p1, m["id"])
    nuovo = obiettivo(client, master, missione_id=m["id"], testo="Restare")["obiettivo_id"]
    with SessionLocal() as db:
        pg, mis = db.get(Character, KELVIN), MI.missione(db, m["id"])
        gradi = {a: False, b: None, nuovo: True}
        monkeypatch.setattr(MI._Lettore, "riga",
                            lambda self, chiave, eid, p: gradi.get(eid) if chiave == "obiettivo_id" else None)
        v = MI.per_giocatore(db, mis, [pg])
    assert [o["testo"] for o in v["obiettivi"]] == ["Tornare", "Restare"]


# ================================================================ la revisione

def _indietro():
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0130")


def _avanti():
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0130"
    assert verifica(engine) == []


def test_revisione_0131_avanti_indietro_avanti(client, master, p2):
    inc, did, kel = passiva_incantatore(), pg_id(client, master, "Dante"), pg_id(client, master, "Kelvin")
    nato = _nuovo_pg(client, p2, "Odo", "Ladro")["id"]
    dai_classe(client, master, did, classe_id=id_classe("Mago"))
    dai_classe(client, master, kel, classe_id=id_classe("Mago"))
    mia = _ok(client.post(D, json={"nome": "Dono"}, headers=master), 201)["id"]
    prima = _borse(client, master)
    _indietro()
    with SessionLocal() as db:
        assert db.scalar(select(Voce.id).where(Voce.tipo == "dotazione")) is None and db.get(Voce, mia) is None
        assert not db.scalar(select(Concessione.vincolata).where(Concessione.oggetto_id == inc))
        pa = sa.table("pg_abilita", sa.column("abilita_id"), sa.column("concessione_id"))  # lo schema di allora (D522)
        assert set(db.scalars(sa.select(pa.c.concessione_id).where(pa.c.abilita_id == inc))) == {None}
        guerriero = id_classe("Guerriero")
        # la classe attuale di Kelvin non è più del ramo del Mago: la sua passiva resta com'è
        pc = sa.table("pg_classe", *(sa.column(c) for c in ("pg_id", "classe_id", "livello_ottenuta", "acquisita_at")))
        db.execute(pc.insert().values(pg_id=kel, classe_id=guerriero, livello_ottenuta=2, acquisita_at=""))
        db.commit()
    for nome in QUATTRO:
        assert set(KIT_COMUNE) <= set(_kit(id_classe(nome))), nome
    _avanti()
    assert _kit(_comune()) == sorted(KIT_COMUNE)
    with SessionLocal() as db:
        for n in QUATTRO:
            assert not set(_kit(id_classe(n))) & set(KIT_COMUNE)
        cid = db.scalar(select(Concessione.id).where(Concessione.oggetto_id == inc))
        assert db.get(Concessione, cid).vincolata
        [a] = db.scalars(select(PgAbilita).where(PgAbilita.pg_id == did, PgAbilita.abilita_id == inc))
        [b] = db.scalars(select(PgAbilita).where(PgAbilita.pg_id == kel, PgAbilita.abilita_id == inc))
        assert (a.concessione_id, b.concessione_id) == (cid, None)
        # ogni PG che c'è già risulta servito da ogni concessione della dotazione, una volta
        for c in db.scalars(select(Concessione).where(Concessione.fonte_id == _comune())):
            righe = list(db.scalars(select(Consegna).where(Consegna.concessione_id == c.id)))
            assert {r.pg_id for r in righe if r.pg_id} == set(prima) and nato in prima
            assert len({(r.pg_id, r.npc_id, r.creatura_id) for r in righe}) == len(righe)
    assert _borse(client, master) == prima
    # riletta, riscritta, archiviata e riportata: nessuno riceve il kit un'altra volta
    com = _comune()
    _ok(client.post(f"{D}/{com}/archivia", headers=master))
    _ok(client.post(f"{D}/{com}/ripristina", headers=master))
    dai_classe(client, master, nato, classe_id=id_classe("Chierico"))
    dopo = _borse(client, master)
    for k in prima:
        assert all(dopo[k].get(n) == prima[k].get(n) for n in KIT_COMUNE), k
    # di nuovo indietro e avanti: niente si raddoppia
    _indietro()
    _avanti()
    assert _kit(_comune()) == sorted(KIT_COMUNE)
