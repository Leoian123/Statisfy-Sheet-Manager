"""Le missioni, le risposte del 02/12 (D276–D284, revisioni 0065 e 0066; scelte tecniche 3937–3949).
- D276: l'orologio che torna indietro riapre i finali scaduti (conferma della scelta 3898).
- D277: «Annulla» toglie solo il tempo dello scontro (conferma della scelta 3899).
- D278: un'offerta a un gruppo la decide il capogruppo; un gruppo senza capogruppo, qualunque membro.
- D279: il committente non vede le spunte dal vivo, ma i report che il titolare gli manda; condivide il progresso
  dell'ultimo report (senza, da capo). Il Master vede tutto.
- D280: il giocatore prende da sé una missione che conosce, entro i limiti; per il gruppo la prende il capogruppo.
- D281: per condividere si vedono tutti i PG degli altri giocatori e tutti i gruppi (conferma della scelta 3929).
- D284: una ricompensa-status «finché l'origine lo mantiene» chiede una durata (422 senza).
- Tecnica (a): un id fuori dagli interi di SQLite è un 404 su ogni rotta di un PG o di un PNG (app/accesso.py).
- La revisione 0065: avanti e indietro, con il registro.
D282 (titoli e classi dei PNG, revisione 0066) è in test_d282.py."""
import logging

from alembic import command
from sqlalchemy import inspect, select

from app import config
from app import status as ST
from app.db import SessionLocal, engine
from app.models import Voce
from conftest import id_gruppo, login
from migrations.runner import _config, prepara, verifica
from test_missioni import ERIC, KELVIN, M, _ok, apri, chiudi, crea, dettaglio, finale, obiettivo, part, per_titolo, \
    spunta
from test_missioni_1c import CORAX, _annulla, _ora, _scontro, _stato_finale, _un_round, passa

ENORME = 2 ** 70  # oltre gli interi di SQLite


# ---------------------------------------------------------------- D276, D277 (conferme)

def test_d276_l_orologio_che_torna_indietro_riapre_i_finali(client, master):
    m = crea(client, master, titolo="Il raccolto")
    finale(client, master, missione_id=m["id"], titolo="Prima della pioggia", scadenza_s=600)
    pid = apri(client, master, m["id"])["partecipazione_id"]
    t0 = _ora(client, master)
    _ok(client.put("/api/tempo/orologio", json={"ora_gioco": t0 + 3600}, headers=master))
    assert _stato_finale(client, master, m["id"], pid) == "scaduto"
    _ok(client.put("/api/tempo/orologio", json={"ora_gioco": t0 + 60}, headers=master))
    assert _stato_finale(client, master, m["id"], pid) == "aperto"  # da solo, nella partecipazione ancora aperta


def test_d277_annulla_toglie_solo_il_tempo_dello_scontro(client, master):
    s = _scontro(client, master)
    inizio = _ora(client, master)
    s = _un_round(client, master, s)
    passa(client, master, 50, (ERIC,))  # tempo fatto passare fuori dallo scontro, intanto
    assert _ora(client, master) == inizio + 56
    while s["can_undo"]:
        s = _annulla(client, master, s)
    assert _ora(client, master) == inizio + 50  # tolti i sei secondi del round, non i cinquanta di fuori


# ---------------------------------------------------------------- D278

