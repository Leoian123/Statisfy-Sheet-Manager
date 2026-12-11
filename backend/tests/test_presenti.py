"""Il tempo asincrono, il primo passo (D468–D474; studio del tempo asincrono §5; revisione 0108).

- D468: ogni PG ha un presente, nato all'ora della campagna; finché nessuno diverge, è l'orologio.
- D469: vivere il tempo muove solo il presente di chi lo vive («Il tempo passa», il riposo, i round di uno scontro);
  «Annulla» riporta indietro solo i presenti di chi era nello scontro; il Master che regola l'orologio porta con sé
  i presenti che erano all'ora del mondo.
- D470: la frontiera è il minimo dei presenti di chi conta; il Master toglie e rimette un PG dalla conta.
- D471: «Fermo nel tempo»: chi lo porta non vive tempo; arriva da sé oltre lo scarto massimo (una regola).
- D472: inneschi, calendario e diario di un PG leggono il suo presente.
- D473: il contatto è solo un avviso per il Master; mai un divieto; la decisione del Master (canone, paradosso,
  backlash di Tempus con la fascia scelta).
- D474: un evento con partecipanti avvisa quando uno è all'inizio e un altro è indietro; chi non partecipa non conta
  durante l'evento.
"""
import pytest
from sqlalchemy import select

from conftest import dai_abilita, id_gruppo, login

from app import presenti, regole
from app.db import SessionLocal
from app.mech_templates import E as EFF, F, M
from app.models import Character, ContattoTempo, Npc, Regola, StatusIstanza, TempoVissuto
from app.tempo import ORA_DI_PARTENZA as T0

GIORNO = 86400
KELVIN, ERIC, CORAX = 1, 2, 3
P = "/api/presenti"
COLPO = M(EFF("danno", F("fissa", tipo="fisico", min=1)), tipo="skill", mp=0, tiro_colpire=False)

pytestmark = pytest.mark.usefixtures("senza_maledizioni")


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json()


def _ctx(client, master) -> int:
    return _ok(client.get("/api/tempo/contesti", headers=master))["contesti"][0]["id"]


def passa(client, master, secondi, pgs, orologio=True) -> dict:
    return _ok(client.post("/api/tempo/avanza", json={"char_ids": list(pgs), "secondi": secondi,
                                                      "contesto_id": _ctx(client, master),
                                                      "muove_orologio": orologio}, headers=master))


def quadro(client, master) -> dict:
    return _ok(client.get(P, headers=master))


def ora_di(q: dict, pg: int) -> int:
    return next(x["ora"] for x in q["presenti"] if x["id"] == pg)


def tutti(client, master) -> list[int]:
    return [x["id"] for x in quadro(client, master)["presenti"]]


def contano_solo(client, master, *pgs) -> None:
    """Gli altri PG del seme escono dalla conta (D470): la frontiera la fanno questi."""
    for pg in tutti(client, master):
        if pg not in pgs:
            _ok(client.put(f"{P}/{pg}/conta", json={"in_conta": False}, headers=master))


def orologio(client, master) -> int:
    return _ok(client.get("/api/tempo/orologio", headers=master))["ora_gioco"]


# ---------------------------------------------------------------- D468, D469: il presente e chi lo muove

def test_d468_finche_nessuno_diverge_ogni_presente_e_l_orologio(client, master):
    q = quadro(client, master)
    assert {KELVIN, ERIC, CORAX} <= {x["id"] for x in q["presenti"]}
    assert all(x["ora"] == T0 and x["scarto"] == 0 and x["conta"] and not x["fermo"] for x in q["presenti"])
    assert q["frontiera"]["ora"] == q["orologio"]["ora"] == T0
    # il gruppo che gioca insieme condivide il presente
    g = next(x for x in q["gruppi"] if x["id"] == id_gruppo())
    assert g["ora"] == T0 and {KELVIN, ERIC, CORAX} <= set(g["membri"])
    # «Il tempo passa» per tutti: orologio e presenti si muovono insieme, come oggi
    passa(client, master, 3600, tutti(client, master))
    q = quadro(client, master)
    assert {x["ora"] for x in q["presenti"]} == {T0 + 3600} == {q["orologio"]["ora"], q["frontiera"]["ora"]}


def test_d468_un_pg_nuovo_nasce_all_ora_della_campagna(client, master):
    passa(client, master, 600, (KELVIN, ERIC, CORAX))
    with SessionLocal() as db:
        pg = db.get(Character, KELVIN)
        c = Character(owner_id=pg.owner_id, name="Nuovo", name_key="nuovo")
        db.add(c)
        db.commit()
        assert db.scalar(select(TempoVissuto.ora).where(TempoVissuto.pg_id == c.id)) == T0 + 600


