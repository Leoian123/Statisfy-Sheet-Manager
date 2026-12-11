"""Le risposte dell'autore del 10 dicembre (D521; revisione 0130). Un test per ogni punto.

- un PG conosce i regni a cui è legato: partenza, cittadinanza e reputazione, anche se nascosti; un titolo con il
  nome del regno si legge;
- le reazioni sono istantanee: non canalizzano (già così, 5431);
- un ramo agisce al grado ereditato ma matura il progresso al suo grado (precisa D89);
- la dotazione di partenza nasce indossata (D485, già così);
- le Vesti di Stoffa danno +2 Difesa magica (e +3 Regen Mana, D476) mentre sono indossate;
- «Focus divino»: il Simbolo Sacro indossato dà più potenza ai miracoli (seme provvisorio);
- le «3 notti alla locanda» sono 3 buoni che si consumano usandoli;
- il valore di un oggetto per rarità ha un seme provvisorio (D457);
- la revisione 0130 avanti, indietro e di nuovo avanti.
"""
import json
import random

import pytest
from alembic import command
from sqlalchemy import MetaData, Table, select

from app import calcolo, config
from app import engine as E
from app import modificatori as MOD
from app import pg_abilita as PA
from app import regni as RG
from app.db import SessionLocal, engine
from app.models import Character, Concessione, Modificatore, Oggetto, PgAbilita, Rarita, Regno, Voce
from conftest import id_regno
from migrations.runner import _config, prepara, verifica
from test_blocco3_oggetti import _copia, _nuovo_pg, _scheda
from test_d489_regno_nascosto import ERIC, _nascondi, _vede
from test_engine import TPL, ab as eab, base_state
from test_oggetti_b import indossa, togli
from test_passo7a import cat, crea, dio
from test_passo7b import dai, nuova
from test_passo7d import CURA
from test_passo8 import derivata
from test_passo9 import dai as dai_titolo
from test_passo9 import titolo

PG = "/api/characters"


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _voce(tipo, nome) -> int:
    with SessionLocal() as db:
        return db.scalar(select(Voce.id).where(Voce.tipo == tipo, Voce.nome == nome))


def _seme_rarita() -> dict:
    from pathlib import Path
    import app
    file = Path(app.__file__).resolve().parent / "seme" / "catalogo.json"
    return {v["dati"]["chiave"]: v["dati"]["valore_oggetto"]
            for v in json.loads(file.read_text(encoding="utf-8"))["voci"] if v["tipo"] == "rarita"}


# ================================================================ i regni a cui un PG è legato

def test_d521_la_reputazione_verso_un_regno_nascosto_lo_fa_conoscere(client, master, p2):
    _nascondi(client, master)
    fr = id_regno("frostland")
    assert not _vede(client, p2, ERIC)
    rep = _ok(client.get(f"/api/reputazione/pg/{ERIC}", headers=p2))
    assert "Frostland" not in str(rep)
    _ok(client.post(f"/api/reputazione/pg/{ERIC}", json={"bersaglio": {"tipo": "regno", "id": fr}, "delta": 1},
                    headers=master))
    assert _vede(client, p2, ERIC)
    assert "Frostland" in str(_ok(client.get(f"/api/reputazione/pg/{ERIC}", headers=p2)))
    with SessionLocal() as db:
        assert RG.parte_del_regno(db, db.get(Character, ERIC), db.get(Regno, fr)) == "Ha una reputazione verso il regno"


def test_d521_un_titolo_con_il_nome_del_regno_si_legge_per_chi_lo_conosce(client, master, p2):
    _nascondi(client, master)
    t = titolo(client, master, "Re di Frostland")
    dai_titolo(client, master, ERIC, t["id"])
    assert "Re di Frostland" not in str(_ok(client.get(f"{PG}/{ERIC}", headers=p2)))
    _ok(client.patch(f"{PG}/{ERIC}", json={"regno_di_partenza_id": id_regno("frostland")}, headers=master))
    assert "Re di Frostland" in str(_ok(client.get(f"{PG}/{ERIC}", headers=p2)))


# ================================================================ le reazioni sono istantanee (5431)