def test_d278_l_offerta_a_un_gruppo_la_decide_il_capogruppo(client, master, p1, p2):
    p3 = login(client, "giocatore3")
    g = _ok(client.post("/api/gruppi", json={"nome": "La compagnia", "membri": [
        {"tipo": "pg", "id": ERIC}, {"tipo": "pg", "id": CORAX}]}, headers=master), 201)
    gid = max(x["id"] for x in g["gruppi"])
    m = crea(client, master, titolo="La chiave d'ottone")
    finale(client, master, missione_id=m["id"], titolo="Trovata")
    pk = apri(client, master, m["id"])["partecipazione_id"]
    # senza capogruppo: qualunque membro (Corax rifiuta)
    off = _ok(client.post(f"{M}/partecipazioni/{pk}/condividi", json={"da_pg_id": KELVIN, "a_gruppo_id": gid},
                          headers=p1), 201)
    assert off["decide"] is None
    _ok(client.post(f"{M}/offerte/{off['id']}", json={"esito": "rifiuta"}, headers=p3))
    # con il capogruppo Eric: decide lui; Corax la vede ma non la decide
    _ok(client.patch(f"/api/gruppi/{gid}", json={"capogruppo": {"tipo": "pg", "id": ERIC}}, headers=master))
    off = _ok(client.post(f"{M}/partecipazioni/{pk}/condividi", json={"da_pg_id": KELVIN, "a_gruppo_id": gid},
                          headers=p1), 201)
    assert off["decide"]["id"] == ERIC
    assert [o["id"] for o in _ok(client.get(f"{M}/offerte", headers=p3))["offerte"] if o["stato"] == "aperta"] \
        == [off["id"]]
    r = client.post(f"{M}/offerte/{off['id']}", json={"esito": "accetta"}, headers=p3)
    assert r.status_code == 409 and "capogruppo" in r.json()["detail"] and "Eric" in r.json()["detail"]
    r = client.post(f"{M}/offerte/{off['id']}", json={"esito": "rifiuta"}, headers=p3)
    assert r.status_code == 409
    nata = _ok(client.post(f"{M}/offerte/{off['id']}", json={"esito": "accetta"}, headers=p2))["nata_id"]
    assert part(dettaglio(client, master, m["id"]), nata)["titolare"] == {
        "tipo": "gruppo", "id": gid, "nome": "La compagnia", "presente": True}


# ---------------------------------------------------------------- D279

def _giudicata(client, master):
    """Kelvin fa «Il mandante», Eric è il committente del finale; due obiettivi, uno segreto non rivelato."""
    m = crea(client, master, titolo="Il mandante")
    o1 = obiettivo(client, master, missione_id=m["id"], testo="Trova il ladro")["obiettivo_id"]
    obiettivo(client, master, missione_id=m["id"], testo="Conta i forzieri", conteggio_totale=5)
    obiettivo(client, master, missione_id=m["id"], testo="Il ladro è il fratello", segreto=True)
    finale(client, master, missione_id=m["id"], titolo="Il ladro preso", condizioni=[o1],
           committente={"tipo": "pg", "id": ERIC})
    d = apri(client, master, m["id"])
    pk = d["partecipazione_id"]
    return m, pk, {o["testo"]: o["id"] for o in part(d, pk)["obiettivi"]}


def test_d279_il_committente_vede_solo_i_report(client, master, p1, p2):
    m, pk, obs = _giudicata(client, master)
    spunta(client, master, obs["Trova il ladro"])
    _ok(client.patch(f"{M}/obiettivi/{obs['Conta i forzieri']}", json={"conteggio": 2}, headers=master))
    # Eric giudica: vede gli obiettivi che conosce, senza le spunte; il finale non è «pronto» per lui
    pv = part(dettaglio(client, p2, m["id"]), pk)
    assert pv["riferita"] is True and pv["report"] == []
    assert [(o["testo"], o["spuntato"], o["conteggio"]) for o in pv["obiettivi"]] == [
        ("Trova il ladro", False, 0), ("Conta i forzieri", False, 0)]
    assert pv["finali"][0]["pronto"] is False
    # Kelvin (che la fa) vede tutto dal vivo e manda il report: la fotografia di ciò che conosce, e una nota
    pk1 = part(dettaglio(client, p1, m["id"]), pk)
    assert pk1["riferita"] is False and pk1["finali"][0]["pronto"] is True
    r = _ok(client.post(f"{M}/partecipazioni/{pk}/report", json={"da_pg_id": KELVIN, "nota": "Preso, quasi."},
                        headers=p1), 201)
    assert r["report_id"] and part(r, pk)["report"][0]["nota"] == "Preso, quasi."
    # dopo, le spunte cambiano: Eric vede quelle del report, non quelle di adesso
    _ok(client.patch(f"{M}/obiettivi/{obs['Conta i forzieri']}", json={"conteggio": 4}, headers=master))
    _ok(client.patch(f"{M}/obiettivi/{obs['Trova il ladro']}", json={"spuntato": False}, headers=master))
    pv = part(dettaglio(client, p2, m["id"]), pk)
    assert [(o["testo"], o["spuntato"], o["conteggio"]) for o in pv["obiettivi"]] == [
        ("Trova il ladro", True, 0), ("Conta i forzieri", False, 2)]
    assert pv["finali"][0]["pronto"] is True  # come lo dice il report
    rep = pv["report"]
    assert len(rep) == 1 and rep[0]["da"]["id"] == KELVIN and rep[0]["a"]["id"] == ERIC
    assert [o["testo"] for o in rep[0]["obiettivi"]] == ["Trova il ladro", "Conta i forzieri"]  # niente segreto
    # il Master vede tutto: le spunte di adesso e i report
    pm = part(dettaglio(client, master, m["id"]), pk)
    assert pm["obiettivi"][0]["spuntato"] is False and pm["obiettivi"][1]["conteggio"] == 4
    assert [x["id"] for x in pm["report"]] == [rep[0]["id"]] and "riferita" in pm