def test_d469_il_tempo_di_qualcuno_muove_solo_il_suo_presente(client, master):
    # D268 reso visibile: Brann va al mercato da solo per un giorno, l'orologio resta
    r = passa(client, master, GIORNO, (KELVIN,), orologio=False)
    assert r["fermi"] == []
    q = quadro(client, master)
    assert ora_di(q, KELVIN) == T0 + GIORNO and ora_di(q, ERIC) == ora_di(q, CORAX) == T0
    assert q["orologio"]["ora"] == T0 and q["frontiera"]["ora"] == T0
    k = next(x for x in q["presenti"] if x["id"] == KELVIN)
    assert k["scarto"] == GIORNO
    # il gruppo non gioca più insieme: nessun presente comune
    assert next(x for x in q["gruppi"] if x["id"] == id_gruppo())["ora"] is None
    # il tempo del mondo per due soli: il terzo resta indietro
    passa(client, master, 3600, (ERIC, CORAX))
    q = quadro(client, master)
    assert ora_di(q, ERIC) == ora_di(q, CORAX) == q["orologio"]["ora"] == T0 + 3600
    assert ora_di(q, KELVIN) == T0 + GIORNO


def test_d469_il_riposo_del_gruppo_muove_i_presenti_di_chi_riposa(client, master):
    _ok(client.post("/api/forge/party/rest", json={"char_ids": [ERIC], "secondi": 7200}, headers=master))
    q = quadro(client, master)
    assert ora_di(q, ERIC) == T0 + 7200 and ora_di(q, KELVIN) == T0 and q["orologio"]["ora"] == T0 + 7200
    assert q["frontiera"]["ora"] == T0


def test_d469_regolare_l_orologio_porta_con_se_chi_era_all_ora_del_mondo(client, master):
    passa(client, master, GIORNO, (KELVIN,), orologio=False)
    _ok(client.put("/api/tempo/orologio", json={"ora_gioco": T0 + 3 * 3600}, headers=master))
    q = quadro(client, master)
    assert ora_di(q, ERIC) == ora_di(q, CORAX) == T0 + 3 * 3600  # erano all'ora del mondo: la seguono
    assert ora_di(q, KELVIN) == T0 + GIORNO  # era avanti: resta dov'era


def test_d469_d270_annulla_riporta_indietro_solo_chi_era_nello_scontro(client, master):
    from test_missioni_1c import _annulla, _scontro, _un_round
    s = _scontro(client, master, party=(KELVIN,))
    inizio = orologio(client, master)
    s = _un_round(client, master, s)
    q = quadro(client, master)
    assert q["orologio"]["ora"] == inizio + 6
    assert ora_di(q, KELVIN) == inizio + 6 and ora_di(q, ERIC) == inizio  # Eric non era nello scontro
    while s["can_undo"]:
        s = _annulla(client, master, s)
    q = quadro(client, master)
    assert q["orologio"]["ora"] == inizio and ora_di(q, KELVIN) == inizio and ora_di(q, ERIC) == inizio


def test_d469_il_turno_della_plancia_non_muove_il_presente(client, master):
    _ok(client.post(f"/api/characters/{KELVIN}/combat/end-turn", headers=master))
    assert ora_di(quadro(client, master), KELVIN) == T0


# ---------------------------------------------------------------- D470: la frontiera e la conta

def test_d470_il_master_toglie_e_rimette_un_pg_dalla_conta(client, master):
    passa(client, master, GIORNO, [x for x in tutti(client, master) if x != CORAX])  # Corax è assente: resta indietro
    q = quadro(client, master)
    assert q["frontiera"]["ora"] == T0
    q = _ok(client.put(f"{P}/{CORAX}/conta", json={"in_conta": False}, headers=master))
    assert q["frontiera"]["ora"] == T0 + GIORNO
    c = next(x for x in q["presenti"] if x["id"] == CORAX)
    assert not c["in_conta"] and not c["conta"] and c["ora"] == T0
    q = _ok(client.put(f"{P}/{CORAX}/conta", json={"in_conta": True}, headers=master))
    assert q["frontiera"]["ora"] == T0
    # nessuno conta: nessuna frontiera
    for pg in tutti(client, master):
        q = _ok(client.put(f"{P}/{pg}/conta", json={"in_conta": False}, headers=master))
    assert q["frontiera"] is None
    # solo il Master
    p1 = login(client, "giocatore1")
    assert client.get(P, headers=p1).status_code == 403
    assert client.put(f"{P}/{KELVIN}/conta", json={"in_conta": True}, headers=p1).status_code == 403
    assert client.put(f"{P}/999/conta", json={"in_conta": True}, headers=master).status_code == 404


