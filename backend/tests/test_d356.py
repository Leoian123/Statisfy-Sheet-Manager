"""D356 (e D1, D4, D6): gli status nelle meccaniche per id, e lo status creato al volo dall'editor delle meccaniche
come abbozzo (revisione 0077; docs/migrazione/REGOLE/status.md, «Che cos'è uno status»)."""
import logging

from alembic import command
import pytest
from sqlalchemy import select

from app import abilita as AB
from app import status
from app import tipi_danno as TD
from app.db import SessionLocal, engine
from app.mech_templates import E as EFF, M
from app.models import Abilita, Voce
from migrations.runner import _config, verifica


def _ok(r, atteso=200):
    assert r.status_code == atteso, r.text
    return r.json() if r.content else None


def _abbozzo(client, h, nome, polarita="cattivo"):
    return _ok(client.post("/api/status", json={"nome": nome, "polarita": polarita, "abbozzo": True}, headers=h), 201)["id"]


def _voc(client, h) -> dict:
    return _ok(client.get("/api/forge/meta", headers=h))["mech"]["status"]["status"]


def test_d356_lo_status_nasce_abbozzo_dall_editor_e_il_master_lo_completa(client, master, p1):
    sid = _abbozzo(client, master, "Fuoco sacro")
    cat = _ok(client.get("/api/status", headers=master))
    s = next(x for x in cat["status"] if x["id"] == sid)
    assert (s["nome"], s["polarita"], s["abbozzo"], s["archiviata"]) == ("Fuoco sacro", "cattivo", True, False)
    # fra i «da completare»: lo stato della voce è quello di ogni abbozzo (D6)
    with SessionLocal() as db:
        assert db.get(Voce, sid).stato == "abbozzo"
    # l'editor delle meccaniche lo trova subito, per id, e sa che è un abbozzo
    v = _voc(client, master)[str(sid)]
    assert (v["id"], v["nome"], v["polarita"], v.get("abbozzo")) == (sid, "Fuoco sacro", "cattivo", True)
    # il giocatore non crea status (D4: lo crea il Master)
    _ok(client.post("/api/status", json={"nome": "Rabbia", "polarita": "buono", "abbozzo": True}, headers=p1), 403)
    # il Master lo cura nel suo editor: diventa definito, e il campo `abbozzo` non torna indietro
    _ok(client.patch(f"/api/status/{sid}", json={"descrizione": "Brucia i non morti.", "abbozzo": True}, headers=master))
    with SessionLocal() as db:
        assert db.get(Voce, sid).stato == "definita"
    assert not next(x for x in _ok(client.get("/api/status", headers=master))["status"] if x["id"] == sid)["abbozzo"]
    # uno status creato nel suo editor nasce definito, come sempre
    altro = _ok(client.post("/api/status", json={"nome": "Unto", "polarita": "cattivo"}, headers=master), 201)["id"]
    with SessionLocal() as db:
        assert db.get(Voce, altro).stato == "definita"


def test_d356_la_meccanica_indica_lo_status_per_id_e_lo_ritrova_rinominato(client, master):
    sid = _abbozzo(client, master, "Fuoco sacro")
    rif = TD.rif_voce(sid)
    mech = M(EFF("danno", {"base": "fissa", "min": 5, "tipo": "fisico"},
                 condizioni=[{"soggetto": "bersaglio", "test": "ha_status", "status": rif}]),
             EFF("status_applica", lato="nemico", applicazione={"status_id": sid, "durata_s": 12}),
             EFF("status_rimuovi", lato="se", status=rif), tipo="skill")
    ab = _ok(client.post("/api/abilita", json={"tipo": "skill", "nome": "Rogo", "mech": mech}, headers=master), 201)
    a = next(x for x in ab["abilita"] if x["id"] == ab["id"])
    # salvata per id; l'editor la riceve per id (`mech_nomi`), il riepilogo dice il nome
    effs = a["mech"]["effetti"]
    assert (effs[0]["condizioni"][0]["status"], effs[1]["azione"]["applicazione"]["status_id"], effs[2]["azione"]["status"]) == (rif, sid, rif)
    nomi = a["mech_nomi"]["effetti"]
    assert (nomi[0]["condizioni"][0]["status"], nomi[1]["azione"]["applicazione"]["status_id"], nomi[2]["azione"]["status"]) == (rif, sid, rif)
    assert "Fuoco sacro" in a["mech_testo"]
    # il Master rinomina lo status: l'abilità lo trova ancora (per id) e lo mostra con il nome nuovo
    _ok(client.patch(f"/api/status/{sid}", json={"nome": "Fiamma divina"}, headers=master))
    a = next(x for x in _ok(client.get("/api/abilita", headers=master))["abilita"] if x["id"] == ab["id"])
    assert a["mech"]["effetti"][1]["azione"]["applicazione"]["status_id"] == sid
    assert "Fiamma divina" in a["mech_testo"] and "Fuoco sacro" not in a["mech_testo"]
    # e salvarla di nuovo così come l'editor la riceve la lascia identica (andata e ritorno)
    r = _ok(client.patch(f"/api/abilita/{ab['id']}", json={"mech": a["mech_nomi"]}, headers=master))
    assert next(x for x in r["abilita"] if x["id"] == ab["id"])["mech"] == a["mech"]