def test_d279_chi_manda_il_report_e_a_chi(client, master, p1, p2):
    m, pk, _ = _giudicata(client, master)
    # il committente non manda report (non la fa); chi non ha accesso non la trova; il PG di un altro non è suo
    r = client.post(f"{M}/partecipazioni/{pk}/report", json={"da_pg_id": ERIC}, headers=p2)
    assert r.status_code == 422 and "titolari" in r.json()["detail"]
    p3 = login(client, "giocatore3")
    _ok(client.post(f"{M}/partecipazioni/{pk}/report", json={"da_pg_id": CORAX}, headers=p3), 404)
    _ok(client.post(f"{M}/partecipazioni/{pk}/report", json={"da_pg_id": KELVIN}, headers=p2), 404)
    # a un PG che non è il committente: 422; senza committenti PG: 409
    _ok(client.post(f"{M}/partecipazioni/{pk}/report", json={"da_pg_id": KELVIN, "a_pg_id": CORAX}, headers=p1),
        422)
    m2 = crea(client, master, titolo="Senza mandante")
    finale(client, master, missione_id=m2["id"], titolo="Fine", committente={"tipo": "npc", "id": 1})
    p2k = apri(client, master, m2["id"])["partecipazione_id"]
    _ok(client.post(f"{M}/partecipazioni/{p2k}/report", json={"da_pg_id": KELVIN}, headers=p1), 409)
    # chiusa, non si riferisce più
    d = dettaglio(client, master, m["id"])
    fid = part(d, pk)["finali"][0]["id"]
    spunta(client, master, part(d, pk)["obiettivi"][0]["id"])
    chiudi(client, master, pk, fid)
    _ok(client.post(f"{M}/partecipazioni/{pk}/report", json={"da_pg_id": KELVIN}, headers=p1), 409)


def test_d279_il_committente_condivide_il_progresso_dell_ultimo_report(client, master, p1, p2):
    p3 = login(client, "giocatore3")
    m, pk, obs = _giudicata(client, master)
    spunta(client, master, obs["Trova il ladro"])
    # senza report: «con il progresso» parte da capo
    off = _ok(client.post(f"{M}/partecipazioni/{pk}/condividi", json={"da_pg_id": ERIC, "a_pg_id": CORAX,
                                                                      "con_progresso": True}, headers=p2), 201)
    nata = _ok(client.post(f"{M}/offerte/{off['id']}", json={"esito": "accetta"}, headers=p3))["nata_id"]
    assert [o["spuntato"] for o in part(dettaglio(client, master, m["id"]), nata)["obiettivi"]] == [False] * 3
    # con il report: il progresso del report, non quello di adesso
    _ok(client.patch(f"{M}/obiettivi/{obs['Conta i forzieri']}", json={"conteggio": 3}, headers=master))
    _ok(client.post(f"{M}/partecipazioni/{pk}/report", json={"da_pg_id": KELVIN}, headers=p1), 201)
    _ok(client.patch(f"{M}/obiettivi/{obs['Conta i forzieri']}", json={"conteggio": 5}, headers=master))
    p6 = login(client, "giocatore6")
    off = _ok(client.post(f"{M}/partecipazioni/{pk}/condividi", json={"da_pg_id": ERIC, "a_pg_id": 6,
                                                                      "con_progresso": True}, headers=p2), 201)
    nata = _ok(client.post(f"{M}/offerte/{off['id']}", json={"esito": "accetta"}, headers=p6))["nata_id"]
    pn = part(dettaglio(client, master, m["id"]), nata)
    assert [(o["testo"], o["spuntato"], o["conteggio"]) for o in pn["obiettivi"]] == [
        ("Trova il ladro", True, 0), ("Conta i forzieri", False, 3), ("Il ladro è il fratello", False, 0)]
    # il titolare che condivide dà il suo progresso di adesso, come prima
    off = _ok(client.post(f"{M}/partecipazioni/{pk}/condividi", json={"da_pg_id": KELVIN, "a_pg_id": 5,
                                                                      "con_progresso": True}, headers=p1), 201)
    nata = _ok(client.post(f"{M}/offerte/{off['id']}", json={"esito": "accetta"},
                           headers=login(client, "giocatore5")))["nata_id"]
    assert part(dettaglio(client, master, m["id"]), nata)["obiettivi"][1]["conteggio"] == 5