# ---------------------------------------------------------------- D471: il fermo

def test_d471_chi_e_fermo_non_vive_tempo(client, master):
    q = _ok(client.put(f"{P}/{KELVIN}/fermo", json={"fermo": True}, headers=master))
    assert next(x for x in q["presenti"] if x["id"] == KELVIN)["fermo"]
    with SessionLocal() as db:  # è uno status del catalogo, con il flag (D112, D113)
        sid = presenti.status_fermo(db)
        assert db.scalar(select(StatusIstanza).where(StatusIstanza.pg_id == KELVIN, StatusIstanza.status_id == sid))
    r = passa(client, master, 3600, (KELVIN, ERIC))
    assert [x["id"] for x in r["fermi"]] == [KELVIN] and [p["id"] for p in r["personaggi"]] == [ERIC]
    q = quadro(client, master)
    assert ora_di(q, KELVIN) == T0 and ora_di(q, ERIC) == T0 + 3600
    q = _ok(client.put(f"{P}/{KELVIN}/fermo", json={"fermo": False}, headers=master))
    assert not next(x for x in q["presenti"] if x["id"] == KELVIN)["fermo"]
    passa(client, master, 3600, (KELVIN,))
    assert ora_di(quadro(client, master), KELVIN) == T0 + 3600


def test_d471_oltre_lo_scarto_massimo_il_fermo_arriva_da_se(client, master):
    # di partenza (0) lo ferma solo il Master
    passa(client, master, 5 * GIORNO, (KELVIN,), orologio=False)
    assert not next(x for x in quadro(client, master)["presenti"] if x["id"] == KELVIN)["fermo"]
    with SessionLocal() as db:
        db.get(Regola, regole.TEMPO_SCARTO_MASSIMO).valore = 3.0
        db.commit()
    passa(client, master, 60, (KELVIN,), orologio=False)  # ora è avanti più di 3 giorni
    q = quadro(client, master)
    assert next(x for x in q["presenti"] if x["id"] == KELVIN)["fermo"]
    assert not next(x for x in q["presenti"] if x["id"] == ERIC)["fermo"]
    assert q["scarto_massimo_s"] == 3 * GIORNO


# ---------------------------------------------------------------- D472: il PG legge il suo presente

def test_d472_l_innesco_il_calendario_e_il_diario_di_un_pg_leggono_il_suo_presente(client, master):
    i = _ok(client.post("/api/inneschi", json={"azione": "avviso", "proprietario": {"tipo": "pg", "id": KELVIN},
                                               "testo": "Il fabbro", "prossima_ora": T0 + 20 * 3600},
                        headers=master), 201)
    assert i["scattato"] == 0
    passa(client, master, GIORNO, (KELVIN,), orologio=False)  # solo Kelvin vive il giorno
    elenco = _ok(client.get("/api/inneschi", headers=master))
    mio = next(x for x in elenco["inneschi"] if x["id"] == i["id"])
    assert mio["scattato"] == 1 and mio["secondi_rimasti"] == 0  # nel suo giorno è scattato
    assert any(a["id"] == i["id"] for a in elenco["avvisi"])
    # il calendario di Kelvin è al suo presente, quello del Master all'orologio
    p1 = login(client, "giocatore1")
    assert _ok(client.get("/api/calendario", params={"pg_id": KELVIN}, headers=p1))["adesso"]["secondi"] == T0 + GIORNO
    assert _ok(client.get("/api/calendario", headers=master))["adesso"]["secondi"] == T0
    # la pagina del diario prende il presente del PG
    e = _ok(client.post("/api/journal", json={"title": "Al mercato", "body": "", "char_id": KELVIN}, headers=p1), 201)
    assert e["ora_gioco"] == T0 + GIORNO


# ---------------------------------------------------------------- D473: il contatto

def _npc() -> int:
    from app import risorse
    with SessionLocal() as db:
        n = Npc(name="Fra' Teodoro", level=3)
        db.add(n)
        db.flush()
        risorse.assegna(db, n, risorse.per_codice(db, "HP")["id"], attuale=400)
        db.commit()
        return n.id