def test_d521_una_reazione_non_canalizza_anche_con_un_tempo_di_lancio():
    s = base_state([eab("Dardo", TPL[1], 1)], enemy_abilities=[eab("Deflettore", TPL[11])])
    assert s.get("strutturato")  # lo scontro strutturato: lì un tempo di lancio sopra 1 canalizza (D433)
    s["combattenti"]["n1"]["mp"] = s["combattenti"]["n1"]["mp_max"] = 500
    out = E.act(s, {"attore": "p1", "abilita": "Dardo", "bersagli": ["n2"]}, random.Random(3))
    E.react(s, out["finestra"]["id"], {"attore": "n1", "abilita": "Deflettore",
                                       "uso": {"grado": 5, "efficacia": 5, "tempo_lancio": 3}}, random.Random(1))
    assert E.lanci_in_corso(s, s["combattenti"]["n1"]) == []  # istantanea: nessun lancio in corso
    assert any("Deflettore" in r["t"] for r in s["registro"])


# ================================================================ un ramo matura al suo grado

def test_d521_il_ramo_agisce_al_grado_ereditato_ma_matura_al_suo(client, master):
    spada = nuova(client, master, "skill", "Spada")
    iaido = nuova(client, master, "skill", "Spada: Iaido", deriva_da_id=spada)
    dai(client, master, spada, grado=10)
    i = dai(client, master, iaido, grado=1)["id"]
    with SessionLocal() as db:
        r = db.get(PgAbilita, i)
        assert PA.grado_agito_nodo(db, r) == 10        # agisce con il grado che eredita (D428)
        assert PA.stato_progresso(db, r)["agito"](1) == 1  # ma il progresso si calcola sul suo
        out = PA.avanza(db, r, 10)
        db.commit()
        assert out["moltiplicatore"] == pytest.approx(1) and (out["grado"], out["pct"]) == (1, pytest.approx(10))


# ================================================================ la dotazione nasce indossata (D485)

def test_d521_la_dotazione_di_partenza_nasce_indossata(client, master, p2):
    pid = _nuovo_pg(client, p2, "Ilda", "Chierico")["id"]
    for nome in ("Mazza Benedetta", "Vesti Sacre", "Simbolo Sacro"):
        assert _copia(client, master, pid, nome)["indossata"], nome
    assert not _copia(client, master, pid, "Borraccia")["indossata"]  # il kit resta in borsa


# ================================================================ Vesti di Stoffa: +2 Difesa magica

def test_d521_le_vesti_di_stoffa_danno_difesa_magica_mentre_indossate(client, master, p2):
    with SessionLocal() as db:
        passiva = db.scalar(select(Voce.id).where(Voce.tipo == "abilita", Voce.nome == "Vesti di Stoffa"))
        righe = {(m.bersaglio_tipo, m.derivata): m for m in
                 db.scalars(select(Modificatore).where(Modificatore.voce_id == passiva))}
        valore = righe[("derivata", "difesaMag")].valore
        assert ("rigenerazione", None) in righe  # +3 Regen Mana resta (D476)
    pid = _nuovo_pg(client, p2, "Talia", "Mago")["id"]
    vesti = _copia(client, master, pid, "Vesti di Stoffa")
    assert vesti["indossata"]
    c = _scheda(client, p2, pid)
    intel = next(r["total"] for r in c["stats"] if r["code"] == "INT")
    con = derivata(c, "difesaMag")["value"]
    togli(client, p2, pid, vesti["id"])
    senza = derivata(_scheda(client, p2, pid), "difesaMag")["value"]
    indossa(client, p2, pid, vesti["id"])
    # la Difesa equip della formula della difesa magica, come le Vesti Sacre (D455): valore × (1 + INT / 100)
    assert con - senza == pytest.approx(valore * (1 + intel / 100), abs=0.11)


# ================================================================ «Focus divino»