# ---------------------------------------------------------------- D280

def test_d280_il_giocatore_prende_una_missione_che_conosce(client, master, p1, p2):
    taglia = per_titolo(client, p1, "Taglia su Dante")
    assert taglia["partecipazioni"] == []
    r = _ok(client.post(f"{M}/{taglia['id']}/prendi", json={"pg_id": KELVIN}, headers=p1), 201)
    p = part(r, r["partecipazione_id"])
    assert p["titolare"]["id"] == KELVIN and p["stato"] == "aperta" and p["finali"][0]["scade_a"] is not None
    # già in corso: no; un altro la prende anche lui (il limite conta le chiusure riuscite)
    assert "in corso" in _ok(client.post(f"{M}/{taglia['id']}/prendi", json={"pg_id": KELVIN}, headers=p1),
                             409)["detail"]
    _ok(client.post(f"{M}/{taglia['id']}/prendi", json={"pg_id": ERIC}, headers=p2), 201)
    # chi non la conosce non la trova; il PG di un altro non è suo
    p6 = login(client, "giocatore6")  # Dante
    _ok(client.post(f"{M}/{taglia['id']}/prendi", json={"pg_id": 6}, headers=p6), 404)
    _ok(client.post(f"{M}/{taglia['id']}/prendi", json={"pg_id": ERIC}, headers=p1), 404)
    # i limiti della missione: una volta per titolare
    m = crea(client, master, titolo="La chiamata alle armi", pubblica=True, max_per_titolare=1)
    finale(client, master, missione_id=m["id"], titolo="Disertato", fallimento=True)
    r = _ok(client.post(f"{M}/{m['id']}/prendi", json={"pg_id": KELVIN}, headers=p1), 201)
    chiudi(client, master, r["partecipazione_id"], part(r, r["partecipazione_id"])["finali"][0]["id"])
    assert "massimo" in _ok(client.post(f"{M}/{m['id']}/prendi", json={"pg_id": KELVIN}, headers=p1),
                            409)["detail"]


def test_d280_per_il_gruppo_la_prende_il_capogruppo(client, master, p1, p2):
    m = crea(client, master, titolo="La bestia del guado", pubblica=True)
    finale(client, master, missione_id=m["id"], titolo="Abbattuta")
    _ok(client.patch(f"/api/gruppi/{id_gruppo()}", json={"capogruppo": {"tipo": "pg", "id": ERIC}}, headers=master))
    r = client.post(f"{M}/{m['id']}/prendi", json={"pg_id": KELVIN, "per_gruppo": True}, headers=p1)
    assert r.status_code == 409 and "Eric" in r.json()["detail"]
    r = _ok(client.post(f"{M}/{m['id']}/prendi", json={"pg_id": ERIC, "per_gruppo": True}, headers=p2), 201)
    assert part(r, r["partecipazione_id"])["titolare"]["tipo"] == "gruppo"
    # il gruppo la tiene: Kelvin la vede in corso (è del suo gruppo), e il gruppo non la riprende
    assert any(p["id"] == r["partecipazione_id"] for p in per_titolo(client, p1, "La bestia del guado")["partecipazioni"])
    _ok(client.post(f"{M}/{m['id']}/prendi", json={"pg_id": ERIC, "per_gruppo": True}, headers=p2), 409)
    # senza capogruppo, qualunque membro
    _ok(client.patch(f"/api/gruppi/{id_gruppo()}", json={"capogruppo": None}, headers=master))
    m2 = crea(client, master, titolo="Il ponte sul fiume", pubblica=True)
    _ok(client.post(f"{M}/{m2['id']}/prendi", json={"pg_id": KELVIN, "per_gruppo": True}, headers=p1), 201)