def test_d473_il_contatto_e_solo_un_avviso_per_il_master(client, master):
    teodoro = _npc()
    kk = dai_abilita(client, master, KELVIN, "Pugno", COLPO, grado=3)["chiave"]
    ke = dai_abilita(client, master, ERIC, "Pugno", COLPO, grado=3)["chiave"]
    # Brann (Kelvin) è avanti di venti ore e colpisce Teodoro: Teodoro vive fino al suo presente
    passa(client, master, 20 * 3600, (KELVIN,), orologio=False)
    out = _ok(client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": KELVIN}, "abilita": kk, "modo": "applica",
                                              "bersagli": [{"tipo": "npc", "id": teodoro}]}, headers=master))
    assert out["contatti"] == []
    with SessionLocal() as db:
        assert db.scalar(select(TempoVissuto.ora).where(TempoVissuto.npc_id == teodoro)) == T0 + 20 * 3600
    # Eric, ancora alle 0, agisce su Teodoro: l'azione passa (mai vietata), il Master riceve l'avviso
    p2 = login(client, "giocatore2")
    out = _ok(client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": ERIC}, "abilita": ke, "modo": "applica",
                                              "bersagli": [{"tipo": "npc", "id": teodoro}]}, headers=p2))
    assert "contatti" not in out  # il giocatore non vede l'avviso
    q = quadro(client, master)
    c = q["contatti"][0]
    assert (c["pg"]["id"], c["altro"]["id"], c["presente"], c["presente_altro"]) == (ERIC, KELVIN, T0, T0 + 20 * 3600)
    assert c["entita"] == {"tipo": "npc", "id": teodoro, "nome": "Fra' Teodoro"} and c["scarto"] == 20 * 3600
    # lo stesso contatto ripetuto aggiorna l'avviso, non ne fa un altro
    _ok(client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": ERIC}, "abilita": ke, "modo": "applica",
                                        "bersagli": [{"tipo": "npc", "id": teodoro}]}, headers=p2))
    assert len(quadro(client, master)["contatti"]) == 1
    # Kelvin che torna su Teodoro non è un contatto (è lui il più avanti)
    out = _ok(client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": KELVIN}, "abilita": kk, "modo": "applica",
                                              "bersagli": [{"tipo": "npc", "id": teodoro}]}, headers=master))
    assert out["contatti"] == []
    # un PG che agisce su un PG già vissuto più avanti è un contatto anche lui
    out = _ok(client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": CORAX}, "abilita": dai_abilita(
        client, master, CORAX, "Pugno", COLPO, grado=3)["chiave"], "modo": "applica",
        "bersagli": [{"tipo": "pg", "id": KELVIN, "lato": "nemico"}]}, headers=master))
    assert [(x["pg"]["id"], x["altro"]["id"], x["entita"]["tipo"]) for x in out["contatti"]] == [(CORAX, KELVIN, "pg")]


def test_d473_le_decisioni_del_master(client, master):
    teodoro = _npc()
    kk = dai_abilita(client, master, KELVIN, "Pugno", COLPO, grado=3)["chiave"]
    ke = dai_abilita(client, master, ERIC, "Pugno", COLPO, grado=3)["chiave"]
    passa(client, master, GIORNO, (KELVIN,), orologio=False)
    for chi, k in ((KELVIN, kk), (ERIC, ke)):
        _ok(client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": chi}, "abilita": k, "modo": "applica",
                                            "bersagli": [{"tipo": "npc", "id": teodoro}]}, headers=master))
    cid = quadro(client, master)["contatti"][0]["id"]
    # un backlash di Tempus con la fascia che il Master orienta: lo status della fascia addosso a chi ha agito
    _ok(client.post(f"{P}/contatti/{cid}/decisione", json={"scelta": "backlash"}, headers=master), 422)
    _ok(client.post(f"{P}/contatti/{cid}/decisione", json={"scelta": "backlash", "fascia": "nessuna"},
                    headers=master), 422)
    c = _ok(client.post(f"{P}/contatti/{cid}/decisione", json={"scelta": "backlash", "fascia": "moderato",
                                                               "nota": "Il paradosso del mercato"}, headers=master))
    assert c["scelta"] == "backlash" and c["fascia"] == "moderato" and c["status_istanza_id"] is not None
    with SessionLocal() as db:
        r = db.get(StatusIstanza, c["status_istanza_id"])
        assert r.pg_id == ERIC and r.veicolo == "sistema"
    # deciso, esce dagli avvisi da decidere e non si decide di nuovo
    assert quadro(client, master)["contatti"] == []
    assert [x["id"] for x in _ok(client.get(f"{P}/contatti", params={"tutti": True}, headers=master))] == [cid]
    _ok(client.post(f"{P}/contatti/{cid}/decisione", json={"scelta": "canone"}, headers=master), 422)
    _ok(client.post(f"{P}/contatti/999/decisione", json={"scelta": "canone"}, headers=master), 404)
    # accettato nel canone: nessun effetto
    passa(client, master, 3600, (KELVIN,), orologio=False)
    _ok(client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": KELVIN}, "abilita": kk, "modo": "applica",
                                        "bersagli": [{"tipo": "npc", "id": teodoro}]}, headers=master))
    _ok(client.post("/api/gesto", json={"chi": {"tipo": "pg", "id": ERIC}, "abilita": ke, "modo": "applica",
                                        "bersagli": [{"tipo": "npc", "id": teodoro}]}, headers=master))
    nuovo = quadro(client, master)["contatti"][0]
    assert nuovo["id"] != cid
    c = _ok(client.post(f"{P}/contatti/{nuovo['id']}/decisione", json={"scelta": "canone"}, headers=master))
    assert c["scelta"] == "canone" and c["fascia"] is None and c["status_istanza_id"] is None
    p1 = login(client, "giocatore1")
    assert client.post(f"{P}/contatti/{cid}/decisione", json={"scelta": "canone"}, headers=p1).status_code == 403


