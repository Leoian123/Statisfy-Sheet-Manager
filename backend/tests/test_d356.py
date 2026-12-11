"""D356 (e D1, D4, D6): gli status nelle meccaniche per id, e lo status creato al volo dall'editor delle meccaniche
come abbozzo (revisione 0077; docs/migrazione/REGOLE/status.md, «Che cos'è uno status»)."""


from app import status
from app import tipi_danno as TD
from app.db import SessionLocal
from app.mech_templates import E as EFF, M
from app.models import Voce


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
    # salvata per id; l'editor la riceve per id (`mech`), il riepilogo dice il nome
    effs = a["mech"]["effetti"]
    assert (effs[0]["condizioni"][0]["status"], effs[1]["azione"]["applicazione"]["status_id"], effs[2]["azione"]["status"]) == (rif, sid, rif)
    nomi = a["mech"]["effetti"]
    assert (nomi[0]["condizioni"][0]["status"], nomi[1]["azione"]["applicazione"]["status_id"], nomi[2]["azione"]["status"]) == (rif, sid, rif)
    assert "Fuoco sacro" in a["mech_testo"]
    # il Master rinomina lo status: l'abilità lo trova ancora (per id) e lo mostra con il nome nuovo
    _ok(client.patch(f"/api/status/{sid}", json={"nome": "Fiamma divina"}, headers=master))
    a = next(x for x in _ok(client.get("/api/abilita", headers=master))["abilita"] if x["id"] == ab["id"])
    assert a["mech"]["effetti"][1]["azione"]["applicazione"]["status_id"] == sid
    assert "Fiamma divina" in a["mech_testo"] and "Fuoco sacro" not in a["mech_testo"]
    # e salvarla di nuovo così come l'editor la riceve la lascia identica (andata e ritorno)
    r = _ok(client.patch(f"/api/abilita/{ab['id']}", json={"mech": a["mech"]}, headers=master))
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