# ---------------------------------------------------------------- D281 (conferma)

def test_d281_per_condividere_si_vedono_tutti_i_giocatori(client, master, p1):
    d = _ok(client.get(f"{M}/destinatari", headers=p1))
    with SessionLocal() as db:
        from app.models import Character
        from app import organizzazioni as OR
        altri = {c.id for c in db.scalars(select(Character)) if c.owner_id is not None and c.id != KELVIN
                 and c.owner_id != db.get(Character, KELVIN).owner_id}
        # D332: i «gruppi» a cui condividere sono le organizzazioni che non sono regni (anche le gilde dell'esempio)
        gruppi = {g.voce_id for g in OR.tutte(db, archiviate=False) if not OR.ha(db, g, OR.CITTADINANZA)}
    assert {x["id"] for x in d["pg"]} == altri and {g["id"] for g in d["gruppi"]} == gruppi
    assert all(x["giocatore"] for x in d["pg"])


# ---------------------------------------------------------------- D284

def _status_mantenuto() -> int:
    with SessionLocal() as db:
        s = ST.crea(db, "Benedizione del santuario", polarita="buono", durata_suggerita_origine=True)
        db.commit()
        return s.voce_id


def test_d284_lo_status_finche_l_origine_lo_mantiene_chiede_una_durata(client, master):
    sid = _status_mantenuto()
    voci = {v["id"]: v for v in _ok(client.get(f"{M}/voci", headers=master))["voci"]}
    assert voci[sid]["durata_necessaria"] is True
    assert not any(v["durata_necessaria"] for v in voci.values() if v["id"] != sid and v["tipo"] != "status")
    m = crea(client, master, titolo="Il santuario")
    # definirla senza durata: 422 con il motivo; con la durata sì
    r = client.post(f"{M}/finali", json={"missione_id": m["id"], "titolo": "Benedetti", "ricompense": [
        {"voce_id": sid}]}, headers=master)
    assert r.status_code == 422 and "finché l'origine lo mantiene" in r.json()["detail"] and "D284" in r.json()["detail"]
    finale(client, master, missione_id=m["id"], titolo="Benedetti", ricompense=[{"voce_id": sid, "durata_s": 3600}])
    d = apri(client, master, m["id"])
    pid = d["partecipazione_id"]
    fid = part(d, pid)["finali"][0]["id"]
    # chiuderla senza durata: 422; con la durata arriva per quel tempo
    r = client.post(f"{M}/partecipazioni/{pid}/chiudi", json={"finale_id": fid, "ricompense": [{"voce_id": sid}]},
                    headers=master)
    assert r.status_code == 422 and "D284" in r.json()["detail"]
    assert part(dettaglio(client, master, m["id"]), pid)["stato"] == "aperta"
    r = chiudi(client, master, pid, fid, ricompense=[{"voce_id": sid, "durata_s": 7200}])
    assert r["consegne"][0]["consegnata"] is True
    from test_missioni_1c import _durata_su
    assert _durata_su(KELVIN, sid) == [7200]


# ---------------------------------------------------------------- tecnica (a): l'id assurdo