def test_d521_il_simbolo_sacro_da_potenza_ai_miracoli_di_chi_lo_tiene(client, master, p2):
    with SessionLocal() as db:
        passiva = db.scalar(select(Voce.id).where(Voce.tipo == "abilita", Voce.nome == "Simbolo Sacro"))
        riga = db.scalar(select(Modificatore).where(Modificatore.voce_id == passiva))
        assert (riga.bersaglio_tipo, riga.tipo, riga.abilita_id) == ("potenza", "aumenta", None)
        simbolo = db.scalar(select(Voce.id).where(Voce.tipo == "oggetto", Voce.nome == "Simbolo Sacro"))
        c = db.scalar(select(Concessione).where(Concessione.fonte_id == simbolo, Concessione.oggetto_id == passiva))
        assert c.vincolata and c.vale_se == "indossato"
        pct = riga.valore
    pid = _nuovo_pg(client, p2, "Bruna", "Chierico")["id"]
    cc = cat(client, master)
    aid = crea(client, master, tipo="miracolo", nome="Luce gentile", dio_id=dio(cc, "Solaria"), mech=CURA,
               potenza_a=50, potenza_b=0.1)["id"]
    iid = dai(client, master, aid, pid=pid)["id"]

    def potenza():
        with SessionLocal() as db:
            return PA.potenza_di(db, db.get(PgAbilita, iid))["valore"]
    simbolo_copia = _copia(client, master, pid, "Simbolo Sacro")
    assert simbolo_copia["indossata"]  # in mano secondaria dalla nascita (D485)
    con = potenza()
    togli(client, p2, pid, simbolo_copia["id"])
    senza = potenza()
    assert con == pytest.approx(senza * (1 + pct / 100))
    with SessionLocal() as db:  # una skill o un incantesimo non sentono la potenza: vale solo per i miracoli
        assert calcolo.per_potenza(MOD.del_portatore(db, db.get(Character, pid)), aid) == []


# ================================================================ il buono della locanda

def test_d521_tre_buoni_della_locanda_che_si_consumano_usandoli(client, master, p2):
    with SessionLocal() as db:
        buono = db.scalar(select(Voce.id).where(Voce.tipo == "oggetto", Voce.nome == "Buono per una notte alla locanda"))
        o = db.get(Oggetto, buono)
        assert o.uso_consuma and o.uso_id is not None and o.impilabile
        [c] = db.scalars(select(Concessione).where(Concessione.oggetto_id == buono))  # D527: la dotazione comune
        assert db.get(Voce, c.fonte_id).tipo == "dotazione"
        n = c.parametri["quantita"]
    pid = _nuovo_pg(client, p2, "Orsa", "Guerriero")["id"]
    copia_ = _copia(client, master, pid, "Buono per una notte alla locanda")
    assert copia_["quantita"] == n
    out = _ok(client.post(f"{PG}/{pid}/oggetti/{copia_['id']}/usa", json={}, headers=p2))
    assert out["consumata"]
    assert _copia(client, master, pid, "Buono per una notte alla locanda")["quantita"] == n - 1


# ================================================================ il valore per rarità (D457)

def test_d521_il_valore_di_un_oggetto_per_rarita_ha_un_seme(client, master):
    seme = _seme_rarita()
    assert all(v is not None and v > 0 for v in seme.values())
    with SessionLocal() as db:
        righe = {r.chiave: r for r in db.scalars(select(Rarita).order_by(Rarita.ordine))}
        valori = [righe[k].valore_oggetto for k in righe]
        assert {k: r.valore_oggetto for k, r in righe.items()} == seme
    assert valori == sorted(valori)  # cresce con la rarità
    grimorio = next(x for x in _ok(client.get("/api/catalogo/oggetti", headers=master))["oggetti"]
                    if x["nome"] == "Grimorio Basilare")
    assert grimorio["effettivi"]["valore"] == seme[grimorio["rarita"]] and "valore" in grimorio["dalla_regola"]


# ================================================================ la revisione

@pytest.mark.revisione
def test_revisione_0130_avanti_indietro_avanti(client, master):
    seme = _seme_rarita()
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0129")
    with engine.begin() as conn:  # alla 0129 una rarità non è ancora una voce (D534)
        t = Table("rarita", MetaData(), autoload_with=conn)
        assert all(v is None for v in conn.scalars(select(t.c.valore_oggetto)))
        conn.execute(t.update().where(t.c.chiave == "raro").values(valore_oggetto=7))
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0129"
    assert verifica(engine) == []
    with SessionLocal() as db:
        valori = {r.chiave: r.valore_oggetto for r in db.scalars(select(Rarita))}
        assert valori["raro"] == 7 and valori["comune"] == seme["comune"]  # quello del Master resta suo
        # idempotente: nessuna voce doppia
        for tipo, nome in (("abilita", "Simbolo Sacro"), ("abilita", "Notte alla locanda"),
                           ("oggetto", "Buono per una notte alla locanda")):
            assert len(list(db.scalars(select(Voce).where(Voce.tipo == tipo, Voce.nome == nome)))) == 1
        passiva = db.scalar(select(Voce.id).where(Voce.tipo == "abilita", Voce.nome == "Vesti di Stoffa"))
        assert len([m for m in db.scalars(select(Modificatore).where(Modificatore.voce_id == passiva))
                    if m.derivata == "difesaMag"]) == 1
