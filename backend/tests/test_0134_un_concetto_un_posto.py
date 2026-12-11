"""La revisione 0134 (D534): rarità e slot nel catalogo, doppioni e doppi modelli (mappa A001, T5 e T6)."""
from sqlalchemy import select

from app.db import SessionLocal
from app import abilita as AB


# ================================================================ D526: abilità, flag, avvisi

def test_cio_che_usa_il_motore_resta_protetto(client, master):
    """D526: il flag «usata dal motore» non si tocca dall'editor e protegge dall'archiviazione."""
    stat = next(s for s in client.get("/api/catalogo/statistiche", headers=master).json()["statistiche"] if s["codice"] == "STR")
    assert stat["di_sistema"] is True and "di_sistema" not in stat["flags"]
    r = client.post(f"/api/catalogo/statistiche/{stat['id']}/archivia", headers=master)
    assert r.status_code == 422 and "non si archivia" in r.text


def test_i_campi_di_un_abilita_valgono_per_ogni_sottotipo(client, master):
    """D526: un'attiva con una sfera, un livello di lancio e la potenza della Fede."""
    cat = client.get("/api/abilita", headers=master).json()
    vis = next(s["id"] for s in cat["sfere"] if s["codice"] == "Vis")
    r = client.post("/api/abilita", headers=master, json={
        "tipo": "attiva", "nome": "Onda runica", "sfere": [vis], "livello_lancio": 2, "potenza_a": 10, "potenza_b": 1,
        "mech": None})
    assert r.status_code == 201, r.text
    d = next(x for x in r.json()["abilita"] if x["nome"] == "Onda runica")
    assert [s["codice"] for s in d["sfere"]] == ["Vis"] and len(d["tipi_danno"]) == 1
    with SessionLocal() as db:
        a = AB.per_id(db, d["id"])
        assert AB.potenza(a, 5)["valore"] == 15


# ================================================================ D536: fiducia, «cosa sa» e debiti sono note del Master

def test_le_note_dei_png_le_vede_solo_il_master(client, master, p1):
    """Nessuna rotta di lettura dice a un giocatore che cosa il Master si è annotato su un PNG."""
    from app.main import app
    from app.models import Npc
    with SessionLocal() as db:
        for n in db.scalars(select(Npc)):
            n.note = "NOTASEGRETA"
        db.commit()
        nid = db.scalar(select(Npc.id))
    sue = next(n for n in client.get("/api/npcs", headers=master).json() if n["id"] == nid)
    assert sue["note"] == "NOTASEGRETA"
    lette = 0
    for path, metodi in app.openapi()["paths"].items():
        if "get" not in metodi or not path.startswith("/api/"):
            continue
        url = path.replace("{npc_id}", str(nid)).replace("{cid}", "1").replace("{tipo}", "npc")
        for pezzo in [x for x in url.split("/") if x.startswith("{")]:
            url = url.replace(pezzo, "1")
        risposta = client.get(url, headers=p1)
        lette += risposta.status_code == 200
        assert "NOTASEGRETA" not in risposta.text, url
    assert lette > 30