def test_un_id_fuori_dagli_interi_di_sqlite_e_un_404(client, master, p1):
    for url in (f"/api/characters/{ENORME}", f"/api/talenti/pg/{ENORME}", f"/api/talenti/png/{ENORME}",
                f"{M}/{ENORME}", f"{M}?pg_id={ENORME}", f"/api/characters/{-ENORME}"):
        r = client.get(url, headers=master)
        assert r.status_code == 404, (url, r.status_code, r.text)
    for url, corpo in ((f"/api/devozione/png/{ENORME}", {"dio_id": 1}), (f"/api/titoli/pg/{ENORME}", {"titolo_id": 1}),
                       (f"/api/classi/png/{ENORME}", {"classe_id": 1}),
                       (f"{M}/partecipazioni/{ENORME}/report", {"da_pg_id": KELVIN}),
                       (f"{M}/1/prendi", {"pg_id": ENORME})):
        r = client.post(url, json=corpo, headers=master)
        assert r.status_code == 404, (url, r.status_code, r.text)
    assert client.get(f"/api/characters/{ENORME}", headers=p1).status_code == 404


# ---------------------------------------------------------------- la revisione 0065

def test_revisione_0065_avanti_e_indietro(client, master, p1, caplog):
    m, pk, _ = _giudicata(client, master)
    _ok(client.post(f"{M}/partecipazioni/{pk}/report", json={"da_pg_id": KELVIN, "nota": "Uno"}, headers=p1), 201)
    engine.dispose()
    with caplog.at_level(logging.WARNING, logger="alembic.runtime.migration"):
        with engine.connect() as conn:
            command.downgrade(_config(conn), "0064")
    assert "1 report ai committenti si perdono" in caplog.text
    with engine.connect() as conn:
        assert "missione_report" not in inspect(conn).get_table_names()
    engine.dispose()
    assert prepara(config.DATABASE_URL, copia=False)["da"] == "0064"
    assert verifica(engine) == []
    pv = part(dettaglio(client, master, m["id"]), pk)
    assert pv["report"] == []
    _ok(client.post(f"{M}/partecipazioni/{pk}/report", json={"da_pg_id": KELVIN}, headers=p1), 201)
    with SessionLocal() as db:
        assert db.scalar(select(Voce.id).limit(1)) is not None


def test_d285_il_titolare_sceglie_che_cosa_riferire(client, master, p1, p2):
    """D285: il report riferisce gli obiettivi che il titolare sceglie fra quelli che conosce; ciò che tace il
    committente lo sa solo da un report di prima (per ogni obiettivo vale l'ultimo report che ne parla). Mentire non
    si può: le spunte riferite sono quelle vere, e un obiettivo che non conosce non si riferisce."""
    m, pk, obs = _giudicata(client, master)
    ladro, forzieri = obs["Trova il ladro"], obs["Conta i forzieri"]
    _ok(client.patch(f"{M}/obiettivi/{forzieri}", json={"conteggio": 2}, headers=master))
    _ok(client.post(f"{M}/partecipazioni/{pk}/report", json={"da_pg_id": KELVIN, "obiettivi": [forzieri]},
                    headers=p1), 201)
    spunta(client, master, ladro)
    _ok(client.patch(f"{M}/obiettivi/{forzieri}", json={"conteggio": 4}, headers=master))
    # tace i forzieri, riferisce solo il ladro: dei forzieri Eric sa ancora i 2 del report di prima
    _ok(client.post(f"{M}/partecipazioni/{pk}/report", json={"da_pg_id": KELVIN, "obiettivi": [ladro]},
                    headers=p1), 201)
    pv = part(dettaglio(client, p2, m["id"]), pk)
    assert [(o["testo"], o["spuntato"], o["conteggio"]) for o in pv["obiettivi"]] == [
        ("Trova il ladro", True, 0), ("Conta i forzieri", False, 2)]
    assert [o["testo"] for o in pv["report"][-1]["obiettivi"]] == ["Trova il ladro"]
    # un obiettivo segreto non rivelato a Kelvin non si può riferire
    segreto = next(o["id"] for o in part(dettaglio(client, master, m["id"]), pk)["obiettivi"] if o["segreto"])
    _ok(client.post(f"{M}/partecipazioni/{pk}/report", json={"da_pg_id": KELVIN, "obiettivi": [segreto]},
                    headers=p1), 422)