def test_d356_i_modelli_e_l_anteprima_della_forgia_lavorano_per_id(client, master):
    voc = _ok(client.get("/api/forge/meta", headers=master))["mech"]
    veleno = next(int(k) for k, v in voc["status"]["status"].items() if v["nome"] == "Veleno")
    # i modelli scrivono i nomi di partenza: l'editor li riceve per id
    con = [t for t in voc["templates"] if any((e.get("azione") or {}).get("applicazione") for e in t["mech"]["effetti"])]
    assert con and all(isinstance(e["azione"]["applicazione"]["status_id"], int)
                       for t in con for e in t["mech"]["effetti"] if (e.get("azione") or {}).get("applicazione"))
    # l'anteprima della Forgia descrive la bozza con il nome dello status scelto per id
    from app import forge
    from app.routers import forge as rotte
    bozza = {"mech": M(EFF("status_applica", lato="nemico", applicazione={"status_id": veleno, "durata_s": 18}), tipo="skill")}
    with SessionLocal() as db:
        testo = forge.preview("skills", bozza, rotte._ctx(db))["computed"]["mech"]["text"]
    assert "Veleno" in testo and "voce:" not in testo and str(veleno) not in testo.split("Veleno")[0]


@pytest.mark.revisione
def test_revisione_0077_converte_i_nomi_in_id_e_lascia_quelli_ignoti(client, master, caplog):
    sid = _abbozzo(client, master, "Fuoco sacro")
    ab = _ok(client.post("/api/abilita", json={"tipo": "skill", "nome": "Rogo", "mech": M(EFF(
        "status_applica", lato="nemico", applicazione={"status_id": sid}), tipo="skill")}, headers=master), 201)["id"]
    with SessionLocal() as db:
        veleno = status.id_di(db, "Veleno")
    # una meccanica scritta con i nomi (prima degli editor per id), con un alias, maiuscole diverse e un nome ignoto
    a_nomi = M(EFF("danno", {"base": "fissa", "min": 5, "tipo": "fisico"},
                   condizioni=[{"soggetto": "bersaglio", "test": "ha_status", "status": "fuoco  SACRO"},
                               {"soggetto": "bersaglio", "test": "non_ha_status", "status": "Unto"}],
                   figli=[EFF("status_rimuovi", lato="se", status="Veleno")]),
               EFF("status_applica", lato="nemico", applicazione={"status_id": "voce:%d" % sid}), tipo="skill")
    a_nomi["costi"] = [{"risorsa": "stack", "status": "Veleno", "valore": 1, "per": "lancio"}]
    with SessionLocal() as db:
        db.get(Abilita, ab).mech = a_nomi
        db.commit()
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0076")  # D368: con la 0078 «-1» non arriva più sotto la 0077
    with SessionLocal() as db:
        assert db.scalar(select(Abilita.mech).where(Abilita.voce_id == ab)) == a_nomi  # all'indietro nulla si riscrive
    engine.dispose()
    with caplog.at_level(logging.INFO, logger="alembic.runtime.migration"), engine.connect() as conn:
        command.upgrade(_config(conn), "head")
    assert "Revisione 0077" in caplog.text and "4 riferimenti a status convertiti per id, 1 nomi non trovati" in caplog.text
    assert "«Unto» (1 volte) non è uno status del catalogo" in caplog.text
    with SessionLocal() as db:
        m = db.get(Abilita, ab).mech
    e0 = m["effetti"][0]
    assert [c["status"] for c in e0["condizioni"]] == [TD.rif_voce(sid), "Unto"]  # l'ignoto resta, non si inventa
    assert e0["figli"][0]["azione"]["status"] == TD.rif_voce(veleno)
    assert m["effetti"][1]["azione"]["applicazione"]["status_id"] == sid
    assert m["costi"][0]["status"] == TD.rif_voce(veleno)
    # idempotente: una seconda volta non trova nulla da convertire
    engine.dispose()
    with engine.connect() as conn:
        command.downgrade(_config(conn), "0076")  # D368: con la 0078 «-1» non arriva più sotto la 0077
    caplog.clear()
    engine.dispose()
    with caplog.at_level(logging.INFO, logger="alembic.runtime.migration"), engine.connect() as conn:
        command.upgrade(_config(conn), "head")
    assert "0 riferimenti a status convertiti per id" in caplog.text
    with SessionLocal() as db:
        assert db.get(Abilita, ab).mech == m
    assert verifica(engine) == []
    # le meccaniche scritte con i nomi restano leggibili dal programma
    with SessionLocal() as db:
        assert AB.descrivi(AB.tabella(db), m)