def test_d473_nello_scontro_un_contatto_e_un_avviso(client, master):
    """Lo scontro strutturato: chi agisce su un esemplare già toccato più avanti da un altro PG."""
    from test_scontri import start
    k3 = dai_abilita(client, master, CORAX, "Pugno", COLPO, grado=3)["chiave"]
    sc = start(client, master, pg_ids=(CORAX,))
    lupo = next(c for c in sc["state"]["combattenti"].values() if c.get("creatura_id"))
    cid_lupo = next(k for k, c in sc["state"]["combattenti"].items() if c.get("creatura_id"))
    with SessionLocal() as db:
        presenti.tocca(db, db.get(Character, KELVIN), [])  # niente: nessuna entità
        from app.models import CreaturaIstanza
        presenti.riga(db, db.get(Character, KELVIN)).ora = T0 + GIORNO
        presenti.tocca(db, db.get(Character, KELVIN), [db.get(CreaturaIstanza, lupo["creatura_id"])])
        db.commit()
    _ok(client.post(f"/api/scontri/{sc['id']}/azione", json={
        "version": sc["version"], "attore": "p3", "abilita": k3, "bersagli": [cid_lupo], "forza": True},
        headers=master))
    with SessionLocal() as db:
        c = db.scalar(select(ContattoTempo))
        assert (c.pg_id, c.altro_pg_id, c.su_creatura_id) == (CORAX, KELVIN, lupo["creatura_id"])


# ---------------------------------------------------------------- D474: gli eventi con partecipanti

def test_d474_l_evento_avvisa_e_chi_non_partecipa_non_conta(client, master):
    ev = _ok(client.post("/api/inneschi", json={"azione": "evento", "proprietario": {"tipo": "mondo"},
                                                "testo": "Il campionato", "prossima_ora": T0 + 10 * GIORNO,
                                                "durata_s": 5 * GIORNO}, headers=master), 201)
    contano_solo(client, master, KELVIN, ERIC, CORAX)
    # senza partecipanti dichiarati niente cambia
    assert quadro(client, master)["avvisi_eventi"] == []
    out = _ok(client.put(f"{P}/eventi/{ev['id']}/partecipanti", json={"pg_ids": [ERIC, CORAX, ERIC]}, headers=master))
    assert out["pg_ids"] == [ERIC, CORAX]
    assert _ok(client.get(f"{P}/eventi/{ev['id']}/partecipanti", headers=master))["pg_ids"] == [ERIC, CORAX]
    # Eric arriva alle soglie del campionato, Corax no
    passa(client, master, 10 * GIORNO, (ERIC,), orologio=False)
    q = quadro(client, master)
    (a,) = q["avvisi_eventi"]
    assert a["evento"]["id"] == ev["id"] and [x["id"] for x in a["avanti"]] == [ERIC]
    assert [x["id"] for x in a["indietro"]] == [CORAX] and "Ferma" in a["testo"]
    # Kelvin non partecipa e indaga durante il campionato: per quel periodo non conta
    passa(client, master, 12 * GIORNO, (KELVIN,), orologio=False)
    passa(client, master, 9 * GIORNO, (CORAX,), orologio=False)
    q = quadro(client, master)
    k = next(x for x in q["presenti"] if x["id"] == KELVIN)
    assert k["escluso_da"]["id"] == ev["id"] and not k["conta"] and k["in_conta"]
    assert q["frontiera"]["ora"] == T0 + 9 * GIORNO  # Corax, il partecipante più indietro
    # si ferma Eric e si mette in pari Corax: l'avviso tace
    _ok(client.put(f"{P}/{ERIC}/fermo", json={"fermo": True}, headers=master))
    passa(client, master, GIORNO, (CORAX,), orologio=False)
    assert quadro(client, master)["avvisi_eventi"] == []
    # dopo il campionato Kelvin conta di nuovo
    passa(client, master, 4 * GIORNO, (KELVIN,), orologio=False)
    assert next(x for x in quadro(client, master)["presenti"] if x["id"] == KELVIN)["conta"]
    # i partecipanti si dichiarano solo per un evento
    av = _ok(client.post("/api/inneschi", json={"azione": "avviso", "proprietario": {"tipo": "pg", "id": KELVIN},
                                                "prossima_ora": T0}, headers=master), 201)
    _ok(client.put(f"{P}/eventi/{av['id']}/partecipanti", json={"pg_ids": [ERIC]}, headers=master), 422)
    _ok(client.put(f"{P}/eventi/999/partecipanti", json={"pg_ids": []}, headers=master), 404)
    _ok(client.put(f"{P}/eventi/{ev['id']}/partecipanti", json={"pg_ids": [999]}, headers=master), 422)


# ---------------------------------------------------------------- la revisione 0108

@pytest.mark.revisione
def test_revisione_0108_avanti_e_indietro(client, master):
    """Indietro: le tabelle nuove e i presenti dei PG si tolgono, con la regola e «Fermo nel tempo». Avanti di nuovo:
    ogni PG ha il suo presente all'ora della campagna, lo status e la regola tornano; una seconda volta non cambia
    nulla."""
    from alembic import command
    from sqlalchemy import MetaData, Table, inspect
    from app import config
    from app.db import engine
    from migrations.runner import _config, prepara, verifica
    _ok(client.put(f"{P}/{KELVIN}/fermo", json={"fermo": True}, headers=master))
    passa(client, master, 3600, (ERIC,))
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0107")
    with engine.begin() as conn:
        t = set(inspect(conn).get_table_names())
        assert not {"tocco_tempo", "contatto_tempo", "evento_partecipante"} & t
        assert "pg_id" not in {c["name"] for c in inspect(conn).get_columns("tempo_vissuto")}
        rg = Table("regola", MetaData(), autoload_with=conn)
        assert conn.scalar(select(rg.c.chiave).where(rg.c.chiave == regole.TEMPO_SCARTO_MASSIMO)) is None
        vf = Table("voce_flag", MetaData(), autoload_with=conn)
        assert conn.scalar(select(vf.c.voce_id).where(vf.c.flag == presenti.FLAG_FERMO)) is None
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0107"
    assert verifica(engine) == []
    with SessionLocal() as db:
        ore = dict(db.execute(select(TempoVissuto.pg_id, TempoVissuto.ora).where(TempoVissuto.pg_id.is_not(None))).all())
        assert set(ore) == set(db.scalars(select(Character.id))) and set(ore.values()) == {T0 + 3600}
        assert presenti.status_fermo(db) is not None and db.get(Regola, regole.TEMPO_SCARTO_MASSIMO).valore == 0
        assert not presenti.fermi(db)
    # idempotente: la semina di nuovo non scrive nulla
    with engine.begin() as conn:
        from app.presenti import _revisione_0108
        r = _revisione_0108()
        sid = r.fermo(conn)
        assert r.semina(conn) == sid and r.presenti(conn) == 0


def test_le_decisioni_sono_scritte(client):
    from app import config
    testo = "".join((config.BACKEND_DIR.parent / "docs" / "migrazione" / f).read_text(encoding="utf-8") for f in ("DECISIONI_GAME_DESIGN.md", "DECISIONI_TECNICHE.md"))
    for d in ("D468", "D469", "D470", "D471", "D472", "D473", "D474"):
        i = testo.index(f"## {d}")
        assert "L'autore (05/12)" in testo[i:i + 3000], d
